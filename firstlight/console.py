"""The console on the screen: the first thing a person sees when the machine starts, and all of Genesis
from a keyboard.

Type a question and the answer comes from the books on the drive, with where it came from. A line that
starts with a slash is a command: /help lists them. While the console waits for a question, news from
the boot service (a drive found, the WiFi up) steps in above the line being typed.
"""

import getpass
import importlib
import os
import re
import shutil
import subprocess
import sys
import time

from . import __version__, api, box, config, library, net, reading
from . import term as T
from .util import human, read_json, write_json

VERSE, VERSE_REF = "And God said, Let there be light: and there was light.", "Genesis 1:3"
COMMANDS = (
    ("/find", "words", "search the books and manuals, with no assistant"),
    ("/read", "n", "read what an answer or a search found: /read 2"),
    ("/phone", "", "the code a phone camera opens Genesis with"),
    ("/wifi", "on|off|join", "the network, the box's own WiFi, or join one"),
    ("/model", "n", "the assistants on the drive, and which one answers"),
    ("/new", "", "start a new conversation"),
    ("/drive", "", "what is on the Genesis drive"),
    ("/update", "", "the newest Genesis, only what changed, and newer versions of what the drive carries"),
    ("/night", "", "night vision: red light that keeps your eyes used to the dark"),
    ("/clear", "", "a clean screen"),
    ("/shell", "", "a shell on this machine; exit comes back here"),
    ("/off", "", "power off safely: Genesis stops and the drive is let go first"),
    ("/restart", "", "start the machine again"),
    ("/help", "", "this list"),
)
ON_THE_BOX = {"/wifi", "/drive", "/shell", "/off", "/restart", "/update"}
MARK = {"ok": ("ok", "√", "+"), "warn": ("warn", "!", "!"), "error": ("err", "x", "x"),
        "info": ("dim", "•", "*")}
PHASE = {"looking": "Looking for the Genesis drive", "starting": "Starting the library, the maps and the assistant",
         None: "Waiting for the boot service"}
THINK = re.compile(r"<think>[\s\S]*?(</think>|$)")
# Amounts a person measures out. A small model can move one from a row of a table to the next: under an answer
# that gives one, the lines of the sources that hold that kind of amount are shown as they are written.
AMOUNT = re.compile(r"(?i)\b\d+(?:[.,/]\d+)?\s*(drops?|teaspoons?|tsp|tablespoons?|tbsp|ml|milliliters?|millilitres?"
                    r"|mg|milligrams?|grams?|tablets?|capsules?|cups?|ounces?|oz|pills?)\b")
EXACT = ("Give every amount with its unit exactly as an excerpt gives it, and never move a number from one row of a "
         "table to another: 2 drops a quart is not 2 drops a gallon.")


def as_written(answer, excerpts, limit=6):
    """The lines of the sources that hold the kinds of amount the answer gives, word for word."""
    kinds = {m.group(1).lower().rstrip("s") for m in AMOUNT.finditer(answer)}
    if not kinds:
        return []
    out, seen = [], set()
    for e in excerpts:
        for line in str(e.get("text") or "").split("\n"):
            line = " ".join(line.split())
            found = [m.group(1).lower().rstrip("s") for m in AMOUNT.finditer(line)]
            if line and line not in seen and kinds & set(found):
                seen.add(line)
                out.append((str(e.get("book") or e.get("title") or ""), line))
    return out[:limit]


def unthink(text):
    return THINK.sub("", text).lstrip()


def held_back(text, tag="<think>"):
    """How many characters at the end might be the start of a tag still arriving."""
    for n in range(min(len(tag) - 1, len(text)), 0, -1):
        if tag.startswith(text[-n:]):
            return n
    return 0


def _genesis_module(code_dirs, name):
    """A module from the Genesis program (its QR code maker), wherever the program is."""
    for code in code_dirs:
        if code and os.path.isfile(os.path.join(code, "genesis", name + ".py")):
            if code not in sys.path:
                sys.path.insert(0, code)
            try:
                return importlib.import_module("genesis." + name)
            except ImportError:
                continue
    return None


