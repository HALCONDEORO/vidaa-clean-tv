#!/usr/bin/env python3
"""classify_dns_log.py - aggregate a DNS query log and classify domains against a blocklist.

Part of VIDAA Clean TV. Standard library only, no network access.

Accepted inputs (auto-detected):
  - AdGuard Home query log JSON export ({"data": [{"question": {"name": ...}, "client": ..., "reason": ...}, ...]})
  - Pi-hole FTL database (pihole-FTL.db, SQLite 'queries' table)
  - dnsmasq log lines ('query[A] example.com from 192.0.2.10')
  - plain text, one domain per line

Examples:
  python3 classify_dns_log.py querylog.json --client 192.0.2.50 \
      --blocklist Blocked_Domains.txt --min-count 3
  python3 classify_dns_log.py dnsmasq.log --rules
"""

import argparse
import json
import math
import sqlite3
from datetime import datetime, timezone
import os
import re
import sys
import urllib.parse
from collections import Counter

DNSMASQ_RE = re.compile(r"\bquery\[[A-Z]+\]\s+([A-Za-z0-9._-]+)\s+from\s+(\S+)")
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([A-Za-z0-9_](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?\.)+[A-Za-z]{2,63}\.?$")
ADGUARD_RULE_RE = re.compile(r"^\|\|([^\s^/]+)\^$")
RFC3339_FRACTION_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2})\.(\d+)(Z|[+-]\d{2}:?\d{2})?$")


def norm(domain):
    return domain.strip().lower().rstrip(".")


def parse_timestamp(value):
    """Parse an AdGuard 'time' field to an aware datetime; None if unusable.

    AdGuard Home formats entry times with Go's RFC3339Nano, which emits 1-9
    fractional-second digits. fromisoformat before Python 3.11 accepts only
    exactly 3 or 6, so normalize the fraction to microseconds first.
    Truncation matches the 3.11+ parser, and minute buckets need no more.
    """
    if not value:
        return None
    text = str(value).strip()
    fraction = RFC3339_FRACTION_RE.match(text)
    if fraction:
        text = "%s.%s%s" % (fraction.group(1),
                            (fraction.group(2) + "000000")[:6],
                            fraction.group(3) or "")
    try:
        ts = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    try:
        return ts.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


SQLITE_MAGIC = b"SQLite format 3\x00"

# Pi-hole FTL status codes (enum query_status in pi-hole/FTL src/enums.h)
# that mean the query was blocked rather than answered from cache or
# forwarded: 1 GRAVITY, 4 REGEX, 5 DENYLIST, 6 EXTERNAL_BLOCKED_IP,
# 7 EXTERNAL_BLOCKED_NULL, 8 EXTERNAL_BLOCKED_NXRA, 9 GRAVITY_CNAME,
# 10 REGEX_CNAME, 11 DENYLIST_CNAME, 18 EXTERNAL_BLOCKED_EDE15 (v6).
PIHOLE_BLOCKED_STATUSES = frozenset({1, 4, 5, 6, 7, 8, 9, 10, 11, 18})


def iter_queries_pihole_ftl(path):
    """Yield (domain, client, filtered, timestamp) from a Pi-hole FTL database.

    Read-only: the database is opened with mode=ro so a live Pi-hole file is
    never modified. Timestamps are unix epoch seconds, matching --timeline.
    """
    uri = "file:%s?mode=ro" % urllib.parse.quote(os.path.abspath(path))
    try:
        conn = sqlite3.connect(uri, uri=True)
        try:
            rows = conn.execute("SELECT domain, client, status, timestamp FROM queries")
            for domain, client, status, ts in rows:
                if not isinstance(domain, str) or not DOMAIN_RE.fullmatch(domain.strip()):
                    continue
                stamp = None
                if isinstance(ts, (int, float)):
                    try:
                        stamp = datetime.fromtimestamp(ts, tz=timezone.utc)
                    except (ValueError, OverflowError, OSError):
                        stamp = None
                yield (norm(domain), str(client or ""),
                       status in PIHOLE_BLOCKED_STATUSES, stamp)
        finally:
            conn.close()
    except sqlite3.Error:
        raise ValueError("Cannot read the Pi-hole FTL database: expected the SQLite "
                         "queries table (domain, client, status, timestamp). "
                         "Copy /etc/pihole/pihole-FTL.db and classify the copy.") from None


