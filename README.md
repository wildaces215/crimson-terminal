# crimson

A small interactive shell written in [Blood](https://github.com/anomalyco/blood), and
the logo that goes with it. ~940 lines of Blood, no dependencies, 23 tests.

![crimson shell](app/screenshot.png)

## The shell

`app/` holds the shell. It is a real terminal shell: builtins stay local, everything
else runs through `sh -c` with both streams captured, so it can frame stderr and tell
you how the command ended.

```
❯ ~/Documents/Hermes/blood-src/skills/blood on dev ▸ nosuchthing
  │ sh: 1: nosuchthing: not found
  ✗ exit 127 · 1ms
```

| Builtin | |
|---|---|
| `help` | the card of builtins |
| `about` | version and build line |
| `cd [dir]` | `~` is home, `cd` alone goes home, `cd -` returns |
| `pwd` | the tracked working directory |
| `clear` | wipe the screen and repaint the wordmark |
| `exit` | leave (also `quit`, `q`, ctrl-d) |

Pipes, globs, redirects, quoting and `&&` work because the line goes to `sh -c`. The
working directory is tracked by the shell and handed to each child through
`std.sys.Command.cwd`, so `cd` is per-session and never touches the parent process.
The prompt walks up to six parents looking for `.git/HEAD`, so a subdirectory still
shows `on dev`; a detached HEAD shows `detached`.

Build and run:

```sh
export PATH="$HOME/.blood/bin:$PATH"   # blood 0.0.28 toolchain (pinned in package.blood)
cd app
blood test        # 23 tests
blood run         # start the shell
blood build -o crimson && ./crimson
```

### Install a package

Fedora 41+, Ubuntu 24.04+ and Arch builds, made in throwaway containers from the tag —
`packaging/` holds the recipes (`crimson.spec`, `build-deb.sh`, `PKGBUILD`),
`.github/workflows/packages.yml` runs the same steps on every `v*.*.*` push and attaches
the results to the release:

```sh
# Fedora
sudo dnf install ./crimson-0.1.3-1.fc41.x86_64.rpm

# Debian / Ubuntu
sudo apt install ./crimson_0.1.3_amd64.deb

# Arch — build from source with the pinned Blood toolchain
cd packaging && makepkg -si
# or install the built package
sudo pacman -U crimson-0.1.3-1-x86_64.pkg.tar.zst
```

All three hold the same ELF: dynamically linked against libc alone, no runtime
dependencies. On Arch the recipe compiles crimson on your machine instead of shipping a
binary, so the result matches your glibc — that is the AUR model, and it is why there is
no Arch binary in the release assets.

At a terminal the line is edited in raw mode: arrows, home/end, delete, ctrl-a/e/u/d,
and ctrl-c cancels the line instead of killing the shell. The cursor is modelled in
cells by one helper used both for reading the last paint's position and parking the
next one, so the DECAWM wrap-pending case — a line that ends exactly on the right
margin — no longer makes the repaint overwrite the line above the prompt (issue #6).

Design notes live in [`app/README.md`](app/README.md). The short version: no FFI and no
declared capabilities, nothing beyond what the host offers for `Stdio`, `Process`, `Fs`,
`Env`, `Tty` and `Poll` — the starting directory comes from `PWD` rather than
`std.sys.cwd()`, which would drag in the C-backed `std.sys.FsSys` service and force the
package to declare an `ffi` block. Output is captured, so a command sees a pipe rather
than a terminal.

The repaint bug is invisible over a pipe, so [`tests/wrap_margin.py`](tests/wrap_margin.py)
drives the binary through a pty and asserts on the rendered cell grid:

```sh
python3 tests/wrap_margin.py app/crimson
```

## The logo

A blood drop with a terminal chevron carved out of it: the shell that bleeds.

![crimson lockup](png/crimson-lockup-2320.png)

![crimson poster](png/crimson-poster-1440x900.png)

### Files

| File | What it is |
|---|---|
| `app/main.blood` | the shell: palette, painter, line reader, path folding, runner, tests |
| `app/banner.blood` | the CRIMSON wordmark rows, gradient, frame |
| `app/package.blood` | entry `crimson.main` |
| `svg/crimson-glyph.svg` | the mark alone — 200×200, transparent, no tile |
| `svg/crimson-mark.svg` | app-icon tile: the glyph on a rounded `#0E090B` square |
| `svg/crimson-lockup.svg` | horizontal lockup: glyph + `crimson` + tagline |
| `svg/crimson-poster.svg` | 1440×900 poster |
| `png/crimson-glyph-1024.png` | glyph, 1024², transparent |
| `png/crimson-mark-512.png` | app icon, 512² |
| `png/crimson-lockup-2320.png` | lockup, 2320×720, transparent |
| `png/crimson-poster-1440x900.png` | poster, opaque |
| `desktop/crimson.desktop` | launcher for the shell |
| `desktop/crimson-logo.desktop` | shortcut that opens the poster |
| `desktop/crimson-launch` | finds a terminal and starts the shell in it |
| `desktop/install.sh` | installs the binary, launcher, icon and both entries |

### Palette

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

### Type

- **Wordmark** — Bodoni Moda Black, 900 weight, tight tracking. High-contrast didone
  serifs against a geometric mark.
- **Tagline** — Raleway SemiBold, uppercase, `letter-spacing: 7.5`.
- **Meta** — DejaVu Sans Mono, matching the shell's own chrome.

The SVGs set these families by name, so they render correctly only where Bodoni Moda
and Raleway are installed (both are OFL). The PNGs are the portable assets — use those
if you are not shipping the fonts.

### Construction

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

## Desktop shortcut (Ubuntu / GNOME)

```sh
desktop/install.sh
```

That installs, for the current user only:

| Where | What |
|---|---|
| `~/.local/bin/crimson` | the shell binary, copied from `app/` (or an existing build) |
| `~/.local/bin/crimson-launch` | wrapper that finds a terminal and runs the shell |
| `~/.local/share/icons/hicolor/512x512/apps/crimson.png` | the app icon |
| `~/.local/share/applications/crimson.desktop` | menu entry, launches the shell |
| `~/.local/share/applications/crimson-logo.desktop` | menu entry, opens the poster |
| `~/Desktop/crimson.desktop` | desktop icon, launches the shell |

A `.desktop` file cannot start a terminal program by itself — the program needs a tty —
so `crimson-launch` asks `xdg-terminal-exec` first (Ubuntu sets that as its default
terminal) and then falls back through ptyxis, gnome-terminal, kgx, konsole,
xfce4-terminal, alacritty, kitty, foot and xterm. `Terminal=false` on the entry, because
the wrapper is what opens the window.

The desktop copy is `chmod +x` and marked with `gio set … metadata::trusted true`; GNOME
will not launch a desktop file it considers untrusted. Verified on Ubuntu GNOME with
`gtk-launch crimson` — the same GIO path the desktop icons and app grid use.

## Licence

MIT — see [LICENSE](LICENSE). The mark is original to this project; it borrows nothing
from GitHub's or anyone else's trademarks.
