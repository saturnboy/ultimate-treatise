---
name: fix-svg
description: Scrub and shrink the book's SVG figures in chapters/images/ with scour, keeping currentColor, the achromatic editions' colors, and the rendered text and rule sizes intact, and add a white background rect to any figure that paints on nothing. Use after exporting a figure from a notebook or editing one in Inkscape, or to check that a figure's labels are still readable at the size the book prints it.
---

# fix-svg

A figure reaches this book by hand -- a notebook exports an SVG, someone edits it and
places it under `chapters/images/` (`CLAUDE.md`, "Figures reach the book by hand").
What arrives carries a lot the book has no use for: matplotlib writes an RDF metadata
block with a timestamp in it and an id on every group, Inkscape adds its own namespace,
a `sodipodi:namedview`, and every paint twice -- once as an attribute and again inside
`style`. It is the same file every edition embeds, one way or another, so that weight
is in both EPUBs a reader downloads, and the timestamp makes a re-export look like a
change when it is not. It also arrives with nothing painted behind it: fine in a PDF,
since Typst's page is white regardless, but an EPUB reader in a dark theme shows its
own background straight through, and `currentColor` text and rules go with it.

`scour` does the scrubbing well. What it cannot know is what this book needs kept, or
that a background belongs there at all, which is why there is a wrapper.

## Run it

```sh
python3 tools/fixsvg.py                                   # scrub chapters/images/*.svg
python3 tools/fixsvg.py --dry-run                          # report, write nothing
python3 tools/fixsvg.py chapters/images/p_same_vs_bias.svg # just this one
python3 tools/fixsvg.py --no-render-check                  # skip the raster comparison
```

Needs `brew install scour`; the script says so if it is missing. It is not a build
dependency -- nothing in `./build.sh` needs it.

**Start with `--dry-run`, and check `git status chapters/images/` first.** The scrub is
in place, so a figure that has never been committed has nothing to go back to. Under
`--dry-run` the exit status is 1 when there is work to do.

One run leaves a file scoured to a fixed point, so a second run reports "already
scrubbed" rather than another diff.

## What it keeps, and refuses to write without

Each of these leaves the file **exactly as it was** and names what it would have cost.
The raster comparison is the general answer -- same pixels, same figure -- and the rest
are there for what a render cannot show.

- **`currentColor`.** The hand-authored figures paint in it deliberately, and it is the
  one paint `common.grayscale_svg` leaves alone, which is what makes them achromatic
  for free. A `currentColor` rewritten to `#000` renders identically in both pipelines,
  so no render would catch it; what catches it is the literal-color count going up.
- **Gray-able color.** Every other paint has to stay in a form `grayscale_svg` can
  convert -- `#rgb`, `#rrggbb`, `rgb(...)`. A named color or an `hsl()` would reach the
  `bw` PDF and the `bw` EPUB as ink. `inkcheck` catches that at release; this catches it
  when the file changes.
- **Sizes.** No text size or stroke width may be *rounded to a value the figure did not
  have*. A rule that goes from 0.28 to 0.3 units moves no pixel and changes what a
  press lays down. Sizes that merely stop being repeated are fine -- that is a folded
  duplicate or a dropped default, and the render speaks to it.
- **Scale.** The viewBox width may not change beyond scour's rounding of the fifth
  significant digit, since every size in the file is relative to it.
- **Geometry.** The figure is rendered before and after through Typst -- the renderer
  three of the five editions use -- at the narrowest width the book gives a figure, and
  compared pixel for pixel. Coordinate rounding flips a little antialiasing, so the
  tolerance is 0.1% of pixels; a visibly lossy setting moves fifty times that.

Deliberately **not** enabled, each for a reason: comment stripping (a commented-out
`<rect>` is the author's note), `--remove-descriptive-elements` (`<title>`/`<desc>` are
what a screen reader announces), `--enable-viewboxing` (both pipelines size figures
themselves), `--set-precision` below scour's default (measured: visibly lossy for 4% of
the file), and one-line output (these files are hand-edited and reviewed).

## The background rect

Every one of the book's figures used to paint on nothing -- matplotlib exports
transparent, and the one hand-authored attempt at a fix, a `<rect fill="#eeeeff">`
commented out in `p_huck_vs_p_throw_table.svg`, was left that way rather than turned
on. This adds a live `fill="#ffffff"` rect the size of the viewBox, first in the file
so everything else lays on top of it, to any figure that does not already have some
opaque shape covering nearly all of it -- a `<clipPath>`'s rect does not count, since it
lives in `<defs>` and never paints.

It is a deliberate addition, not an optimization, so it is decided once up front and
proved safe the same way scour's own changes are -- rendered before and after, compared
pixel for pixel, reverted if anything moved -- rather than folded into the guards below,
which exist to catch scour changing something by accident. A figure can gain the rect
and still have its scour refused; the report says both, as two separate lines.

## The size findings

Every run also reports, per figure, what its smallest text and thinnest rule come to
once rendered at 246pt -- 70% of the 7x10 trim's measure, the narrowest of the five
editions, and near enough to either EPUB on a phone. A `!!` line is text under 6pt or a
rule under 0.3pt.

These are **not** failures and do not change the exit status: the fix is to re-export
the plot with larger fonts or to widen the figure, and both are the author's call. Text
drawn as outlines is measured too -- matplotlib's glyph groups carry their em in a
scale transform -- so a plot with no `<text>` in it still gets a number.

## Then

1. Report the per-file savings, which figures gained a background rect, and pass on
   the `!!` lines, with the numbers. Do not "fix" a small label by editing the SVG --
   say which figure is small, at what size, and that the plot wants re-exporting.
2. If any file was kept back, quote the reason. That is a finding about the figure, not
   a problem with the tool.
3. Rebuild so the figures can be checked in place: `./build.sh all`. Skip it if nothing
   changed.
4. `python3 tools/inkcheck.py out/ultimate-treatise-bw.pdf` -- the achromatic edition
   is the one a color paint would show up in.
