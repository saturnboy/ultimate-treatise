# `tools/`

The build. `../README.md` covers the book, its dependencies and its outputs; this
file covers how the markdown becomes them, and the conventions the prose is
written in.

| Tool | What it is |
|:--|:--|
| **`common.py`** | what both builders need: pandoc, the book's metadata, front matter, image desaturation, the master's chapter list, and the conventions the two editions must agree about. |
| **`md2typst.py`** | the Markdown → Typst translator, the only thing standing between `chapters/*.md` and a compiled book. `build.sh` calls it as its first step. |
| **`md2epub.py`** | the Markdown → EPUB builder. Same sources, no Typst; `--variant color` or `bw`, same split as the PDFs. |
| **`md2md.py`** | the Markdown → Markdown builder: every chapter in book order as one `.md` plus an `images/` folder. No pandoc, no Typst, no achromatic variant. |
| **`grayimages.py`** | mirrors `chapters/images/` into `build/images-bw/`, desaturated, for the achromatic PDF. |
| **`inkcheck.py`** | reads a finished PDF and fails on any ink that is not gray. The release gate's last word. |
| **`lint.py`** | checks the markdown for mistakes that are invisible in the source. Run on every build, advisory; `./build.sh lint` gates. |
| **`fixquotes.py`** | folds curly quotes back to ASCII. Also the engine behind the `/fix-quotes` skill and one of lint's checks. |
| **`fixsvg.py`** | scrubs the SVG figures with `scour`, and refuses any scrub that costs the book something. The `/fix-svg` skill. |
| **`test.py`** | the tests: unit asserts, golden files, a Typst compile check, and the per-variant image mapping. `./build.sh test`. |

Stdlib-only Python 3, so there is no venv, no lockfile, and nothing to install
beyond `pandoc`, `typst` and `imagemagick` themselves — and `scour`, which only
`fixsvg.py` shells out to and which no edition needs to build.

---

# Writing conventions

Everything in this section is something the translator implements, which is why it
is documented next to it rather than in the book's README.

## Front matter

Flat `key: value` pairs between `---` fences — deliberately *not* real YAML, which
keeps PyYAML off the dependency list. Values `true/yes/on/1` and `false/no/off/0`
become booleans; everything else stays a string. A line without a `:` is an error
rather than a silent skip. Every key is optional:

```yaml
---
title: Introduction     # heading text; defaults to the leading `# H1`
numbered: false         # unnumbered chapter (wraps in bookly's #chapter-nonum)
minitoc: true           # per-chapter table of contents after the heading
label: ch:intro         # attach <ch:intro> for cross-references
skip: true              # leave this file out of the book
export: book-praise     # bind the content to a name for the master to place,
                        # instead of laying it out as a chapter
---
```

| Key | Type | Effect |
|:--|:--|:--|
| `title` | string | Heading text. Defaults to the leading `# H1` of the file. |
| `numbered` | bool | `false` wraps the chapter in bookly's `#chapter-nonum`, so the heading, figures and equations are unnumbered. Use for a preface. |
| `minitoc` | bool | `true` emits `#minitoc` and a `#pagebreak()` right after the chapter heading. |
| `label` | string | Attaches `<value>` to the chapter heading, for `@ch:intro`-style references. |
| `skip` | bool | `true` excludes the file from both editions. An empty stub `.typ` is written in its place, because the master's `#include` still has to resolve — with no file the build dies, and with a leftover file from an earlier run it silently ships the old text. It is also how you tell the build that a chapter is deliberately not in the book yet. |
| `export` | string | Binds the file's content to `#let <value> = […]` instead of laying it out as a chapter, for a front-matter page the master places itself. The value has to be a Typst identifier; hyphens are fine. `title`, `numbered`, `minitoc` and `label` have nothing to do in such a file. |

Front matter never reaches pandoc in either pipeline, and that matters more than it
sounds: pandoc reads a leading `---` block as real YAML metadata, and in-document
metadata *overrides* `--metadata-file`, so a chapter with `title:` in it would
quietly retitle the whole EPUB.

## Typography

Write ASCII for quotes and dashes — `"`, `'`, `--`, `---` — and Typst produces curly
quotes, en dash and em dash at render time. Write the real character for an ellipsis
(`…`) and the arrows (`→`, `←`): `/fix-quotes` turns a typed `...`, `->` or `<-` into
them. Non-ASCII characters pass through untouched when you mean them: café, 40°, ©,
½, α. The one case nothing can
infer is a leading apostrophe, so the translator resolves years (`'90s`) and common
elisions (`'em`, `'til`, `'n'`, `'round`, …) to `’` for you.

## Figures

A figure is written as a one-column table, so that it still reads as a figure in
plain markdown — a viewer draws the header as a title, the image beneath it, and
the last row as the caption:

```markdown
| Always call "same"                                |
|:---------------------------------------------------|
| ![](images/p_same_vs_bias.svg)                    |
| Calling "same" is always in your favor. ...       |
```

Left-aligned (`:---`), not centered, matching the built editions' own caption
alignment — but only as a courtesy to a plain-markdown reader (GitHub, an
editor preview): the column's alignment marker is parsed and then never read
again. `figure_parts` (common.py) counts columns, not their alignment, so both
builders lay the figure out themselves regardless of what the source table says.

