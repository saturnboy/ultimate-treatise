#!/usr/bin/env python3
"""Test the translator: golden files for every transform, plus a compile check.

Three things run here, in increasing order of what they prove:

  units    The pure helpers the two builders share -- typography, elisions,
           image paths, attribution splitting, figure detection -- asserted
           directly, including the cases that must *not* match.
  goldens  Every file in tests/cases/ is converted and compared byte for byte
           against tests/expected/. This is what catches a transform quietly
           changing its output: a stray newline inside a #quote body, a lost
           label, an escaped dash. No normalizing: the generated header carries no
           version number, so there is nothing in a golden that a package bump
           would churn.
  compiles Every converted file is then compiled by Typst inside a minimal
           bookly document. A golden can be stable and still be broken Typst,
           which is exactly what a hand-built raw node gets wrong.

    tools/test.py              # run everything
    tools/test.py --update     # rewrite the goldens, then read the diff
    tools/test.py quotes       # only cases whose name contains "quotes"

`--update` is the ergonomic half of golden files and the dangerous half: it makes
any change look intentional. Review `git diff tools/tests/expected/` before
believing it.

Stdlib only, so it runs under the system python with no venv.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import common  # noqa: E402
import fixquotes  # noqa: E402
import fixsvg  # noqa: E402
import inkcheck  # noqa: E402
import lint  # noqa: E402
import md2epub  # noqa: E402
import md2md  # noqa: E402
import md2typst  # noqa: E402

CASES = ROOT / "tools" / "tests" / "cases"
EXPECTED = ROOT / "tools" / "tests" / "expected"
WORK = ROOT / "build" / "tests"

# What a generated chapter is included *into*, so the compile check exercises the
# same scope the real book gives it: bookly's helpers defined, main-matter set,
# the book's own helpers importable. One import, because helpers.typ imports bookly
# and Typst re-exports what a module imported with `*` -- the same reason a
# generated chapter needs only that line.
WRAPPER = """#import "/helpers.typ": *
#show: bookly.with(title: "Test", author: "Test", theme: obook, colors: palette)
#show: main-matter
"""


class Failure(Exception):
    pass


def check(condition, what):
    if not condition:
        raise Failure(what)


# =============================================================================
#  Units
# =============================================================================


def para(*inlines):
    return {"t": "Para", "c": list(inlines)}


def str_run(text):
    """The inline run pandoc would produce for `text`: Str and Space nodes."""
    out = []
    for i, word in enumerate(text.split(" ")):
        if i:
            out.append({"t": "Space"})
        out.append(common.str_node(word))
    return out


def unit_tests():
    """Every assert here is a case some transform has to get right or wrong."""
    # -- Typography ------------------------------------------------------------
    check(md2typst.is_elision("90s"), "'90s is an elision")
    check(md2typst.is_elision("em"), "'em is an elision")
    check(not md2typst.is_elision("hello"), "'hello is a quotation, not an elision")
    check(not md2typst.is_elision("s"), "'s is a possessive, not an elision")
    kinds = [node["t"] for node in md2typst.typography('say "hi"')]
    check("RawInline" in kinds, "quotes are re-emitted raw so Typst can curl them")
    # fixquotes: quotes fold down to ASCII, `...` and the arrows come up to real glyphs
    ell, right, left = "\u2026", "\u2192", "\u2190"
    folded = lambda text: fixquotes.fold(text)[0]  # noqa: E731
    check(folded("so... then a->b and c<-d") == f"so{ell} then a{right}b and c{left}d",
          "fixquotes makes an ellipsis and both arrows real")
    check(folded("\u201cit\u2019s\u201d") == "\"it's\"", "fixquotes still folds curly quotes")
    check(folded("a.... b --> c <-- d <-> e") == "a.... b --> c <-- d <-> e",
          "fixquotes leaves four dots, --> <-- and <-> alone")
    check(folded("`a...b->c` and $x_1,...,x_n$") == "`a...b->c` and $x_1,...,x_n$",
          "fixquotes leaves code spans and inline math alone")
    check(folded("costs $5 and... then $6") == f"costs $5 and{ell} then $6",
          "fixquotes does not mistake two prices for a formula")
    check(folded("```\na...b\n```") == "```\na...b\n```", "fixquotes leaves fenced code alone")
    check(folded(f"```pull-quote\n...a->b\n```") == f"```pull-quote\n{ell}a{right}b\n```",
          "fixquotes sets a pull quote, which is prose in a fence")
    check(folded("```info-box\nwait...\n```\n\nthen... ") == f"```info-box\nwait{ell}\n```\n\nthen{ell} ",
          "fixquotes sets a callout box and returns to prose after it")
    check(fixquotes.fold(f"x{ell}")[1] == [], "fixquotes has nothing to do to an ellipsis already real")
    check(md2typst.typography("plain words") == [common.str_node("plain words")],
          "text with no typography is left as one Str")
    check(md2typst.expand_str("LaTeX") == [md2typst.raw_node("#latex")],
          "a bare LaTeX becomes the wordmark, raw")
    check(md2typst.expand_str("latex gloves") == [common.str_node("latex gloves")],
          "lowercase latex is not the wordmark")
    check(md2typst.expand_str("LaTeXish") == [common.str_node("LaTeXish")],
          "LaTeX inside a longer word is left alone")
    check(
        md2typst.expand_str("Typeset with LaTeX, please")
        == [
            common.str_node("Typeset with "),
            md2typst.raw_node("#latex"),
            common.str_node(", please"),
        ],
        "LaTeX mid-sentence keeps the words around it and still gets the wordmark",
    )

    # -- Slugs and image paths -------------------------------------------------
    check(common.slug("p_same_vs_bias") == "p-same-vs-bias", "slug folds underscores")
    chapters = ROOT / "chapters"
    check(md2typst.image_src("images/x.svg", chapters) == "/chapters/images/x.svg",
          "a relative image path becomes root-relative")
    check(md2typst.image_src("https://e.com/x.svg", chapters) == "https://e.com/x.svg",
          "an external URL is left alone")
    check(md2typst.image_src("/chapters/images/x.svg", chapters) == "/chapters/images/x.svg",
          "an already-root-relative path is left alone")

    # -- Attributions ----------------------------------------------------------
    quote = para(*str_run("A quotation."))
    for dash in ("---", "--", "—"):
        split = common.split_attribution([quote, para(common.str_node(dash), {"t": "Space"}, *str_run("A. Person"))])
        check(split is not None, f"{dash} opens an attribution")
        check(len(split[0]) == 1, f"{dash} leaves the quotation as the body")
    check(common.split_attribution([quote]) is None, "one paragraph is not attributed")
    check(common.split_attribution([quote, para(*str_run("Just more prose."))]) is None,
          "a paragraph that does not open with a dash is not an attribution")
    check(common.split_attribution([quote, para(common.str_node("---"))]) is None,
          "a bare dash is punctuation, not a name")
    check(common.split_attribution([para(common.str_node("---"), {"t": "Space"}, *str_run("A. Person"))]) is None,
          "an attribution with no quotation above it is not one")
    check(common.split_attribution([quote, para(common.str_node("--"), {"t": "Space"}, *str_run("20 yards"))]) is not None,
          "`-- 20 yards` does parse as an attribution once a quotation precedes it")

    # -- Figure detection ------------------------------------------------------
    image = {"t": "Image", "c": [["", [], []], [], ["images/dot.svg", ""]]}
    check(common.lone_image([para(image)]) is image, "a paragraph holding only an image is a figure row")
    check(common.lone_image([para(image, *str_run(" and text"))]) is None,
          "an image with prose beside it is not a figure row")
    check(common.lone_image([para(*str_run("prose"))]) is None, "prose is not a figure row")

    # -- The EPUB side of the shared conventions -------------------------------
    work = WORK / "media"
    if work.exists():
        shutil.rmtree(work)
    blockquote = {"t": "BlockQuote", "c": [quote, para(common.str_node("—"), {"t": "Space"}, *str_run("A. Person"))]}
    epub = md2epub.transform(blockquote, work, "color")
    classes = [b["c"][0][1] for b in epub["c"] if b.get("t") == "Div"]
    check(["quote-source"] in classes, "the EPUB puts an attribution in a quote-source div")
    check(len(epub["c"]) == 2, "the EPUB keeps the source inside the blockquote")

    bug_tests()
    anchor_tests()
    svg_tests()


def svg_tests():
    """The figure scrubber's guards, which are all "is this change the same figure?".

    Asserted on both sides, because a guard that never passes is a tool nobody runs:
    the things scour legitimately does have to get through, and the things it must not
    do have to be caught. Every "must pass" case here is a real one taken from the
    book's own figures.
    """
    # -- What the achromatic editions can still desaturate ----------------------
    for value in ('fill="#abc"', 'fill="#aabbcc"', 'fill="rgb(42, 120, 214)"',
                  'fill="currentColor"', 'fill="none"', 'fill="url(#grad)"'):
        check(fixsvg.ungrayable_paints("<rect " + value + "/>") == [],
              f"{value} is a paint grayscale_svg can handle")
    for value in ('fill="red"', 'stroke="hsl(200, 50%, 40%)"', 'fill="#aabbccdd"'):
        check(fixsvg.ungrayable_paints("<rect " + value + "/>") != [],
              f"{value} would reach the B&W editions in color")
    # And the check is only as good as the code it is checking against.
    check("#2a78d6" not in common.grayscale_svg('fill="#2a78d6"'), "the premise holds")
    check(common.grayscale_svg('fill="red"') == 'fill="red"',
          "a named color really does pass through grayscale_svg untouched")

    # -- currentColor, counted asymmetrically ----------------------------------
    inkscape = (
        '<text fill="currentColor" style="fill:currentColor">x</text>'
        '<line stroke="#2a78d6"/>'
    )
    folded = '<text fill="currentColor">x</text><line stroke="#2a78d6"/>'
    substituted = '<text fill="#000">x</text><line stroke="#2a78d6"/>'
    check(fixsvg.paints(inkscape) == (2, 1), f"both mentions counted: {fixsvg.paints(inkscape)}")
    check(fixsvg.paints(folded) == (1, 1), "folding Inkscape's duplicate loses a mention")
    check(fixsvg.paints(substituted) == (0, 2), "substituting one gains a literal")

    # -- Sizes, in viewBox units ----------------------------------------------
    text_units, stroke_units = fixsvg.sizes(
        '<text font-size="15px">a</text><text font-size="15">b</text>'
        '<text font-size="9pt">c</text><line stroke-width="0.6"/>'
    )
    check(text_units == {15.0: 2, 12.0: 1}, f"px and unitless agree, pt converts: {text_units}")
    check(stroke_units == {0.6: 1}, f"stroke widths are collected: {stroke_units}")
    # Outline text: matplotlib's glyph groups, whose em is in the scale transform.
    outlines = '<path transform="scale(.015625)" d="M 0 0"/><g transform="scale(.15 -.15)">'
    check(fixsvg.sizes(outlines)[0] == {15.0: 1},
          f"a scale(.15) glyph group is a 15-unit em: {fixsvg.sizes(outlines)[0]}")
    check(fixsvg.sizes('<g transform="scale(.15 -.15)">')[0] == {},
          "without the FreeType marker, no size is claimed")

    # A size guard that rounds its own inputs cannot see rounding, which is how this
    # shipped once: `round(v, 4)` made 0.123456789 and scour's .12346 the same number.
    # So the tolerance is relative, and these two cases are the whole point of it --
    # only reachable today by lowering --set-precision, which is why they are asserted
    # here rather than left to a figure to demonstrate.
    check(fixsvg.size_changes({0.123456789: 1}, {0.12346: 1}) == [],
          "five significant digits is the same hairline")
    check(fixsvg.size_changes({0.28: 1}, {0.3: 1}) == [0.3],
          "0.28 to 0.3 is a rule a fifth heavier, and is caught")
    check(fixsvg.size_changes({15.0: 3}, {15.0: 1}) == [],
          "a size that merely stops repeating is a folded duplicate, not a change")

    # -- Scale, which scour rounds to five significant digits -------------------
    check(fixsvg.same_scale(640.59125, 640.59), "rounding the fifth digit is the same figure")
    check(not fixsvg.same_scale(640.59125, 496.0), "a rescale is not")
    check(not fixsvg.same_scale(496.0, None), "a viewBox that vanished is not")
    check(fixsvg.viewbox_width('<svg viewBox="0 0 496 268">') == 496.0, "the width is read")
    check(fixsvg.viewbox_width("<svg>") is None, "a file with no viewBox says so")

    # -- And the report the whole thing exists to print -------------------------
    _scale, findings, summary = fixsvg.readability(
        '<svg viewBox="0 0 496 268"><text font-size="11">x</text>'
        '<line stroke-width="2"/></svg>'
    )
    # Computed from FIGURE_PT rather than written in: how wide the book renders a
    # figure is the master's decision, it has changed once already, and a hard-coded
    # size here would fail for that rather than for anything about this code.
    expected = "%.1fpt" % (11 * fixsvg.FIGURE_PT / 496)
    check(expected in summary,
          f"11 units in a 496 viewBox is {expected} rendered: {summary}")
    check(len(findings) == 1 and "under the 6pt floor" in findings[0],
          f"and that is under the floor: {findings}")
    check(fixsvg.readability('<svg viewBox="0 0 496 268"><line stroke-width="0"/></svg>')[1] == [],
          "a zero stroke width is an absent rule, not a thin one")

    # -- The background rect, added because a transparent SVG shows a dark EPUB
    # reader's own background straight through, currentColor text and all --------
    covered = '<svg viewBox="0 0 100 50"><rect x="0" y="0" width="100" height="50" fill="#eee"/></svg>'
    check(fixsvg.has_background(covered, (0.0, 0.0, 100.0, 50.0)),
          "an opaque rect over the whole viewBox already counts as a background")
    clipped = ('<svg viewBox="0 0 100 50"><defs><clipPath id="c">'
               '<rect x="0" y="0" width="100" height="50"/></clipPath></defs></svg>')
    check(not fixsvg.has_background(clipped, (0.0, 0.0, 100.0, 50.0)),
          "a clipPath's rect never paints, so it is not a background")
    commented = ('<svg viewBox="0 0 100 50">'
                 '<!--<rect x="0" y="0" width="100" height="50" fill="#eee"/>--></svg>')
    check(not fixsvg.has_background(commented, (0.0, 0.0, 100.0, 50.0)),
          "a commented-out rect is the author's note, not a live background")
    corner = '<svg viewBox="0 0 100 50"><rect x="0" y="0" width="10" height="10" fill="#eee"/></svg>'
    check(not fixsvg.has_background(corner, (0.0, 0.0, 100.0, 50.0)),
          "a rect over one corner does not cover the figure")
    none_fill = '<svg viewBox="0 0 100 50"><rect x="0" y="0" width="100" height="50" fill="none"/></svg>'
    check(not fixsvg.has_background(none_fill, (0.0, 0.0, 100.0, 50.0)),
          "fill=none paints nothing, background or not")

    bare = '<svg viewBox="0 0.5 100.25 50">line here</svg>'
    added = fixsvg.ensure_background(bare)
    expected_rect = '<rect x="0" y="0.5" width="100.25" height="50" fill="%s"/>' % fixsvg.BACKGROUND_FILL
    check(expected_rect in added, f"the rect reuses the viewBox's own numbers, unrounded: {added}")
    check(added.index("<rect") < added.index("line here"),
          "painted first, so everything else lays on top of it")
    check(fixsvg.ensure_background(added) == added,
          "a figure that already has the rect is left alone the second time")
    check(fixsvg.ensure_background("<svg>no viewBox</svg>") == "<svg>no viewBox</svg>",
          "no viewBox means no rect can be sized, so nothing is added")


def header(level, ident, text):
    return {"t": "Header", "c": [level, [ident, [], []], str_run(text)]}


def anchor_link(target, text):
    return {"t": "Link", "c": [["", [], []], str_run(text), [target, ""]]}


def anchor_tests():
    """The section-anchor convention, whose whole point is that four readings agree.

    `[Huck it or work it?](#huck-or-not)` has to resolve in the repo's markdown, in
    both PDFs and in the EPUB, and each of those resolves it against a slug computed
    by something else: GitHub's rule, pandoc's, and pandoc's again with `smart` on.
    The last block below is the one that proves it for the book as written; the rest
    are the pieces that hold it up.
    """
    blocks = [
        header(1, "chapter", "Chapter"),
        para(anchor_link("#huck-or-not", "huck it"), anchor_link("#sec:zone", "zone")),
        header(2, "huck-or-not", "Huck or not?"),
    ]
    targets, headings = common.anchor_map(blocks)
    check(targets == ["huck-or-not", "sec:zone"], f"both link targets are found: {targets}")
    check(headings == {"chapter": 1, "huck-or-not": 2}, f"so are the headings: {headings}")
    check(common.anchor_map([para(*str_run("no links here"))]) == ([], {}),
          "prose with no links and no headings yields nothing")

    # A target nothing answers to has to stop the build. In the EPUB it would ship as
    # a dead href; in the PDF it is a Typst label error a hundred lines from the prose
    # that caused it, and in the markdown it is a link that silently does nothing.
    def rejects(blocks, min_level, what):
        try:
            common.check_anchors(blocks, "this chapter", min_level=min_level)
        except common.BuildError:
            return
        raise Failure(what)

    check(common.check_anchors(blocks, "this chapter", min_level=2) == targets,
          "a resolvable chapter-local anchor passes, deliberate label and all")
    rejects([para(anchor_link("#nope", "x"))], 2, "a target with no heading is rejected")
    check(common.check_anchors([para(anchor_link("#nope", "x"))], "this chapter",
                               min_level=2, elsewhere={"nope"}) == ["nope"],
          "unless another chapter answers to it, which is what `elsewhere` says")
    # The EPUB is one document, so a chapter's own title is a real destination there;
    # a generated .typ rebuilds that heading by hand from the front matter, so it is
    # not one in print. Hence the level, and hence its own error message.
    to_title = [header(1, "chapter", "Chapter"), para(anchor_link("#chapter", "the top"))]
    rejects(to_title, 2, "the chapter's own title is not an anchor in print")
    check(common.check_anchors(to_title, "the book") == ["chapter"],
          "the same link does resolve for the EPUB, which is one document")

    # And the slug rules themselves. common.anchor_id owns GitHub's, because it is the
    # only reading pandoc cannot tell us about.
    check(lint.anchor_id("Huck or not?") == "huck-or-not", "punctuation is dropped")
    check(lint.anchor_id("The flip") == "the-flip", "a space becomes a hyphen")
    check(lint.anchor_id('Is calling "same" really better?') == "is-calling-same-really-better",
          "quotation marks are dropped, not hyphenated")
    check(lint.anchor_id("Blades_for the win") == "blades_for-the-win",
          "an underscore survives, because every reading keeps it")
    check(lint.anchor_id("Zone defense {#sec:zone}") == "zone-defense",
          "an explicit label is markup, not part of the slug")

    # An underscore in a bare URL is not emphasis, but one in prose still is.
    check("_" not in lint.bare("see https://www.youtube.com/watch?v=1_V42CTgCJs now"),
          "a bare URL's underscores are not counted")
    check(lint.bare("a _real_ span").count("_") == 2,
          "emphasis outside a URL still counts")

    # -- Across a chapter boundary --------------------------------------------
    # One master document holds every chapter, so a label is in scope wherever it was
    # written: what a chapter cannot know on its own is that another one points into
    # it and it must keep the label. That is the survey's job, and these are the three
    # edges it has to get right.
    scratch = WORK / "anchors"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    (scratch / "3-offense.md").write_text(
        "# Offense\n\nSee [the break](#the-timely-break) and [huck](#huck-or-not).\n"
        "\n## Huck or not?\n\nLocal, as it always was.\n",
        encoding="utf-8",
    )
    (scratch / "4-defense.md").write_text(
        "# Defense\n\n## The timely break\n\nNothing here links to this heading.\n",
        encoding="utf-8",
    )
    offense = scratch / "3-offense.md"
    defense = scratch / "4-defense.md"
    owners, inbound, linkers = common.book_anchors([offense, defense])
    check(owners["the-timely-break"] == [defense], "the survey knows which file owns a slug")
    check(inbound[defense] == {"the-timely-break"},
          f"and that another chapter points into it: {inbound[defense]}")
    check(inbound[offense] == set(),
          "a chapter's link to its own heading is not inbound anything")
    check(linkers[defense] == {offense}, "the reverse edge is what makes the target stale")

    saved = (md2typst.SRC_DIR, md2typst.OUT_DIR)
    md2typst.SRC_DIR, md2typst.OUT_DIR = scratch, scratch / "out"
    try:
        book = md2typst.survey_book()
        for src in (offense, defense):
            md2typst.convert(src, force=True, book=book)
        out_offense = (scratch / "out" / "3-offense.typ").read_text(encoding="utf-8")
        out_defense = (scratch / "out" / "4-defense.typ").read_text(encoding="utf-8")
        check("#link(<4-defense:the-timely-break>)" in out_offense,
              "a link into another chapter is namespaced with the chapter that owns it")
        check("#link(<3-offense:huck-or-not>)" in out_offense,
              "and a local one is still namespaced with its own")
        check("<4-defense:the-timely-break>" in out_defense,
              "the target chapter keeps the label its own prose does not justify")

        # Ambiguity is the one case the build refuses to guess at: two chapters with
        # the same section name, and a third linking to it by slug alone.
        (scratch / "5-both.md").write_text(
            "# Both\n\n## The timely break\n\nSame heading as chapter 4.\n",
            encoding="utf-8",
        )
        clash = common.book_anchors([offense, defense, scratch / "5-both.md"])[0]
        try:
            md2typst.cross_targets(offense, offense.read_text(encoding="utf-8"), clash)
            raise Failure("an ambiguous cross-chapter slug is rejected")
        except common.BuildError as exc:
            check("ambiguous" in str(exc), f"and says so: {str(exc).splitlines()[0]}")
    finally:
        md2typst.SRC_DIR, md2typst.OUT_DIR = saved

    # The book itself: every anchor it actually uses, resolved the way each edition
    # resolves it. This is what would fail if a heading were reworded and the link
    # left behind, or written with a `--` or a leading digit in it, where GitHub's
    # slug and pandoc's part company.
    #
    # Book-wide now, because an anchor may cross a chapter boundary. GitHub is the one
    # reading that cannot follow such a link -- its `#anchor` is page-local whatever
    # the build does -- so a crossing target is asserted against lint's note instead
    # of against GitHub's slugs, and a local one against both as before.
    chapters = sorted((ROOT / "chapters").glob("*.md"))
    pandoc_headings, github_headings, used = {}, {}, {}
    for path in chapters:
        text = path.read_text(encoding="utf-8")
        doc = json.loads(
            common.pandoc(
                [f"--from={md2typst.READER_FORMAT}", "--to=json"],
                common.parse_front_matter(text)[1],
            )
        )
        targets, headings = common.anchor_map(doc["blocks"])
        pandoc_headings[path] = headings
        github_headings[path] = {lint.anchor_id(m.group(2)) for m in
                                 (lint.HEADING.match(line)
                                  for _n, line in lint.prose_lines(text)) if m}
        used[path] = [target for target in targets if ":" not in target]

    book_owners = common.book_anchors(chapters)[0]
    for path in chapters:
        text = path.read_text(encoding="utf-8")
        notes = {p.line for p in lint.check_anchors(path, text, book_owners)
                 if p.code == "cross-chapter"}
        for target in used[path]:
            if target in pandoc_headings[path]:
                check(target in github_headings[path],
                      f"{path.name}: the plain markdown resolves #{target}")
                continue
            owning = book_owners.get(target, [])
            check(len(owning) == 1,
                  f"{path.name}: exactly one chapter answers to #{target}: "
                  f"{[p.name for p in owning]}")
            check(target in pandoc_headings[owning[0]],
                  f"{path.name}: pandoc resolves #{target} in {owning[0].name} too")
            check(notes, f"{path.name}: lint notes that #{target} crosses a chapter")
        check(not [p for p in lint.check_anchors(path, text, book_owners) if p.fatal],
              f"{path.name}: lint agrees about every anchor in it")



def bug_tests():
    """One assert per bug this pipeline has actually shipped.

    Each of these passed review by reading the code and failed the moment it was
    tested, which is the whole argument for the file.
    """
    scratch = WORK / "scratch"
    if scratch.exists():
        shutil.rmtree(scratch)
    (scratch / "images" / "a").mkdir(parents=True)
    (scratch / "images" / "b").mkdir(parents=True)

    # A skipped chapter still has to leave something for the master to include, or
    # `skip: true` takes the build down -- or worse, silently ships the .typ from
    # the last run.
    skipped = scratch / "skipped.md"
    skipped.write_text("---\nskip: true\n---\n\n# Not in the book\n", encoding="utf-8")
    saved = (md2typst.SRC_DIR, md2typst.OUT_DIR)
    md2typst.SRC_DIR, md2typst.OUT_DIR = scratch, scratch / "out"
    try:
        check(md2typst.convert(skipped, force=True)[0] is None, "a skipped chapter reports as skipped")
        stub = scratch / "out" / "skipped.typ"
        check(stub.is_file(), "a skipped chapter still writes a stub for the master to include")
        check("deliberately empty" in stub.read_text(), "the stub says why it is empty")
        check("Not in the book" not in stub.read_text(), "the stub carries none of the prose")
    finally:
        md2typst.SRC_DIR, md2typst.OUT_DIR = saved

    # Front matter must never reach pandoc: it parses as a YAML metadata block,
    # and in-document metadata beats --metadata-file, so `title:` in a chapter
    # would retitle the whole book.
    chapter = scratch / "chapter.md"
    chapter.write_text("---\ntitle: Chapter Title\n---\n\n# Heading\n\nProse.\n", encoding="utf-8")
    body = common.chapter_body(chapter)
    check("title: Chapter Title" not in body, "the EPUB strips front matter before pandoc")
    check("Prose." in body, "the EPUB keeps the prose")

    # Two images with one basename must not land on the same file.
    dot = (ROOT / "tools" / "tests" / "cases" / "images" / "dot.svg").read_text()
    (scratch / "images" / "a" / "same.svg").write_text(dot, encoding="utf-8")
    (scratch / "images" / "b" / "same.svg").write_text(dot, encoding="utf-8")
    saved_src, md2epub.SRC_DIR = md2epub.SRC_DIR, scratch
    md2epub.PREPARED.clear()
    try:
        first = md2epub.prepare_image("images/a/same.svg", scratch / "media", "color")
        second = md2epub.prepare_image("images/b/same.svg", scratch / "media", "color")
        check(first != second, "same-named images in different folders get different files")
        check(first.is_file() and second.is_file(), "both images survive the copy")
    finally:
        md2epub.SRC_DIR = saved_src
        md2epub.PREPARED.clear()

    # The two EPUB editions differ in exactly one place: whether prepare_image
    # desaturates. `color` has to copy the original through byte for byte --
    # not just visually the same -- since that is the whole point of a color
    # edition; `bw` has to actually gray it, the same promise gray_copy makes
    # to the achromatic PDF. A real color, not dot.svg's already-gray fill:
    # grayscale_svg is a no-op on a gray that is already gray, which would pass
    # this check whether or not `variant` was even read.
    blue = '<svg xmlns="http://www.w3.org/2000/svg"><path fill="#2a78d6"/></svg>'
    (scratch / "images" / "blue.svg").write_text(blue, encoding="utf-8")
    saved_src, md2epub.SRC_DIR = md2epub.SRC_DIR, scratch
    md2epub.PREPARED.clear()
    try:
        color_dest = md2epub.prepare_image("images/blue.svg", scratch / "media-color", "color")
        check(color_dest.read_text() == blue, "the color edition copies an image through untouched")
        md2epub.PREPARED.clear()
        bw_dest = md2epub.prepare_image("images/blue.svg", scratch / "media-bw", "bw")
        check("#2a78d6" not in bw_dest.read_text(), "the bw edition desaturates rather than copying")
    finally:
        md2epub.SRC_DIR = saved_src
        md2epub.PREPARED.clear()

    # An inlined SVG puts currentColor in the page's own DOM instead of an
    # isolated <img> document, so it can track whatever color scheme the reader
    # applies -- but only if the splice is well-formed: an XML declaration and a
    # comment ahead of the root element (both real, in dot.svg) are illegal once
    # they land in the middle of a chapter's XHTML, and have to be dropped, not
    # kept.
    node = md2epub.image_node(first, [common.str_node("A dot")], "", ["", [], []])
    check(node["t"] == "RawInline" and node["c"][0] == "html",
          "an SVG is inlined as raw HTML, not referenced with <img>")
    svg = node["c"][1]
    check(svg.startswith("<svg"), "the XML declaration and comment ahead of <svg> are dropped")
    check('role="img"' in svg, 'the inlined SVG carries role="img"')
    check('aria-label="A dot"' in svg, "the caption becomes the SVG's aria-label")

    raster = md2epub.image_node(Path("photo.jpg"), [], "", ["", [], []])
    check(raster == {"t": "Image", "c": [["", [], []], [], ["photo.jpg", ""]]},
          "a raster image keeps the ordinary <img> path")

    # Raw Typst with no EPUB equivalent has to stop the build, not warn: a warning
    # in a five-target build scrolls past and the content is gone.
    raw = {"t": "RawBlock", "c": ["typst", "#pagebreak()"]}
    try:
        md2epub.transform(raw, scratch / "media", "color")
        raise Failure("raw Typst with no stand-in must fail the EPUB build")
    except common.BuildError:
        pass
    allowed = {"t": "RawBlock", "c": ["typst", "// epub-drop-ok\n#pagebreak()"]}
    check(md2epub.transform(allowed, scratch / "media", "color") is allowed,
          "a snippet marked epub-drop-ok is dropped without failing")
    inline = {"t": "RawInline", "c": ["typst", "#latex"]}
    check(md2epub.transform(inline, scratch / "media", "color") == {"t": "Str", "c": "LaTeX"},
          "a mapped snippet still becomes its plain-text stand-in")

    # One date for every edition in a run.
    meta = md2epub.metadata_yaml(common.book_meta(), "2027-01-05")
    check('date: "January 5, 2027"' in meta, "the EPUB prints the date it was given")
    check('"2027-01-05"' not in meta, "the ISO input is formatted, not echoed")

    # Pandoc invents a fresh urn:uuid per build when nothing is supplied, which
    # makes every rebuild a different book to a reader's library. The identifier is
    # the title and the author, and nothing that changes between versions -- a v0.2
    # has to arrive as an update to the same book.
    book = {
        "title": "Ultimate Treatise",
        "subtitle": "s",
        "author": "Justin “Juice” Shacklette",
        "version": "0.1",
    }
    check(
        md2epub.book_id(book) == "ultimate-treatise-justin-shacklette",
        f"the identifier is kebab title and author: {md2epub.book_id(book)}",
    )
    check(
        md2epub.book_id(book) == md2epub.book_id({**book, "version": "9.9"}),
        "a new version keeps the identifier, or it is a new book to a reader",
    )
    check(
        f'identifier: "{md2epub.book_id(book)}"' in md2epub.metadata_yaml(book, ""),
        "the identifier reaches pandoc's metadata",
    )
    # A reader's library keys off this field, so the bw edition needs its own --
    # otherwise it looks like an update to the color one, and the library keeps
    # only whichever it saw last.
    check(
        f'identifier: "{md2epub.book_id(book)}-bw"' in md2epub.metadata_yaml(book, "", "bw"),
        "the bw edition's identifier is not the color edition's",
    )
    check(
        md2epub.metadata_yaml(book, "") != md2epub.metadata_yaml(book, "", "bw"),
        "the two variants' metadata actually differ",
    )

    gray_tests(scratch)
    epub_css_tests()
    ink_tests()
    usage_tests()
    include_tests(scratch)
    markdown_tests(scratch)
    metadata_tests(scratch)


def epub_css_tests():
    """tools/epub.css claims to be grays only; tools/epub-color.css is the escape.

    Nothing else in the build reads inside a stylesheet the way inkcheck.py
    reads a finished PDF, so this is the one check standing behind that claim --
    without it, a color pasted into the wrong file would only ever be caught by
    someone looking at a `bw` EPUB on a screen.
    """
    css = (ROOT / "tools" / "epub.css").read_text(encoding="utf-8")
    hexes = re.findall(r"#([0-9a-fA-F]{6})\b", css)
    check(len(hexes) >= 5, "the grays-only check actually found colors to check")
    for value in hexes:
        r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
        check(r == g == b, f"tools/epub.css is grays only, found a color: #{value}")

    color_css = (ROOT / "tools" / "epub-color.css").read_text(encoding="utf-8")
    color_hexes = re.findall(r"#([0-9a-fA-F]{6})\b", color_css)
    check(
        any(
            len({int(v[i : i + 2], 16) for i in (0, 2, 4)}) > 1
            for v in color_hexes
        ),
        "epub-color.css carries an actual hue, not more grays",
    )


def gray_tests(scratch):
    """Both black-and-white editions desaturate through one implementation."""
    check(common.luma(0, 0, 0) == 0 and common.luma(255, 255, 255) == 255,
          "luma keeps the ends of the range")
    grayed = common.grayscale_svg('<path fill="#2a78d6" stroke="rgb(42, 120, 214)"/>')
    check("#2a78d6" not in grayed, "a hex color is desaturated")
    check("rgb(42, 120, 214)" not in grayed, "an rgb() color is desaturated")
    hexes = set(re.findall(r"#([0-9a-f]{2})\1\1", grayed))
    check(len(hexes) == 1, f"the gray is one value repeated three times: {grayed}")
    check(common.grayscale_svg('fill="#abc"') == 'fill="#b9b9b9"',
          "a three-digit hex expands before it is desaturated")

    # The vector path is arithmetic and always available; the raster path needs
    # ImageMagick, so what is asserted is the contract -- a file is written either
    # way, and the return value says whether it is honestly gray.
    svg = scratch / "in.svg"
    svg.write_text('<svg><path fill="#2a78d6"/></svg>', encoding="utf-8")
    dest = scratch / "gray" / "in.svg"
    check(common.gray_copy(svg, dest) is True, "an SVG is always desaturated")
    check("#2a78d6" not in dest.read_text(), "the copy is the gray one")

    raster = scratch / "in.jpg"
    raster.write_bytes((ROOT / "chapters" / "images" / "justin_shacklette_headshot.jpg").read_bytes())
    raster_dest = scratch / "gray" / "in.jpg"
    converted = common.gray_copy(raster, raster_dest)
    check(raster_dest.is_file(), "a raster reaches the build tree either way")
    if shutil.which("magick") is None:
        check(converted is False, "without ImageMagick the raster is reported as color")
    else:
        check(converted is True, "with ImageMagick the raster is desaturated")

    # A vector figure can carry a raster *inside* itself too: matrix_win_pct.svg
    # is the book's own example, a matplotlib heatmap baked in as a base64 PNG
    # rather than drawn as paths, which grayscale_svg's fill/stroke regex never
    # sees at all -- see gray_embedded_rasters. Same contract as the plain
    # raster above: a file either way, honest gray only when magick answers.
    heatmap = ROOT / "chapters" / "images" / "matrix_win_pct.svg"
    embedded, embedded_ok = common.gray_embedded_rasters(heatmap.read_text(encoding="utf-8"))
    check('base64,' in embedded, "the embedded image is still there either way")
    if shutil.which("magick") is None:
        check(embedded_ok is False, "without ImageMagick an embedded raster is reported as color")
    else:
        check(embedded_ok is True, "with ImageMagick the embedded raster is desaturated")
        check(
            common.gray_copy(heatmap, scratch / "gray" / "matrix_win_pct.svg") is True,
            "gray_copy's own return value tracks an embedded raster too",
        )


def ink_tests():
    """The release gate's last check reads a finished PDF, so read its reader.

    What it looks for is narrow on purpose -- a compressed font program is bytes,
    and "three decimals then rg" must not match one -- so both halves of that are
    asserted: the shapes it must catch, and the ones it must not.
    """
    check(inkcheck.non_gray_ops(b"0.431 0.431 0.431 rg") == set(),
          "equal components are gray")
    check(inkcheck.non_gray_ops(b"0 0 1 rg") == {(0.0, 0.0, 1.0)},
          "blue is not gray")
    check(inkcheck.non_gray_ops(b"0.1 0.2 0.9 RG") == {(0.1, 0.2, 0.9)},
          "a stroke color counts too")
    check(inkcheck.non_gray_ops(b"0.5 0.5 0.5 scn") == set(),
          "a gray set through a colorspace is gray")
    # One 8-bit step is the line: decimal rounding must not read as color.
    check(inkcheck.non_gray_ops(b"0.431 0.431 0.4313 rg") == set(),
          "rounding within one channel step is still gray")
    check(inkcheck.non_gray_ops(b"0.5 0.5 0.52 rg") != set(),
          "a visible difference is reported")
    # Gray in CMYK is K alone; ink in C, M or Y is a plate coming back full.
    check(inkcheck.non_gray_ops(b"0 0 0 0.5 k") == set(), "K alone is gray")
    check(inkcheck.non_gray_ops(b"0.2 0 0 0.5 k") != set(), "cyan is not gray")

    # Image colorspaces, which is where a photograph hides: its pixels are not in
    # the content stream, so the operator scan above cannot see it at all.
    gray_pdf = (
        b"1 0 obj\n<</Subtype /Image /ColorSpace 2 0 R>>\nendobj\n"
        b"2 0 obj\n[/ICCBased 3 0 R]\nendobj\n"
        b"3 0 obj\n<</N 1>>\nstream\nx\nendstream\nendobj\n"
    )
    check(inkcheck.image_spaces(gray_pdf) == [("ICCBased/1", True)],
          f"a one-component ICC image is gray: {inkcheck.image_spaces(gray_pdf)}")
    check(inkcheck.image_spaces(gray_pdf.replace(b"/N 1", b"/N 3")) == [("ICCBased/3", False)],
          "a three-component ICC image is not")
    direct = b"4 0 obj\n<</Subtype /Image /ColorSpace /DeviceRGB>>\nendobj\n"
    check(inkcheck.image_spaces(direct) == [("/DeviceRGB", False)], "DeviceRGB is color")
    check(inkcheck.image_spaces(direct.replace(b"/DeviceRGB", b"/DeviceGray"))
          == [("/DeviceGray", True)], "DeviceGray is not")
    check(inkcheck.image_spaces(b"5 0 obj\n<</Length 3>>\nendobj\n") == [],
          "an object that is not an image is not inspected")

    # A color emoji reaches a PDF as a Type3 font's glyph: font -> Resources ->
    # Form -> Resources -> Image, exactly how Typst wraps Apple Color Emoji.
    # That chain is the one thing this check exempts -- a figure the same color,
    # the same size, is never reachable by walking a font's own resources.
    type3_pdf = (
        b"10 0 obj\n<</Subtype /Type3 /Resources 11 0 R>>\nendobj\n"
        b"11 0 obj\n<</XObject <</x0 12 0 R>>>>\nendobj\n"
        b"12 0 obj\n<</Subtype /Form /Resources 13 0 R>>\nendobj\n"
        b"13 0 obj\n<</XObject <</x0 14 0 R>>>>\nendobj\n"
        b"14 0 obj\n<</Subtype /Image /ColorSpace /DeviceRGB>>\nendobj\n"
    )
    check(inkcheck.glyph_images(inkcheck.objects(type3_pdf)) == {14},
          "the image at the end of a Type3 font's Form chain is found")
    check(inkcheck.image_spaces(type3_pdf) == [],
          "a color-emoji glyph does not reach the image colorspace check at all")
    # The same image, minus the font wrapping it, is exactly `direct` above --
    # still color, still caught. Being reachable from a Type3 font is what
    # changes the verdict, not the image's own colorspace.
    check(inkcheck.glyph_images(inkcheck.objects(direct)) == set(),
          "an ordinary image is never mistaken for a glyph")

    # And the artifact itself, when there is one: the check that would have caught
    # the blue figure this pipeline shipped before the mirror existed.
    bw = common.OUT_DIR / f"{common.SLUG}-bw.pdf"
    if bw.is_file():
        complaints, images, _exempt = inkcheck.inspect(bw)
        check(not complaints, f"{common.show(bw)} is achromatic: {complaints}")
        check(images >= 1, "the achromatic PDF's images were actually inspected")
    else:
        print(f"  -- {common.show(bw)} not built, skipping the artifact check")


def usage_tests():
    """`./build.sh help` prints the header comment, so the two cannot disagree.

    The help text and the targets that exist are the classic pair that drifts: a
    target gets added, the usage does not, and the only way to learn what the script
    accepts is to read it. So the case arms are read out of the script and each one
    is required to appear in the block that `help` prints.
    """
    text = (ROOT / "build.sh").read_text(encoding="utf-8")
    header = "\n".join(
        line for line in text.split("\n")[1:] if line.startswith("#")
    )
    check("usage()" in text, "build.sh has a usage function")
    check(header.strip(), "build.sh has a header comment for it to print")

    arms = re.findall(r"^  ([^)\n]+)\)$", text, re.M)
    targets = [t.strip() for arm in arms for t in arm.split("|")]
    check("help" in targets and "-h" in targets and "--help" in targets,
          f"help and its aliases are targets: {targets}")
    for target in targets:
        if target == "*":
            continue
        check(target in header, f"`{target}` is described in the help text")
    # And the other direction: the header must not promise a target that is gone.
    for line in header.split("\n"):
        named = re.match(r"^#   ([a-z]+)\s{2,}\S", line)
        if named:
            check(named.group(1) in targets,
                  f"the help describes `{named.group(1)}`, which is not a target")


def include_tests(scratch):
    """The master's include list is the book, so reading it has to be exact."""
    check(common.master_includes('#include "build/chapters/a.typ"\n') == ["a"],
          "an include is found")
    # The README says to group chapters with #part(...), and an author who indents
    # the includes under it used to drop those chapters out of the EPUB silently.
    check(common.master_includes('  #include "build/chapters/a.typ"\n') == ["a"],
          "an indented include is still found")
    check(common.master_includes('// see #include "build/chapters/a.typ"\n') == [],
          "an include named mid-sentence in a comment is not one")
    check(common.master_imports('#import "build/chapters/book-praise.typ": book-praise\n')
          == {"book-praise"}, "an import is found")
    check(common.master_includes('#import "build/chapters/book-praise.typ": x\n') == [],
          "an import is not an include -- front matter is placed, not read in order")
    order = common.master_includes('#include "build/chapters/b.typ"\n#include "build/chapters/a.typ"\n')
    check(order == ["b", "a"], "includes keep the master's order, not the file system's")

    # A chapter the master never mentions is written and not published, and the
    # build used to say nothing: the PDF simply lacked it.
    tree = scratch / "book"
    (tree / "chapters").mkdir(parents=True, exist_ok=True)
    master = tree / "master.typ"
    master.write_text('#include "build/chapters/one.typ"\n', encoding="utf-8")
    (tree / "chapters" / "one.md").write_text("# One\n\nProse.\n", encoding="utf-8")
    stray = tree / "chapters" / "two.md"
    stray.write_text("# Two\n\nProse.\n", encoding="utf-8")

    try:
        common.chapter_order(master, tree / "chapters")
        raise Failure("a chapter the master never includes must fail the build")
    except common.BuildError as exc:
        check("two.md" in str(exc), f"the error names the unpublished chapter: {exc}")
    # `skip: true` is how you say it is deliberate.
    stray.write_text("---\nskip: true\n---\n\n# Two\n", encoding="utf-8")
    check([p.name for p in common.chapter_order(master, tree / "chapters")] == ["one.md"],
          "a skipped chapter is neither published nor complained about")


