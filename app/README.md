# crimson

A small interactive shell written in [Blood](https://github.com/anomalyco/blood),
drawn in truecolor: a block-glyph wordmark, a prompt that knows its directory and
git branch, and a status badge under every command.

![crimson](screenshot.png)

## Run it

```sh
export PATH="$HOME/.blood/bin:$PATH"   # blood 0.0.28 (pinned in package.blood)
cd crimson
blood test                              # 23 tests
blood run                               # start the shell
blood build -o crimson && ./crimson     # or build a binary
```

## What it does

| Builtin | |
|---|---|
| `help` | the card of builtins |
| `about` | version and build line |
| `cd [dir]` | `~` is home, `cd` alone goes home, `cd -` returns |
| `pwd` | the tracked working directory |
| `clear` | wipe the screen and repaint the wordmark |
| `exit` | leave (also `quit`, `q`, ctrl-d) |

Everything else goes through `sh -c`, so pipes, globs, redirects, quoting and
`&&` all behave the way the system shell does. Both streams are captured, so the
shell can frame stderr with a red gutter and print how the command ended:

```
❯ ~/Documents/Hermes/blood-src/skills/blood on dev ▸ nosuchthing
  │ sh: 1: nosuchthing: not found
  ✗ exit 127 · 1ms
```

The working directory is tracked by the shell and handed to each child through
`std.sys.Command.cwd`, so `cd` is per-session and never mutates the parent
process.

## Design notes

- **Palette:** one truecolor ramp, `#FF2A55` to `#FF829B` for the wordmark, rose
  prompt, gold keys, mint for success, rust for failures, dim `#7A6C72` for
  chrome. No 256-color fallback — the shell assumes a modern terminal.
- **The wordmark** is six `const` rows in `banner.blood`, padded to one width at
  generation time and pinned by a test that counts characters (box glyphs are
  three bytes each, so `.len()` would lie).
- **No FFI, no declared capabilities.** The shell asks for `Stdio`, `Process`,
  `Fs`, `Env`, `Tty` and `Poll` from the host and nothing else — `package.blood`
  declares no `caps` and no `ffi`. The starting directory comes from `PWD` rather
  than `std.sys.cwd()`, because that call lives behind the C-backed `std.sys.FsSys`
  service and would force an `ffi` block the shell does not otherwise need.
- **The prompt walks up to six parents** looking for `.git/HEAD`, so a
  subdirectory of a repo still shows `on dev`; a detached HEAD shows `detached`.
- **Line reading is chunked**, not byte-at-a-time: bytes land in one `Bytes`
  buffer and each line is cut out of it, so piped input of many lines is cheap.
- **At a terminal the line is edited in raw mode.** `read_line` puts stdin in raw
  mode through `std.sys.Tty`, waits on it with `std.sys.Poll`, and repaints the
  prompt on every keystroke: left/right/up/down, home/end, delete, backspace,
  ctrl-a/e/u/d, ctrl-c cancels the line rather than the shell, ctrl-d on an empty
  line leaves. A short `Poll` timeout is what tells a lone ESC from the first byte
  of an arrow key.

  The cursor is modelled in cells, not bytes, by one helper — `cell_of` — used both
  to work out where the last paint left the cursor and where the next one parks it.
  The case that matters is DECAWM **wrap-pending**: a write that ends exactly on the
  right margin leaves the cursor in the last column of its row until another
  character arrives, so a positive multiple of the width is `(row - 1, cols - 1)`,
  not `(row, 0)`. Divide alone and the next repaint walks up one row too many and
  eats the line above the prompt (issue #6).
- **Piped input never enters raw mode:** the whole editor is behind
  `is_tty(0) && is_tty(1)`, so a redirect cannot pick up cursor escapes.
- **Non-interactive input stays quiet:** when stdin is not a tty the banner still
  prints but prompts and the window title are skipped, so `printf 'ls\n' | ./crimson`
  yields clean output for scripts and tests.
- **Known limits:** no history and no tab completion yet (Tab inserts a space);
  a captured command still sees a pipe, so `ls` comes out one entry per line and
  uncoloured, which is the child's own non-tty policy rather than a formatting bug.

## Layout

```
package.blood   entry: crimson.main
banner.blood    the CRIMSON wordmark rows, gradient, frame
main.blood      palette, painter, cell grid, line editor, path folding, runner, tests
../tests/wrap_margin.py  pty harness: drive the shell and assert on the cell grid
```

## Tests

`blood test` covers the wordmark rectangle and width, home folding, newline
scanning, status badges for clean exits, failures and signals, key padding,
`.git/HEAD` parsing (ref, detached, nonsense), path folding for `~`, relatives and
`..`, escape stripping, the wrap-pending cell model and the utf8-safe edit
operations.

The repaint bug cannot be caught from a pipe — piping turns the editor off — so
`tests/wrap_margin.py` drives the built binary through a pty, renders the byte
stream into a 50×24 cell grid (stdlib only, no pyte), and asserts that the line
above the prompt survives a shrink across the margin. Build first, then:

```sh
python3 tests/wrap_margin.py app/crimson
```

It exits non-zero on failure, so it can gate a release. Point it at any other
binary to compare builds: run against a `cell_of` without the wrap-pending case
and five checks fail, the anchor line replaced by the prompt.