The header becomes the short caption: a bold title above the long caption under
the figure, and the title alone in `#listoffigures` (`fig-caption`, helpers.typ
— bookly's own `ls-caption` shows only the long one under the figure, which
this book's figures do not use for exactly that reason). Ordinary one-column
tables are left alone — the shape only counts as a figure when one of its rows
holds nothing but an image. Width is 90% of the measure by default; override
one figure with `{width=40%}` on its image.

The label comes from a deliberate `{#fig:name}` if there is one, and otherwise from
the image's file stem, which is why two figures built from one image file collide
(lint's `dup-label`).

Relative image paths are rewritten to root-relative (`images/x.svg` →
`/chapters/images/x.svg`) so they resolve from `build/` as well as `chapters/`. A
raw Typst fence has to write that root-relative form itself — nothing rewrites paths
inside a raw block.

## Attributed quotations

Markdown has no syntax for the source of a quotation, so a last paragraph that is a
dash and a name is treated as one:

```markdown
> All warfare is based on deception.
>
> --- Sun Tzu, *The Art of War*
```

It comes out of the quotation and is set flush right beneath it in both editions,
instead of running on as another line of the quote. Write the dash as `---` or `--`;
a real em or en dash is accepted too. It has to stand alone, so `-- 20 yards` still
opens an ordinary paragraph, and a blockquote with no quotation above the dash is
left alone.

## Callout boxes

A fenced code block whose language is `info-box`, `tip-box`, or `warning-box`
becomes one of bookly's boxes:

````markdown
```info-box
Prose, with *emphasis* and a footnote[^n] — this is still markdown, read a
second time, so everything behaves as it does anywhere else.

[^n]: the note
```
````

A code fence rather than a `::: info-box ... :::` div: the fence is CommonMark,
so GitHub renders it, and unlike a div it leaves no stray `:::` lines in that
reading — the trade is that GitHub shows the box's own prose as a plain,
unformatted code block, since a fence exists to be shown verbatim. The PDF and
the EPUB do not pay that price: both come from this translator, which reads the
fence's text as markdown a second time rather than leaving it opaque.

Prefer this to writing `#info-box[…]` in a raw Typst fence. Pandoc never parses
the markdown inside a raw block, so a `[^n]` there reaches Typst as literal text
and its definition is dropped as unused — and the EPUB, which has no use for raw
Typst, loses the whole box.

## Pull quotes

A fenced code block whose language is `pull-quote` becomes a line or two of
prose pulled out and set large and in italics, centered, with no border, fill,
or icon:

````markdown
```pull-quote
"...simply choose the option that maximizes goals."
```
````

Same fence-and-reread mechanism as a callout box (`PULL_QUOTE_CLASS` in
`common.py`, `#pull-quote` in `helpers.typ`, `.pull-quote` in `epub.css`), but
it is not one of the boxes: no chrome to color or override for the B&W
edition, and it sits at whatever point in the chapter's prose the fence
occupies — it does not float to a different page, and there is no page-count
budget to keep it off, so use it sparingly.

## Section anchors

A cross-reference from one part of the book to another is an ordinary markdown link
to the target heading's slug:

```markdown
- [Huck it or work it?](#huck-or-not) -> Huck more (usually)

### Huck or not?
```

Nothing else is needed, and nothing appears in the prose that a reader has to look
past. It works in all four readings because each one already knows how to slug a
heading: GitHub resolves `#huck-or-not` in the repo, pandoc slugs the heading the
same way for the EPUB and resolves the link across the split files itself, and
md2typst turns the pair into a Typst label and a `#link()` to it.

The slug is the heading text, lower-cased, punctuation dropped, spaces hyphenated —
`### Huck or not?` is `#huck-or-not`. Three things follow from the four readings
having to agree, and each one is checked rather than trusted:

- **An anchor may cross a chapter, and GitHub is the one reading that cannot follow
  it.** Every chapter is `#include`d into one master document, so a Typst label is in
  scope wherever it was written, and the EPUB is one pandoc document for the same
  reason. GitHub's `#anchor` is page-local: from `3-offense.md` it looks for a heading
  in `3-offense.md` and finds nothing. So a crossing link is a deliberate trade — it
  works in all three PDFs and in the EPUB, and does nothing in the repo — and `lint`
  reports it as a `cross-chapter` **note**, which no run fails on, not even
  `--strict`. Keep them few, and prefer a local target when the prose allows one.
- **A chapter's own title is not an anchor.** That heading is rebuilt from the front
  matter, so use `label: ch:name` and an `@ch:name` reference in a raw Typst span.
  This is true of another chapter's title as well: the survey below indexes level-2
  and deeper only, so a link to a chapter title is dead wherever it is written.
- **Keep a linked heading to plain words.** Pandoc's slug and GitHub's agree on
  ordinary prose and part company over a `--`, a period or a leading digit. `lint`
  checks GitHub's reading, the two builders check pandoc's, so a heading in that
  divergent class fails one of the three loudly instead of linking in some editions
  and not others.
- **A slug two chapters answer to is ambiguous, and stops the build** — but only for a
  link from outside both of them. Two chapters may each have a "Catching" section, and
  each one's own prose reaches its own; it is the third chapter linking by slug alone
  that md2typst refuses to guess at. Give one of them a `{#sec:name}` label.

In the PDF the reference takes the palette's `primary`, the same as a URL — a `show
link` rule in the master, because bookly's own colors a string destination and leaves
a label alone. The EPUB does it in `epub.css`, in gray.

### Surveying the book first

A chapter cannot know on its own that another one points at one of its headings — and
it has to know, because md2typst drops the slug of every heading nothing links to. So
`md2typst.survey_book()` reads every chapter before translating any of them, and
`common.book_anchors()` returns the three edges that follow from one link crossing a
file boundary:

| | |
|:--|:--|
| `owners` | `{slug: [path, ...]}` — every level-2+ heading in the book |
| `inbound` | `{path: {slug}}` — slugs *another* chapter links to, so the labels this one has to keep though its own prose points at none of them |
| `linkers` | `{path: {path}}` — the reverse edge, which is what makes a chapter stale when the chapter linking into it changes |

That last one matters more than it looks: the label in `4-defense.typ` exists because
of a line in `3-offense.md`, so editing the link has to rewrite the *target's* file.
`linkers` is why `convert()` treats those chapters as dependencies alongside
`md2typst.py`, `common.py` and `helpers.typ`.

The survey reads the markdown as text rather than through pandoc. Nine pandoc passes
to translate the one chapter that changed would cost more than the rest of the build,
and `./build.sh watch` re-runs the whole thing every second. It is the same reading
`lint` does, which is the point: `common.py` owns the regexes, GitHub's slug rule and
the survey, so the checker and the translator cannot drift about what a heading is. A
`skip: true` chapter is left out — the master includes an empty stub for one, so a
heading in it is not in the book and an anchor into it is as dead as a typo.

## Explicit labels

Pandoc slugs every heading by default, and those slugs are global in Typst, so they
collide across chapters (`<code>`, `<table>`) and the translator strips the ones
nothing links to. A slug that *is* linked to is kept and namespaced with its chapter:
`<3-offense:huck-or-not>`.

Labels containing a colon are kept as deliberate, because that is something the
author wrote: `## Zone defense {#sec:zone}`, referenced with `` `@sec:zone`{=typst} ``.
Those are global on purpose — they are how a raw Typst span reaches a heading — and
they do not mix with the anchor form, since the braces are literal text in the plain
markdown reading.

## Escape hatch to raw Typst

Anything bookly can do is reachable from a fenced block, which is how you get
subfigures and sidenotes -- or a figure's two captions, the same way the
one-column-table convention itself does it (`fig-caption`, helpers.typ):

````markdown
```{=typst}
#figure(
  image("/chapters/images/field.svg", width: 70%),
  caption: [#fig-caption([The long caption.], [Short one for the figure list.])],
) <fig:field>
```
````

A plain ` ```typst ` fence is displayed as source code instead of executed. Inline,
use `` `#emph[like this]`{=typst} ``.

Three things to know:

- **Scope.** A generated chapter is `#include`d, which means it is evaluated in
  **its own scope**: it can see bookly's helpers and everything in `helpers.typ`,
  but nothing defined in `ultimate-treatise.typ`. Put anything a chapter should be
  able to call in `helpers.typ` — that is where the `#latex` wordmark lives, though
  prose reaches it without the escape hatch: plain "LaTeX", spelled correctly, is
  rewritten to `#latex` automatically (`expand_str` in `md2typst.py`). The raw
  span, `` `#latex`{=typst} ``, still works, for whatever the automatic rewrite
  does not cover.
- **The EPUB.** Raw Typst means nothing to the EPUB, so a snippet that would be
  dropped **fails the EPUB build** rather than vanishing from it. Either map it to a
  plain-text stand-in in `TYPST_TEXT` (`md2epub.py`), the way `#latex` → "LaTeX"
  works for the raw span, or mark it print-only with a `// epub-drop-ok` comment
  inside the snippet. A plain "LaTeX" in prose needs neither: it never becomes raw
  Typst on this side, so it reaches the EPUB as the word it already is.
- **Set and show rules on images.** `helpers.typ` shadows `image` with a
  per-variant wrapper (see `grayimages.py` below), so a set or show rule has to name
  the element itself: `#set std.image(width: 90%)`. Typst says so plainly if you
  forget.

---

# `common.py`

The two builders read the same markdown and disagree only about what they write.
Everything they have to *agree* about lives here, because the two things this
repository cannot afford are a convention that means one thing in the PDF and
another in the EPUB, and a fact about the book that is stored twice.

- **Plumbing** — the pandoc wrapper (it was duplicated verbatim) and `show()`.
- **Names** — `SLUG` is the book's file-name stem, written down once: the master,
  the identity file and every output are derived from it, and `build.sh` asks Python
  for it rather than restating it. `helpers.typ` holds the one copy that cannot be
  derived, because Typst's `toml()` needs a literal path; `test.py` checks the two
  against each other, and both against the book's title, so a book retitled in the
  TOML and not on disk is a failing test rather than a stray `out/old-name.pdf`.
  Renaming the book is that constant plus `git mv`.
- **Metadata** — `book_meta()` reads `ultimate-treatise.toml`, which Typst reads
  too, on the same terms: flat `key = "value"` only, because the system python is
  3.9 and has no `tomllib`. Unknown keys, unquoted values, TOML tables and missing
  keys are all errors, since a half-understood identity file is how the two editions
  would drift apart. It is the reason the EPUB build no longer scrapes `#let`
  strings out of the Typst master.
- **The master's chapter list** — `master_includes()`, `master_imports()` and
  `chapter_stem()`. The book's table of contents is that run of `#include` lines,
  and three things read it, so one pattern is what keeps them agreeing. Leading
  whitespace is allowed deliberately: the includes may be indented under a
  `#part(...)`, and an anchored pattern used to drop those chapters out of the EPUB
  with nothing said.
- **Front matter** — `parse_front_matter()`, which *both* builders must call.
- **Images** — `grayscale_svg()`, `gray_embedded_rasters()`, `gray_raster()` and
  `gray_copy()`, because the `bw` PDF and the `bw` EPUB have to mean the same
  thing by "gray".
- **Conventions** — `figure_parts()`, `split_attribution()`, `box_class()` (with
  `BOX_CLASSES`), `is_pull_quote()` (with `PULL_QUOTE_CLASS`), and `anchor_map()`
  with the `check_anchors()` both builders gate on.

The conventions are split so that only *detection* is shared and construction stays
with each builder: `figure_parts` finds the image and the captions, then the Typst
side builds a `#figure(...)` and the EPUB side builds a pandoc `Figure`. Sharing the
detection is what stops the two editions disagreeing about which tables are figures;
sharing the construction would be nonsense.

Section anchors are the one convention where a *check* is shared too, because the
question is the same in both editions and the answer has to be: does this link point
at a heading that exists? A dead `#target` is invisible in the markdown, ships as a
dead href in the EPUB, and in the PDF it is a Typst label error a hundred lines from
the prose that caused it. `check_anchors()` takes the scope it is resolving
against — the chapter for print, the whole book for the EPUB, which pandoc assembles
as one document — and fails the build with the near misses named.

---

# `md2typst.py`

## What it does

Converts every `chapters/**/*.md` into a matching `build/chapters/**/*.typ`,
mirroring the directory tree and replacing the `.md` suffix with `.typ`.

Pandoc runs **twice** per file, with the AST transformed in Python in between:

```
markdown ──pandoc──▶ JSON AST ──transform_ast()──▶ JSON AST ──pandoc──▶ typst
```

The round trip is the whole design. Everything valuable this tool does needs to know
*what a piece of text is*, not just what characters it contains — and that
information exists only in the AST. Post-processing the finished `.typ` with regexes
would require parsing Typst to tell prose from code, math and raw blocks.

## Usage

```sh
tools/md2typst.py                          # convert whatever changed
tools/md2typst.py --force                  # convert everything, ignore mtimes
tools/md2typst.py --clean                  # delete the output dir first
tools/md2typst.py --include-skipped        # also convert `skip: true` files
tools/md2typst.py chapters/intro.md        # convert only these files
```

| Flag | Effect |
|:--|:--|
| *(none)* | Converts a file only if its `.md` is newer than its `.typ`. Also rebuilds everything when `md2typst.py`, `common.py` or `helpers.typ` changed, since all three shape every output. The master does not, and is not checked: nothing in a generated chapter is read from it. |
| `--force` | Skips the staleness check entirely. |
| `--quiet` | Reports only the files it rewrote. `./build.sh watch` re-runs the translator every second, and this is what keeps it silent until prose actually changes. |
| `--clean` | Removes the output dir before converting, for when a rename left an orphan `.typ` behind. |
| `--include-skipped` | Converts files whose front matter says `skip: true`. |
| `sources...` | Positional `.md` paths. Must be inside `chapters/`. |

Output is one line per file:

```
  ok chapters/intro.md -> build/chapters/intro.typ
skip chapters/draft-later.md -- empty stub written
FAIL chapters/broken.md: front matter line is not `key: value`: 'oops'
```

Exit status is `0` on success, `1` if any file failed. Failures are reported per
file and do not stop the run, so one bad chapter does not hide the rest.

## The six transforms, and why each earns its place

**1. Typography — the reason the AST round trip exists.**

The markdown writes quotes and dashes in ASCII so they stay diffable and free of
invisible characters. Typst then produces the real glyphs. (An ellipsis and the
arrows are the exception: they are written as the real character, `…` `→` `←`.) Pandoc's own `smart` extension is
turned **off** (`markdown-smart`) because it actively makes this worse: it parses
`the '90s, rock 'n roll` into a bogus quoted span, and normalizes its own curly
quotes back to ASCII on output anyway.

Two problems remain, and both are fixed here:

- Pandoc's Typst writer *escapes* quotes and dashes in prose, emitting `\"` and
  `-\-`. Escaped characters are literal, which defeats exactly the conversion we
  want. So they are re-emitted as `RawInline` nodes, which pass through unescaped
  for Typst to interpret.
- A leading apostrophe (`'90s`, `'em`, `rock 'n' roll`) is genuinely ambiguous with
  an opening single quote, and Typst guesses wrong: ‘90s. So years and a list of
  common elisions are resolved to `’` directly. Only the *leading* one needs help —
  Typst already gets `don't` → don’t and `players'` → players’.

This is the transform that cannot be done with regexes. Given one line of markdown:

```markdown
| `the '90s` | the '90s |
```

the output is `the '90s` in the left cell and *the ’90s* in the right one. Correct,
because pandoc hands over the first as a `Code` node and the second as `Str`.
Verbatim content — code spans, code blocks, math, raw blocks — stores its text as
plain JSON strings rather than `Str` nodes, so it is *structurally* unreachable by
this rewrite. That safety is free; a text-level pass would have to earn it by
parsing Typst.

The same `Str`-level pass also catches a plain "LaTeX" and rewrites it to
`#latex`, the hand-built wordmark `helpers.typ` defines (`expand_str`, which
wraps `typography` rather than replacing it). Word-bounded and case-exact, so
"latex" the rubber and a compound like "LaTeXish" are left as prose; a `LaTeX`
already inside a code span is untouched for the same structural reason the
quotes are.

**2. Heading labels, and the section anchors that keep some of them.**

Pandoc slugs every heading, so `## Code` becomes `<code>` and `## Tables` becomes
`<table>`. Those are Typst labels, they are global, and they collide the moment two
chapters both have a "Code" section — which then breaks or silently misdirects every
`@ref`. So slugs are dropped, and an identifier containing `:` is kept, because that
is something the author wrote deliberately.

Which is also how a section anchor survives. `resolve_anchors()` runs as its own pass
*before* `transform_ast`, over the same AST: it collects what the chapter links to,
fails the build on a target no heading answers to, and namespaces the slugs that are
left with the chapter they came from — `huck-or-not` becomes `3-offense:huck-or-not`,
on the heading and in the link both. That cannot collide with another chapter's, it
cannot collide with a deliberate `{#sec:foo}`, and because it now contains a colon it
survives the rule above without that rule having to learn about anchors at all.

It is a separate pass because it rewrites *identifiers*, not nodes: two strings per
node and the tree's shape untouched, which is what `common.walk` is for.
`transform_ast` rebuilds, because a `Str` can expand into several nodes and a callout
`Div` into blocks around its content.

**3. Image paths.**

Generated `.typ` files live in `build/chapters/`, not next to the markdown, so a
path relative to the source would dangle. `images/field.svg` in `chapters/foo.md` is
rewritten to `/chapters/images/field.svg` — root-relative, which Typst resolves from
`--root`, and which is therefore independent of where the generated file sits.
External URLs, `data:` URIs and already-absolute paths are left alone.

Doing this on the AST means only real `Image` nodes are touched. A regex over
`image("…")` would also corrupt a code listing that *displays* an `image()` call.

Which *file* that path resolves to is a separate question, answered at compile time
rather than here — see `grayimages.py`.

**4. Callout boxes.**

A fenced code block whose language is one of `BOX_CLASSES` (`common.py`) has its
text read as markdown a second time -- a fence's content is otherwise opaque,
verbatim text, not blocks -- and the result becomes the matching bookly call,
with those blocks translated normally in between:

```typst
#info-box(..box-color)[
Prose, with a footnote.#footnote[the note]
]
```

`..box-color` spreads a dict from `helpers.typ`: empty for the color editions, so
each box keeps the hue bookly gives it, and a `color:` override for the B&W one,
whose boxes would otherwise come out blue regardless of the palette. A fenced
code block naming any other language is left as Typst's own ` ```lang ` code
block, unchanged.

**5. Pull quotes.**

A fenced code block naming `PULL_QUOTE_CLASS` (`common.py`) goes through the same
reread as a box, but becomes `#pull-quote[...]` instead -- no `..box-color`, since
there is no color to override:

```typst
#pull-quote[
"...simply choose the option that maximizes goals."
]
```

`pull_quote_from_codeblock()` is a sibling of `box_from_codeblock()`, not a branch
inside it: a pull quote is not a callout, and the two builders share nothing past
"reread this fence's text as markdown."

**6. Attributed quotes.**

A blockquote whose last paragraph is a dash and a name is split in two:

```typst
#quote(block: true, attribution: [Dana Iyer, captain, Portland Squall])[We read the zone chapter at halftime and broke the press.]
```

That is what lets `ultimate-treatise.typ` set the source apart from the quotation —
flush right beneath it — rather than running it on as body text. A one-paragraph
quote is emitted on a single line, deliberately: `it.body` is what the
advance-praise page wraps in quotation marks, and a newline between the brackets
would print as a space inside them.

`split_attribution()` is shared with `md2epub.py`, which has to find the same line
in the same place — the EPUB has no attribution slot either, so the source becomes a
`<div class="quote-source">` inside the `<blockquote>`.

**7. Chapter assembly.**

Pandoc knows nothing about bookly, so the wrapper is added here: the
`#import "/helpers.typ": *` line, the chapter heading with its optional label,
`#minitoc`, and the `#chapter-nonum[…]` wrapper.

A file with `export: <name>` gets none of that furniture; its content is bound to
the name instead, for a page the master arranges itself. With nothing to bind, the
output is exactly `#let name = []`, so the master's `#if book-praise != []` guard
drops the page: whitespace between the brackets would be a parbreak, not empty
content.

That one import line matters and is easy to overlook: a Typst file pulled in with
`#include` is evaluated in **its own scope** and does *not* inherit the master's
imports. Without it, `#minitoc`, `#ls-caption` and `#subfigure` are undefined. One
line is enough because `helpers.typ` imports bookly itself and Typst re-exports what
a module imported with `*` — which is also why the bookly version appears in exactly
one file.

## Adding another transform

Add a branch to `transform_ast()`, keyed on the node's `t` field. Recursion is
generic for anything not named explicitly, so unhandled node types pass through
untouched. `Str` is the one node that can expand into several, so its splice is
handled at the list level rather than in the node branch.

`pandoc --to=json <file.md> | python3 -m json.tool` is the fastest way to see what
you are working with.

---

# `md2epub.py`

The print editions go through Typst; this one does not. Pandoc reads the same
chapters and writes EPUB directly.

```sh
tools/md2epub.py                                   # -> out/ultimate-treatise.epub
tools/md2epub.py --variant bw                       # -> out/ultimate-treatise-bw.epub
tools/md2epub.py --date 2026-08-19 --cover build/cover/epub-cover-color.png --output /tmp/x.epub
```

What it fixes up in between:

- **Figures.** The one-column table convention has to come out as a real
  `<figure>`/`<figcaption>`, not an HTML table. Detection is `common.figure_parts`,
  shared with the Typst path, so the two editions cannot disagree about which tables
  are figures. The short caption reaches its own slot on the Figure node, where
  pandoc's EPUB writer has no template for it and drops it silently -- so it is
  folded into the visible caption too, bold above the long one, same as the Typst
  side's `fig-caption` fixes the same gap in bookly's own caption. The long one
  doubles as the image's alt text, which is what a screen reader announces.
- **Quotations.** An attributed source becomes a `<div class="quote-source">` inside
  the `<blockquote>`, this edition's answer to Typst's `attribution:`.
- **Callout boxes.** A fenced code block naming one of `common.BOX_CLASSES` is read
  as markdown a second time -- pandoc's own answer to a CodeBlock is `<pre><code>`,
  verbatim and unstyled, the opposite of a callout -- and the result becomes a
  `<div class="info-box">` (etc.), which `epub.css` draws. Detection is shared
  with the Typst path (`common.box_class`); each side builds its own wrapper.
- **Pull quotes.** The same fence-and-reread as a callout box, but for
  `common.PULL_QUOTE_CLASS`, and there is only one wrapper to build: a
  `<div class="pull-quote">`, since the Typst and EPUB sides have nothing to
  disagree about past which class name goes in it.
- **Section anchors.** Nothing to fix: every chapter is in one pandoc document, so the
  writer resolves `#huck-or-not` to `ch005.xhtml#huck-or-not` by itself — across
  chapters as readily as within one, which is why `common.check_anchors` is called with
  the *book* as its scope here, and with the chapter plus md2typst's survey of the
  others in print. What pandoc will not do is complain about a target nothing answers
  to, and a tap on a dead link does nothing at all, so that fails the build.
- **Color.** Two editions, `--variant color` (the default) and `--variant bw`, the
  same split as the PDFs. `bw` runs every image through `common.gray_copy` and ships
  `epub.css` alone, which is grays only; `color` copies images through untouched and
  appends `epub-color.css`, which restates the handful of rules that need the book's
  actual hue instead of a gray. `variant` is threaded through `transform()`,
  `figure_from_table()` and `prepare_image()` rather than read from a global, so a
  test can call either path directly.
- **Chapter order.** From the master's `#include` lines, so the EPUB and the PDF read
  in the same sequence even when file names sort differently. A chapter the master
  never includes *or imports* stops the build: it is written and not published, and
  neither edition would otherwise have said so. `skip: true` is the way to say that
  is deliberate, and it leaves the chapter out here rather than stubbing it.
- **Front matter.** The advance-praise page from `chapters/book-praise.md` and the
  dedication from `chapters/dedication.md` — the same two files the print editions
  set those pages from. Each gets a level-1 header so `--split-level=1` gives it
  its own file; the praise page's header carries real text, the dedication's is
  empty and hidden by the stylesheet.
- **Identity.** `dc:identifier` is `book_id()`: kebab-case title and author, with a
  quoted nickname dropped, and no version in it. Left to itself pandoc invents a
  fresh `urn:uuid` per build, which makes every rebuild a *different book* to
  anything that reads that field — a reader will not replace v0.1 with v0.2, and a
  library shelves both. The `bw` edition's identifier gets its own `-bw` suffix on
  top of `book_id()`, for the same reason in the other direction: without it, a
  reader's library would treat the two variants as the same book and keep only one.
- **Cover.** `--cover` is passed through as `--epub-cover-image`. `build.sh` renders
  `cover.typ` at 300 ppi, once per variant, and hands over the matching one, so the
  shelf tile for `--variant bw` is the same art the `bw` PDF's title page uses. A
  path that was given and is not there is an error; a coverless EPUB is a blank
  tile, which is exactly the thing nobody notices.
- **Styling.** `epub.css` holds this edition's rules and is **appended to** pandoc's
  default `epub.css`, not passed as a replacement: `--css` on its own would drop the
  baseline typography for lists, code, tables and headings. Only differences from the
  default belong in that file, and only grays — `epub-color.css` is appended after it,
  last of all, for `--variant color` alone; see that file for the few rules it
  restates and why. `tools/test.py` checks both files' colors, so a color pasted into
  the wrong one fails the build rather than a screen.
- **Typography.** The one deliberate difference between the pipelines: pandoc's
  `smart` extension is **on** here, because there is no render stage to curl quotes.
- **Media names.** A copied image mirrors its path under `chapters/` rather than
  taking its bare file name, so two images called `x.svg` in different folders cannot
  land on the same file. A genuine collision is reported, not resolved.

---

# `md2md.py`

The chapters already are markdown, so this edition republishes them rather than
rendering them: one file, `out/ultimate-treatise.md`, and the figures beside it in
`out/images/`.

```sh
tools/md2md.py                              # -> out/ultimate-treatise.md, out/images/
tools/md2md.py --output somewhere/book.md   # images/ lands beside it
```

`./build.sh md` runs it, and `all` and `release` include it. Full color only: the
images are copied untouched, and there is no achromatic markdown. It reads text and
writes text — no pandoc, no Typst, nothing to install — and `build.sh` gives it no
cover, since a markdown file has none.

- **Order and titles.** The file opens `# Ultimate Treatise`, then the subtitle,
  byline and version, and has no table of contents. After that: Praise, Dedication,
  the chapters in the master's order (`common.chapter_order()`, the same list the
  EPUB reads, `skip: true` honored), Recommended Reading, Acknowledgements, and the
  author page. The pages and their titles come from `common.PAGE_TITLES`, so all
  five other editions and this one call them the same thing.
- **Headings** move down one level so the book's title is the only `# `. A trailing
  attribute (`{#sec:zone}`) is dropped.
- **Boxes and pull quotes.** The fenced forms (see *Callout boxes*, *Pull quotes*)
  have no meaning to a markdown viewer, which would show them as code. A box becomes
  a GitHub alert (`> [!NOTE]`, `[!TIP]`, `[!WARNING]`), a pull quote a blockquote.
  A footnote defined inside a box is moved out below it.
- **Definition lists** (`Term` over `: text`) are pandoc's, and GFM would run them
  into one paragraph; each becomes `- **Term** - text`.
- **Raw Typst** fails this build just as it fails the EPUB's, unless the fence is
  marked `// epub-drop-ok`, in which case it is dropped.
- **Links are checked over the whole document**, which is where GitHub resolves
  them: a section link no heading answers to fails the build, and so does one that
  GitHub would send to a *different* chapter's heading of the same name (it picks
  the first), or that no chapter owns and several share. So does a footnote label
  defined in two files — each chapter was its own document until now, and a label
  only has to be unique within one.