def _unique_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def iter_queries_adguard_jsonl(path):
    """Read a local copy of AdGuard Home's native log, without network access.

    Only QH, IP, T and Result.IsFiltered are consumed. The upstream internal
    format is unstable. Reject malformed records without echoing private data.
    """
    with open(path, encoding="utf-8-sig") as stream:
        for lineno, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line, object_pairs_hook=_unique_json_keys)
                if not isinstance(entry, dict):
                    raise ValueError
                domain = entry.get("QH")
                client = entry.get("IP")
                stamp = entry.get("T")
                result = entry.get("Result")
                if (not isinstance(domain, str)
                        or not DOMAIN_RE.fullmatch(domain.strip())
                        or not isinstance(client, str)
                        or not isinstance(stamp, str)
                        or not isinstance(result, dict)
                        or not isinstance(result.get("IsFiltered", False), bool)):
                    raise ValueError
                timestamp = parse_timestamp(stamp)
                if timestamp is None:
                    raise ValueError
                yield norm(domain), client, result.get("IsFiltered", False), timestamp
            except (ValueError, RecursionError):
                raise ValueError("Invalid native AdGuard JSONL record on line %d; "
                                 "private input values are not shown" % lineno) from None
            except UnicodeError:
                raise ValueError("Native AdGuard JSONL must be UTF-8") from None


def _iter_dnsmasq_only(text):
    """Yield dnsmasq queries; other log lines are skipped, never read as hostnames."""
    matched = False
    for line in text.splitlines():
        m = DNSMASQ_RE.search(line)
        if m:
            matched = True
            if DOMAIN_RE.fullmatch(m.group(1)):
                yield norm(m.group(1)), m.group(2), False, None
    if not matched:
        raise ValueError("Input does not match --format dnsmasq: no query lines found")


INPUT_FORMATS = ("auto", "adguard", "adguard-jsonl", "pihole-ftl", "dnsmasq")


def iter_queries_timed(path, input_format="auto"):
    """Yield (domain, client, filtered, timestamp_or_None) from any supported input.

    AdGuard Home JSON exports and Pi-hole FTL databases carry timestamps;
    dnsmasq and plain lists yield None in the last field.

    Only "auto" detects the format. Any other name selects that parser alone
    and raises ValueError, without input values, when the file does not match.
    """
    if input_format not in INPUT_FORMATS:
        raise ValueError("Unknown input format; use one of: " + ", ".join(INPUT_FORMATS))
    if input_format == "adguard-jsonl":
        yield from iter_queries_adguard_jsonl(path)
        return
    with open(path, "rb") as fh:
        magic = fh.read(len(SQLITE_MAGIC))
    is_sqlite = magic == SQLITE_MAGIC
    if input_format == "pihole-ftl" and not is_sqlite:
        raise ValueError("Input does not match --format pihole-ftl: not a SQLite database")
    if input_format in ("adguard", "dnsmasq") and is_sqlite:
        raise ValueError("Input does not match --format %s: it is a SQLite database"
                         % input_format)
    if is_sqlite:
        yield from iter_queries_pihole_ftl(path)
        return
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, RecursionError):
        # RecursionError: JSON nested beyond the interpreter limit is not a
        # usable log; treat it like any other unrecognized format.
        data = None
    if input_format == "dnsmasq":
        if isinstance(data, (dict, list)):
            raise ValueError("Input does not match --format dnsmasq: it is JSON")
        yield from _iter_dnsmasq_only(text)
        return
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        for entry in data["data"]:
            if not isinstance(entry, dict):
                continue
            question = entry.get("question")
            if not isinstance(question, dict):
                continue
            raw_name = question.get("name")
            if not isinstance(raw_name, str):
                continue
            # Validate before norm strips the optional DNS root dot.
            # Multiple trailing dots must not become a different valid name.
            if not DOMAIN_RE.fullmatch(raw_name.strip()):
                continue
            name = norm(raw_name)
            client_info = entry.get("client_info")
            if not isinstance(client_info, dict):
                client_info = {}
            client = entry.get("client") or client_info.get("name") or ""
            if not isinstance(client, str):
                client = ""
            reason = str(entry.get("reason") or "")
            yield name, str(client), reason.startswith("Filtered"), parse_timestamp(entry.get("time"))
        return
    if input_format == "adguard":
        raise ValueError("Input does not match --format adguard: expected a JSON "
                         "export with a \"data\" list")
    for line in text.splitlines():
        m = DNSMASQ_RE.search(line)
        if m:
            raw_name = m.group(1)
            if DOMAIN_RE.fullmatch(raw_name):
                yield norm(raw_name), m.group(2), False, None
            continue
        candidate = line.strip()
        if DOMAIN_RE.fullmatch(candidate):
            yield norm(candidate), "", False, None


