# Try the DNS tools offline

English | [Español](06-offline-example.es.md)

These examples are invented test data, not a real TV capture or a recommended
blocklist. The example addresses and domains do not identify any actual TV
or service. Run commands from the repository root with Python 3.10 or later.
No dependencies, credentials, TV, router or network requests are needed.

Only want to see what a shareable report looks like? Go straight to
[Build and review a shareable report](#build-and-review-a-shareable-report).
On Windows, read [Run it on Windows](#run-it-on-windows) first.

## Find the synthetic client identifiers

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --clients
```

```text
client	queries	filtered
client:"192.0.2.50"	3	2
client:"192.0.2.99"	1	0
```

These identifiers come from the invented input, not device discovery.

## Count queries from one synthetic client

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --blocklist examples/synthetic-blocklist.txt
```

Expected output (columns are tab-separated):

```text
domain	queries	already_blocked	seen_filtered
ads.example.com	2	yes	yes
video.example.net	1	no	no
```

## Inspect activity over time

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --timeline 60
```

```text
Timeline: 60-minute buckets (times in UTC)
bucket_start	total	filtered	unblocked
2026-10-01T09:00Z	2	2	0
2026-10-01T10:00Z	1	0	1
```

Counts describe DNS queries, not data content or proof that telemetry stopped.

## Preview candidate rules, without installing them

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --blocklist examples/synthetic-blocklist.txt --rules
```

```text
||video.example.net^
```

An unblocked domain is not automatically advertising or telemetry. This
candidate is intentionally fictional: do not install it or treat any
candidate output as a safe blocklist. Real rules need observations,
functional tests and rollback notes from your own device.

## Build and review a shareable report

This turns the same invented log into one HTML page you open in a browser.

### Run it on Windows

You need the internet only once, to get Python and the project files.

1. Install Python 3.10 or later from [python.org](https://www.python.org/downloads/).
2. On the [project page](https://github.com/HALCONDEORO/vidaa-clean-tv), choose
   **Code > Download ZIP**, then right-click the ZIP and choose **Extract All**.
3. Open the extracted folder until you see `README.md`, `examples` and
   `scripts` side by side. Click the File Explorer address bar, type `cmd`
   and press Enter: the command window opens in that folder.
4. Check Python with `py --version`. If `py` is not found, try
   `python --version` and use `python` below instead.

In every command on this page, replace `python3` with `py`. The rest stays
the same; Python accepts the forward slashes on Windows. For the report:

```bat
py scripts/build_session_pack.py examples/synthetic-dns.json --blocklist examples/synthetic-blocklist.txt -o session-pack-example.html
```

### Build the report

On Linux or macOS:

```sh
python3 scripts/build_session_pack.py examples/synthetic-dns.json --blocklist examples/synthetic-blocklist.txt -o session-pack-example.html
```

```text
Wrote the session pack. No domain is named unless you used --name-domain; review the HTML before sharing.
```

The report is `session-pack-example.html`, in the folder where you ran the
command. Double-click it. Running the command again replaces that file. "No
such file or directory" or "can't open file" means the window is not in the
folder that contains `scripts`.

### Check the expected numbers

The Summary table should show exactly this:

| Metric | This log |
|---|---|
| Queries | 4 |
| Blocked | 2 (50.0%) |
| Unique domains in the log | 3 |
| Blocklist matches (counted, not named) | 1 (2 queries) |
| Other domains (counted, not named) | 2 (2 queries) |

The separate Coverage section describes the timestamps in the log, not how
long the TV was in use. The page should also say "No domain is named in this report." The date
is the day you built it. If a number differs, check that you used both
example files unchanged.

There are 4 queries, not the 3 counted above for `192.0.2.50`, because the
report covers **every client in the log**, not just one device.

### Review before sharing

This example is safe to share because it is invented. With a report from
your own log, open the HTML and check:

- **Named domains:** the section should be empty, or list only names you
  deliberately added with `--name-domain`.
- **Totals:** they show how much your network is used. If the log includes
  other people's devices, so do the totals; ask them first.
- **Date:** the report shows the day it was built.
- **File name and screenshots:** do not put a name or address in the file
  name. Crop the browser's address bar, which can show your user name and
  folders.
- **Attachments:** share only the HTML, never the original log.
- **Claims:** describe it as DNS counts, not as proof that a TV was tested,
  that ads were removed or that telemetry stopped.

You can delete the example report when you finish. For options and limits,
see [Share your results](09-share-your-results.md).

## Next steps

For your own capture, see [route 3](03-observing-dns.md). Keep private logs
local. For physical testing, follow the [first-session protocol](05-first-hardware-session.md).
