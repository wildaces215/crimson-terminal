# crimson — logo

Logo for **crimson**, a small interactive shell written in
[Blood](https://github.com/anomalyco/blood). The shell itself is still a local project
(`~/Documents/Hermes/crimson`), not published yet.

A blood drop with a terminal chevron carved out of it: the shell that bleeds.

![crimson lockup](png/crimson-lockup-2320.png)

## The poster

![crimson poster](png/crimson-poster-1440x900.png)

## Files

| File | What it is |
|---|---|
| `svg/crimson-glyph.svg` | the mark alone — 200×200, transparent, no tile |
| `svg/crimson-mark.svg` | app-icon tile: the glyph on a rounded `#0E090B` square |
| `svg/crimson-lockup.svg` | horizontal lockup: glyph + `crimson` + tagline |
| `svg/crimson-poster.svg` | 1440×900 poster |
| `png/crimson-glyph-1024.png` | glyph, 1024², transparent |
| `png/crimson-mark-512.png` | app icon, 512² |
| `png/crimson-lockup-2320.png` | lockup, 2320×720, transparent |
| `png/crimson-poster-1440x900.png` | poster, opaque |
| `desktop/crimson-logo.desktop` | shortcut that opens the poster |
| `desktop/install.sh` | installs the shortcut and its icon |

## Palette

| Hex | Role |
|---|---|
| `#FF6B8A` | drop highlight |
| `#FF2A55` | crimson — the primary |
| `#A50F35` | drop shadow |
| `#B8103A` | wordmark tail |
| `#0E090B` | tile / background |
| `#2C131A` | hairline |
| `#B2949D` | tagline |
| `#6B565D` | meta text |

## Type

- **Wordmark** — Bodoni Moda Black, 900 weight, tight tracking. High-contrast didone
  serifs against a geometric mark.
- **Tagline** — Raleway SemiBold, uppercase, `letter-spacing: 7.5`.
- **Meta** — DejaVu Sans Mono, matching the shell's own chrome.

The SVGs set these families by name, so they render correctly only where Bodoni Moda
and Raleway are installed (both are OFL). The PNGs are the portable assets — use those
if you are not shipping the fonts.

## Construction

- Glyph: one teardrop path plus a 15-unit chevron knocked out with an SVG `mask`, so
  the mark takes the colour of whatever sits behind the cut — on the poster the
  background gradient shows through, on the tile the dark square does.
- No bitmap tracing and no third-party marks: every path is drawn here.
- The mark stays legible down to ~24 px because the chevron is a single carve, not
  a fine detail.

### Re-rendering the PNGs

The PNGs are Chromium screenshots of the SVGs at 2× device scale, so they carry the
real Bodoni Moda and Raleway outlines:

```sh
chromium --headless --default-background-color=00000000 \
  --window-size=1160,360 --force-device-scale-factor=2 \
  --screenshot=png/crimson-lockup-2320.png svg/crimson-lockup.svg
```

Drop `--default-background-color` for the poster, which is opaque by design.

## Desktop shortcut

```sh
desktop/install.sh          # installs to ~/.local/share/applications and ~/Desktop
```

It rewrites the template's `__ROOT__` to wherever the checkout lives, installs the
icon, and marks the desktop copy trusted so GNOME will launch it. Clicking it opens
`png/crimson-poster-1440x900.png`.

## Licence

MIT — see [LICENSE](LICENSE). The mark is original to this project; it borrows nothing
from GitHub's or anyone else's trademarks.
