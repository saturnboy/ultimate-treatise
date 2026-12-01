# CLAUDE.md

How this book gets built. The book itself is `README.md`; the translator's manual,
in full, is `tools/README.md`.

`chapters/*.md` is the prose. Everything else turns those files into six editions
of the same book, down three pipelines that share their sources and their metadata:

```
chapters/*.md ──pandoc──▶ AST ──transform──▶ typst ──▶ 3 PDFs
              ├─pandoc────────────────────────────────▶ 2 EPUBs
              └─text rewrite──────────────────────────▶ 1 markdown file + images/
```

## Dependencies

```sh
brew install typst pandoc imagemagick uv
```

Python is stdlib-only on the system `python3` (3.9 — no `tomllib`, no f-string
`=`, no `match`). There is no venv, no lockfile, nothing to pip install. Keep it
that way: a new third-party import is a change to how the book is built, not a
convenience. `cover/` is the one exception — its own `uv` project, shelled out to
rather than imported, the same way `pandoc` and `typst` are.

| Tool | What needs it |
|:--|:--|
| `typst` | the three PDFs, and each EPUB's cover render |
| `pandoc` | every edition — it reads the markdown for both pipelines |
| `imagemagick` | desaturating photographs for the achromatic editions |
| `uv` | drawing the cover art (`cover/cover.py`), for every edition |
| `python3` | everything in `tools/` |

`scour` (`brew install scour`) is the one optional tool: `tools/fixsvg.py`, the
`/fix-svg` skill, shells out to it to scrub the SVG figures. No edition needs it.