def iter_queries(path, input_format="auto"):
    """Yield (domain, client, filtered) tuples from any supported input format."""
    for domain, client, filtered, _ts in iter_queries_timed(path, input_format):
        yield domain, client, filtered


def load_blocklist(path):
    """Return {domain: include_subdomains}, preserving each rule's scope.

    Comment styles skipped: AdGuard '!', '#', '[' headers and '//' (the
    annotated format the upstream list currently uses). Only plain hostnames
    and unconditional ||hostname^ rules are supported, not filter options,
    exceptions or wildcard matching. Reject them rather than claim coverage.
    """
    domains = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith(("!", "#", "[", "//")):
                continue
            m = ADGUARD_RULE_RE.match(line)
            domain = m.group(1) if m else line
            if not DOMAIN_RE.fullmatch(domain) or "*" in domain:
                raise ValueError(f"Unsupported blocklist entry on line {lineno}: "
                                 "use plain hostnames or unconditional ||hostname^ rules")
            domain = norm(domain)
            domains[domain] = domains.get(domain, False) or m is not None
    return domains


def is_blocked(domain, blocked):
    """Match exact plain hostnames and AdGuard rules with subdomain scope."""
    if domain in blocked:
        return True
    parts = domain.split(".")
    return any(blocked.get(".".join(parts[i:]), False)
               for i in range(1, len(parts) - 1))


def main():
    try:
        run_cli()
    except UnicodeError:
        sys.exit("Native AdGuard JSONL must be UTF-8; private input values are not shown")
    except OSError:
        sys.exit("Cannot read a local input file. Check its path and permissions.")
    except ValueError as e:
        sys.exit(str(e))