- **Prose is not retypeset.** ASCII quotes and `--` stay as written (`…` and the arrows were written real); a markdown
  viewer does not curl them, and the file reads fine.
- **Images.** `chapters/images/` is mirrored to `images/` beside the output (removed
  and recopied, so a deleted figure leaves too), every file, referenced or not.

---

# `grayimages.py`

```sh
tools/grayimages.py            # mirror what changed
tools/grayimages.py --force    # rewrite everything
tools/grayimages.py --clean    # remove the mirror first
```

Writes `build/images-bw/`, a desaturated mirror of `chapters/images/`, and drops
files whose source is gone so a rename cannot ship the old figure. `./build.sh bw`
runs it before Typst.

The palette in `helpers.typ` takes care of every rule, tint and heading, but an
image is a file Typst embeds as it finds it: a matplotlib plot in matplotlib's blues
would put a color plate back on the press for one figure, and the author page's
headshot would do the same. SVGs are desaturated by relative luminance (arithmetic
on the text), photographs by `magick -colorspace Gray`. Without ImageMagick
installed the file is copied in color and the run says so once, rather than a color
photograph reaching a black-and-white book in silence.

Nothing rewrites paths for this. `helpers.typ` shadows Typst's `image` with a
wrapper that sends `/chapters/images/…` to `/build/images-bw/…` when the variant is
`bw`, so **one translation of the markdown serves all three PDFs** and no generated
file knows which edition it is in. The cost of the shadow is that a set or show rule
has to name the element — `#set std.image(width: 90%)`, as the master does — and
that a bare `typst compile --input variant=bw` on a clean tree will not find the
mirror. `test.py` asserts the mapping in Typst, for both variants.

