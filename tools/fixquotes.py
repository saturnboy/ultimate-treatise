#!/usr/bin/env python3
"""Normalize the book's markdown typography: curly quotes down to ASCII, `...` and
`->` / `<-` up to the real characters.

The chapters are written in ASCII `"`, `'`, `--`, `---` and Typst produces the real
glyphs at render time (see tools/README.md, transform 1). Smart quotes get in
anyway: pasted from a browser, retyped in an editor with substitution on,
dictated. In the source they are invisible, so nothing catches them by eye. This
folds them back:

    U+201C U+201D U+201E U+201F  ->  "
    U+2018 U+2019 U+201A U+201B  ->  '

Ellipses and arrows go the other way, because the book wants the actual characters
there, not ASCII stand-ins:

    ...  ->  U+2026 (ellipsis)
    ->   ->  U+2192 (rightwards arrow)
    <-   ->  U+2190 (leftwards arrow)

A run of four or more dots is left alone, and so are `-->`, `<--` and `<->`, which
are HTML comments and double arrows rather than the two-character forms.

The mapping is spelled in code points rather than glyphs on purpose: the quote
glyphs themselves are in QUOTES below, where they have to be, and a docstring full
of them is exactly the thing this script exists to remove.

Code is left alone, the same bargain md2typst.py makes: a curly quote, `...` or
`->` inside a code span or a fenced block was put there to be *shown*, so it
survives. So is inline math, where `...` and `->` are TeX's business. Nothing else
is touched either -- a dash or a prime is a different question from a quote -- but
the ones seen are reported rather than silently left.

    tools/fixquotes.py              # fix chapters/**/*.md
    tools/fixquotes.py --dry-run    # report, change nothing
    tools/fixquotes.py chapters/3-offense.md

Exit status is 0 when the markdown is clean or was cleaned, and 1 when --dry-run
found work to do, so it can gate a build or a commit. tools/lint.py imports
`fold` for the same check with line numbers, and the /fix-quotes skill runs this
script, so the mapping above lives in exactly one place.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "chapters"

QUOTES = {
    "“": '"',  # left double
    "”": '"',  # right double
    "„": '"',  # double low-9
    "‟": '"',  # double high-reversed-9
    "‘": "'",  # left single
    "’": "'",  # right single, the one an apostrophe usually becomes
    "‚": "'",  # single low-9
    "‛": "'",  # single high-reversed-9
}

FOLD = str.maketrans(QUOTES)

ELLIPSIS = "\u2026"
ARROW_RIGHT = "\u2192"
ARROW_LEFT = "\u2190"

# ASCII stand-ins that become the real character. The lookarounds keep these off
# the longer things that merely contain them: `....`, the `-->` that closes an HTML
# comment, `<--`, and the double arrow `<->`.
ELLIPSIS_RE = re.compile(r"(?<!\.)\.\.\.(?!\.)")
ARROW_RIGHT_RE = re.compile(r"(?<![-<])->(?!>)")
ARROW_LEFT_RE = re.compile(r"<-(?![->])")

# Typography that is not a quote, an ellipsis or an arrow, and not this script's
# business. Reported so a stray one does not sit in the markdown unnoticed, but
# never rewritten: `--` is the ASCII form Typst folds, and a prime is not a quote
# at all -- Typst already sets 20" as an inch mark rather than a quotation.
OTHER = {
    "–": "en dash",
    "—": "em dash",
    "′": "prime",
    "″": "double prime",
    "«": "guillemet",
    "»": "guillemet",
}

# What a line's prose is cut around. First a run of backticks and everything
# through the matching run: markdown's inline code span. The delimiters have to be
# the same length, so ``a ` b`` is one span rather than two. Second, pandoc's rule
# for inline math: the opening `$` has a non-space after it, the closing one a
# non-space before it and no digit after, so "$5 and $6" is money and not a formula.
PROTECTED = re.compile(
    r"(?P<ticks>`+)(?P<code>.*?)(?P=ticks)"
    r"|(?<![\\$])\$(?=[^\s$])[^$\n]*?(?<=[^\s\\])\$(?!\d)"
)

FENCE = re.compile(r"^\s*(?P<marker>```+|~~~+)\s*(?P<lang>[\w-]*)")

# Fences whose contents are the book's prose, not code to be shown: the callout
# boxes and the pull quote (tools/README.md). Everything else in a fence is left alone.
PROSE_FENCES = {"info-box", "tip-box", "warning-box", "pull-quote"}


def fold_prose(prose):
    """(prose with its quotes folded and its ellipses and arrows made real, Counter)."""
    kinds = Counter()
    kinds["quote"] = sum(prose.count(char) for char in QUOTES)
    prose = prose.translate(FOLD)
    for kind, pattern, glyph in (
        ("ellipsis", ELLIPSIS_RE, ELLIPSIS),
        ("arrow", ARROW_RIGHT_RE, ARROW_RIGHT),
        ("arrow", ARROW_LEFT_RE, ARROW_LEFT),
    ):
        prose, count = pattern.subn(glyph, prose)
        kinds[kind] += count
    return prose, +kinds


def fold_line(line):
    """(line with its typography normalized outside code and math, Counter by kind)."""
    out, kinds, pos = [], Counter(), 0
    for span in PROTECTED.finditer(line):
        prose, found = fold_prose(line[pos : span.start()])
        out.append(prose)
        out.append(span.group(0))
        kinds.update(found)
        pos = span.end()
    prose, found = fold_prose(line[pos:])
    out.append(prose)
    kinds.update(found)
    return "".join(out), kinds


def fold(text):
    """(normalized text, [(line number, how many changes), ...], Counter by kind).

    Fenced code is skipped whole, except the callout boxes and pull quotes, which
    are prose. The per-line detail is what lint.py reports; this script wants the
    breakdown by kind.
    """
    out, hits, fence, prose_fence, kinds = [], [], None, False, Counter()
    for number, line in enumerate(text.split("\n"), start=1):
        marker = FENCE.match(line)
        if fence is not None:
            # Inside a fence, the only line that matters is the one that closes
            # it: same character, and at least as long as the one that opened it.
            if marker and marker["marker"][0] == fence[0] and len(marker["marker"]) >= len(fence):
                fence = None
                out.append(line)
                continue
            if not prose_fence:
                out.append(line)
                continue
        elif marker:
            fence = marker["marker"]
            prose_fence = marker["lang"] in PROSE_FENCES
            out.append(line)
            continue
        line, found = fold_line(line)
        out.append(line)
        if found:
            hits.append((number, sum(found.values())))
            kinds.update(found)
    return "\n".join(out), hits, kinds


def show(path):
    """Path relative to the project root when possible, else absolute."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def tally(kinds):
    """'5 quotes, 2 ellipses, 1 arrow' -- the kinds in a Counter, in a fixed order."""
    words = {"quote": ("quote", "quotes"), "ellipsis": ("ellipsis", "ellipses"), "arrow": ("arrow", "arrows")}
    parts = []
    for kind, (one, many) in words.items():
        count = kinds.get(kind, 0)
        if count:
            parts.append(f"{count} {one if count == 1 else many}")
    return ", ".join(parts)


