"""The terminal: colors, the banner, words wrapped as they stream in, a line editor that news can
interrupt, a pager, a spinner and QR codes drawn in half blocks.

Plain ANSI escape codes and the standard library, so it runs on the Linux console, a serial line, SSH,
the Mac's Terminal and Windows Terminal alike. Every glyph used is in the Linux console's own font.
"""

import codecs
import os
import re
import shutil
import sys
import threading
import time
import unicodedata

POSIX = os.name == "posix"
if POSIX:
    import select
    import termios

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")

# Each role's color: 256 color terminals, 16 color ones (the Linux console, serial lines), and night vision.
ROLES = {
    #         256 color            16 color   night 256          night 16
    "logo1": ("1;38;5;222", "1;33", "1;38;5;203", "1;31"),
    "logo2": ("1;38;5;214", "1;33", "1;38;5;196", "1;31"),
    "logo3": ("1;38;5;208", "33", "1;38;5;160", "31"),
    "verse": ("38;5;180", "33", "38;5;131", "31"),
    "text": ("", "", "38;5;167", "31"),
    "strong": ("1", "1", "1;38;5;203", "1;31"),
    "dim": ("38;5;244", "1;30", "38;5;95", "31"),
    "accent": ("38;5;221", "33", "38;5;203", "31"),
    "head": ("1;38;5;221", "1;33", "1;38;5;203", "1;31"),
    "ok": ("38;5;114", "32", "38;5;203", "31"),
    "warn": ("38;5;215", "1;33", "1;38;5;203", "1;31"),
    "err": ("38;5;203", "1;31", "1;38;5;196", "1;31"),
    "you": ("1;38;5;230", "1;37", "1;38;5;203", "1;31"),
    "prompt": ("1;38;5;214", "1;33", "1;38;5;196", "1;31"),
    "src": ("38;5;180", "33", "38;5;131", "31"),
    "code": ("38;5;222", "33", "38;5;210", "31"),
    # A QR code is black on white in every mode, or no phone reads it.
    "qr": ("38;5;16;48;5;231", "30;47", "38;5;16;48;5;231", "30;47"),
}