def markdown_tests(scratch):
    """The markdown edition: GFM out of this book's dialect, and links that hold."""
    origin = scratch / "x.md"
    out = md2md.convert(
        "# Title {#sec:t}\n\n## Part\n\n"
        "```info-box\nNote text[^n]\n\n[^n]: the note\n```\n\n"
        '```pull-quote\n"a line"\n```\n\n'
        "Term\n: its meaning\n\n"
        "![](images/a.svg){width=42%}\n\n"
        "```python\n# not a heading\n: not a definition\n```\n",
        origin,
    )
    check(out.startswith("## Title\n"), "a heading moves down a level and loses its label")
    check("\n### Part\n" in out, "every heading moves down, not only the first")
    check("> [!NOTE]\n> Note text[^n]" in out, "an info box becomes a GitHub alert")
    check(out.index("[^n]: the note") > out.index("Note text"), "a footnote leaves its box")
    check("> [^n]" not in out, "a footnote definition is not left inside a quote")
    check('> "a line"' in out and "[!" not in out.split("pull-quote")[0].split("[^n]")[-1],
          "a pull quote is a plain blockquote")
    check("- **Term** - its meaning" in out, "a definition list becomes a bullet")
    check("![](images/a.svg)\n" in out and "{width" not in out, "an image attribute is dropped")
    check("# not a heading\n: not a definition" in out, "code is left alone")

    try:
        md2md.convert("```{=typst}\n#pagebreak()\n```\n", origin)
        raise Failure("raw Typst must fail the markdown build unless marked droppable")
    except common.BuildError:
        pass
    check("pagebreak" not in md2md.convert("```{=typst}\n// epub-drop-ok\n#pagebreak()\n```\n", origin),
          "raw Typst marked epub-drop-ok is dropped")

    a, b = scratch / "a.md", scratch / "b.md"

    def rejects(sections, needle, what):
        try:
            md2md.check_book(sections)
        except common.BuildError as exc:
            check(needle in str(exc), f"{what}: {exc}")
        else:
            raise Failure(f"{what}: should have failed")

    md2md.check_book([(a, "## One\n\n### Zone\n\nSee [z](#zone).\n"), (b, "## Two\n")])
    rejects([(a, "## One\n\nSee [z](#zone).\n")], "matches no heading", "a dead link")
    rejects([(a, "## One\n\n### Zone\n"), (b, "## Two\n\n### Zone\n\nSee [z](#zone).\n")],
            "would land in", "a link GitHub sends to an earlier chapter")
    rejects([(a, "## One\n\n### Zone\n"), (b, "## Two\n\n### Zone\n"), (scratch / "c.md", "[z](#zone)\n")],
            "ambiguous", "a link no chapter owns the name of")
    rejects([(a, "[^n]: one\n"), (b, "[^n]: two\n")], "defined 2 times", "a repeated footnote label")

    # The real book: starts with its title, has no table of contents, and no
    # attribute braces from the dialect survive into it.
    built = md2md.build(scratch / "book.md", scratch / "book-images")[0].read_text(encoding="utf-8")
    check(built.startswith("# " + common.book_meta()["title"] + "\n"),
          "the markdown edition opens on the book's title")
    check(sum(1 for line in built.split("\n") if line.startswith("# ")) == 1,
          "the title is the only top-level heading")
    check((scratch / "book-images").is_dir(), "the images are copied beside it")


