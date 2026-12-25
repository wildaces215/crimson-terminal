# crimson

A small interactive shell written in [Blood](https://github.com/anomalyco/blood),
drawn in truecolor: a block-glyph wordmark, a prompt that knows its directory and
git branch, and a status badge under every command.

![crimson](screenshot.png)

## Run it

```sh
export PATH="$HOME/.blood/bin:$PATH"   # blood 0.0.23 toolchain
cd crimson
blood test                              # 12 tests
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
- **No FFI, no capabilities.** The shell only needs `Stdio`, `Process`, `Fs` and
  `Env`. The starting directory comes from `PWD` rather than `std.sys.cwd()`,
  because that call lives behind the C-backed `std.sys.FsSys` service and would
  force the package to declare an `ffi` block it does not otherwise need.
- **The prompt walks up to six parents** looking for `.git/HEAD`, so a
  subdirectory of a repo still shows `on dev`; a detached HEAD shows `detached`.
- **Line reading is chunked**, not byte-at-a-time: bytes land in one `Bytes`
  buffer and each line is cut out of it, so piped input of many lines is cheap.
- **Non-interactive input stays quiet:** when stdin is not a tty the banner still
  prints but prompts and the window title are skipped, so `printf 'ls\n' | ./crimson`
  yields clean output for scripts and tests.
- **Known limit:** captured output means full-screen TTY programs (`vim`, `top`)
  will not work inside this shell yet; that needs `Stream.Inherit` plus a policy
  for when to use it.

## Layout

```
package.blood   entry: crimson.main
banner.blood    the CRIMSON wordmark rows, gradient, frame
main.blood      palette, painter, line reader, path folding, command runner, tests
```

## Tests

`blood test` covers the wordmark rectangle and width, home folding, newline
scanning, status badges for clean exits, failures and signals, key padding,
`.git/HEAD` parsing (ref, detached, nonsense) and path folding for `~`,
relatives and `..`.
