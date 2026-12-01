# Hisense VIDAA

Status: best-documented VIDAA family for this project, mostly through other
people's published work. One owner-reported DNS session on a Hisense 65A67H is
logged in [../../TESTING.md](../../TESTING.md); nothing else has been tested
on a Hisense set here.

Use the [compatibility guide](../07-compatibility.md) to separate OS
identification from evidence for each feature. The DNS session below does
not validate settings menus or other Hisense models.

| What | Status |
|---|---|
| Upstream DNS blocklist | Tested by its author on Hisense VIDAA sets in Europe (Germany), AdGuard Home on a Raspberry Pi; YouTube and Netflix reported working |
| Settings paths in [../01-on-device-settings.md](../01-on-device-settings.md) | Written from Hisense-family guides; verify the wording on your model |
| This project's own hardware tests | Route 2 (DNS) on a 65A67H, firmware V0000.09.09G.P0930, 2026-11-08: TV queries blocked, home screen reported cleaner, YouTube and Netflix working. Route 1 settings not yet logged |

The [Clean Your TV non-Android guide](https://cleanyour.tv/not-android)
covers the VIDAA settings route step by step, sourced to the official VIDAA
U5/U6/U9 manuals; it is the best-maintained external reference for the menu
paths right now.

Newer Hisense generations may call the system **HomeOS U9 / U9.5** instead of
VIDAA. Per the justatv.eu guide it is the same system under a new name, with
the settings in the same places.

Watch out: Hisense also sells Android TV / Google TV models, and some
China-market sets branded "VIDAA" actually run Android underneath. Those
belong to [Clean Your TV](https://github.com/Gathin23/cleanyourtv) territory,
not to this project.

### Published teardown of ACR on one Hisense VIDAA TV (November 2026)

Source: Gabriel Werneck, [vidaa-tv-spyware](https://github.com/gwerneckp/vidaa-tv-spyware)
(created 23 November 2026; checked 21-23 November 2026 on one rooted Hisense
55U65QEVS, UK model, VIDAA U09.60, firmware V0000.09.60A.Q0602). Press
coverage that relies on it: [Privacy Affairs, 24 November 2026](https://www.privacyaffairs.com/hisense-tv-acr-hdmi-fingerprinting/).
This project has not reproduced any of it. Status: reported by one author on
one TV.

What the author reports for that TV:

- A background program, `HamService`, makes a fingerprint from the TV's own
  sound output (not the microphone, per the author) on every input, HDMI
  included, and sends it to Nexxen, an ad-tech company, about every 2.7 seconds
  while there is sound. Each message carries the TV's device ID, the time and
  the input number.
- It was on since setup, through the consent item "Agree to Enhanced Viewing
  Service". Turning Personalised Ads off did not stop it: that setting controls
  the advertising ID. The author counts five related settings in two menus.
- Unticking "Agree to Enhanced Viewing Service" (Settings > Support >
  Disclaimer and Privacy > Data Sharing, Privacy and EULA) stopped the sending
  on that TV within a second. The program kept running; the author blocks the
  servers at the router as well.
- Hostnames seen: `acr.unruly.co` (registration) and `NN.fp.gb.acr.unruly.co`
  on port 8883 (the `gb` part appears to be the country).

Not verified here: other models, other regions, firmware versions, and
Toshiba 50UV1553DB. The menu names above are from that one UK set.
One secondary article (TechSpot, 26 November 2026) says the microphone is
used; the author's own write-up says the TV's sound output. The primary
source is the author's write-up.

Blocking: the upstream list subscribed in [../02-dns-filtering.md](../02-dns-filtering.md)
has `||acr.unruly.co^` (checked 1 December 2026), which in AdGuard syntax also
covers its subdomains. Hosts-file lists match exact names only, so they need
each fingerprint host listed (the author's addition to StevenBlack/hosts was
merged on 24 November 2026). DNS blocking is a second layer: the author notes
that a firmware update or ticking the box again would switch sending back on.