def metadata_tests(scratch):
    """The TOML is the one place the book's identity lives, and SLUG its name."""
    book = common.book_meta()
    for key in common.BOOK_KEYS:
        check(key in book, f"{key} is in {common.BOOK_FILE.name}")
    check(book["title"], "the book has a title")

    # Every name the build uses is derived from common.SLUG, so this is what would
    # catch a script that went back to spelling the book out for itself.
    check(common.BOOK_FILE.name == f"{common.SLUG}.toml", "the TOML is named from SLUG")
    check(common.MASTER.name == f"{common.SLUG}.typ", "the master is named from SLUG")
    check(common.EPUB_OUT.name == f"{common.SLUG}.epub", "the EPUB is named from SLUG")
    check(common.EPUB_BW_OUT.name == f"{common.SLUG}-bw.epub",
          "the bw EPUB is named from SLUG, suffixed like the bw PDF")
    check(md2epub.OUT == common.EPUB_OUT, "the EPUB builder takes its default from common")
    check(common.BOOK_FILE.is_file() and common.MASTER.is_file(),
          "SLUG names files that are actually there")
    # SLUG cannot be read out of the TOML -- a title cannot say which file to read
    # the title from -- so the two are checked against each other here instead. A
    # book retitled in the TOML and not on disk fails this rather than quietly
    # publishing out/old-name.pdf.
    check(common.slug(book["title"]) == common.SLUG,
          f'the file names match the title: {common.slug(book["title"])!r} vs {common.SLUG!r}')
    # build.sh asks Python for the stem rather than restating it.
    build_sh = (ROOT / "build.sh").read_text(encoding="utf-8")
    check("from common import SLUG" in build_sh, "build.sh reads SLUG from common.py")
    check(f'"{common.SLUG}"' not in build_sh and f"={common.SLUG}" not in build_sh,
          "build.sh does not spell the book's name out for itself")

    # Both readers, one file: Typst must be reading the TOML rather than carrying
    # its own copy of the strings. This is the check that would fail if someone
    # pasted the title back into a .typ file. helpers.typ is where the Typst side
    # reads it, because the master is not the only file that needs it -- cover.typ
    # sets the cover from the same names.
    typst_files = {
        name: (ROOT / name).read_text(encoding="utf-8")
        for name in ("helpers.typ", common.MASTER.name, "cover.typ")
    }
    helpers = typst_files["helpers.typ"]
    # The one copy of the stem that cannot be derived: `toml()` needs a literal.
    check(f'toml("{common.BOOK_FILE.name}")' in helpers,
          f"helpers.typ reads {common.BOOK_FILE.name}")
    for key in ("title", "subtitle", "author"):
        check(f"#let book-{key} = book.{key}" in helpers,
              f"helpers.typ takes {key} from the TOML")
        # A literal string assignment is the drift coming back: the value would
        # then live in two files, and only one of them would be edited.
        for name, text in typst_files.items():
            check(
                f'#let book-{key} = "' not in text,
                f"book-{key} is not also hardcoded in {name}",
            )
    for name, text in typst_files.items():
        check("version.txt" not in text, f"the old version file is gone from {name}")
    check("dedication" not in common.BOOK_KEYS,
          "the dedication is prose, not a TOML string -- see chapters/dedication.md")

    # The dedication is a chapter in every way but layout: markdown, translated by
    # md2typst.py, bound to a name with `export:` and placed by the master --
    # exactly how chapters/book-praise.md reaches its own front-matter page. That
    # is what buys it more than one line, which a flat TOML string never could.
    dedication_md = (ROOT / "chapters" / "dedication.md").read_text(encoding="utf-8")
    check("export: book-dedication" in dedication_md,
          "dedication.md binds its content for the master to place")
    check('#import "build/chapters/dedication.typ": book-dedication'
          in typst_files[common.MASTER.name],
          "the master imports the dedication rather than reading it from the TOML")
    check("book.dedication" not in typst_files[common.MASTER.name] + helpers,
          "the dedication is not also read from the TOML")

    # The cover is rendered twice -- as the master's title page, and on its own for
    # the EPUB's cover image -- from one definition, in the file that can do both.
    check("#let cover-page" in typst_files["cover.typ"],
          "cover.typ defines the cover")
    check('#import "cover.typ": cover-page' in typst_files[common.MASTER.name],
          "the master imports the cover rather than restating it")
    # cover/cover.py draws the artwork; cover.typ only places it, one file per
    # variant, so it has to pick the file by the same `variant` helpers.typ reads
    # rather than hardcoding a single trim.
    check('cover-" + variant' in typst_files["cover.typ"],
          "cover.typ selects its art by variant rather than hardcoding one")

    # The reader is strict on purpose: a line it cannot parse, or a key the build
    # does not act on, is the silent-misread bug that front matter already had.
    def rejects(text, what):
        path = scratch / "book.toml"
        path.write_text(text, encoding="utf-8")
        try:
            common.book_meta(path)
        except common.BuildError:
            return
        raise Failure(what)

    every = "\n".join(f'{key} = "x"' for key in common.BOOK_KEYS)
    rejects(every + "\nfonts = { body = \"Lato\" }\n", "a TOML table is rejected, not half-read")
    rejects(every + '\nkeywords = "ultimate"\n', "an unknown key is rejected")
    rejects(every + "\ntitle = unquoted\n", "an unquoted value is rejected")
    rejects('title = "only this"\n', "a file missing keys is rejected")

    (scratch / "book.toml").write_text("# a comment\n\n" + every + "\n", encoding="utf-8")
    parsed = common.book_meta(scratch / "book.toml")
    check(parsed["title"] == "x", "comments and blank lines are skipped")