# A small pixel font, five rows high, drawn two rows to a line with half blocks so its pixels are square.
FONT = {
    "F": ["####", "#...", "###.", "#...", "#..."],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "R": ["###.", "#..#", "###.", "#.#.", "#..#"],
    "S": [".###", "#...", ".##.", "...#", "###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "L": ["#...", "#...", "#...", "#...", "####"],
    "G": [".###", "#...", "#.##", "#..#", ".###"],
    "H": ["#..#", "#..#", "####", "#..#", "#..#"],
    "E": ["####", "#...", "###.", "#...", "####"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    " ": ["..", "..", "..", "..", ".."],
}
HALF = {(True, True): "█", (True, False): "▀", (False, True): "▄", (False, False): " "}
ZERO_WIDTH = {chr(0x200B), chr(0x200C), chr(0x200D), chr(0xFE0F)}  # spaces and joiners that take no column


def strip(text):
    return ANSI.sub("", text)


def cell(ch):
    """How many columns a character takes on screen."""
    if unicodedata.combining(ch) or ch in ZERO_WIDTH:
        return 0
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def width(text):
    return sum(cell(c) for c in strip(text))


def color_depth(term=None, environ=os.environ):
    """0 for no color, 16 or 256."""
    if environ.get("NO_COLOR"):
        return 0
    term = term if term is not None else environ.get("TERM", "")
    if os.name == "nt":
        return 256
    if not term or term == "dumb":
        return 0
    if "256color" in term or environ.get("COLORTERM") in ("truecolor", "24bit") or term in ("xterm-kitty", "alacritty"):
        return 256
    return 16


def _windows_vt():
    """Windows 10 and newer draw ANSI codes once asked to."""
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel.SetConsoleMode(handle, mode.value | 0x0004)
    except (AttributeError, OSError, ImportError):
        pass


class Term:
    def __init__(self, out=None, inp=None, depth=None):
        self.out, self.inp = out or sys.stdout, inp or sys.stdin
        try:
            self.out.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
        if os.name == "nt":
            _windows_vt()
        self.tty = bool(getattr(self.inp, "isatty", lambda: False)() and getattr(self.out, "isatty", lambda: False)())
        self.depth = color_depth() if depth is None else depth
        if not getattr(self.out, "isatty", lambda: False)() and depth is None:
            self.depth = 0
        self.night = False
        self.lock = threading.RLock()
        encoding = (getattr(self.out, "encoding", "") or "").lower().replace("-", "")
        self.unicode = encoding in ("utf8", "utf_8")

    # ------------------------------------------------------------ the screen

    @property
    def cols(self):
        return max(20, shutil.get_terminal_size((80, 24)).columns)

    @property
    def rows(self):
        return max(10, shutil.get_terminal_size((80, 24)).lines)

    def paint(self, role, text):
        if not self.depth or not text:
            return text
        codes = ROLES.get(role, ROLES["text"])
        code = codes[(2 if self.night else 0) + (0 if self.depth >= 256 else 1)]
        return "\x1b[%sm%s\x1b[0m" % (code, text) if code else text

    def write(self, text):
        with self.lock:
            if not self.depth:
                text = strip(text)
            if not self.unicode:
                text = text.encode("ascii", "replace").decode("ascii")
            self.out.write(text)
            self.out.flush()

    def line(self, text=""):
        self.write(text + "\n")

    def clear(self):
        if self.tty:
            self.write("\x1b[H\x1b[2J\x1b[3J")

    def glyph(self, fancy, plain):
        return fancy if self.unicode else plain

    def rule(self, role="dim"):
        return self.paint(role, self.glyph("─", "-") * min(self.cols - 2, 76))

    # ------------------------------------------------------------ keys

    def key(self, prompt=""):
        """One key, without Enter. Off a terminal, one line."""
        if prompt:
            self.write(prompt)
        if not (POSIX and self.tty):
            line = self.inp.readline()
            if prompt:
                self.write("\n")
            return line[:1] if line else "q"
        fd = self.inp.fileno()
        old = termios.tcgetattr(fd)
        new = termios.tcgetattr(fd)
        new[3] &= ~(termios.ECHO | termios.ICANON)
        new[6][termios.VMIN], new[6][termios.VTIME] = 1, 0
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, new)
            data = os.read(fd, 16).decode("utf-8", "replace")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
            if prompt:
                self.write("\r\x1b[K")
        return data[:1] if data else "q"

    def quiet_keys(self):
        """While an answer streams in, keys typed are not echoed over it. Ctrl C still stops it."""
        return _Quiet(self)


class _Quiet:
    def __init__(self, term):
        self.term, self.old = term, None

    def __enter__(self):
        if POSIX and self.term.tty:
            fd = self.term.inp.fileno()
            self.old = termios.tcgetattr(fd)
            new = termios.tcgetattr(fd)
            new[3] &= ~(termios.ECHO | termios.ICANON)
            termios.tcsetattr(fd, termios.TCSADRAIN, new)
        return self

    def __exit__(self, *exc):
        if self.old is not None:
            fd = self.term.inp.fileno()
            termios.tcflush(fd, termios.TCIFLUSH)  # what was typed during the answer is dropped
            termios.tcsetattr(fd, termios.TCSADRAIN, self.old)
        return False


# ---------------------------------------------------------------- the banner

def banner_rows(word, scale=1):
    """The word in the pixel font as lines of half blocks."""
    letters = [FONT.get(c.upper(), FONT[" "]) for c in word]
    pixels = []
    for r in range(5):
        row = []
        for i, glyph in enumerate(letters):
            if i:
                row.append(False)
            row += [c == "#" for c in glyph[r]]
        pixels.append([p for p in row for _ in range(scale)])
    pixels = [row for row in pixels for _ in range(scale)]
    if len(pixels) % 2:
        pixels.append([False] * len(pixels[0]))
    return ["".join(HALF[(a, b)] for a, b in zip(pixels[y], pixels[y + 1])).rstrip() for y in range(0, len(pixels), 2)]


# ---------------------------------------------------------------- QR codes

def qr_rows(size, dark, border=2):
    """A QR code as lines of half blocks: dark(x, y) says whether a module is dark."""
    full = size + 2 * border

    def at(x, y):
        return border <= x < size + border and border <= y < size + border and dark(x - border, y - border)
    return ["".join(HALF[(at(x, y), at(x, y + 1))] for x in range(full)) for y in range(0, full, 2)]


# ---------------------------------------------------------------- streaming words

class Flow:
    """Streamed text, wrapped to the screen as it arrives, with the little markdown small models write:
    headings, bullets, **bold** and `code`."""

    def __init__(self, term, indent=2, role="text"):
        self.term, self.indent, self.role = term, indent, role
        self.col, self.word, self.owed_space = 0, "", False
        self.line_start, self.blank_lines, self.hang = True, 0, 0
        self.bold = self.code = self.head = False
        self.written = 0

    @property
    def room(self):
        return max(20, min(self.term.cols, 100) - self.indent - 1)

    def feed(self, text):
        for ch in text:
            if ch == "\n":
                self._flush_word()
                self._newline()
            elif ch in " \t":
                self._flush_word()
                if not self.line_start:
                    self.owed_space = True
            else:
                self.word += ch
                if width(self.word) >= self.room:  # one endless word: break it where it must
                    self._flush_word()

    def close(self):
        self._flush_word()
        if self.col:
            self.term.write("\n")
        self.col = 0

    def _newline(self):
        if self.line_start:
            self.blank_lines += 1
            if self.blank_lines > 1:
                return
        self.term.write("\n")
        self.col, self.line_start, self.owed_space, self.hang = 0, True, False, 0
        self.head = self.bold = self.code = False

    def _styled(self, word):
        out, bold, code, chunk = [], self.bold, self.code, ""
        i = 0
        while i < len(word):
            if word.startswith("**", i) and not code:
                out.append((chunk, bold, code))
                chunk, bold, i = "", not bold, i + 2
                continue
            if word[i] == "`":
                out.append((chunk, bold, code))
                chunk, code, i = "", not code, i + 1
                continue
            chunk += word[i]
            i += 1
        out.append((chunk, bold, code))
        self.bold, self.code = bold, code
        text = ""
        for chunk, b, c in out:
            if chunk:
                role = "head" if self.head else ("code" if c else ("strong" if b else self.role))
                text += self.term.paint(role, chunk)
        return text

    def _flush_word(self):
        word, self.word = self.word, ""
        if not word:
            return
        if self.line_start:
            if re.fullmatch(r"#{1,6}", word):
                self.head = True
                return
            if word in ("-", "*", "+"):
                word, self.hang = self.term.glyph("•", "-"), 2
                self._put(self.term.paint("accent", word), 1)
                return
            if re.fullmatch(r"\d{1,2}[.)]", word):
                self.hang = len(word) + 1
                self._put(self.term.paint("accent", word), len(word))
                return
        styled = self._styled(word)
        self._put(styled, width(styled))

    def _put(self, styled, cells):
        space = 1 if (self.owed_space and self.col) else 0
        if self.col and self.col + space + cells > self.room:
            self.term.write("\n")
            self.col, space = 0, 0
        if self.col == 0:
            self.term.write(" " * (self.indent + (self.hang if not self.line_start else 0)))
            self.col = self.hang if not self.line_start else 0
        self.term.write(" " * space + styled)
        self.col += space + cells
        self.line_start, self.owed_space, self.blank_lines = False, False, 0
        self.written += cells


def wrap(text, cols, indent=0):
    """Plain text wrapped to `cols`, keeping blank lines between paragraphs."""
    out = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        if not words:
            out.append("")
            continue
        for w in words:
            if line and width(line) + 1 + width(w) > cols - indent:
                out.append(" " * indent + line)
                line = w
            else:
                line = (line + " " + w) if line else w
        out.append(" " * indent + line)
    return out


# ---------------------------------------------------------------- waiting

class Spinner:
    """A glowing ember and how long the wait has been, on one line that clears when the wait is over."""

    def __init__(self, term, text):
        self.term, self.text = term, text
        self.began, self.stopped = time.monotonic(), threading.Event()
        self.thread = None

    def say(self, text):
        self.text = text

    def __enter__(self):
        if self.term.tty:
            self.thread = threading.Thread(target=self._spin, daemon=True)
            self.thread.start()
        else:
            self.term.line("  " + self.text)
        return self

    def __exit__(self, *exc):
        self.stop()
        return False

    def _spin(self):
        frames = self.term.glyph("░▒▓█▓▒", "|/-\\")
        i = 0
        while not self.stopped.wait(0.15):
            seconds = int(time.monotonic() - self.began)
            self.term.write("\r  %s %s\x1b[K" % (self.term.paint("prompt", frames[i % len(frames)]),
                                                  self.term.paint("dim", "%s  %d s" % (self.text, seconds))))
            i += 1

    def stop(self):
        if self.thread and not self.stopped.is_set():
            self.stopped.set()
            self.thread.join()
            self.term.write("\r\x1b[K")
        self.stopped.set()


# ---------------------------------------------------------------- the line editor

class Editor:
    """Reads a line with editing and history, and lets news through while it waits: the line being typed
    steps aside, the news is printed, and the line comes back as it was."""

    def __init__(self, term, commands=()):
        self.term, self.history, self.commands = term, [], sorted(commands)

    def read(self, prompt, news=None):
        if not (POSIX and self.term.tty):
            self.term.write(prompt)
            line = self.term.inp.readline()
            if not line:
                raise EOFError
            return line.rstrip("\r\n")
        fd = self.term.inp.fileno()
        old = termios.tcgetattr(fd)
        new = termios.tcgetattr(fd)
        new[0] &= ~(termios.IXON | termios.ICRNL | termios.INLCR)
        new[3] &= ~(termios.ECHO | termios.ICANON)
        new[6][termios.VMIN], new[6][termios.VTIME] = 1, 0
        termios.tcsetattr(fd, termios.TCSADRAIN, new)
        self.buf, self.pos, self.seq, self.at = [], 0, "", len(self.history)
        self.saved = None
        decode = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            self._draw(prompt)
            while True:
                try:
                    ready, _, _ = select.select([fd], [], [], 0.4)
                    if not ready:
                        if self.seq == "\x1b":
                            self.seq = ""
                        lines = news() if news else None
                        if lines:
                            with self.term.lock:
                                self.term.write("\r\x1b[K" + "\n".join(lines) + "\n")
                                self._draw(prompt)
                        continue
                    data = os.read(fd, 1024)
                    if not data:
                        raise EOFError
                    for ch in decode.decode(data):
                        done = self._key(ch, prompt)
                        if done is not None:
                            self._draw(prompt, final=True)
                            self.term.write("\n")
                            if done.strip() and (not self.history or self.history[-1] != done):
                                self.history.append(done)
                            return done
                except KeyboardInterrupt:
                    self.term.write(self.term.paint("dim", "^C") + "\n")
                    self.buf, self.pos, self.seq = [], 0, ""
                    self._draw(prompt)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def _key(self, ch, prompt):
        """Act on one key. Returns the finished line on Enter, else None."""
        if self.seq:
            self.seq += ch
            s = self.seq
            if s.startswith("\x1b[") and len(s) > 2 and (ch.isalpha() or ch == "~"):
                self.seq = ""
                self._escape(s, prompt)
            elif s.startswith("\x1bO") and len(s) == 3:
                self.seq = ""
                self._escape(s, prompt)
            elif not s.startswith(("\x1b[", "\x1bO")) or len(s) > 12:
                self.seq = ""
            return None
        if ch == "\x1b":
            self.seq = ch
        elif ch in "\r\n":
            return "".join(self.buf)
        elif ch in "\x7f\x08":
            if self.pos:
                del self.buf[self.pos - 1]
                self.pos -= 1
        elif ch == "\x01":
            self.pos = 0
        elif ch == "\x05":
            self.pos = len(self.buf)
        elif ch == "\x15":
            del self.buf[:self.pos]
            self.pos = 0
        elif ch == "\x0b":
            del self.buf[self.pos:]
        elif ch == "\x17":
            start = self.pos
            while start and self.buf[start - 1] == " ":
                start -= 1
            while start and self.buf[start - 1] != " ":
                start -= 1
            del self.buf[start:self.pos]
            self.pos = start
        elif ch == "\x0c":
            self.term.clear()
        elif ch == "\x04":
            if not self.buf:
                raise EOFError
            if self.pos < len(self.buf):
                del self.buf[self.pos]
        elif ch == "\t":
            self._complete()
        elif ch >= " ":
            self.buf.insert(self.pos, ch)
            self.pos += 1
        else:
            return None
        self._draw(prompt)
        return None

    def _escape(self, s, prompt):
        if s in ("\x1b[A", "\x1bOA"):
            if self.at > 0:
                if self.at == len(self.history):
                    self.saved = list(self.buf)
                self.at -= 1
                self.buf = list(self.history[self.at])
                self.pos = len(self.buf)
        elif s in ("\x1b[B", "\x1bOB"):
            if self.at < len(self.history):
                self.at += 1
                self.buf = list(self.saved or []) if self.at == len(self.history) else list(self.history[self.at])
                self.pos = len(self.buf)
        elif s in ("\x1b[C", "\x1bOC"):
            self.pos = min(len(self.buf), self.pos + 1)
        elif s in ("\x1b[D", "\x1bOD"):
            self.pos = max(0, self.pos - 1)
        elif s in ("\x1b[H", "\x1bOH", "\x1b[1~", "\x1b[7~"):
            self.pos = 0
        elif s in ("\x1b[F", "\x1bOF", "\x1b[4~", "\x1b[8~"):
            self.pos = len(self.buf)
        elif s == "\x1b[3~" and self.pos < len(self.buf):
            del self.buf[self.pos]
        self._draw(prompt)

    def _complete(self):
        text = "".join(self.buf)
        if not text.startswith("/") or " " in text or self.pos != len(self.buf):
            return
        matches = [c for c in self.commands if c.startswith(text)]
        if len(matches) == 1:
            self.buf, self.pos = list(matches[0] + " "), len(matches[0]) + 1
        elif matches:
            common = os.path.commonprefix(matches)
            if len(common) > len(text):
                self.buf, self.pos = list(common), len(common)
            else:
                self.term.write("\r\x1b[K" + self.term.paint("dim", "  " + "  ".join(matches)) + "\n")

    def _draw(self, prompt, final=False):
        cols = self.term.cols
        room = max(10, cols - width(prompt) - 1)
        cells = [cell(c) for c in self.buf]
        start = 0
        if not final:
            while sum(cells[start:self.pos]) > room - 1:
                start += 1
        end, used = start, 0
        while end < len(self.buf) and used + cells[end] <= room:
            used += cells[end]
            end += 1
        shown = "".join(self.buf[start:end])
        back = sum(cells[self.pos:end]) if not final else 0
        self.term.write("\r" + prompt + shown + "\x1b[K" + ("\x1b[%dD" % back if back > 0 else ""))


def page(term, lines, keep=2):
    """Show lines a screen at a time. Space or Enter for more, q to stop."""
    rows = max(5, term.rows - keep)
    i = 0
    while i < len(lines):
        for text in lines[i:i + rows]:
            term.line(text)
        i += rows
        if i >= len(lines):
            break
        k = term.key(term.paint("dim", "  %d%%  Space or Enter for more, q to stop " % (100 * i // len(lines))))
        if k in ("q", "Q", "\x1b", "\x03", "\x04"):
            break