---

# `inkcheck.py`

```sh
tools/inkcheck.py                  # out/<book>-bw.pdf
tools/inkcheck.py out/other.pdf
```

Exit 0 when the PDF is achromatic, 1 when it is not, so it can gate a release —
`./build.sh release` runs it last.

Every other check in this repository reads a *source*. This one reads the artifact,
which is the only reason it is worth having: the palette being `luma()` and the
mirror being desaturated are promises made upstream, and this is the question asked
downstream. It catches what the source-level machinery structurally cannot —

- a color `grayscale_svg` does not know how to fold: `fill="blue"`, `hsl(…)`, a
  named color in a hand-edited SVG
- a raster that never reached ImageMagick, or reached it and failed — including
  one baked *into* an SVG, the way matplotlib rasterizes a `pcolormesh` heatmap
  as a base64 PNG rather than drawing it as paths; `gray_embedded_rasters` folds
  that case in, but the fallback (magick missing) is exactly this check's job
- a color emoji or other color glyph sitting in the prose itself. Nothing before
  this check reads a font's outlines, so `chapters/*.md` looks the same whether
  the glyph is `❤` or `x` — it is Typst, shaping the page, that decides a color
  font demands a raster, and only the finished PDF shows it
- a figure placed by a raw Typst block from outside `chapters/images/`, which the
  `image` wrapper has no gray copy for