# =============================================================================
#  Goldens
# =============================================================================


def convert(case):
    """Translate one case into build/tests/, returning the generated text."""
    md2typst.SRC_DIR = CASES
    md2typst.OUT_DIR = WORK / "out"
    out, _wrote = md2typst.convert(case, force=True, include_skipped=True)
    return out, out.read_text(encoding="utf-8")


def golden_tests(cases, update):
    failures = []
    for case in cases:
        expected = EXPECTED / (case.stem + ".typ")
        out, produced = convert(case)
        if update:
            expected.parent.mkdir(parents=True, exist_ok=True)
            expected.write_text(produced, encoding="utf-8")
            print(f"  up {md2typst.show(expected)}")
            continue
        if not expected.is_file():
            failures.append(f"{case.stem}: no golden yet -- run tools/test.py --update")
            continue
        want = expected.read_text(encoding="utf-8")
        got = produced
        if want == got:
            print(f"  ok {case.stem}")
            continue
        diff = "\n".join(
            line.rstrip()
            for line in __import__("difflib").unified_diff(
                want.split("\n"), got.split("\n"), "expected", "produced", lineterm=""
            )
        )
        failures.append(f"{case.stem}: output changed\n{diff}")
    return failures


# =============================================================================
#  Compiles
# =============================================================================


