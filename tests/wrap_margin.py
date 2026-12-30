#!/usr/bin/env python3
"""Drive crimson through a pty and assert on the terminal's cell grid.

The repaint bug (issue #6) is invisible over a pipe: piping turns the line editor off
entirely, because `is_tty(0)` is false. So this harness allocates a real pty, feeds
keystrokes, and renders the byte stream into a grid of cells — the same view the
screenshot in `docs/bug-wrapline.png` was taken from.

    python3 tests/wrap_margin.py [path-to-binary]

Exit status is 0 when every check passes, 1 otherwise, so it can gate a release.

Stdlib only: the renderer below covers the escapes crimson and a plain `sh` emit
(CR, LF, BS, CSI n A/B/C/D, CSI H/F, CSI J/K, SGR), which is all a prompt needs.
"""

import codecs
import os
import pty
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import fcntl

COLS = 50
ROWS = 24

# The last line `about` prints, used as the marker the bug overwrites.
ANCHOR = "type help for the card"


class Grid:
    """A terminal screen: cells, a cursor, and just enough escape parsing."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cells = [[" "] * width for _ in range(height)]
        self.row = 0
        self.col = 0
        # DECAWM wrap pending: a write that ends exactly on the right margin leaves
        # the cursor in the last column of its row until the next character arrives.
        # Modelling this is the whole point of the harness.
        self.wrap_pending = False
        # A read can end in the middle of an escape sequence; keep the tail for the
        # next chunk instead of dropping it (dropping it desyncs the parser and shows
        # up as phantom rows).
        self.stash = ""

    def _scroll(self):
        self.cells.pop(0)
        self.cells.append([" "] * self.width)

    def _down(self):
        self.row += 1
        if self.row >= self.height:
            self._scroll()
            self.row = self.height - 1

    def feed(self, text):
        text = self.stash + text
        self.stash = ""
        i = 0
        n = len(text)
        while i < n:
            ch = text[i]
            if ch == "\x1b":
                nxt = self._escape(text, i)
                if nxt is None:
                    self.stash = text[i:]
                    break
                i = nxt
                self.wrap_pending = False
                continue
            if ch == "\r":
                self.col = 0
                self.wrap_pending = False
            elif ch == "\n":
                self._down()
                self.wrap_pending = False
            elif ch == "\b":
                self.wrap_pending = False
                if self.col > 0:
                    self.col -= 1
            elif ch == "\x07":
                pass
            elif ch < " ":
                pass
            else:
                if self.wrap_pending:
                    self._down()
                    self.col = 0
                    self.wrap_pending = False
                self.cells[self.row][self.col] = ch
                if self.col + 1 >= self.width:
                    self.col = self.width - 1
                    self.wrap_pending = True
                else:
                    self.col += 1
            i += 1

    def _escape(self, text, i):
        j = i + 1
        if j >= len(text):
            return None
        kind = text[j]
        if kind == "[":
            j += 1
            start = j
            while j < len(text) and not ("@" <= text[j] <= "~"):
                j += 1
            if j >= len(text):
                return None
            final = text[j]
            params = text[start:j]
            self._csi(final, params)
            return j + 1
        if kind == "]":
            # OSC ... BEL or ST
            j += 1
            while j < len(text):
                if text[j] == "\x07":
                    return j + 1
                if text[j] == "\x1b" and j + 1 < len(text) and text[j + 1] == "\\":
                    return j + 2
                j += 1
            return None
        return j + 1

    def _csi(self, final, params):
        nums = []
        for part in params.split(";"):
            part = part.strip()
            nums.append(int(part) if part.isdigit() else 0)
        arg = nums[0] if nums else 0
        if final == "A":
            self.row = max(0, self.row - max(1, arg))
        elif final == "B":
            self.row = min(self.height - 1, self.row + max(1, arg))
        elif final == "C":
            self.col = min(self.width - 1, self.col + max(1, arg))
        elif final == "D":
            self.col = max(0, self.col - max(1, arg))
        elif final in ("H", "f"):
            self.row = min(self.height - 1, (nums[0] if nums else 1) - 1)
            self.col = min(self.width - 1, (nums[1] if len(nums) > 1 else 1) - 1)
        elif final == "J":
            if arg == 2 or arg == 3:
                self.cells = [[" "] * self.width for _ in range(self.height)]
            elif arg == 0:
                for c in range(self.col, self.width):
                    self.cells[self.row][c] = " "
                for r in range(self.row + 1, self.height):
                    self.cells[r] = [" "] * self.width
        elif final == "K":
            if arg == 0:
                for c in range(self.col, self.width):
                    self.cells[self.row][c] = " "
            elif arg == 2:
                self.cells[self.row] = [" "] * self.width
        # SGR and everything else: no effect on the grid

    def line(self, row):
        return "".join(self.cells[row]).rstrip()

    def find(self, needle):
        for r in range(self.height):
            if needle in self.line(r):
                return r
        return -1

    def find_last(self, needle):
        for r in range(self.height - 1, -1, -1):
            if needle in self.line(r):
                return r
        return -1

    def dump(self, upto=None):
        last = self.height if upto is None else upto + 1
        return "\n".join("%2d|%s" % (r, self.line(r)) for r in range(last))


class Session:
    def __init__(self, binary, cwd, home):
        self.master, slave = pty.openpty()
        fcntl.ioctl(self.master, termios.TIOCSWINSZ,
                    struct.pack("HHHH", ROWS, COLS, 0, 0))
        env = dict(os.environ)
        env.update({"PWD": cwd, "HOME": home, "TERM": "xterm-256color"})
        self.proc = subprocess.Popen(
            [binary], stdin=slave, stdout=slave, stderr=slave,
            cwd=cwd, env=env, close_fds=True, preexec_fn=os.setsid,
        )
        os.close(slave)
        self.grid = Grid(COLS, ROWS)
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

    def settle(self, quiet=0.25, limit=6.0):
        deadline = time.time() + limit
        last = time.time()
        while time.time() < deadline:
            ready, _, _ = select.select([self.master], [], [], 0.05)
            if ready:
                try:
                    chunk = os.read(self.master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                self.grid.feed(self.decoder.decode(chunk))
                last = time.time()
            elif time.time() - last > quiet:
                break
        return self.grid

    def send(self, text, quiet=0.12):
        os.write(self.master, text.encode("utf-8"))
        return self.settle(quiet=quiet)

    def close(self):
        try:
            os.write(self.master, b"\x04")
        except OSError:
            pass
        time.sleep(0.15)
        if self.proc.poll() is None:
            self.proc.kill()
        os.close(self.master)
        self.proc.wait(timeout=5)


def prompt_cells(grid):
    """Width of the prompt in cells, measured from the painted prompt row."""
    row = grid.find_last("\u276f")
    if row < 0:
        return -1
    return len(grid.line(row))


DUMP_GRID = None


def check(results, name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok and os.environ.get("CRIMSON_HARNESS_DUMP") and DUMP_GRID is not None:
        print(DUMP_GRID.dump())
    return ok


def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "app", "crimson")
    binary = os.path.abspath(binary)
    if not os.access(binary, os.X_OK):
        print("no binary at %s — build it with `blood build -o crimson` in app/" % binary)
        return 2

    # A short path: the prompt prints the working directory, and a long one would
    # fill the test terminal before a keystroke arrives.
    work = tempfile.mkdtemp(prefix="cr", dir="/tmp")
    cwd = os.path.join(work, "w")
    home = os.path.join(work, "h")
    os.makedirs(cwd)
    os.makedirs(home)

    global DUMP_GRID
    results = []
    session = Session(binary, cwd, home)
    try:
        grid = session.settle()
        DUMP_GRID = grid
        pw = prompt_cells(grid)
        if pw < 0:
            print(grid.dump())
            print("the prompt never appeared")
            return 1
        check(results, "prompt fits the test terminal", pw + 2 < COLS,
              "prompt is %d cells on %d columns" % (pw, COLS))

        # A marker line above the prompt: the bug eats exactly this row. It is the
        # last line `about` prints, so it sits directly above the next prompt.
        session.send("about\r", quiet=0.35)
        check(results, "anchor line is on the grid", count_lines(grid, ANCHOR) == 1)

        # Fill the margin one keystroke at a time, so the test never has to guess at
        # the prompt's width: stop as soon as the prompt row is exactly full.
        typed = 0
        while typed < COLS:
            session.send("x", quiet=0.05)
            typed += 1
            if len(grid.line(prompt_row(grid))) >= COLS:
                break
        check(results, "the line reaches the right margin exactly",
              len(grid.line(prompt_row(grid))) == COLS,
              "prompt row is %d cells" % len(grid.line(prompt_row(grid))))
        check(results, "the anchor is the line directly above the prompt",
              ANCHOR in grid.line(prompt_row(grid) - 1),
              repr(grid.line(prompt_row(grid) - 1)))

        at_margin = typed_text(grid, pw).count("x")
        session.send("yyy", quiet=0.3)
        check(results, "the anchor survives a line that wraps",
              count_lines(grid, ANCHOR) == 1)
        session.send("\x7f\x7f\x7f", quiet=0.3)
        back = typed_text(grid, pw).count("x")
        check(results, "text survives a wrap and unwrap",
              back == at_margin,
              "%d x after unwrapping, %d before" % (back, at_margin))

        # Now the reported failure: one more backspace from exactly the margin. A
        # repaint that walks up one row too many overwrites the anchor with the prompt.
        session.send("\x7f", quiet=0.35)
        check(results, "the line above the prompt survives shrinking across the margin",
              count_lines(grid, ANCHOR) == 1,
              "anchor appears %d times" % count_lines(grid, ANCHOR))
        check(results, "the repaint left the row above the prompt alone",
              ANCHOR in grid.line(prompt_row(grid) - 1),
              repr(grid.line(prompt_row(grid) - 1)))

        # The issue's fuller repro: 55 characters, then 20 backspaces.
        session.send("echo " + "abcdefghij" * 5, quiet=0.3)
        session.send("\x7f" * 20, quiet=0.4)
        check(results, "20 backspaces from a wrapped line keep the line above",
              count_lines(grid, ANCHOR) == 1 and ANCHOR in grid.line(prompt_row(grid) - 1),
              "anchor appears %d times" % count_lines(grid, ANCHOR))

        # Editing still works: cursor motion, mid-line insert, ctrl-c.
        session.send("\x15", quiet=0.2)             # ctrl-u: kill the line
        session.send("abcd", quiet=0.2)
        session.send("\x1b[D\x1b[D", quiet=0.2)     # left twice
        session.send("Z", quiet=0.2)
        check(results, "arrows + insert land in the middle of the line",
              "abZcd" in grid.line(prompt_row(grid)), grid.line(prompt_row(grid)))
        session.send("\x1b[H", quiet=0.2)           # home
        session.send("Q", quiet=0.2)
        check(results, "home key jumps to the start of the line",
              grid.line(prompt_row(grid)).endswith("QabZcd"), grid.line(prompt_row(grid)))
        session.send("\x03", quiet=0.3)             # ctrl-c
        check(results, "ctrl-c cancels the line, not the shell",
              grid.find("\u276f") >= 0 and grid.find("^C") >= 0)
        session.send("about\r", quiet=0.35)
        check(results, "the shell keeps running after ctrl-c",
              grid.find("no dependencies") >= 0)

        # A real command still runs and is framed.
        session.send("nosuchthing\r", quiet=0.5)
        check(results, "a failing command is still framed with its exit status",
              grid.find("exit 127") >= 0 or grid.find("not found") >= 0)

        # Type-ahead: a block of commands pasted in one write must all run, not just
        # the first line — the bytes after the newline belong to the next prompt.
        session.send("echo alpha\recho beta\recho gamma\r", quiet=0.9)
        check(results, "a pasted block of commands runs every line",
              count_lines(grid, "gamma") >= 1 and count_lines(grid, "beta") >= 1,
              "beta %d, gamma %d" % (count_lines(grid, "beta"), count_lines(grid, "gamma")))

        # ctrl-d at an empty prompt leaves.
        session.send("\x04", quiet=0.4)
        time.sleep(0.2)
        check(results, "ctrl-d at an empty line exits", session.proc.poll() is not None,
              "exit status %s" % session.proc.poll())
    finally:
        session.close()
        shutil.rmtree(work, ignore_errors=True)

    failed = [name for name, ok, _ in results if not ok]
    print()
    print("%d checks, %d failed" % (len(results), len(failed)))
    for name in failed:
        print("  failed: " + name)
    return 0 if not failed else 1


def typed_text(grid, prompt_cells):
    """The row's content after the prompt. Counting the whole row is a trap: the
    prompt prints the working directory, and a temp path can contain the character
    the test types."""
    row = prompt_row(grid)
    if row < 0:
        return ""
    return grid.line(row)[prompt_cells:]


def prompt_row(grid):
    """The live prompt: the lowest row carrying it (earlier ones are echoed commands)."""
    return grid.find_last("\u276f")


def count_lines(grid, needle):
    """How many rows carry `needle`: the bug erases one, so the count is the check."""
    return sum(1 for r in range(grid.height) if needle in grid.line(r))


if __name__ == "__main__":
    sys.exit(main())
