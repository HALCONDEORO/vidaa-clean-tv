#!/usr/bin/env python3
"""validate_blocklist.py - validate an AdGuard-format blocklist.

Part of VIDAA Clean TV. Standard library only, no network access.

Checks:
  - every non-comment line is a well-formed AdGuard rule (||domain^) or a
    plain hostname (wildcards are unsupported)
  - no duplicate rules
  - no rule shadowed by a parent-domain rule in the same list
  - optionally, no overlap with an upstream list (--upstream FILE),
    including subdomains of upstream rules

Exit code 0 when valid, 1 with diagnostics otherwise (2 for bad arguments).

Usage:
  python3 validate_blocklist.py LIST [--upstream UPSTREAM_LIST]
                                [--candidate HOSTNAME]...

Match preview (--candidate, repeatable), printed only when LIST is valid:
  exact      a rule in LIST names the hostname itself
  parent     a ||parent^ rule in LIST covers the hostname as a subdomain
  unmatched  no rule in LIST covers it (a plain-hostname rule never covers
             its subdomains)
Example:
  python3 validate_blocklist.py my-list.txt --candidate app.example.com \\
      --candidate cdn.example.net
The preview is read-only and offline. It compares names with LIST only: it does
not apply --upstream, allowlists, client policy or other lists, sends no DNS
query, and does not show what a TV requests or whether an app will work.
A match does not change the exit code.
"""

import argparse
import re
import sys

ADGUARD_RULE_RE = re.compile(r"^\|\|([A-Za-z0-9*_.-]+)\^$")
HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)([A-Za-z0-9_](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?\.)+[A-Za-z]{2,63}$")


def parent_domains(domain):
    """Parent domains of a hostname, closest first, never the bare TLD."""
    parts = domain.split(".")
    return [".".join(parts[i:]) for i in range(1, len(parts) - 1)]


def load_rules(path):
    """Return (rules, errors): rules as list of (lineno, raw, domain)."""
    rules, errors = [], []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith(("!", "#", "[", "//")):
                continue
            m = ADGUARD_RULE_RE.match(line)
            # Recognizing glob syntax is not enough to certify redundancy or
            # upstream coverage. Refuse it rather than issue a false OK.
            if m and "*" in m.group(1):
                errors.append(f"line {lineno}: wildcard rules are unsupported: "
                              "cannot verify redundancy or upstream coverage")
                continue
            if m and HOSTNAME_RE.fullmatch(m.group(1)):
                rules.append((lineno, line, m.group(1).lower()))
            elif HOSTNAME_RE.fullmatch(line):
                rules.append((lineno, line, line.lower()))
            else:
                errors.append(f"line {lineno}: not a valid rule or hostname: {line!r}")
    return rules, errors


def candidate_hostname(value):
    """argparse type: a plain hostname, lowercased. No rules, URLs or globs."""
    if not HOSTNAME_RE.fullmatch(value):
        raise argparse.ArgumentTypeError(f"not a valid hostname: {value!r}")
    return value.lower()


def match_candidate(host, rules):
    """Return (kind, lineno, raw) for each rule covering host, closest first.

    Same scope as the redundancy checks: any rule matches its own name
    ("exact"); only ||parent^ also matches subdomains ("parent").
    """
    matches = [("exact", lineno, raw) for lineno, raw, domain in rules
               if domain == host]
    for parent in parent_domains(host):
        matches.extend(("parent", lineno, raw) for lineno, raw, domain in rules
                       if domain == parent and raw.startswith("||"))
    return matches


def print_preview(candidates, rules):
    print("PREVIEW rule-text match only; not policy/allowlist evaluation, "
          "not a DNS observation")
    for host in dict.fromkeys(candidates):
        matches = match_candidate(host, rules)
        for kind, lineno, raw in matches:
            print(f"  {host}: {kind} (line {lineno}: {raw})")
        if not matches:
            print(f"  {host}: unmatched")


def main():
    try:
        run_cli()
    except OSError:
        sys.exit("Cannot read a blocklist file. Check its path and permissions.")


def run_cli():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("listfile", help="Blocklist to validate (AdGuard format or plain hostnames)")
    ap.add_argument("--upstream", help="Upstream list; rules duplicated there are reported as errors")
    ap.add_argument("--candidate", action="append", default=[], metavar="HOSTNAME",
                    type=candidate_hostname,
                    help="Preview offline whether LIST's rules match this hostname (repeatable)")
    args = ap.parse_args()

    rules, errors = load_rules(args.listfile)

    seen = {}
    for lineno, raw, domain in rules:
        if domain in seen:
            errors.append(f"line {lineno}: duplicate of line {seen[domain]}: {raw!r}")
        else:
            seen[domain] = lineno

    # Only an AdGuard ||parent^ rule covers the whole tree. A plain hostname
    # covers itself, not its subdomains (AdGuard DNS domains-only syntax).
    tree_rules = {domain: lineno for lineno, raw, domain in rules
                  if raw.startswith("||")}
    for lineno, raw, domain in rules:
        for parent in parent_domains(domain):
            if parent in tree_rules:
                errors.append(f"line {lineno}: redundant, already covered by "
                              f"parent domain on line {tree_rules[parent]}: {raw!r}")
                break

    if args.upstream:
        upstream_rules, upstream_errors = load_rules(args.upstream)
        errors.extend(f"upstream: {e}" for e in upstream_errors)
        upstream_domains = {domain for _, _, domain in upstream_rules}
        upstream_trees = {domain for _, raw, domain in upstream_rules
                          if raw.startswith("||")}
        for lineno, raw, domain in rules:
            if (domain in upstream_trees or
                    (not raw.startswith("||") and domain in upstream_domains)):
                errors.append(f"line {lineno}: already covered by upstream: {raw!r}")
                continue
            for parent in parent_domains(domain):
                if parent in upstream_trees:
                    errors.append(f"line {lineno}: subdomain of an upstream rule, "
                                  f"already covered: {raw!r}")
                    break

    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        sys.exit(1)
    print(f"OK {args.listfile}: {len(rules)} rules valid")
    if args.candidate:
        print_preview(args.candidate, rules)


if __name__ == "__main__":
    main()