def compile_tests(cases):
    if shutil.which("typst") is None:
        print("  -- typst not on PATH, skipping the compile check")
        return []
    failures = []
    for case in cases:
        generated = WORK / "out" / (case.stem + ".typ")
        if not generated.is_file():
            continue
        text = generated.read_text(encoding="utf-8")
        # An `export:` file binds its content to a name and lays nothing out. It
        # has to be *imported* to reach that name, exactly as the master does:
        # `#include` evaluates a file in its own scope, so a `#let` inside it is
        # invisible to the includer. Getting this wrong is what the check is for.
        bound = re.search(r"^#let\s+([A-Za-z_][A-Za-z0-9_-]*)\s*=", text, re.M)
        wrapper = WRAPPER
        if bound:
            # `header: none` because an exported binding is front matter, and that
            # is how the master places it. Without it, bookly's running header
            # queries for a preceding level-1 heading and panics on the empty
            # array -- a property of the theme, not of the generated file.
            wrapper += "#set page(header: none, footer: none, numbering: none)\n"
            wrapper += f'#import "{generated.name}": {bound.group(1)}\n#{bound.group(1)}\n'
        else:
            wrapper += f'#include "{generated.name}"\n'
        main = WORK / "out" / f"main-{case.stem}.typ"
        main.write_text(wrapper, encoding="utf-8")
        proc = subprocess.run(
            ["typst", "compile", "--root", str(ROOT), str(main), str(WORK / "out" / f"{case.stem}.pdf")],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            print(f"  ok {case.stem} compiles")
        else:
            failures.append(f"{case.stem}: typst rejected the generated file\n{proc.stderr.strip()}")
    return failures


def variant_tests():
    """Where each edition reads its figures from, asserted in Typst itself.

    helpers.typ shadows `image` so that the achromatic edition reads the
    desaturated mirror without any markdown or generated .typ knowing which
    edition is being built. That mapping is the whole of the B&W figure fix, and
    it is one line of Typst, so it is checked in Typst rather than inferred from a
    finished PDF.
    """
    if shutil.which("typst") is None:
        print("  -- typst not on PATH, skipping the variant check")
        return []
    probe = WORK / "out" / "variant-probe.typ"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text(
        """#import "/helpers.typ": *
#let mirrored = image-path("/chapters/images/x.svg")
#let elsewhere = image-path("/elsewhere/x.svg")
#if is-bw {
  assert.eq(mirrored, "/build/images-bw/x.svg", message: "bw reads the mirror")
  assert.eq(elsewhere, "/elsewhere/x.svg", message: "only chapters/images is mirrored")
} else {
  assert.eq(mirrored, "/chapters/images/x.svg", message: "color reads the original")
}
Probe.
""",
        encoding="utf-8",
    )
    failures = []
    for variant in ("color", "bw"):
        proc = subprocess.run(
            [
                "typst", "compile", "--root", str(ROOT),
                "--input", f"variant={variant}",
                str(probe), str(WORK / "out" / f"variant-{variant}.pdf"),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            print(f"  ok {variant} resolves image paths as it should")
        else:
            failures.append(f"variant {variant}: {proc.stderr.strip()}")
    return failures


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("filter", nargs="?", help="only cases whose name contains this")
    ap.add_argument("--update", action="store_true", help="rewrite the goldens")
    args = ap.parse_args()

    if shutil.which("pandoc") is None:
        sys.exit("pandoc not found on PATH -- install it with `brew install pandoc`")

    cases = sorted(p for p in CASES.glob("*.md") if not args.filter or args.filter in p.stem)
    if not cases:
        sys.exit(f"no cases matched under {md2typst.show(CASES)}")

    failures = []
    print("== units")
    try:
        unit_tests()
        print("  ok all unit checks")
    except Failure as exc:
        failures.append(f"unit: {exc}")

    print("== goldens")
    failures += golden_tests(cases, args.update)

    print("== compiles")
    failures += compile_tests(cases)
    failures += variant_tests()

    if failures:
        print()
        for failure in failures:
            print(f"FAIL {failure}")
        sys.exit(f"{len(failures)} failure(s)")
    print(f"\n  ok {len(cases)} case(s), no failures")


if __name__ == "__main__":
    main()