def run_cli():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logfile", help="Query log: AdGuard Home JSON, Pi-hole FTL database, dnsmasq log, or plain domain list")
    ap.add_argument("--format", choices=INPUT_FORMATS, default="auto",
                    help="Input format. auto (default) detects every format except adguard-jsonl, and is the "
                         "only choice for plain domain lists; adguard: JSON export; adguard-jsonl: local native "
                         "AdGuard Home querylog.json copy; pihole-ftl: SQLite database; dnsmasq: log lines. "
                         "An explicit format fails if the input does not match")
    ap.add_argument("--client", help="Only count queries from this client IP (e.g. the TV)")
    ap.add_argument("--clients", action="store_true",
                    help="List client identifiers and query counts to help choose --client")
    ap.add_argument("--blocklist", help="Plain-hostname or AdGuard-format list to compare against")
    ap.add_argument("--min-count", type=int, default=None,
                    help="Minimum domain query count (>= 1; table/--rules only, default: 1)")
    ap.add_argument("--rules", action="store_true", help="Print AdGuard candidate rules for unblocked domains")
    ap.add_argument("--timeline", nargs="?", const=60, type=int, metavar="MINUTES",
                    help="Per-bucket query counts over time (default 60). Needs timestamps: AdGuard JSON or Pi-hole FTL database")
    args = ap.parse_args()

    # Validate all options before reading a private log. A mode must never
    # silently discard another requested output or filtering option.
    if args.min_count is not None and args.min_count < 1:
        ap.error("--min-count must be >= 1")
    if args.clients:
        if (args.client or args.blocklist or args.rules or args.timeline is not None
                or args.min_count is not None):
            ap.error("--clients cannot be combined with --client, --blocklist, "
                     "--rules, --timeline or --min-count")
    if args.timeline is not None:
        if args.timeline < 1:
            ap.error("--timeline minutes must be >= 1")
        if args.rules or args.blocklist or args.min_count is not None:
            ap.error("--timeline cannot be combined with --rules, --blocklist or --min-count; "
                     "use --client to select a device")
    if args.min_count is None:
        args.min_count = 1

    if args.clients:
        clients = Counter()
        filtered_counts = Counter()
        for _domain, client, filtered in iter_queries(args.logfile, args.format):
            clients[client] += 1
            filtered_counts[client] += int(filtered)
        if not clients:
            sys.exit("No DNS queries found. Check the input format (see --help).")
        print("client\tqueries\tfiltered")
        for client, count in sorted(clients.items(), key=lambda item: (-item[1], item[0])):
            # Escape controls; a literal prefix also prevents spreadsheet formulas.
            label = "client:" + json.dumps(client, ensure_ascii=True) if client else "<unknown>"
            print(f"{label}\t{count}\t{filtered_counts[client]}")
        return

    if args.timeline is not None:
        buckets = Counter()
        bucket_filtered = Counter()
        untimed = 0
        for domain, client, filtered, ts in iter_queries_timed(args.logfile, args.format):
            if args.client and client != args.client:
                continue
            if ts is None:
                untimed += 1
                continue
            try:
                epoch = math.floor(ts.timestamp())
                bucket = epoch - (epoch % (args.timeline * 60))
                # Ensure the bucket can be rendered on this platform too.
                datetime.fromtimestamp(bucket, tz=timezone.utc)
            except (ValueError, OverflowError, OSError):
                untimed += 1
                continue
            buckets[bucket] += 1
            if filtered:
                bucket_filtered[bucket] += 1
        if not buckets:
            sys.exit("No timestamped queries found. --timeline needs an AdGuard Home JSON export or a Pi-hole FTL database.")
        print(f"Timeline: {args.timeline}-minute buckets (times in UTC)")
        print("bucket_start\ttotal\tfiltered\tunblocked")
        for bucket in sorted(buckets):
            stamp = datetime.fromtimestamp(bucket, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            filt = bucket_filtered.get(bucket, 0)
            print(f"{stamp}\t{buckets[bucket]}\t{filt}\t{buckets[bucket] - filt}")
        if untimed:
            print(f"Entries without a timestamp (excluded): {untimed}")
        return

    counts = Counter()
    filtered_seen = set()
    for domain, client, filtered in iter_queries(args.logfile, args.format):
        if args.client and client != args.client:
            continue
        counts[domain] += 1
        if filtered:
            filtered_seen.add(domain)

    if not counts:
        sys.exit("No DNS queries found. Check the input format (see --help).")

    try:
        blocked = load_blocklist(args.blocklist) if args.blocklist else {}
    except ValueError as e:
        sys.exit(str(e))

    if args.rules:
        for domain, count in sorted(counts.items()):
            if count >= args.min_count and not is_blocked(domain, blocked):
                print(f"||{domain}^")
        return

    print("domain\tqueries\talready_blocked\tseen_filtered")
    for domain, count in counts.most_common():
        if count < args.min_count:
            continue
        print(f"{domain}\t{count}\t{'yes' if is_blocked(domain, blocked) else 'no'}"
              f"\t{'yes' if domain in filtered_seen else 'no'}")


if __name__ == "__main__":
    main()