class Console:
    def __init__(self, at=None, term=None):
        self.t = term or T.Term()
        self.local = at is None
        self.g = api.Genesis(at or "http://127.0.0.1:%d" % config.DASHBOARD_PORT)
        self.ed = T.Editor(self.t, [c for c, _, _ in COMMANDS if self.local or c not in ON_THE_BOX])
        self.messages, self.sources = [], []
        self.seen, self.state, self.ready_said = 0, {}, False
        self.prefs_path = os.path.join(config.RUN, "console.json")
        prefs = read_json(self.prefs_path, {}) or {}
        self.model, self.t.night = prefs.get("model"), bool(prefs.get("night"))

    # ------------------------------------------------------------ small helpers

    def p(self, role, text):
        return self.t.paint(role, text)

    def say(self, text, role="text", indent=2):
        for line in T.wrap(text, min(self.t.cols, 100), indent):
            self.t.line(self.p(role, line) if role != "text" else line)

    def keep_prefs(self):
        try:
            write_json(self.prefs_path, {"model": self.model, "night": self.t.night})
        except OSError:
            pass

    def read_state(self):
        if self.local:
            self.state = read_json(config.state_path(), {}) or {}
        return self.state

    def code_dirs(self):
        genesis = (self.state or {}).get("genesis") or {}
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return [genesis.get("code"), os.environ.get("FIRSTLIGHT_GENESIS"), config.POCKET,
                os.path.join(os.path.dirname(here), "genesis"), os.path.join(here, "genesis")]

    def event_line(self, e):
        role, fancy, plain = MARK.get(e.get("kind"), MARK["info"])
        mark = self.p(role, self.t.glyph(fancy, plain))
        lines = T.wrap(e.get("text", ""), min(self.t.cols, 100) - 4)
        return ["  %s %s" % (mark, lines[0] if lines else "")] + ["    " + rest for rest in lines[1:]]

    def news(self):
        """New events from the boot service, as lines to print. None when there are none."""
        if not self.local:
            return None
        before = self.state.get("phase")
        st = self.read_state()
        out = []
        for e in st.get("events") or []:
            if e.get("n", 0) > self.seen:
                self.seen = e["n"]
                out += self.event_line(e)
        if st.get("phase") == "ready" and before != "ready" and not self.ready_said:
            self.ready_said = True
            out += [""] + self.status_lines()
        return out or None

    # ------------------------------------------------------------ the screen

    def header(self):
        self.t.line()
        if self.t.unicode and self.t.cols >= 54:
            rows = T.banner_rows("FIRSTLIGHT")
            for i, row in enumerate(rows):
                self.t.line("  " + self.p("logo%d" % (i + 1), row))
        else:
            self.t.line("  " + self.p("logo1", "F I R S T L I G H T"))
        self.t.line()
        verse = "%s  %s" % (VERSE, VERSE_REF)
        if T.width(verse) + 2 <= self.t.cols:
            self.t.line("  " + self.p("verse", VERSE) + "  " + self.p("dim", VERSE_REF))
        else:
            self.say(VERSE, "verse")
        self.t.line("  " + self.t.rule())

    def status_lines(self):
        st, out = self.read_state(), []
        if not self.local:
            out.append("  %s  %s" % (self.p("accent", "Genesis  "), "at %s" % self.g.base))
        else:
            drive = st.get("drive") or {}
            if st.get("mode") == "drive" and drive:
                out.append("  %s  %s" % (self.p("accent", "Genesis  "), drive.get("describe", "")))
            elif st.get("mode") == "pocket":
                out.append("  %s  %s" % (self.p("accent", "Genesis  "), "carried on this stick: %d books, %d models"
                                         % (drive.get("books") or 0, drive.get("models") or 0)))
            elif st.get("phase") == "waiting":
                out.append("  " + self.p("warn", "No Genesis drive yet. Plug it in: it is picked up by itself."))
        if self.local and st.get("phase") != "ready":
            return out
        models = self.g.models()
        names = [m["name"] for m in models.get("models") or []]
        if names:
            pick = self.model if self.model in names else names[0]
            more = len(names) - 1
            out.append("  %s  %s%s" % (self.p("accent", "Assistant"), pick,
                                       self.p("dim", "  (%d more: /model)" % more) if more else ""))
        else:
            out.append("  %s  %s" % (self.p("accent", "Assistant"),
                                     self.p("dim", "none on this drive. /find still searches every book")))
        spot = ((st.get("network") or {}).get("hotspot")) if self.local else None
        links = (self.g.phone().get("links") or []) if (not self.local or st.get("phase") == "ready") else []
        if spot:
            out.append("  %s  WiFi %s, password %s  %s" % (self.p("accent", "Phones   "), spot.get("name"),
                                                          spot.get("password"), self.p("dim", "(/phone shows the codes)")))
        elif links:
            out.append("  %s  %s  %s" % (self.p("accent", "Phones   "), links[0], self.p("dim", "(/phone shows the code)")))
        return out

    def hello(self):
        self.t.line()
        self.say("Ask anything. The answer comes from the books on the drive, with where it came from. "
                 "/help lists the rest.", "dim")
        self.t.line()

    def prompt(self):
        return self.p("prompt", "ask %s " % self.t.glyph("»", ">"))

    def big_font(self):
        """A larger console font on a large screen, so the words can be read from a chair."""
        if os.environ.get("TERM") != "linux" or not shutil.which("setfont"):
            return
        cols = self.t.cols
        font = "Uni2-TerminusBold32x16" if cols >= 200 else ("Uni2-TerminusBold24x12" if cols >= 150 else None)
        if font and os.path.exists("/usr/share/consolefonts/%s.psf.gz" % font):
            subprocess.call(["setfont", font], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def wait_for_genesis(self):
        """Show what the boot service does until Genesis is up, or there is nothing to wait for."""
        began = time.monotonic()
        frames = self.t.glyph("░▒▓█▓▒", "|/-\\")
        i = 0
        while True:
            lines = self.news() or []
            if lines:
                self.t.write("\r\x1b[K" + "\n".join(lines) + "\n")
            st = self.state
            phase = st.get("phase")
            if phase in ("ready", "waiting", "error", "stopped"):
                break
            waited = time.monotonic() - began
            if not st and waited > 20:
                self.t.write("\r\x1b[K")
                self.say("The boot service has not said anything. /shell, then: systemctl status firstlight", "warn")
                break
            if self.t.tty:
                self.t.write("\r  %s %s\x1b[K" % (self.p("prompt", frames[i % len(frames)]),
                                                   self.p("dim", "%s  %d s" % (PHASE.get(phase, PHASE[None]), waited))))
            i += 1
            if self._enter_pressed(0.2):
                break
        self.t.write("\r\x1b[K")
        if not self.ready_said and phase == "ready":
            self.ready_said = True
            self.t.line()
            for line in self.status_lines():
                self.t.line(line)

    def _enter_pressed(self, wait):
        if not (T.POSIX and self.t.tty):
            time.sleep(wait)
            return False
        import select
        ready, _, _ = select.select([self.t.inp], [], [], wait)
        if ready:
            os.read(self.t.inp.fileno(), 1024)
            return True
        return False

    # ------------------------------------------------------------ the loop

    def run(self):
        if self.local:
            self.big_font()
        self.t.clear()
        self.header()
        if self.local:
            self.wait_for_genesis()
        elif self.g.up():
            for line in self.status_lines():
                self.t.line(line)
        else:
            self.say("Nothing answers at %s. Is Genesis running there?" % self.g.base, "warn")
        self.hello()
        while True:
            try:
                line = self.ed.read(self.prompt(), news=self.news).strip()
            except EOFError:
                if self.local:
                    continue  # the box's own screen never closes on a stray Ctrl D
                self.t.line()
                return 0
            if not line:
                continue
            try:
                self.handle(line)
            except KeyboardInterrupt:
                self.t.line(self.p("dim", "  stopped"))
            except api.Unreachable as e:
                if "timed out" in str(e).lower():
                    self.say("The assistant took longer than Genesis waits, which happens with a large model on a slow "
                             "machine. A smaller one answers sooner: /model. /find still searches every book.", "warn")
                else:
                    self.say("Genesis did not answer: %s" % e, "err")
            except Exception as e:  # the console never falls over in front of a person
                self.say("Something went wrong: %s: %s" % (type(e).__name__, e), "err")
            self.t.line()

    def handle(self, line):
        if not line.startswith("/"):
            return self.ask(line)
        word, _, rest = line.partition(" ")
        word, rest = word.lower(), rest.strip()
        names = [c for c, _, _ in COMMANDS]
        if word in ("/quit", "/exit", "/q"):
            if self.local:
                return self.say("This console is the box's own screen, so it stays. /off powers the box off.", "dim")
            raise EOFError
        match = [c for c in names if c == word] or [c for c in names if c.startswith(word)]
        if len(match) != 1:
            return self.say("No command %s. /help lists them." % word if not match else
                            "%s could be %s." % (word, ", ".join(match)), "warn")
        cmd = match[0]
        if cmd in ON_THE_BOX and not self.local:
            return self.say("%s works on the box itself, not across the network." % cmd, "warn")
        return getattr(self, "cmd_" + cmd[1:])(rest)

    # ------------------------------------------------------------ asking

    def pick_model(self):
        names = [m["name"] for m in self.g.models().get("models") or []]
        if not names:
            return None
        return self.model if self.model in names else names[0]

    def ask(self, q, show_sources=True):
        if not self.g.up():
            st = self.read_state()
            if self.local and st.get("phase") == "waiting":
                return self.say("No Genesis drive yet. Plug it in and ask again: it is picked up by itself.", "warn")
            return self.say("Genesis is not running yet. Give it a moment, or see /drive.", "warn")
        model = self.pick_model()
        with T.Spinner(self.t, "Reading the library"):
            words = library.keywords(q)
            hits = self.g.find(" ".join(words) if words else q)
            excerpts, used = library.gather(self.g, q, hits) if model else ([], [])
        if not excerpts:  # nothing inside matched: the names and notes the search found, as the web page does
            excerpts = [h for h in hits if h.get("text")][:6]
            used = excerpts
        if not model:
            self.say("No assistant on this drive, so here is what the books say.", "dim")
            return self.show_hits(hits)
        self.messages.append({"role": "user", "content": q})
        sending = self.messages[-12:]
        if excerpts:
            # The passages go with this one question, whole: as many and as long as the model reads well. The
            # conversation keeps only the question, so a follow up does not carry them along.
            lead = "Excerpts from the library on this box:\n" + "\n".join(
                "[%s] %s" % (str(e.get("book") or e.get("title"))[:120], e["text"]) for e in excerpts)
            sending = sending[:-1] + [{"role": "user", "content": "%s\n\n%s\n\nQuestion: %s" % (lead, EXACT, q)}]
        flow, answer, shown, stats, began, first = T.Flow(self.t), "", 0, {}, time.monotonic(), None
        stopped, visible = False, ""
        spinner = T.Spinner(self.t, "Waking the assistant. Its first answer can take a minute")
        with self.t.quiet_keys():
            spinner.__enter__()
            try:
                for part in self.g.chat(model, sending, []):
                    if part.get("error"):
                        raise api.Unreachable(part["error"])
                    msg = part.get("message") or {}
                    if msg.get("thinking") and not answer:
                        spinner.say("Thinking it through")
                    if msg.get("content"):
                        answer += msg["content"]
                        visible = unthink(answer)
                        upto = len(visible) - held_back(visible)
                        if upto > shown:
                            if first is None:
                                spinner.stop()
                                first = time.monotonic()
                            flow.feed(visible[shown:upto])
                            shown = upto
                    if part.get("done"):
                        stats = part
            except KeyboardInterrupt:
                stopped = True
            except api.Unreachable:
                self.messages.pop()
                raise
            finally:
                spinner.stop()
                visible = unthink(answer)
                if len(visible) > shown:
                    flow.feed(visible[shown:])
                flow.close()
        if not visible.strip():
            if self.messages and self.messages[-1].get("role") == "user":
                self.messages.pop()
            return self.say("Stopped before the first word." if stopped else "The assistant gave no answer.", "warn")
        self.messages.append({"role": "assistant", "content": visible})
        if stopped:
            self.t.line(self.p("dim", "  (stopped)"))
        self.t.line()
        written = as_written(visible, excerpts)
        if written:
            self.t.line("  " + self.p("warn", "Amounts as the source writes them") + self.p("dim", "  (go by these)"))
            for book, line in written:
                for row in T.wrap(line, min(self.t.cols, 100), 4):
                    self.t.line(row)
            self.t.line()
        if show_sources and used:
            self.sources = used
            self.t.line("  " + self.p("accent", "From the library") + self.p("dim", "  (/read and a number opens one)"))
            self.list_sources(used, snippet=False)
        self.t.line("  " + self.p("dim", self.stats_line(model, stats, began, first)))
        return visible

    @staticmethod
    def stats_line(model, stats, began, first):
        bits = [model]
        count, spent = stats.get("eval_count"), stats.get("eval_duration")
        if count and spent:
            bits.append("%.1f tokens a second" % (count / (spent / 1e9)))
        if first:
            bits.append("first word after %.0f s" % (first - began))
        bits.append("%.0f s in all" % (time.monotonic() - began))
        return " · ".join(bits)

    def list_sources(self, hits, snippet=True):
        cols = min(self.t.cols, 100)
        for i, h in enumerate(hits, 1):
            kind = {"manual": "manual", "book": "book", "page": h.get("book") or "page"}.get(h.get("kind"), "")
            title = re.sub(r"\s+", " ", h.get("title") or "").strip()
            line = "  %s  %s" % (self.p("accent", "%2d" % i), title)
            if kind:
                line += self.p("dim", "  · %s" % kind)
            self.t.line(line)
            if snippet and h.get("text"):
                text = re.sub(r"\s+", " ", h["text"]).strip()
                for row in T.wrap(text, cols, 6)[:2]:
                    self.t.line(self.p("dim", row))

    def show_hits(self, hits):
        if not hits:
            return self.say("Nothing in the books matched. Try one or two plain words.", "warn")
        self.sources = hits[:12]
        self.list_sources(self.sources)
        self.t.line()
        self.say("/read and a number opens one.", "dim")

    # ------------------------------------------------------------ commands

    def cmd_help(self, _):
        self.t.line()
        for cmd, arg, about in COMMANDS:
            if cmd in ON_THE_BOX and not self.local:
                continue
            name = cmd + (" " + arg if arg else "")
            self.t.line("  %s%s" % (self.p("accent", name.ljust(18)), about))
        self.t.line()
        self.say("Anything else you type is a question. Ctrl C stops an answer. Up and Down bring back earlier lines, "
                 "Tab finishes a command.", "dim")
        if self.local:
            self.say("Phones and laptops get the full Genesis, with the maps: /phone shows the way in.", "dim")
        self.say("Firstlight %s" % __version__, "dim")

    def cmd_find(self, q):
        if not q:
            return self.say("What should I look for? /find water", "warn")
        with T.Spinner(self.t, "Looking through the manuals and the books"):
            hits = self.g.find(q)
        self.show_hits(hits)

    def cmd_read(self, rest):
        if not self.sources:
            return self.say("Nothing to read yet: ask a question or /find something first.", "warn")
        try:
            n = int(rest or "1")
            hit = self.sources[n - 1]
            assert n >= 1
        except (ValueError, IndexError, AssertionError):
            return self.say("/read takes a number from 1 to %d." % len(self.sources), "warn")
        with T.Spinner(self.t, "Opening it"):
            title, body, kind = self.g.page(hit)
        cols = min(self.t.cols, 100)
        if "pdf" in kind or (hit.get("href") or "").lower().endswith(".pdf"):
            text = reading.pdf_text(body)
            if text is None:
                return self.say("This manual is a PDF and this machine has no pdftotext to read it. Open it on a "
                                "phone or laptop: %s%s" % (self.g.base, hit.get("href")), "warn")
            lines = []
            for row in text.splitlines():
                lines += [row[i:i + cols - 2] for i in range(0, max(1, len(row)), cols - 2)] if row else [""]
            lines = ["  " + row for row in lines]
        elif "html" in kind:
            page_title, text = reading.html_text(body)
            lines = []
            for row in T.wrap(text, cols - 2, 2):
                lines.append(self.p("head", row.replace("## ", "")) if row.lstrip().startswith("## ") else row)
            title = title or page_title
        else:
            lines = T.wrap(body.decode("utf-8", "replace"), cols - 2, 2)
        self.t.line()
        self.t.line("  " + self.p("head", title or "Untitled"))
        self.t.line("  " + self.t.rule())
        T.page(self.t, lines or ["  (nothing to show)"])

    def qr(self, text):
        maker = _genesis_module(self.code_dirs(), "qrcodegen")
        if not maker:
            return None
        code = maker.QrCode.encode_text(text, maker.QrCode.Ecc.LOW)
        return T.qr_rows(code.get_size(), code.get_module)

    def cmd_phone(self, _):
        info = self.g.phone()
        links = info.get("links") or net.links(config.DASHBOARD_PORT)
        if not links:
            return self.say("This box has no network address yet. /wifi on makes it a WiFi network of its own.", "warn")
        spot = ((self.read_state().get("network") or {}).get("hotspot")) if self.local else None
        wifi = info.get("wifi") or (spot and {"name": spot.get("name"), "password": spot.get("password")})
        codes = []
        if wifi:
            join = "WIFI:T:WPA;S:%s;P:%s;;" % (_esc(wifi["name"]), _esc(wifi["password"]))
            codes.append(("1. Join the WiFi %s" % wifi["name"], "password %s" % wifi["password"], self.qr(join)))
            codes.append(("2. Open Genesis", links[0], self.qr(links[0])))
        else:
            codes.append(("Open Genesis on a phone", links[0], self.qr(links[0])))
        self.t.line()
        if any(c[2] is None for c in codes):
            for title, sub, _ in codes:
                self.t.line("  %s  %s" % (self.p("accent", title), sub))
            return self.say("(The QR code maker comes with the Genesis program, which is not here.)", "dim")
        w = max(len(c[2][0]) for c in codes)
        side = len(codes) == 2 and self.t.cols >= 2 * w + 8
        groups = [codes] if side else [[c] for c in codes]
        for group in groups:
            self.t.line("  " + "    ".join(self.p("accent", c[0].ljust(w)) for c in group))
            self.t.line("  " + "    ".join(self.p("dim", c[1][:w].ljust(w)) for c in group))
            for row in range(len(group[0][2])):
                self.t.line("  " + "    ".join(self.p("qr", c[2][row].ljust(w)) for c in group))
            self.t.line()
        self.say("Point the phone's camera at the code. Every phone on the same network can open: %s"
                 % "  ".join(links[:3]), "dim")

    def cmd_model(self, rest):
        models = self.g.models().get("models") or []
        if not models:
            return self.say("No assistant answers on this drive. Genesis's Get more page brings one down.", "warn")
        if rest:
            try:
                self.model = models[int(rest) - 1]["name"]
            except (ValueError, IndexError):
                pick = [m["name"] for m in models if m["name"].startswith(rest)]
                if len(pick) != 1:
                    return self.say("/model takes a number from 1 to %d." % len(models), "warn")
                self.model = pick[0]
            self.keep_prefs()
            return self.say("%s answers from now on." % self.model, "ok")
        now = self.pick_model()
        for i, m in enumerate(models, 1):
            mark = self.p("ok", "  »") if m["name"] == now else "   "
            self.t.line("%s %s  %s  %s" % (mark, self.p("accent", "%d" % i), m["name"],
                                           self.p("dim", "%s · %s" % (human(m.get("bytes")), m.get("use") or ""))))
        self.say("The smallest is the quickest. /model and a number picks another.", "dim")

    def cmd_new(self, _):
        self.messages = []
        self.say("A new conversation. Earlier questions are forgotten.", "dim")

    def cmd_night(self, _):
        self.t.night = not self.t.night
        self.keep_prefs()
        self.t.clear()
        self.header()
        self.say("Night vision %s." % ("on: red light keeps your eyes used to the dark" if self.t.night else "off"), "dim")

    def cmd_clear(self, _):
        self.t.clear()
        self.header()
        for line in self.status_lines():
            self.t.line(line)

    def cmd_drive(self, _):
        st = self.read_state()
        drive, genesis = st.get("drive") or {}, st.get("genesis") or {}
        if not drive:
            return self.say("No Genesis drive is in use. Plug one in: it is picked up by itself.", "warn")
        rows = [("Genesis", drive.get("describe", "")),
                ("Vault", "%s%s" % (drive.get("vault"), "" if drive.get("rw") else "  (read only)")),
                ("Program", genesis.get("code") or "none"),
                ("Running", ", ".join(k for k, v in (genesis.get("parts") or {}).items() if v) or "nothing")]
        try:
            fs = os.statvfs(drive["vault"])
            rows.append(("Free", "%s of %s" % (human(fs.f_bavail * fs.f_frsize), human(fs.f_blocks * fs.f_frsize))))
        except (OSError, KeyError, TypeError):
            pass
        for label, value in rows:
            self.t.line("  %s  %s" % (self.p("accent", label.ljust(8)), value))
        for said in genesis.get("said") or []:
            if said.startswith("not started"):
                self.say(said, "warn", 4)

    def cmd_wifi(self, rest):
        st = self.read_state()
        genesis, network = st.get("genesis") or {}, st.get("network") or {}
        rest = rest.lower()
        if rest in ("on", "off", "auto"):
            write_json(os.path.join(config.RUN, "wish.json"), {"hotspot": rest})
            if rest == "auto":
                return self.say("The box becomes a WiFi network by itself when it finds no other.", "dim")
            if not genesis.get("code"):
                return self.say("Genesis is not running yet, and the hotspot comes with it.", "warn")
            with T.Spinner(self.t, "Starting the WiFi hotspot" if rest == "on" else "Stopping the WiFi hotspot"):
                code, said = box.hotspot(genesis["code"], genesis["vault"], "start" if rest == "on" else "stop")
            if rest == "off":
                return self.say("The hotspot is off.", "ok")
            if code != 0:
                return self.say("The hotspot did not start: %s" % (said.strip().splitlines() or ["no reason"])[-1], "err")
            return self.cmd_phone("")
        if rest == "join":
            return self.wifi_join()
        spot = network.get("hotspot")
        self.t.line("  %s  %s" % (self.p("accent", "Network "), "connected" if network.get("online") else "none"))
        self.t.line("  %s  %s" % (self.p("accent", "WiFi    "), ", ".join(network.get("wifi") or []) or "no WiFi card"))
        if spot:
            self.t.line("  %s  %s, password %s, at %s" % (self.p("accent", "Hotspot "), spot.get("name"),
                                                         spot.get("password"), spot.get("address")))
        self.t.line("  %s  %s" % (self.p("accent", "Address "), ", ".join(network.get("addresses") or []) or "none"))
        self.say("/wifi on makes this box a WiFi network of its own, /wifi off stops it, /wifi join joins one.", "dim")

    def wifi_join(self):
        with T.Spinner(self.t, "Looking for WiFi networks"):
            found = net.wifi_networks()
        if not found:
            return self.say("No WiFi networks in reach, or no WiFi card.", "warn")
        for i, (name, signal, secured, used) in enumerate(found[:15], 1):
            self.t.line("  %s  %s  %s" % (self.p("accent", "%2d" % i), name, self.p("dim", "%d%%%s%s" % (
                signal, "" if secured else ", open", ", in use" if used else ""))))
        pick = self.ed.read(self.p("prompt", "  which one (number, Enter to cancel) %s " % self.t.glyph("»", ">")))
        try:
            name, _, secured, _ = found[int(pick) - 1]
        except (ValueError, IndexError):
            return self.say("Left as it was.", "dim")
        password = getpass.getpass("  password for %s: " % name) if secured else None
        write_json(os.path.join(config.RUN, "wish.json"), {"hotspot": "off"})
        genesis = self.read_state().get("genesis") or {}
        if (self.state.get("network") or {}).get("hotspot") and genesis.get("code"):
            box.hotspot(genesis["code"], genesis["vault"], "stop")
        with T.Spinner(self.t, "Joining %s" % name):
            code, said = net.wifi_join(name, password)
        if code == 0:
            return self.say("Joined %s. Phones on it reach Genesis: /phone." % name, "ok")
        self.say("Could not join %s: %s" % (name, said.splitlines()[-1] if said else "no reason given"), "err")

    def cmd_shell(self, _):
        shell = os.environ.get("SHELL") if os.environ.get("SHELL", "").startswith("/") else None
        shell = shell or shutil.which("bash") or "/bin/sh"
        self.say("A shell on this machine. Type exit to come back to Firstlight.", "dim")
        drive = (self.read_state().get("drive") or {}).get("root")
        subprocess.call([shell, "-l"], cwd=drive if drive and os.path.isdir(drive) else "/")
        self.t.clear()
        self.header()

    def _power(self, verb, action):
        k = self.t.key(self.p("warn", "  %s now? Genesis stops and the drive is let go first. y or n: " % verb))
        self.t.line(k if k.isprintable() else "")
        if k.lower() != "y":
            return self.say("Left running.", "dim")
        self.say("%s. Genesis stops and the drive is let go first." % verb, "ok")
        subprocess.call(["systemctl", action])
        time.sleep(120)

    def cmd_update(self, _):
        """The newest Genesis, only the files that changed, then newer versions of what the drive carries."""
        try:
            with T.Spinner(self.t, "Looking for a newer Genesis"):
                u = self.g.get("update", timeout=45) or {}
        except api.Unreachable:
            return self.say("Genesis is not running yet. Give it a moment, or see /drive.", "warn")
        if u.get("kind") == "git" and not u.get("git"):
            self.say("The Genesis on this drive is a git clone and this machine has no git: update it where git is, "
                     "with git pull.", "dim")
        elif u.get("error"):
            return self.say("Updates need the internet, and GitHub did not answer. /wifi join gets this box online.", "warn")
        elif u.get("available") or u.get("kind") == "git":
            if not u.get("can"):
                return self.say(u.get("why") or "This Genesis cannot be updated from here.", "warn")
            if u.get("available"):
                self.say("A newer Genesis is out: %d files to bring, %s. The vault stays as it is."
                         % (u.get("files") or 0, human(u.get("bytes") or 0)), "info")
            try:
                started = self.g.post("update/start", timeout=20)
            except api.Unreachable as e:
                return self.say("The update did not start: %s" % e, "warn")
            if started.get("error"):
                return self.say(started["error"], "warn")
            if not self._watch_program():
                return None
        else:
            self.say("Genesis is up to date.", "ok")
        self._vault_updates()

    def _watch_program(self):
        """Wait for the new Genesis to come down and the dashboard to start again with it."""
        done, began = None, time.monotonic()
        try:
            with T.Spinner(self.t, "Bringing the new Genesis down, each file checked") as spin:
                while time.monotonic() - began < 900:
                    time.sleep(1.5)
                    try:
                        u = self.g.get("update", timeout=20) or {}
                    except api.Unreachable:
                        spin.say("Genesis is starting again with the new version")
                        continue
                    job = u.get("job") or {}
                    done = done or (None if job.get("running") else job.get("result"))
                    if done and (done.get("code") or not done.get("changed") or u.get("running_commit") == done.get("to")):
                        break
                    if done:
                        spin.say("Genesis is starting again with the new version")
        except KeyboardInterrupt:
            self.say("Stopped watching. The update goes on by itself: /update again shows where it is.", "dim")
            return False
        if not done:
            self.say("The update is taking long. /update again shows where it is.", "warn")
            return False
        if done.get("code"):
            self.say("The update did not finish: %s. Genesis is as it was." % (done.get("error") or "see the log"), "warn")
            return False
        self.say("Genesis brought up to date: %d files came down." % (done.get("files") or 0) if done.get("changed")
                 else "Genesis is up to date.", "ok")
        return True

    def _vault_updates(self):
        """Newer versions of the books, maps and programs the drive carries: asked for, then watched."""
        try:
            g = self.g.get("get", timeout=45) or {}
        except api.Unreachable:
            return None
        more = (g.get("options") or {}).get("updates") or {}
        if not more.get("items"):
            return self.say("Everything on the drive is the newest version the catalog knows.", "dim")
        if not g.get("can"):
            return self.say("Newer versions of %d thing%s wait, %s: %s" % (more["items"], "" if more["items"] == 1 else "s", human(more.get("to_get")),
                                                                      g.get("why") or "they cannot come down from here"), "dim")
        k = self.t.key(self.p("warn", "  Newer versions of %d thing%s on the drive, %s. Bring them now? y or n: "
                              % (more["items"], "" if more["items"] == 1 else "s", human(more.get("to_get")))))
        self.t.line(k if k.isprintable() else "")
        if k.lower() != "y":
            return self.say("Left as they are. Get more on the dashboard, or /update again, brings them later.", "dim")
        try:
            started = self.g.post("get/start", {"choices": [{"set": "updates"}]}, timeout=60)
        except api.Unreachable as e:
            return self.say("The download did not start: %s" % e, "warn")
        if started.get("error"):
            return self.say(started["error"], "warn")
        try:
            with T.Spinner(self.t, "Bringing the newer versions down") as spin:
                while True:
                    time.sleep(3)
                    try:
                        st = (self.g.get("get", timeout=30) or {}).get("status") or {}
                    except api.Unreachable:
                        continue
                    spin.say("%d of %d, %s of %s" % (st.get("done", 0), st.get("items", 0), human(st.get("so_far", 0)),
                                                       human(st.get("bytes", 0))))
                    if not st.get("running"):
                        break
        except KeyboardInterrupt:
            return self.say("Stopped watching. The download goes on by itself: /update shows it again.", "dim")
        failed = (st.get("result") or {}).get("code")
        self.say("Done: the newer versions are on the drive." if st.get("result") and not failed else
                 "Done, with some that did not come down: /update again tries those once more.", "warn" if failed else "ok")

    def cmd_off(self, _):
        self._power("Powering off", "poweroff")

    def cmd_restart(self, _):
        self._power("Starting again", "reboot")


def _esc(text):
    return "".join("\\" + c if c in '\\;,:"' else c for c in str(text))


def main(at=None, question=None):
    console = Console(at)
    if question:  # one question, answered and done: for scripts and for checking a box from afar
        console.read_state()
        return 0 if console.ask(question) else 1
    return console.run()