- bookly, or a Typst release, drawing its own chrome in a color the palette was
  never asked about

Two things are inspected, because color reaches a PDF two ways. **Operators** —
`r g b rg` and friends in the content streams — are the vector ink a diagram, a rule
or a heading is made of; gray means equal components, and for CMYK that only K is
set. **Image colorspaces** are the other half: a photograph's pixels never appear in
a content stream, so a color JPEG is invisible to the operator scan and shows up here
as `/DeviceRGB` or as an ICC profile with three components.

The threshold is just under one 8-bit channel step, so a gray rounded through a PDF's
decimal form reads as gray and `#4a4a4b` does not. The operator pattern is
deliberately narrow — three decimals and then the operator — because a compressed
font program is bytes and must not match. If a PDF declares images but none of their
colorspaces can be read, that is reported as a failure rather than passed over: it
means the file stores its objects in a way this check cannot follow, and the check
needs updating rather than trusting.

There is no EPUB equivalent, for either variant. The `bw` EPUB's images go
through the same `gray_copy`, but its figures stay SVG *text* rather than
becoming ink, so there is nothing here to read; the color EPUB is not
achromatic to begin with, so the question does not apply.

---

# `lint.py`

Every check in this file exists because the defect it catches is invisible while you
write: the markdown looks right, the build succeeds, and the damage shows up in the
PDF — or does not show up at all, which is worse. Three of these shipped in the book
before the linter existed.

