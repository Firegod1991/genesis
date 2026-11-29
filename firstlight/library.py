"""Reading closer: the passages inside the books and manuals that answer a question.

Genesis's search finds which manuals and pages matter, by their names and by the reader's own search.
A small model answers far better from the words inside them than from their titles, so the console opens
the best few, finds the paragraphs that hold the question's words, and hands those over as the excerpts
the assistant reads. Text drawn out of a manual is kept for the rest of the session, so asking again is
quick. Whatever cannot be read in time is left out, never waited on.
"""

import hashlib
import math
import os
import re
import time

from . import config, reading

STOP = set("""a about above after again against all also am an and any are aren as at be because been before being
below between both but by can cannot could did do does doing don down during each few for from further get gets
got had has have having he her here hers herself him himself his how i if in into is isn it its itself just let me
more most my myself need no nor not now of off on once only or other ought our ours ourselves out over own please
same she should so some such tell than that the their theirs them themselves then there these they this those
through to too under until up very want was way we were what when where which while who whom why will with would
you your yours yourself yourselves""".split())
EXCERPT = 900         # the longest passage handed over
PER_SOURCE = 3        # passages taken from any one manual or page
LIMIT = 8             # passages handed over for one question
BIGGEST_PDF = 60e6    # larger manuals are left to the title search
WHOLE_GUIDE = 6 * EXCERPT  # a short guide named for the question is handed over whole, in order


def stem(word):
    for end in ("ing", "edly", "ed", "ies", "es", "ly", "s"):
        if len(word) > len(end) + 3 and word.endswith(end):
            return word[:-len(end)] + ("y" if end == "ies" else "")
    return word


def keywords(question):
    """The words of a question that carry its meaning, in order, each once."""
    out = []
    for w in re.findall(r"[a-z0-9]+", question.lower()):
        if len(w) > 2 and w not in STOP and w not in out:
            out.append(w)
    return out


