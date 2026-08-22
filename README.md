# Ultimate Treatise

A book about ultimate, written in Markdown and typeset with
[Typst](https://typst.app) using the
[bookly](https://github.com/maucejo/bookly) template.

The prose lives in `chapters/*.md`. Everything else in this repository exists to
turn those files into four editions of the same book.

## Installing

```sh
brew install typst pandoc imagemagick
```

`python3` is required and the system one is enough — the build is stdlib only, so
there is no venv, no lockfile and nothing to install with pip.

| Tool | What needs it |
|:--|:--|
| `typst` | the three PDF editions, and the EPUB's cover render |
| `pandoc` | every edition: it reads the markdown for both pipelines |
| `imagemagick` | desaturating photographs for the black-and-white editions |
| `python3` | the build scripts in `tools/` |

Typst's package registry (`packages.typst.org`) has to be reachable the first time
you build, so it can download bookly; after that it is cached.

## Building

```sh
./build.sh          # canonical color        -> out/ultimate-treatise.pdf
./build.sh bw       # black & white          -> out/ultimate-treatise-bw.pdf
./build.sh book     # 7x10 textbook trim     -> out/ultimate-treatise-book.pdf
./build.sh epub     # reflowable, B&W        -> out/ultimate-treatise.epub
./build.sh all      # all four
./build.sh release  # all four, gated: strict lint, tests, and an ink check
./build.sh watch    # live-rebuild while editing, prose included
./build.sh lint     # check the markdown, stop on anything wrong
./build.sh test     # run the translator's tests
./build.sh clean    # empty build/ and out/, keeping the directories
./build.sh help     # describe every target (also -h, --help)
```

`./build.sh help` prints the same block that heads the script, so the two cannot
fall out of step — and a mistyped target prints it too, rather than leaving you to
guess what the script accepts.

`watch` watches the prose, not just the `.typ`: `typst watch` handles the Typst
tree while a one-second poll loop re-runs the translator, which is mtime-guarded
and quiet unless something changed. Editing a chapter and seeing the PDF update is
the loop that matters, so it is the one that is automated.

Every build lints the markdown first and prints what it finds, without blocking —
a draft should always compile. `./build.sh lint` is the gating version and takes
`--strict`, which promotes the warnings (`FIXME` markers, orphaned chapters,
colliding figure labels) to failures for a release check. What it looks for, and
why each check is there, is in `tools/README.md`.

`./build.sh test` covers the build: unit asserts on the shared helpers, golden
files for every transform, and a Typst compile check on each translated result —
because a golden can be stable and still be invalid Typst.

### Releasing

`./build.sh release` is `all` with everything a release should not take on trust:

1. `lint --strict`, so a `FIXME`, an orphaned chapter or a colliding figure label
   *stops* the release instead of printing.
2. The tests.
3. A rebuild of all four editions from a wiped `build/` and `out/`, because the
   fastest way to ship last week's chapter is to trust an mtime.
4. `tools/inkcheck.py` on the black-and-white PDF — the one check that reads the
   finished artifact instead of the sources.

It prints the version from the TOML as it starts and again when it finishes, and
fails at the first step that fails. So a release is: edit `version`, run
`./build.sh release`, and fix whatever it says.

### Outputs

| Variant | File | Trim | Margins | Color | Blank pages |
|:--|:--|:--|:--|:--|:--|
| `color` | `ultimate-treatise.pdf` | US Letter | 1.25″ uniform | full color | none |
| `bw` | `ultimate-treatise-bw.pdf` | US Letter | 1.25″ uniform | achromatic | none |
| `book` | `ultimate-treatise-book.pdf` | 7 × 10″ | 1.125″ inside / 1″ outside / 0.875″ top / 1.125″ bottom | full color | blank versos, so chapters open on a recto |
| `epub` | `ultimate-treatise.epub` | reflowable | reader's | achromatic | n/a |

`color` and `bw` match each other page for page, and neither has blank pages to
scroll past. `book` is the print edition: the standard 7 × 10 textbook trim,
double-sided for binding.

The `book` margins follow two book-design conventions: **inside > outside**,
because the gutter swallows part of the inside edge once bound, and
**bottom > top**, because a text block on the geometric center reads as sitting
low. The widths are set for line length, not just printer safety — a 4.875″
measure at 11pt runs ~72 characters per line, within the 45–75 range that reads
comfortably. The tightest margins a printer would accept give ~83.

### Black and white all the way down

The two achromatic editions carry no color at all, which takes more than a
palette: the template chrome comes from a `luma()`-only palette, and the
**figures are desaturated too**, since an image is a file that arrives already
colored. A matplotlib plot in matplotlib's blues would otherwise put a color plate
back on the press for one figure, and the author page's headshot would do the same.

So `./build.sh bw` mirrors `chapters/images/` into `build/images-bw/` first —
vectors by relative luminance, photographs through `magick -colorspace Gray` — and
the Typst side reads that copy instead. The EPUB does the same on its way in. You
write one figure; both black-and-white editions get a gray one.

Desaturating is an upstream promise, so `./build.sh release` checks the result:
`tools/inkcheck.py` reads the finished PDF and fails on any ink whose components
are not equal, and on any image in a color space. That catches what a desaturator
cannot — a `fill="blue"` or an `hsl(…)` in a hand-edited SVG, a raster that never
reached ImageMagick, a figure placed by raw Typst from outside `chapters/images/`,
or bookly drawing its own chrome in a color the palette was never asked about. The
EPUB has no equivalent, because its figures stay SVG text rather than becoming ink;
there, the desaturator is the only line of defense.

### The EPUB

A reflowable book has no pages, so none of the Typst machinery applies. `epub` is
a second pipeline: pandoc reads the same `chapters/*.md` and writes the book
directly. Three things are worth knowing as an author; the mechanics are in
`tools/README.md`.

- **The cover is the print cover.** A reader shows a cover image on the shelf, and
  a reflowable book has no title page of its own, so the cover is rendered to PNG
  and handed to pandoc. It comes from `cover.typ`, which the print master imports
  as its title page — one definition, two editions, and the render needs no
  chapters, so a half-written chapter cannot break the EPUB's cover.
- **The book has a fixed identity.** `dc:identifier` is derived from the title and
  the author — `ultimate-treatise-justin-shacklette` — and deliberately excludes
  the version, so releasing v0.2 reads as an *update* to the same book rather than
  a new one. Left to itself, pandoc would invent a fresh UUID on every build.
- **Typography is baked in.** This is the one place the two pipelines genuinely
  differ. The Typst path keeps ASCII in the markdown and lets Typst curl quotes at
  render time; an EPUB has no render stage, so pandoc's `smart` extension is
  switched on here to bake in the real quotes, dashes and ellipses.

Math is MathML, which EPUB3 readers handle without JavaScript.

## Writing

1. Write `chapters/your-chapter.md`.
2. Add one line to `ultimate-treatise.typ`:
   ```typst
   #include "build/chapters/your-chapter.typ"
   ```
   The order of these `#include`s is the order of the book. Group them with
   bookly's `#part("...")` if the book grows parts.
3. `./build.sh`

A chapter the master never includes is written but not published, so the build
says so rather than shipping a book without it. `skip: true` in the file's front
matter is how you say that is deliberate.

Write plain ASCII — straight quotes, `--`, `---`, `...` — and Typst produces the
real thing: curly quotes, en dash, em dash, ellipsis. The markdown stays diffable
and free of invisible characters. Smart quotes pasted in from a browser look
identical to straight ones in the source, so there is a tool rather than an eye for
them:

```sh
python3 tools/fixquotes.py             # fold them back to ASCII
python3 tools/fixquotes.py --dry-run   # report only; exit 1 if any
```

`/fix-quotes` runs the same thing from Claude Code, and `./build.sh lint` reports
the same quotes with line numbers.

**Front matter, figures, callout boxes, attributed quotations, cross-references,
math, and the escape hatch to raw Typst are all documented in
`tools/README.md`** — that file is the translator's manual, and the conventions
belong with the code that implements them.

## Versioning

The version lives in `ultimate-treatise.toml` and nowhere else, alongside the rest
of the book's identity:

```toml
title = "Ultimate Treatise"
subtitle = "Tips and Tactics for Ultimate Frisbee"
author = "Justin “Juice” Shacklette"
dedication = "for Andrew “Stitches” Graham and James “The Burb” Burfisher"
version = "0.1"
```

A release is a one-line edit to `version` followed by `./build.sh release`.

Both pipelines read that one file — Typst with its own `toml()`, Python with a
ten-line reader in `tools/common.py` — so the editions cannot disagree about what
the book is called. The build date is passed in by `build.sh`, one value per run,
so a build that crosses midnight cannot date the PDF and the EPUB differently.

The chapter *order* deliberately stays in `ultimate-treatise.typ`. Those
`#include` lines are the book's table of contents, and Typst cannot loop an
include, so moving the order out would mean two lists to keep in step.

The book's *file* name is derived too: `SLUG` in `tools/common.py` names the master,
the TOML and all four outputs, so renaming the book is that one line plus `git mv`
(and the literal path in `helpers.typ`, which Typst needs spelled out). A test checks
those against each other and against the title.

## Repository layout

```
ultimate-treatise.typ     book master: element styles, front matter, includes each chapter
ultimate-treatise.toml    the book's identity: title, subtitle, author, dedication, version
cover.typ                 the cover: the master's title page, and the EPUB's cover image
helpers.typ               variant, geometry, palette, identity and content helpers -- shared with the chapters
chapters/*.md             the prose you actually write
chapters/book-praise.md   advance-praise blurbs; front matter, not a chapter
chapters/author-blurb.md  the author page; back matter, not a chapter
chapters/images/          figures referenced from the markdown
tools/                    the build: see tools/README.md
build/                    generated Typst, EPUB inputs, gray images, cover PNG -- gitignored
out/                      compiled PDFs and EPUB -- gitignored
```

The figures come from four analysis projects, each a self-contained `uv` +
JupyterLab notebook with its own README:

```
the-flip/                 the biased flip that decides who receives
huck-sim/                 huck completion odds and how many throws a point sustains
game-sim/                 game outcomes from per-possession scoring odds
ufa-stats/                UFA team and game statistics
```

Getting a figure from one of those into the book is a **deliberate manual step**:
export the SVG, then edit and place it under `chapters/images/`. A plot straight
out of matplotlib is a draft of a figure, not a published one, and the book's
copy is the one that gets hand-finished.

## Known gaps

- **Lato / Lete Sans Math are not installed**, so the book currently uses
  bookly's defaults (New Computer Modern + New Computer Modern Math), which ship
  with Typst. To switch, `brew install --cask font-lato` and update `book-fonts`
  in `helpers.typ` — both the book and the cover read it from there.
- **bookly's boxes carry their own hardcoded colors**, from the obook theme
  rather than from the palette the master hands it, so a bare `#info-box[…]` puts
  blue on the page even in the B&W build. The `::: info-box` markdown form is
  immune: it spreads `box-color` from `helpers.typ` into the call, which overrides
  the color in the achromatic edition and leaves the color editions alone. A box
  written directly in a raw Typst fence has to pass `color: palette.primary`
  itself.
- **Nothing is under version control yet.** There are no commits in this
  repository, which makes `git diff tools/tests/expected/` — the review step the
  golden tests are built around — unavailable until there is a history to diff
  against.

## License

Book generation code (`tools/`, `build.sh`, `ultimate-treatise.typ`): MIT.

Book content (prose, pictures, diagrams): © 2026 Justin Shacklette.