```sh
tools/lint.py                        # every chapters/**/*.md
tools/lint.py --strict               # warnings fail too, for a release check
tools/lint.py chapters/3-offense.md
```

`--strict` is what `./build.sh release` runs, which is the whole reason the two tiers
exist: a `FIXME` marker or an orphaned chapter is expected in a draft and is not
allowed out the door.

| Check | Fails the run | What it catches |
|:--|:--|:--|
| `flat-list` | yes | A list starting on the line after a paragraph. Markdown reads that as lazy continuation, so pandoc escapes the bullets and the whole block renders as one paragraph of `\* text`. Fifteen lists in this book were flat this way. |
| `smart-quotes` | yes | Curly quotes in prose, or a `...` / `->` / `<-` that should be `…` / `→` / `←`, via `fixquotes.fold()` — the same code the `/fix-quotes` skill runs. |
| `odd-quotes` | yes | A paragraph with an odd number of `"`, which leaves Typst's smartquote pairing opening a quotation it never closes. This is what a stray `"` in front of a `>` blockquote marker looks like from the outside. |
| `empty-item` | yes | A list marker with nothing after it, which renders as an empty bullet. |
| `front-matter` | yes | A malformed line, or a key the translator does not act on. An unknown key is *silently ignored* by the build, so `numbred: false` quietly ships a numbered chapter. |
| `missing-image` | yes | An image path with no file behind it. |
| `bad-anchor` | yes | A `[text](#anchor)` section link no heading anywhere in the book answers to — a link that quietly does nothing when clicked. This is the one check written against *GitHub's* slug rule rather than pandoc's, because the plain-markdown reading is the one the builders cannot see; they check pandoc's from the other side. The message names the near misses. |
| `cross-chapter` | note | A section link into another chapter. Both PDF and EPUB resolve it — one master document, one pandoc document — and GitHub cannot, because its `#anchor` is page-local. A note is outside the exit status altogether, `--strict` included: this is something the book does on purpose and pays a known price for, where a warning would either nag on every build or fail every release for as long as the prose is written that way. |
| `odd-emphasis` | no | A paragraph with an odd number of `_`, usually a broken emphasis span. |
| `dup-label` | no | Two figures that would land on the same Typst label, which makes any `@fig:` reference to it ambiguous. This is the one check that needs the whole book at once. |
| `fixme` | no | `FIXME` markers, in either case (`TODO` is not one), collapsed to one line per file — a draft is supposed to have them, and fifteen lines of them on every build is how a linter teaches you to ignore it. |
| `orphan` | no | A chapter the master neither includes nor imports: written, but not in the book. The EPUB build treats this as an error; here it is a warning, because a draft chapter you have not wired up yet should not stop a PDF. |

