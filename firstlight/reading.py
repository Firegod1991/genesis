"""Pages and manuals as plain text, to read on a screen with no browser: a page from a book in the reader
(HTML), or a manual (PDF, through pdftotext when the machine has it)."""

import html.parser
import os
import re
import shutil
import subprocess
import tempfile

BLOCKS = {"p", "div", "br", "li", "tr", "section", "article", "blockquote", "pre", "dd", "dt", "figcaption",
          "table", "ul", "ol", "dl", "hr", "h1", "h2", "h3", "h4", "h5", "h6"}
SKIP = {"script", "style", "noscript", "svg", "math", "head", "template", "button", "nav"}


class _Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip, self.title, self.in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag == "title":
            self.in_title = True
        elif tag in BLOCKS:
            self.parts.append("\n")
            if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                self.parts.append("\n## ")
            elif tag == "li":
                self.parts.append("• ")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "title":
            self.in_title = False
        elif tag in BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.parts.append(data)


def html_text(body):
    """(title, text) of an HTML page: the words, with paragraphs and headings kept apart."""
    parser = _Text()
    parser.feed(body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
    text = "".join(parser.parts)
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out, blank = [], True
    for line in lines:
        if not line:
            if not blank:
                out.append("")
            blank = True
            continue
        if line == "##":
            continue
        out.append(line)
        blank = False
    return " ".join(parser.title.split()), "\n".join(out).strip()


def pdf_text(body, layout=True):
    """The words of a PDF, page by page, or None when this machine cannot read one. With layout the
    columns stay where the page has them, for reading on a screen; without, the words come in reading
    order, for finding passages."""
    tool = shutil.which("pdftotext")
    if not tool:
        return None
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(body)
        path = f.name
    try:
        done = subprocess.run([tool] + (["-layout"] if layout else []) + ["-enc", "UTF-8", path, "-"], stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=120)
        text = done.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        os.remove(path)
    text = text.replace("\f", "\n\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()