def chunks(text, size=EXCERPT):
    """Paragraphs, each under the heading it sits beneath, with long ones cut at sentence ends into pieces
    that fit an excerpt. A heading alone is never a passage."""
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n|\n(?=\s*(?:##|•|[-*] ))", text)]
    out, heading = [], ""
    for p in paras:
        if p.startswith("##"):
            heading = p.lstrip("# ").strip()
            continue
        if len(p) < 40:
            continue
        lead = (heading + ": ") if heading and len(heading) < 80 else ""
        if len(lead) + len(p) <= size:
            out.append(lead + p)
            continue
        piece = lead
        for sentence in re.split(r"(?<=[.!?])\s+", p):
            if piece.strip() and len(piece) + 1 + len(sentence) > size:
                out.append(piece.strip())
                piece = lead
            piece = (piece + " " + sentence).strip() if len(sentence) <= size else sentence[:size]
        if len(piece.strip()) > len(lead) + 20:
            out.append(piece.strip())
    return out


def pack(texts, size=EXCERPT):
    """Passages joined in their order into as few excerpts as fit."""
    out, cur = [], ""
    for t in texts:
        if cur and len(cur) + 1 + len(t) > size:
            out.append(cur)
            cur = t
        else:
            cur = (cur + "\n" + t) if cur else t
    if cur:
        out.append(cur)
    return out


def tokens(text):
    return [stem(w) for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2 and w not in STOP]


class Ranker:
    """BM25 over the passages of the manuals and pages that were opened, then once more with the words the
    best passages share added to the question. A question says "safe to drink"; the passage that answers it
    says "boil" and "chlorine". The second round finds that passage."""

    K1, B = 1.4, 0.75

    def __init__(self, passages):
        self.passages = passages  # (source index, text)
        self.bags = []
        for _, text in passages:
            bag = {}
            for t in tokens(text):
                bag[t] = bag.get(t, 0) + 1
            self.bags.append(bag)
        self.n = len(passages)
        self.avg = (sum(sum(b.values()) for b in self.bags) / self.n) if self.n else 1.0
        self.df = {}
        for bag in self.bags:
            for t in bag:
                self.df[t] = self.df.get(t, 0) + 1

    def idf(self, t):
        df = self.df.get(t, 0)
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def scores(self, weights):
        out = []
        for bag in self.bags:
            size, total = sum(bag.values()) or 1, 0.0
            for t, w in weights.items():
                tf = bag.get(t)
                if tf:
                    total += w * self.idf(t) * tf * (self.K1 + 1) / (tf + self.K1 * (1 - self.B + self.B * size / self.avg))
            out.append(total)
        return out

    def rank(self, stems, feedback=6, extra=6, weight=0.35):
        weights = {t: 1.0 for t in stems}
        first = self.scores(weights)
        top = sorted(range(self.n), key=lambda i: -first[i])[:feedback]
        pool = {}
        for i in top:
            if first[i] <= 0:
                continue
            for t, tf in self.bags[i].items():
                if t not in weights and len(t) > 3:
                    pool[t] = pool.get(t, 0) + tf * self.idf(t)
        for t in sorted(pool, key=lambda t: -pool[t])[:extra]:
            weights[t] = weight
        second = self.scores(weights)
        return [(second[i], i) for i in range(self.n) if first[i] > 0 or second[i] > 0]


def score(chunk, stems):
    """A quick match of one passage against the question's words, for when there is only one to judge."""
    bag = tokens(chunk)
    hits = [t for t in bag if t in stems]
    return len(set(hits)) + 0.1 * len(hits)


def _cache_path(key):
    return os.path.join(config.RUN, "text", hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".txt")


def text_of(genesis, hit, timeout_left):
    """The plain text of what a hit points at, from the cache when it was read before."""
    key = "%s|%s" % (hit.get("href") or "", hit.get("path") or "")
    path = _cache_path(key)
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        pass
    if timeout_left <= 0:
        return None
    _, body, kind = genesis.page(hit)
    if "pdf" in kind or (hit.get("href") or "").lower().endswith(".pdf"):
        if len(body) > BIGGEST_PDF:
            return None
        text = reading.pdf_text(body, layout=False)
    elif "html" in kind:
        text = reading.html_text(body)[1]
    else:
        text = body.decode("utf-8", "replace")
    if text is None:
        return None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(path + ".tmp", path)
    except OSError:
        pass
    return text


def title_matches(hit, stems):
    """How many of the question's words the name of a manual or page holds: a strong sign it is on topic."""
    name = "%s %s" % (hit.get("title") or "", hit.get("shelf") or "")
    return len(stems & {stem(w) for w in re.findall(r"[a-z0-9]+", name.lower())})


def gather(genesis, question, hits, budget=8.0, sources=6):
    """The excerpts to answer from: the best passages of the best few hits, each with where it came from.
    Returns (excerpts, the hits they came from), or ([], []) when nothing inside matched."""
    stems = {stem(w) for w in keywords(question)}
    if not stems:
        return [], []
    # What is named for the question is read first; then the pages the reader ranked, then the other manuals.
    readable = [(i, h) for i, h in enumerate(hits) if h.get("kind") in ("page", "manual")]
    readable.sort(key=lambda ih: (-title_matches(ih[1], stems), ih[1].get("kind") != "manual", ih[0]))
    until, opened, passages = time.monotonic() + budget, [], []
    for _, hit in readable[:sources]:
        try:
            text = text_of(genesis, hit, until - time.monotonic())
        except Exception:  # one unreadable manual never costs the answer
            continue
        if not text:
            continue
        opened.append(hit)
        passages += [(len(opened) - 1, c) for c in chunks(text)]
    if not passages:
        return [], []
    excerpts, used, per = [], [], {}

    def take(source, text):
        hit = opened[source]
        excerpts.append({"book": hit.get("book") or hit.get("title"), "title": hit.get("title"), "text": text})
        per[source] = per.get(source, 0) + 1
        if hit not in used:
            used.append(hit)

    # A short guide written for exactly this (Genesis's own pocket guides are) is worth more whole than in pieces.
    need = 2 if len(stems) > 2 else 1
    guides = [i for i, hit in enumerate(opened) if title_matches(hit, stems) >= need]
    for source in guides[:1]:
        mine = [text for s, text in passages if s == source]
        if mine and sum(len(t) + 1 for t in mine) <= WHOLE_GUIDE:
            for text in pack(mine)[:LIMIT - 2]:
                take(source, text)
    whole = set(per)
    ranked = []
    for s, i in Ranker(passages).rank(stems):
        source = passages[i][0]
        named = title_matches(opened[source], stems)
        prior = (1 + 0.5 * named) if named else 0.5
        ranked.append((s * prior * (1 - 0.03 * source), i))
    ranked.sort(key=lambda r: -r[0])
    for s, i in ranked:
        if len(excerpts) >= LIMIT:
            break
        source, text = passages[i]
        if s <= 0 or source in whole or per.get(source, 0) >= PER_SOURCE:
            continue
        take(source, text)
    return excerpts, used