Fenced code is skipped whole, and code spans, math, link destinations and bare URLs
are blanked before the punctuation checks — otherwise `20"` in a code span, `P_{HH}` in
math, `p_same_vs_bias.svg` in an image path, and `v=1_V42CTgCJs` in a footnote's URL
would all read as unbalanced. A `"` immediately
after a digit is an inch mark, which Typst sets as a prime and which never takes part
in quote pairing, so it is not counted either.

The front-matter parser, the slug rule, the master's chapter list and the quote table
are imported from `common.py` and `fixquotes.py` rather than restated, so a check
cannot drift from the thing it is checking.

---

# `fixquotes.py`

```sh
tools/fixquotes.py              # fix chapters/**/*.md
tools/fixquotes.py --dry-run    # report, change nothing (exit 1 if any)
tools/fixquotes.py chapters/3-offense.md
```

Folds the four double and four single curly forms to `"` and `'`, and goes the other
way for `...` → `…`, `->` → `→` and `<-` → `←`. Four or more dots, `-->`, `<--` and
`<->` are left alone. Code spans, inline math and fenced blocks are left alone — a
curly quote or `->` in code was put there to be shown — except the `info-box`,
`tip-box`, `warning-box` and `pull-quote` fences, whose contents are prose and are
set like any other. Dashes, primes and guillemets are left to you, but counted in a
`note:` line so a stray one does not sit in the markdown unnoticed. `lint.py` imports `fold`
for the same check with line numbers, and the `/fix-quotes` skill runs this script,
so the mapping lives in exactly one place.

---

# `fixsvg.py`

```sh
tools/fixsvg.py                             # scrub chapters/images/*.svg
tools/fixsvg.py --dry-run                   # report, write nothing (exit 1 if any)
tools/fixsvg.py chapters/images/plot.svg
tools/fixsvg.py --no-render-check           # skip the raster comparison
```

Runs `scour` over the figures and **refuses any scrub that costs the book something**,
leaving that file exactly as it was with the reason named. It also makes one
deliberate addition scour would never make on its own: a white `<rect>` the size of
the viewBox, painted first, in any figure that does not already have one. The `/fix-svg`
skill runs this; `brew install scour` is what it needs, and no edition needs it to build.

The scrubbing is worth doing because a figure arrives with a lot the book has no use
for — matplotlib writes an RDF block with a timestamp in it and an id on every group,
Inkscape adds its own namespace, a `namedview`, and every paint twice, once as an
attribute and again in `style`. Two editions ship the SVG itself, so that weight is in
the download; the timestamp makes a re-export look like a change when it is not. The
book's own four figures gave up 41%, 44%, 40% and 0.3% of their bytes.

Scouring runs to a fixed point rather than once — shortening ids frees up shorter ids
still — so one run leaves a file the next run reports as `already scrubbed`, instead of
a figure that shows up in every diff.

## The background rect

None of the book's figures have ever painted anything behind themselves — matplotlib
exports transparent, and the one hand-authored attempt at a fix, a commented-out
`<rect fill="#eeeeff">` in `p_huck_vs_p_throw_table.svg`, was left that way. It costs
nothing in a PDF, since Typst's page is white regardless of what the figure draws, but
an EPUB reader in a dark theme shows its own background straight through a transparent
SVG, and `currentColor` text and rules — black in both pipelines — disappear into it.

