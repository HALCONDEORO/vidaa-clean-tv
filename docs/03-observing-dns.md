# Route 3: observe what your TV talks to

Goal: replace guesses with observations. Classify queries that reached the
selected resolver during the recorded period, not every connection from the TV.

An empty log does not prove that the TV is offline, telemetry stopped or a
filter succeeded. Check the selected client, time window, export completeness
and whether a normal TV action produces entries. A lookup from a laptop tests
only that laptop's path, not the TV's. The
[AdGuard troubleshooting guide](https://adguard-dns.io/kb/adguard-home/faq/)
explains checking the resolver and query log on the device making the lookup.

Community author [carteakey's alvidaa report](https://carteakey.dev/blog/alvidaa/alvidaa/)
describes direct and encrypted DNS observations on a Hisense 50A51HUV/MTK9602.
That is model/firmware-specific reported evidence, not a Toshiba 50UV1553DB
test or proof about every VIDAA set. It motivates checking visibility, not
copying its root, firewall or update-freezing procedures. This project adds
none of those. DNS counts do not reveal payload contents or all outbound traffic.

1. Set up AdGuard Home (route 2, option A) or Pi-hole (option B) and point
   only the TV at it.
2. Use the TV normally for a day or two: home screen, YouTube, Netflix,
   settings.
3. Get the query log. AdGuard Home: export from the web UI, or use
   `scripts/fetch_query_log.py`, which pulls it from the `/control/querylog`
   API of your own AdGuard Home. Pi-hole: make a SQLite backup as described in
   [Back up a live Pi-hole database](#back-up-a-live-pi-hole-database), then
   classify that backup. Do not `cp`, `scp` or move the live file.

   Credential and data hygiene:

   - Never put the password on the command line (it lands in your shell
     history), in a chat, or in any file you might commit. The script asks
     for it without echo, or reads `ADGUARD_PASSWORD` from the environment
     of that one command.
   - Run it only against your own AdGuard Home on your own network. The
     script refuses HTTP redirects so your credentials cannot be forwarded
     to a different address. Prefer HTTPS if your AdGuard Home has it.
   - The exported `querylog.json` is a record of what your TV looked up:
     treat it as private browsing data. Keep it local and never commit it
     (it is covered by `.gitignore` along with `.env`).
   One page holds 500 entries by default; a day or two of TV traffic is often more. `--pages N` requests older offset pages, stopping on a short page (max 100 pages). If the last page is full, older entries may remain. Increasing N may fetch more, but does not prove completeness.

   Multi-page export is **not a snapshot**. Each page reads a live log; arrivals, expiry, clearing or rotation can repeat or omit entries, even if the final page is short. The exporter warns whenever it fetched multiple pages and keeps rows as returned. Do not treat row counts as unique query counts or proof that a time range is complete. Do not deduplicate by domain, timestamp or identical JSON: separate legitimate queries may share those values. The API's `older_than` filter is strictly earlier than its timestamp, so switching blindly to that cursor can omit equal-timestamp events at a page boundary. A separately obtained stable local log copy may support consistent offline analysis; this HTTP exporter does not provide that guarantee.

4. Run `scripts/classify_dns_log.py` on the export. It aggregates domains,
   marks which are already covered by the upstream blocklist, and prints
   candidate rules for the rest.
5. Add candidates one functional group at a time, test after each group, keep
   what breaks nothing. Log everything in TESTING.md.

Never add a domain you have not observed your own TV resolve.

### Catching startup and input-switch ads

Owners also report full-screen ads at power-on or when switching inputs.
To find the domains behind them instead of guessing: note the exact time,
cold-boot the TV or switch inputs once, then export the query log and
search the raw entries in the seconds around that moment. `--timeline 1`
narrows the search to the one-minute bucket that spikes, but buckets only
carry counts - the domains come from the log itself. Cross-check each
candidate against the classified table: a domain that appears only in the
seconds around the ad is a candidate; one that also serves artwork or
search shows up in normal browsing too, which is how you avoid breaking
the home screen.

```sh
python3 scripts/fetch_query_log.py --host http://192.0.2.10:3000 \
    --user admin --pages 10 -o querylog.json
python3 scripts/classify_dns_log.py querylog.json \
    --client 192.0.2.50 \
    --blocklist Blocked_Domains.txt \
    --min-count 3 --rules

# Pi-hole: same command on the verified backup (see below)
python3 scripts/classify_dns_log.py ~/ftl-capture/pihole-FTL.db \
    --client 192.0.2.50 \
    --blocklist Blocked_Domains.txt \
    --min-count 3 --rules
```

To see *when* the TV is most active, run a separate command with `--timeline` (bucket size in minutes,
default 60). It prints per-bucket counts split into filtered and unblocked:

```sh
python3 scripts/classify_dns_log.py querylog.json --client 192.0.2.50 --timeline
```

Timestamps exist in AdGuard Home JSON exports and in Pi-hole FTL
databases; dnsmasq logs and plain domain lists cannot produce a timeline. A timeline shows request volume over
time - for example whether queries spike right after you unblock a domain.
Volume says nothing about what data was sent, so use it to decide when to
look closer, not to draw conclusions about content.

### Back up a live Pi-hole database

Pi-hole FTL keeps writing to `/etc/pihole/pihole-FTL.db`, by default in
[write-ahead log (WAL) mode](https://github.com/pi-hole/FTL/blob/master/src/config/config.c)
(`database.useWAL`). Committed queries can then sit in `pihole-FTL.db-wal`
until SQLite moves them into the main file. Copying only the main file can
silently miss them, and
[copying a database while it is being written](https://sqlite.org/howtocorrupt.html#_backup_or_restore_while_a_transaction_is_active)
can produce a corrupt copy. Copying the `-wal` file as well does not help:
the separate copies are not taken at the same instant.

Use SQLite's `.backup` command instead. It uses the
[online backup API](https://sqlite.org/backup.html), reads committed WAL
content and writes one consistent file. Pi-hole
[documents this method](https://docs.pi-hole.net/database/query-database/#backup-database)
for use while FTL is running.

**1. On the Pi-hole host**, in a shell of your normal user, with FTL running.
This needs the `sqlite3` command-line tool, and free space for a second copy
of the database. If you changed `files.database`, use that path.

```sh
(
  set -eu
  umask 077
  dir=$(mktemp -d "$HOME/ftl-capture.XXXXXX")
  cd "$dir"
  sudo sqlite3 -readonly /etc/pihole/pihole-FTL.db ".backup pihole-FTL.db"
  sudo chown "$(id -u):$(id -g)" pihole-FTL.db
  chmod 600 pihole-FTL.db
  printf 'Backup ready in: %s\n' "$dir"
)
```

- `sudo` is there because the live file is normally not readable by other
  users. Do not loosen permissions on `/etc/pihole` or its files instead.
- [`-readonly`](https://sqlite.org/cli.html) stops this connection from
  changing database content. SQLite may still use the live `-shm` file to
  coordinate locks; that is
  [normal for WAL readers](https://sqlite.org/wal.html).
  Never delete the live `-wal` or `-shm` file, and do not add `immutable=1`:
  it tells SQLite to ignore changes and locking on a file that is changing.
- The new directory is accessible only to your user (and root), and the backup
  only readable by you (and root).
- Run it on the machine that runs FTL, not over a network share:
  [WAL does not work over a network filesystem](https://sqlite.org/wal.html).
- If another process writes during the backup, SQLite may start the copy
  again. If the command reports an error, no "Backup ready" line appears:
  discard that directory and run the block again at a quieter time.
- FTL saves queries [periodically, once per minute by default](https://docs.pi-hole.net/database/query-database/).
  Wait a couple of minutes after the TV activity you want to capture. The
  backup cannot contain queries FTL has not saved yet.

**2. On the computer with this repository**, fetch the backup into a private
directory outside the checkout. Replace `piuser`, the documentation address
and the `XXXXXX` suffix with your own (skip this if it is the same machine,
and use the printed directory in the commands below):

```sh
mkdir -m 700 ~/ftl-capture
scp -o User=piuser \
    192.0.2.10:ftl-capture.XXXXXX/pihole-FTL.db ~/ftl-capture/
chmod 600 ~/ftl-capture/pihole-FTL.db
```

**3. On that same computer**, verify the backup, not the live database:

```sh
sqlite3 -readonly ~/ftl-capture/pihole-FTL.db "PRAGMA integrity_check;"
sqlite3 -readonly ~/ftl-capture/pihole-FTL.db \
    "SELECT count(*), datetime(min(timestamp),'unixepoch'), datetime(max(timestamp),'unixepoch') FROM queries;"
```

The first command must print `ok`. The second prints the number of queries and
the first and last times in UTC; the last should be close to when you made the
backup if clients were active. `ok` means the file is structurally sound, not
that FTL logged every lookup. These checks print no domains or clients.

The backup holds the browsing history of **every** client Pi-hole served, not
only the TV. Do not upload or attach it. `.gitignore` does not cover `*.db`,
so keep it out of the checkout. When finished, delete the capture directories
you created on both machines, and never anything in `/etc/pihole`.

### Supported comparison lists

The offline classifier compares plain hostnames (exact name only) and
unconditional `||hostname^` rules (the name and its subdomains), following
[AdGuard DNS rule scope](https://adguard-dns.io/kb/general/dns-filtering-syntax/).
It is not an AdGuard filtering engine:
options (such as client conditions), exceptions, wildcards, hosts-file lines
and regex filters are rejected with a line number instead of being silently
misreported as coverage. Use a separate supported-syntax list for comparison;
do not strip conditions or exceptions from a real filter to make it pass.
The standalone validator also rejects wildcard rules, including in an
`--upstream` file: it cannot certify wildcard redundancy or coverage. This is
an intentional restriction of these offline tools, not a claim that AdGuard
rejects wildcard syntax. Do not remove active wildcard rules from a real
filter just to make validation pass.

### Find the client identifier first

Not sure which identifier to use with `--client`? List the clients present in
an export without making a network request:

```sh
python3 scripts/classify_dns_log.py querylog.json --clients
```

The table shows each identifier, query count and count marked filtered in the
log. Identifiers have a literal `client:` prefix and a JSON-quoted value so
unusual characters cannot break the table or become spreadsheet formulas;
for normal IP addresses, copy the address inside the quotes to `--client`
(not the quotes themselves). A label with escaped control characters is not
a normal IP address; inspect your export before using it as a filter.
`<unknown>` means the input had no client identifier; plain domain files cannot
identify a TV. Check the TV's network settings or your router to choose the
right client. This command cannot prove which physical device owns an address.
Counts include only supported, valid query records, not malformed entries.
Keep the inventory private just like the log. `--clients` is a separate mode,
not combined with client filters, blocklist comparisons, rules or timelines.

### Choose one output mode

| Output | Options you can combine |
| --- | --- |
| Domain table (default) | `--client`, `--blocklist`, `--min-count N` |
| Candidate rules (`--rules`) | `--client`, `--blocklist`, `--min-count N` |
| Timeline (`--timeline [MINUTES]`) | `--client` only |
| Client inventory (`--clients`) | No other filtering or output options |

`--min-count` is a domain-query threshold, not a timeline-bucket or client
threshold. It must be at least 1; its default is 1 for tables and rules.
Timeline minutes must also be at least 1. Conflicting options are rejected
before the log or comparison list is read, with an error on stderr and exit
code 2. No partial table or rules are printed. Run separate commands when you
need both rules and a timeline; options are never silently ignored.

## Local AdGuard Home native logs (no API credentials)

If you already have a local copy of AdGuard Home's `data/querylog.json`
or rotated `querylog.json.1`, read it directly. Copy the file rather than
working on a log the server is writing. Do not upload the copy anywhere.

```sh
python3 scripts/classify_dns_log.py querylog-copy.json --format adguard-jsonl --clients
python3 scripts/classify_dns_log.py querylog-copy.json --format adguard-jsonl \
    --client 192.0.2.50 --timeline 1
```

This adapter uses the native `QH`, `IP`, `T` and `Result.IsFiltered` fields,
not the API export schema. The same table, rules and timeline options work.
Use `--format adguard-jsonl` explicitly, including for a single record.
Blank lines are ignored. Malformed records fail with a line number, without
printing private values. No network requests or input writes are made.

The internal format is not a stable API. A changed upstream format may need
an adapter update. A truncated final record from a live copy is an error,
not a silently shortened report. Native logs still contain private client
identifiers, timestamps, domains and response data. The existing
`redact_dns_log.py` accepts API exports only, not native JSONL; do not use
it on this format or assume a classifier report is anonymous.

Format sources, not copied implementation:
[AdGuard Home native-log discussion](https://github.com/AdguardTeam/AdGuardHome/discussions/5653),
[entry fields](https://github.com/AdguardTeam/AdGuardHome/blob/bb189854/internal/querylog/entry.go),
and [filter-result decoder](https://github.com/AdguardTeam/AdGuardHome/blob/bb189854/internal/querylog/decode.go).
No AdGuard Home Go source or GPL code is included; this small adapter reuses
this project's Python parser, validator and standard library. Tests use only
synthetic `.invalid` names and documentation-range client addresses.
