# CLAUDE.md

The book is `chapters/*.md`. Everything else turns those files into six editions of
the same book, down three pipelines that share their sources and their metadata. This
file is what must not get broken; `tools/README.md` is the full manual for the build
and for the markdown conventions, and is where changes to either belong.

```
chapters/*.md ──pandoc──▶ AST ──transform──▶ typst ──▶ 3 PDFs
              ├─pandoc────────────────────────────────▶ 2 EPUBs
              └─text rewrite──────────────────────────▶ 1 markdown file + images/
```

## Build

```sh
brew install typst pandoc imagemagick uv     # scour is optional: tools/fixsvg.py (/fix-svg)
```

- **Python is stdlib-only, on the system `python3` (3.9).** No `tomllib`, no f-string
  `=`, no `match`; no venv, no lockfile, nothing to pip install. A new third-party
  import is a change to how the book is built, not a convenience. `cover/` is the one
  exception: two self-contained `uv` scripts that declare their dependencies in a
  header comment, shelled out to like `pandoc` and `typst`.
- `packages.typst.org` must be reachable on the first build, to fetch the
  [bookly](https://github.com/maucejo/bookly) template. Cached after that.
- `./build.sh help` lists every target (it prints the script's own header, so it
  cannot drift). With no target it builds all six. Trailing args pass through:
  `./build.sh all --force`, `./build.sh test quotes`, `./build.sh lint --strict`.
  `release` takes none, deliberately.
- Run `./build.sh test` after touching anything in `tools/`, and read
  `git diff tools/tests/expected/` before believing a `--update`.
- Project skills: `/fix-quotes`, `/fix-svg`, `/fixme-list`.

## Layout

```
ultimate-treatise.typ     book master: styles, front matter, one #include per chapter
ultimate-treatise.toml    identity: title, subtitle, author, dedication, version
helpers.typ               variant, geometry, palette, identity; shared with chapters
cover.typ                 the cover: print title page and EPUB cover image both
cover/                    the cover art: cover.py draws one SVG per trim/palette
chapters/                 the prose; chapters/images/ holds the figures
tools/                    the build
docs/  .github/           the download page, and the release workflow behind it
build/  out/              generated; gitignored
```

## Invariants

Things that will quietly produce a wrong book if broken.

- **Quotes and dashes are plain ASCII; ellipses and arrows are real characters.**
  Write `"`, `'`, `--`, `---`; Typst renders the real glyphs. Write `…`, `→`, `←`,
  never `...`, `->`, `<-`. Pasted smart quotes look identical in the source, so `lint`
  and `/fix-quotes` catch them, and fix the ellipses and arrows too. The EPUB is the
  one exception: pandoc's `smart` is on there, because an EPUB has no render stage.
- **The version lives in `ultimate-treatise.toml` and nowhere else.** Both pipelines
  read it.
- **Chapter order is the run of `#include` lines in the master.** Typst cannot loop an
  include, so that list is the table of contents, and three things parse it. A new
  chapter needs its `#include` or it is written but not published: a lint warning, and
  a hard error for the EPUB and the markdown. `skip: true` says it is on purpose.
- **The book's file-name stem is `SLUG` in `tools/common.py`.** Master, TOML and all
  six outputs derive from it. `helpers.typ` holds the one copy that cannot be derived
  (Typst's `toml()` needs a literal path); a test checks the two against each other.
- **Every edition must agree.** Anything the pipelines share belongs in
  `tools/common.py`: front matter, figure detection, attribution splitting, gray
  conversion. Detection is shared; construction stays with each builder.
- **Figures reach the book by hand.** The notebooks export SVGs; someone edits and
  places the result under `chapters/images/`. A plot straight out of matplotlib is a
  draft of a figure, not a published one. Do not automate this. `/fix-svg` scrubs a
  figure that has already been placed (it never chooses or places one) and reports what
  its labels come to at print size. The cover is the one exception: `build.sh` runs
  `cover/cover.py` fresh for every edition, since the cover has no hand-tuned content
  to disturb, and only the trim and palette change.
- **Achromatic means achromatic.** The `bw` PDF and `bw` EPUB read a desaturated mirror
  of the images, not the images. `color` and the color EPUB read them untouched, plus
  `tools/epub-color.css` for the few rules that carry the book's hue. `tools/inkcheck.py`
  reads the finished `bw` PDF at release time and fails on any non-gray ink or any image
  in a color space; `tools/test.py` reads `tools/epub.css` the same way, since a
  PDF-reading check has nothing to read there.

## Markdown conventions

Each is a few lines here and a section in `tools/README.md`.

- **Front matter** is flat `key: value` between `---` fences, not real YAML. Keys:
  `title`, `numbered`, `minitoc`, `label`, `skip`, `export`. An unknown key fails lint,
  because the build would otherwise ignore it silently.
- **Figures**: a one-column table whose middle row is nothing but an image. The header
  is the short caption, the last row the long one.
- **Callout boxes**: a fenced code block naming `info-box`, `tip-box` or `warning-box`
  as its language. Prefer these to a raw `#info-box[…]`, which loses footnotes and the
  whole EPUB box.
- **Pull quotes**: a fence naming `pull-quote`. Same mechanism as a callout, but not
  one; it sits where it is written.
- **Attributed quotes**: a blockquote whose last paragraph is `--- Name`.
- **Section anchors**: a cross-reference is a plain markdown link to the target
  heading's slug, `[Huck it or work it?](#huck-or-not)` against `### Huck or not?`.
  A chapter's own title is not a target (that is `label:`), and the checkers fail on a
  target no heading answers to. An anchor may point into another chapter, which every
  edition resolves but a chapter viewed alone on GitHub cannot; `lint` notes that as
  `cross-chapter` and fails nothing.
- **Explicit labels** with a colon survive (`{#sec:zone}`), for a raw Typst
  `@sec:zone`. Pandoc's auto-slugs are stripped unless something links to them, and
  then they are namespaced per chapter, since they collide across chapters.
- **Raw Typst** goes in ` ```{=typst} ` fences. Chapters are `#include`d and evaluated
  in their own scope, so anything a chapter calls must be in `helpers.typ`. Raw Typst
  *fails* the EPUB build rather than vanishing from it: map it in `TYPST_TEXT`
  (`md2epub.py`) or mark it `// epub-drop-ok`.

## Releasing, and the download page

- **A release is a bump of `version` in `ultimate-treatise.toml`**, pushed to `main`.
  `.github/workflows/release.yml` runs `./build.sh release` and publishes four files
  (`ultimate-treatise-vX.Y.pdf`, `-bw-vX.Y.pdf`, and the same two as `.epub`). To
  publish by hand, or retry, run the workflow from the Actions tab. The bot then commits
  to `main`, so `git pull` before your next commit.
- **The gate is the point.** `release` runs strict lint, the tests, a rebuild from an
  empty `build/`, and the ink check. Any `fixme` left in `chapters/` fails it
  (`/fixme-list` finds them), as does any other lint warning.
- **`docs/` is a static page** served by GitHub Pages from `main` and `/docs`: no
  Jekyll, no build step. It has two download buttons (color PDF, color EPUB), each
  linking straight to its release file.
- **The workflow edits `docs/index.html` by `sed`** (`.github/scripts/pagelinks.sh`), so
  keep each download link on one line with `href` before `data-asset`, every version in
  a span with a `data-version` attribute, and each file size in a span with
  `data-size="pdf"` or `"epub"`. The script fails the run if it can't find them. Don't
  write those spans' tags in a comment; they would be rewritten too.
- **The same script retargets the `README.md` download links.** Keep all four as plain
  markdown links to `…/releases/download/vX.Y/ultimate-treatise[-bw]-vX.Y.pdf|epub`;
  each keeps its own variant, and only the version changes. The run fails if one is
  missing or still names another version. The bot commits `README.md` and
  `docs/index.html` together.
- **`docs/cover.svg` is the cover art with no text**, made by hand with
  `cd cover && uv run cover.py --art --output ../docs/cover.svg` and committed. The page
  draws it as a CSS mask in the text color. The release does not regenerate it: `SEED`
  is fixed, so it changes only when the mesh does.
- Fonts on the page (Playfair Display, Geist) come from Google Fonts by link; nothing
  is vendored.

## Notebooks

`huck-sim`, `game-sim`, `ufa-stats`, `the-flip`, `throw-sim` and `break-sim` each hold a
Jupyter notebook that produces draft figures. Only the `.ipynb` is shared: the root
`.gitignore` ignores everything else in those folders (their `pyproject.toml`,
`uv.lock`, READMEs, exported SVGs), which stays local. Files tracked before that rule
(`ufa-stats/ufa_data.py` and `data/`) stay tracked. Never hand-edit a `.ipynb`.

## Known gaps

- **Lato / Lete Sans Math are not installed**, so the book uses bookly's defaults (New
  Computer Modern). To switch: `brew install --cask font-lato`, then update `book-fonts`
  in `helpers.typ`; book and cover both read it from there.
- **bookly's boxes carry hardcoded colors** from the obook theme, so a bare
  `#info-box[…]` in raw Typst puts blue on the page even in the `bw` build. The
  ` ```info-box ` form spreads `box-color` from `helpers.typ` and is immune; a raw box
  has to pass `color: palette.primary` itself.