`ensure_background` adds a `fill="#ffffff"` rect sized to the viewBox as the first
child of `<svg>`, so everything else still lays on top of it, unless `has_background`
finds a `<rect>` already covering at least 95% of both axes outside any `<defs>` or
comment — a `<clipPath>`'s rect, sharing the axes' exact bounds, lives in `<defs>` for
exactly the reason that it must not be mistaken for one. The addition is proved safe
the same way scour's own changes are: rendered before and after and compared pixel for
pixel, and reverted rather than written if anything moved. It runs before scouring, not
folded into scour's own guards, because a deliberate addition and an accidental loss
are different questions — a figure can gain the rect and still have its scour refused,
and the report says so as two separate lines.

## What it refuses to write, and why each check exists

The raster comparison is the general answer: rendered through Typst at the narrowest
width the book gives a figure, same pixels means same figure. The rest are for what a
render cannot show.

| Guard | The change it catches |
|:--|:--|
| `currentColor` | The hand-authored figures paint in it deliberately, and it is the one paint `grayscale_svg` leaves alone — which is what makes them achromatic for free. Rewritten to `#000` it renders *identically*, so the count of literal colors going up is what gives it away. |
| gray-able color | Every other paint must stay in a form `grayscale_svg` converts (`#rgb`, `#rrggbb`, `rgb(...)`). A named color or an `hsl()` would reach the `bw` PDF and the `bw` EPUB as ink — `inkcheck` catches that at release, this catches it at the edit. |
| sizes | No text size or stroke width may be *rounded to a value the figure did not have*: 0.28 units to 0.3 moves no pixel and changes what a press lays down. A size that merely stops repeating is a folded duplicate or a dropped default, which is allowed and which the render speaks to. |
| scale | The viewBox width may not move beyond scour's rounding of the fifth significant digit, since every size in the file is relative to it. |
| geometry | Rendered before and after at 300ppi and compared. Coordinate rounding flips a little antialiasing, so the tolerance is 0.1% of pixels — measured, scour's default precision moves 0.01% and a lossy setting fifty times that. |

The flag set is conservative, and `SCOUR_FLAGS` records what is left off and why:
comment stripping (a commented-out `<rect>` is the author's note to themselves),
`--remove-descriptive-elements` (`<title>`/`<desc>` are what a screen reader
announces), `--enable-viewboxing` (both pipelines size figures themselves and read the
ratio off the viewBox), `--set-precision` below the default of 5 (significant digits,
not decimals: measured visibly lossy for 4% of the file), and one-line output (these
files are hand-edited and reviewed).

## The size report

Every run prints what each figure's smallest text and thinnest rule come to once
rendered at 240pt — an EPUB on a 320px phone, whose `max-width: 100%` column is the
narrowest of the four editions now that the master sets `std.image` to 90% and the
print measures are wider (316pt in the 7x10 trim, 389pt on Letter). Text under 6pt or a rule under 0.3pt gets a `!!` line.

Those do not fail the run: the fix is a re-export with larger fonts or a wider figure,
and both are the author's call. Text matplotlib drew as *outlines* is measured too —
its glyph groups carry the em in a `scale(s -s)` transform, at 100 units per em, which
the glyph advances in the file confirm — and a group without FreeType's `1/64` marker
on its glyphs is left unmeasured rather than guessed at.

---

# `test.py`

```sh
tools/test.py              # everything
tools/test.py --update     # rewrite the goldens, then read the diff
tools/test.py quotes       # only cases whose name contains "quotes"
```

Four layers, in increasing order of what they prove:

1. **Units.** The pure helpers both builders share — `typography`, `is_elision`,
   `image_src`, `slug`, `split_attribution`, `lone_image`, the EPUB's attribution
   handling, the gray-copy dispatch, the identifier, the master's include list, the
   figure scrubber's guards, and the ink check's two scanners — asserted directly,
   *including the cases that must not match*: a paragraph that does not open with a
   dash, a bare dash, an attribution with no quotation above it, an image with prose
   beside it, an include named mid-sentence in a comment, a gray that rounding moved
   by less than one channel step. There is also one assert per bug this pipeline has
   actually shipped.
2. **Goldens.** Every `tests/cases/*.md` is translated and compared byte for byte
   with `tests/expected/*.typ`. This is the layer that catches a transform quietly
   changing its output — a stray newline inside a `#quote` body would show up as a
   space inside the praise page's quotation marks, and nothing else would notice.
   Nothing is normalized on either side, because the generated header carries no
   version number: there is nothing in a golden that a package bump would churn.
3. **Compiles.** Every translated file is then compiled by Typst inside a minimal
   bookly document. A golden can be perfectly stable and still be invalid Typst,
   which is exactly the failure mode of a hand-assembled `RawInline` node. Files with
   `export:` are *imported* rather than included, because that is how the master
   reaches the binding — `#include` evaluates a file in its own scope.
4. **Variants.** `image-path` is asserted in Typst, for `color` and for `bw`, since
   that one line is the whole of the black-and-white figure fix and a finished PDF is
   a slow way to ask.

Cases cover typography, heading labels, section anchors, image paths, figure tables
(with and without a short caption, with an explicit label, and a one-column table that
is *not* a figure), callout boxes, pull quotes, attributed quotes, front matter,
`numbered: false`,
`export:` with and without content, and the list/definition-list/math shapes.
`tests/cases/figures.md` deliberately points two figures at one image, so the
auto-derived label collides — that is what surfaced lint's `dup-label` check.
`tests/cases/anchors.md` is the one whose *compile* is the assertion: Typst rejects a
`#link()` to a label that is not in the document, so a namespaced anchor that failed to
land would fail layer 3 rather than merely differing in layer 2.

The anchor convention gets one more assert than a golden can give it, because its whole
point is that four readings of the same markdown agree: for every anchor the book
actually uses, the target is checked against pandoc's identifiers *and* against
GitHub's slug rule, over `chapters/*.md` as written. A heading reworded without its
link, or written with a `--` or a leading digit in it, fails there.

`--update` is the ergonomic half of golden files and the dangerous half: it makes any
change look intentional. Read `git diff tools/tests/expected/` before believing it.

## Requirements and failure modes

Needs `pandoc` on `PATH`; `typst` and `imagemagick` are checked for at the point of
use and their absence downgrades a layer rather than failing it. Needs no Python
packages.

Reported as a per-file `FAIL` rather than a traceback: a missing file, a path outside
`chapters/`, malformed front matter, and any pandoc error (whose stderr is passed
through).
