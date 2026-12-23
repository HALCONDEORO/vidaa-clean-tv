# Route 2: DNS filtering

English | [Español](02-dns-filtering.es.md)

**What it is:** a DNS filter can block matching domain lookups that reach it.
That is not a view of every TV connection: cached answers, other resolvers or
encrypted DNS can leave traffic outside its query log. The TV software is not
modified. Revert by restoring your recorded DNS settings and removing the list.

**What it is not:** a TV setting. It is network administration, and depending
on how you set it up it can affect every device on the network. Do not start
this on a shared network without the agreement of everyone affected.

## Setup options

- **A. AdGuard Home on an always-on device** (Raspberry Pi or similar).
  Recommended: per-client rules, a query log (needed for route 3), easy
  rollback.
- **B. Pi-hole.** Same idea.
- **C. Router-level DNS filtering.** Only if the router supports per-device
  filtering rules.

Point only the TV at a dedicated resolver when possible, or use a filtering
system whose client/group isolation you have verified. Setting manual DNS on
the TV does not isolate a newly enabled list on an AdGuard Home instance that
other devices already use. Record the previous DNS and list settings first.

## The blocklist

Subscribe, do not copy. **Complete the
[preflight](#tv-only-trial-and-rollback) before adding it:**

```text
https://raw.githubusercontent.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/main/Blocked_Domains_AdGuard.txt
```

AdGuard Home: **Filters → DNS blocklists → Add blocklist → Add a custom list**,
paste the URL, save, then **Update filters**.

Pi-hole: **Lists** (v6; **Group Management → Adlists** on v5) → paste the
same URL in the address field, save, then update gravity
(**Tools → Update Gravity** or `pihole -g`). Pi-hole parses the AdGuard
syntax of that list directly; use `Blocked_Domains.txt` from the same repo
if your filter wants plain hostnames.

### Limit the filter to the TV only

AdGuard Home: do not assume **Client settings** offers a per-client blocklist
selector. As checked 24 November 2026, the upstream
[per-client list assignment proposal](https://github.com/AdguardTeam/AdGuardHome/pull/8274)
is still open. The official
[client guide](https://adguard-dns.io/kb/adguard-home/clients/) documents custom
rules using `client`/`ctag`, not assigning a downloaded subscription to one TV.
MAC identification also requires AdGuard Home to be the network's DHCP server.

For a first reversible trial, use a separate AdGuard Home instance used only
by the TV, and change only the TV's DNS settings. If that is not available,
stop before enabling this subscription on a shared resolver. A client entry
alone does not make the subscription TV-only. Custom scoped rules are an
advanced alternative, not a way to scope an unmodified downloaded list; this
project's offline validator deliberately rejects rule options. Do not strip
options or disable every other client's protection as a workaround.

Pi-hole: **Group Management** (v5; **Clients/Groups** on v6) → create a
group (for example `tv`), add the TV as a client by IP or MAC, then assign
the VIDAA list to that group only. Every other device keeps your previous
setup unchanged, and removing the TV from the group reverts it instantly.
This is a different setup: do not use groups on a shared Pi-hole as a
substitute for the first TV-only trial below.

The author's observations come from Hisense VIDAA sets in Europe/Germany;
individual rule comments distinguish observed hosts from inferred candidates.
The author reports YouTube and Netflix working, not every app or every model.
Effects on Toshiba remain untested here (see [TESTING.md](../TESTING.md)).

### Upstream snapshot: 11 November 2026

[IPanalytics' update `045c377`](https://github.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/commit/045c377)
adds 13 active rules and two documented-but-disabled options: **150 active,
45 disabled, 195 total** at that commit, checked 14 November. These are
upstream counts, not a hardware-verification result or a fixed promise about
future subscriptions. Refreshing the subscription brings future changes too.

The new active rules cover advertising/monetization reporting and resources,
regional monetization backends, an advertising-portal CDN, Hisense/Xumo
beacons and telemetry/tracking hosts. These additions overlap the reporting
and monetization coverage that our 9 November community comparison described
as missing. Do not add a second list just to fill that old gap.

The same update explicitly documents the **Prime Video trade-off**: six
recommendation API/UI rules remain active because upstream prioritizes the
clean home screen, but owners reported missing Prime Video thumbnails and
parts of its UI. That setup does not use Prime Video. See the six named hosts
and smallest-change recovery procedure in
[TROUBLESHOOTING.md](../TROUBLESHOOTING.md#an-app-stopped-loading-after-enabling-the-blocklist).
The upstream author credits the
[Owen3H fork](https://github.com/Owen3H/Hisense-VIDAA-DNS-Clean-TV-Blocklist)
that disables those rules; this is a reported workaround, not a test here.

Since that snapshot, upstream's 29 November update moved two more rules from
active to documented-but-disabled (`a56cffeb`): `m.media-amazon.com`, Amazon's
artwork CDN, whose blocking left Prime Video without thumbnails even with the
six recommendation rules disabled (upstream issue #4), and
`tvmodules-vidaa.vidaahub.com`, which also delivers app modules, so blocking
it stops waipu.tv from launching with error W1 (upstream issue #3). Upstream
reports 150 active rules becoming 148. These are upstream-reported breakages,
not observations on our test TVs.

Four options now stay disabled upstream: `recommend-ui.vidaahub.com`
can affect launcher tiles and artwork; `api-4know-eu.hismarttv.com` can affect
search suggestions and voice answers; `m.media-amazon.com` costs Prime Video
artwork; `tvmodules-vidaa.vidaahub.com` costs waipu.tv startup. They are not
default blocks, and this project does not recommend enabling them without
observations on your set.
No rules are copied into our supplement and no TV results are added by this
documentation update.

## TV-only trial and rollback

This is a proposed procedure, not a result verified on a TV. Menu names and
behavior vary by model and firmware.

### Preflight

Complete items 1-4 before changing the TV's DNS. If you cannot, do not continue.

1. **Record the current state.** Model, firmware, whether IP and DNS are
   automatic or manual, and every address shown: IP, subnet mask, gateway and
   all DNS servers. Also record the resolver's active lists. Keep the
   addresses private.
2. **Check streaming without the filter.** On the original DNS, open the home
   screen and every app you use. Record whether each one loads, shows artwork,
   can search and plays a video. Anything already failing is not caused by the
   filter.
3. **Confirm that only the TV is affected.** The trial resolver must be
   dedicated to it. Do not change DNS on the router or on other devices.
4. **Choose how to change DNS.** Read the next section and make sure you know
   how to return to the original mode before you start.
5. **Test without the list first.** Point the TV at the dedicated resolver and
   repeat item 2. If that works, add the list and repeat it again. This
   separates a resolver failure from a block.

After each change, look in the dedicated resolver's log for a new query from
the TV and none from any other device. An empty log does not prove that the
filter works; see
[what to check](../TROUBLESHOOTING.md#the-query-log-shows-no-traffic-from-the-tv).
If fixing it means changing the router, stop the trial.

### Automatic or static DNS

- **Automatic:** the TV uses the DNS the network hands out. Changing that on
  the router can affect other devices, so it does not suit this trial.
- **Static (manual):** you enter the dedicated resolver's address on the TV, and
  that address must not change during the trial. If the TV requires manual IP settings too, confirm a static address reserved
  for the TV or a free address outside the DHCP pool, plus the correct subnet
  mask and gateway. Do not copy an unreserved DHCP lease into a static setting.
  Stop if you cannot confirm a safe address.
- **Secondary DNS:** do not add a public one as a fallback. Queries that go to
  it bypass the filter and its log.
- **Going back:** if it was automatic, restore automatic IP and DNS; if it was
  manual, enter the original values. Removing the list does not change the
  TV's DNS.

### Rollback matrix

| Situation | First action | Then |
|---|---|---|
| An app fails or artwork is missing | Reproduce the failure and see what was blocked at that moment | Allow only the likeliest domain and retest. If you need the app now, restore the recorded DNS |
| Nothing loads or the resolver does not answer | Restore the recorded DNS on the TV | Repeat the baseline check and repair the resolver with the TV already off it |
| The failure remains after restoring DNS | Compare every network value with your record | Power-cycle the TV and retest. If it continues, do not blame the filter alone |
| Another device is affected | Stop the trial and undo the network change that reached it | Remove the list from any shared resolver and check that device |
| You end the trial | Restore the recorded DNS on the TV first | Repeat the baseline check; only then remove the list or shut down the resolver |
{:.responsive-cards}

To isolate a block, follow the
[per-app procedure](../TROUBLESHOOTING.md#an-app-stopped-loading-after-enabling-the-blocklist).
Record what failed and what you restored with the
[first-session protocol](05-first-hardware-session.md).

## Other community lists

The upstream list above is the one this project documents and tests against.
Others exist; know their trade-offs before mixing:

- [Okazakee/tv-dns-blocklist](https://github.com/Okazakee/tv-dns-blocklist) -
  multi-brand, with a "non-breaking" curation policy claimed by its author.
  Its README distinguishes device tests on Sony/LG from resolution-level
  checks on other platforms, so that label is not VIDAA hardware validation.
  It also uses `$important` exceptions that can override other AdGuard
  subscriptions, and offers separate Pi-hole files. The 11 November
  IPanalytics update closes part of the earlier coverage gap; compare current
  rules and exception semantics rather than choosing by rule count. Use one
  TV list at a time and observe its effects before mixing lists.
- Lists recommended in forum threads come and go:
  `jnmobilesoft/hisense-u8n-pihole-blocklist`, widely linked on Reddit in
  2025, already returns 404. This is the practical
  reason for "subscribe, do not copy": a copied snapshot never gets fixes,
  and a dead subscription fails loudly instead of silently protecting you.
- [Perflyst/PiHoleBlocklist](https://github.com/Perflyst/PiHoleBlocklist) -
  the long-running smart-TV list for other brands; its issues are a good
  preview of the breakage patterns to expect.

## The supplement

[blocklists/toshiba-uv1553db-supplement.txt](https://github.com/HALCONDEORO/vidaa-clean-tv/blob/main/blocklists/toshiba-uv1553db-supplement.txt)
holds domains observed on our Toshiba that the upstream list misses. It starts
empty on purpose: rules are added only from real DNS observations on the
device, never guessed.

Before you subscribe the TV to any list of your own, check the file offline:

```
python3 scripts/validate_blocklist.py your-list.txt
```

It rejects malformed rules (including scoped Adblock options like
`$client=`, which this project does not interpret), duplicates and rules
shadowed by a parent-domain rule, and `--upstream` checks your list adds
nothing the upstream list already covers. This validates syntax only;
whether the rules block the right domains comes from observing your own TV,
never from the validator.

## Honest warnings

From the upstream author and justatv.eu:

- Blocking blind breaks things. The same domains can serve artwork, search or
  updates. If an app stops loading, check the query log first.
- The TV may queue telemetry while blocked and send it later if you unblock.
- If anything you need breaks: remove the list and refresh the filters.
  Nothing on the TV was modified.