`packages.typst.org` must be reachable on the first build, to fetch the
[bookly](https://github.com/maucejo/bookly) template. Cached after that.

## Commands

```sh
./build.sh          # all six, sharing one build date -- the default
./build.sh bw       # achromatic PDF
./build.sh book     # 7x10 print trim
./build.sh epub     # reflowable EPUB, color -- out/<book>.epub
./build.sh epub-bw  # reflowable EPUB, achromatic -- out/<book>-bw.epub
./build.sh md       # one markdown file + images/, color -- out/<book>.md
./build.sh all      # all six, sharing one build date
./build.sh release  # all six, gated: strict lint, tests, clean tree, ink check
./build.sh watch    # live rebuild while writing, prose included
./build.sh lint     # gating lint; takes --strict
./build.sh test     # golden files, unit asserts, Typst compile checks
./build.sh clean    # empty build/ and out/
./build.sh help     # every target
```

Trailing args pass through — `./build.sh all --force`, `./build.sh test quotes`,
`./build.sh lint --strict`. `release` takes none, deliberately.

`./build.sh help` prints the comment block at the head of the script, so the two
cannot drift. Run `test` after touching anything in `tools/`, and read
`git diff tools/tests/expected/` before believing a `--update`.

## Layout

```
ultimate-treatise.typ     book master: styles, front matter, one #include per chapter
ultimate-treatise.toml    identity: title, subtitle, author, dedication, version
cover.typ                 the cover -- print title page and EPUB cover image both
cover/                    the cover *art* -- cover.py draws it, one SVG per trim/palette
helpers.typ               variant, geometry, palette, identity; shared with chapters
chapters/*.md             the prose
chapters/images/          figures referenced from the markdown
tools/                    the build -- see tools/README.md
build/ out/               generated; gitignored
```

## Notebooks

Six sibling folders (`huck-sim`, `game-sim`, `ufa-stats`, `the-flip`,
`throw-sim`, `break-sim`) are standalone `uv` projects with a Jupyter
notebook each, producing the figures under `chapters/images/`; `cover/` is
not one (no notebook). Never hand-edit a `.ipynb`.

## Invariants

Things that will quietly produce a wrong book if broken.

- **Quotes and dashes are plain ASCII; ellipses and arrows are real characters.**
  Write `"`, `'`, `--`, `---`; Typst renders the real glyphs. Write `…`, `→`, `←`,
  never `...`, `->`, `<-`. Pasted smart quotes look identical in the source, so
  `lint` and `tools/fixquotes.py` (`/fix-quotes`) catch them, and fix the ellipses
  and arrows too. The EPUB is the one exception —
  pandoc's `smart` is on there, because an EPUB has no render stage.
- **The version lives in `ultimate-treatise.toml` and nowhere else.** Both
  pipelines read that file. A release is a one-line edit to `version` plus
  `./build.sh release`.
- **Chapter order is the run of `#include` lines in the master.** Typst cannot
  loop an include, so that list is the table of contents; three things parse it.
  A new chapter needs its `#include` added or it is written but not published —
  a lint warning, and a hard error for the EPUB and the markdown. `skip: true` says it is on purpose.
- **The book's file-name stem is `SLUG` in `tools/common.py`.** Master, TOML and
  all six outputs derive from it. `helpers.typ` holds the one copy that cannot be
  derived, since Typst's `toml()` needs a literal path, and a test checks them
  against each other.
- **Every edition must agree.** Anything the pipelines have to share belongs
  in `tools/common.py` — front matter, figure detection, attribution splitting,
  gray conversion. Detection is shared; construction stays with each builder.
- **Figures reach the book by hand.** The notebook projects export SVGs; someone
  edits and places the result under `chapters/images/`. A plot straight out of
  matplotlib is a draft of a figure, not a published one. Do not automate this.
  `/fix-svg` scrubs a figure that has already been placed — it never chooses or
  places one — and reports what its labels come to at print size. The cover is the
  one exception: `cover/cover.py` draws it and `build.sh` (`render_cover`) runs it
  fresh for every edition, because the cover has no hand-tuned content to disturb —
  only the trim and palette change, and both come from the variant being built.
- **Achromatic means achromatic.** `bw` and `bw` EPUB read a desaturated mirror of
  the images, not the images; `color` and the color EPUB read the images
  untouched, plus `tools/epub-color.css` for the handful of rules that carry the
  book's actual hue. `tools/inkcheck.py` reads the finished PDF at release time
  and fails on any non-gray ink or any image in a color space; `tools/test.py`
  reads `tools/epub.css` itself the same way, since a PDF-reading check has
  nothing to read there.

## Conventions the translator implements

Summarized here; `tools/README.md` is the reference, and is where changes to any
of this belong.

- **Front matter** — flat `key: value` between `---` fences, not real YAML. Keys:
  `title`, `numbered`, `minitoc`, `label`, `skip`, `export`. An unknown key is a
  lint failure, because the build would otherwise ignore it silently.
- **Figures** — a one-column table whose middle row is nothing but an image. The
  header is the short caption, the last row the long one.
- **Callout boxes** — a fenced code block naming `info-box` / `tip-box` /
  `warning-box` as its language. Prefer these to raw `#info-box[…]`, which loses
  footnotes and the whole EPUB box.
- **Pull quotes** — a fenced code block naming `pull-quote`: a line or two set
  large and in italics, no chrome, same fence mechanism as a callout box but not
  one of them. Sits where the fence is written; it does not float to a page of
  its own.
- **Attributed quotes** — a blockquote whose last paragraph is `--- Name`.
- **Section anchors** — a cross-reference is a plain markdown link to the target
  heading's slug: `[Huck it or work it?](#huck-or-not)` against `### Huck or not?`.
  All six readings resolve it on their own; a chapter's own title is not one (that is
  `label:`), and all four checkers fail on a target no heading answers to. An anchor
  may point into another chapter, which the PDFs, the EPUBs and the one-file markdown
  resolve and a chapter viewed alone on GitHub cannot — `lint` says so as a `cross-chapter` note that fails nothing. md2typst
  surveys every chapter before translating any, since the label a chapter has to keep
  can be justified by another chapter's prose.
- **Cross-references** — labels with a colon survive (`{#sec:zone}`), for a raw Typst
  `@sec:zone`; pandoc's auto-slugs are stripped unless something links to them, in
  which case they are namespaced per chapter, since they collide across chapters.
- **Raw Typst** — ` ```{=typst} ` fences. Chapters are `#include`d and evaluated in
  their own scope, so anything a chapter calls must be in `helpers.typ`. Raw Typst
  *fails* the EPUB build rather than vanishing from it: map it in `TYPST_TEXT`
  (`md2epub.py`) or mark it `// epub-drop-ok`.

## Known gaps

- **Lato / Lete Sans Math are not installed**, so the book uses bookly's defaults
  (New Computer Modern). To switch: `brew install --cask font-lato`, then update
  `book-fonts` in `helpers.typ` — book and cover both read it from there.
- **bookly's boxes carry hardcoded colors** from the obook theme, so a bare
  `#info-box[…]` in raw Typst puts blue on the page even in the B&W build. The
  ` ```info-box ` form spreads `box-color` from `helpers.typ` and is immune; a raw
  box has to pass `color: palette.primary` itself.