def note(counts):
    """The one-line report of typography this script leaves as it found it."""
    if not counts:
        return None
    parts = []
    for char, count in counts.items():
        name = OTHER[char]
        plural = "s" if count > 1 and not name.endswith("s") else ""
        parts.append(f"{count} {name}{plural}")
    return "note: left as written, not quotes: " + ", ".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sources", nargs="*", type=Path, help="specific .md files")
    ap.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="report what would change and write nothing (exit 1 if anything would)",
    )
    args = ap.parse_args()

    sources = [p.resolve() for p in args.sources] or sorted(SRC_DIR.rglob("*.md"))
    if not sources:
        sys.exit(f"no markdown found under {show(SRC_DIR)}")

    total, changed, others, overall = 0, 0, {}, Counter()
    for src in sources:
        if not src.is_file():
            sys.exit(f"no such file: {show(src)}")
        text = src.read_text(encoding="utf-8")
        folded, hits, kinds = fold(text)
        count = sum(n for _, n in hits)
        for char in OTHER:
            if char in folded:
                others[char] = others.get(char, 0) + folded.count(char)
        if count == 0:
            print(f"skip {show(src)} -- clean")
            continue
        total += count
        changed += 1
        overall.update(kinds)
        if not args.dry_run:
            src.write_text(folded, encoding="utf-8")
        print(f"fold {show(src)} -- {tally(kinds)}")

    summary = note(others)
    if summary:
        print(summary)

    if not total:
        print(f"nothing to change in {len(sources)} file(s)")
        return
    if args.dry_run:
        print(f"{tally(overall)} to change in {changed} file(s); nothing written")
        sys.exit(1)
    print(f"{tally(overall)} changed in {changed} file(s)")


if __name__ == "__main__":
    main()
