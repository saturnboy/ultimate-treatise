// =============================================================================
//  Ultimate Treatise -- shared by the master and every generated chapter
// =============================================================================
//
//  A Typst file pulled in with `#include` is evaluated in its own scope and does
//  not inherit the master's imports or its `#let`s, so a helper defined in
//  ultimate-treatise.typ is invisible to a generated chapter -- and therefore to
//  any `{=typst}` block an author writes in markdown. Everything a chapter might
//  reasonably reach for lives here instead, and both sides import it:
//
//      ultimate-treatise.typ   #import "helpers.typ": *
//      build/chapters/*.typ    #import "/helpers.typ": *   (added by md2typst.py)
//
//  That makes this the single source of truth for the variant, the palette and
//  the house content helpers. The master keeps what is genuinely its own: the
//  cover, the element styles, and the chapter includes.
// =============================================================================

// bookly, imported here and nowhere else. Typst re-exports what a module imports
// with `*`, so everyone who imports this file gets bookly's helpers -- minitoc,
// ls-caption, subfigure, the boxes, the matter functions -- along with the book's
// own. That is why a generated chapter needs exactly one import line, and why the
// version below is the only place it appears: an `#import` needs a literal string,
// so a second copy of it in the master or in the translator would be a second
// version to keep in step.
#import "@preview/bookly:4.1.3": *

// =============================================================================
//  The book's identity
// =============================================================================
// Title, subtitle, author and version live in ultimate-treatise.toml, which
// tools/md2epub.py reads too -- one file, two languages, no drift. They sit here
// rather than in the master because the master is not the only Typst file that
// needs them: cover.typ sets the cover from them, and a chapter could reasonably
// reach for the title in a `{=typst}` block. `toml` resolves relative to this
// file. The dedication is not among them: it is prose, long enough to want
// multiple lines, so it lives in chapters/dedication.md like a chapter does and
// reaches the master the same way book-praise.md does, by `#import`.
//
// The file name below is the one copy of the book's stem that cannot be derived:
// Typst's `toml()` loads at compile time and needs a literal path, so it cannot
// ask tools/common.py, where SLUG lives and where every other name comes from.
// tools/test.py checks the two against each other.
//
// The curly quotes in the author are written out literally in the TOML: this is
// a string, not markup, so Typst's smartquotes never fire on it and what is
// there is what prints.
#let book = toml("ultimate-treatise.toml")
#let book-title = book.title
#let book-subtitle = book.subtitle
#let book-author = book.author
#let book-version = book.version

// The build date, as "August 9, 2026". build.sh passes the day in as
// `--input date=2026-08-09` so that every edition in one run carries the same
// date; a bare `typst compile` falls back to today. Only ISO 8601 travels between
// the two builders, because neither Typst nor a bare strftime gives a
// locale-independent month name -- so each side keeps its own table and [month] is
// used only to index it. [day] rather than [day padding:zero] to avoid "August 09".
#let month-names = (
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
)
#let book-date = {
  let iso = sys.inputs.at("date", default: "")
  let parts = if iso.match(regex("^\d{4}-\d{2}-\d{2}$")) != none {
    iso.split("-").map(int)
  } else {
    let today = datetime.today()
    (today.year(), today.month(), today.day())
  }
  month-names.at(parts.at(1) - 1) + " " + str(parts.at(2)) + ", " + str(parts.at(0))
}

// The book's type. Shared for the same reason the identity is: the master hands
// this to bookly, and cover.typ has to set it for itself when it is compiled on
// its own to render the EPUB's cover image -- otherwise that cover comes out in
// Typst's default face while the printed one is in the book's, and every size on
// the page is an em of the wrong font.
//
// Lato / Lete Sans Math are not installed on this machine; these are bookly's
// defaults and ship with Typst. Swap them here once the fonts are available
// (`brew install --cask font-lato`) and both covers follow.
#let book-fonts = (
  size: 11pt,
  body: "New Computer Modern",
  math: "New Computer Modern Math",
  raw: "DejaVu Sans Mono",
)

// =============================================================================
//  Output variants
// =============================================================================
// Chosen with `typst compile --input variant=<name>`; build.sh wraps this.
//
//   color   canonical edition. US Letter, full color, single-sided so the reader
//           never scrolls past a blank page. This is the one people download.
//   bw      the same page for page, achromatic only, for printing at home or
//           anywhere a color plate is not wanted.
//   book    7x10 textbook trim, the standard size for a bound trade book.
//           Double-sided: chapters open on a recto and blank versos are inserted,
//           because that is what binding needs.
#let letter-geometry = (
  width: 8.5in,
  height: 11in,
  margin: 1.25in,
)

// Standard 7x10 textbook margins. Two conventions are at work:
//
//   inside > outside   The gutter swallows part of the inside edge once the block
//                      is bound, so it gets the extra width. Typst alternates
//                      inside/outside by page parity on its own.
//   bottom > top       Optical centering: a text block set on the geometric
//                      center reads as sitting low, and the footer needs room.
//
// The widths are chosen for line length, not just safety. A 4.875in measure at
// 11pt New Computer Modern runs ~72 characters per line, inside the 45-75 range
// that reads comfortably. The tighter 0.625in margins a printer will accept
// would give ~83, which is past it.
#let book-geometry = (
  width: 7in,
  height: 10in,
  margin: (
    inside: 1.125in,
    outside: 1in,
    top: 0.875in,
    bottom: 1.125in,
  ),
)

#let variants = (
  color: (achromatic: false, open-right: false, geometry: letter-geometry),
  bw: (achromatic: true, open-right: false, geometry: letter-geometry),
  book: (achromatic: false, open-right: true, geometry: book-geometry),
)

#let variant = sys.inputs.at("variant", default: "color")

#if not variants.keys().contains(variant) {
  panic(
    "unknown variant '" + variant + "'; expected one of " + repr(variants.keys()),
  )
}

#let config = variants.at(variant)
#let is-bw = config.achromatic
#let open-right = config.open-right
#let geometry = config.geometry

// bookly's themes call `set page(paper: ...)` and need a valid preset name, but
// `geometry` is the real source of truth: an explicit width/height set closer to
// the content wins. There is no preset for a 7x10 trim.
#let paper-size = "us-letter"

// -- Palette ------------------------------------------------------------------
// The B&W palette uses luma() throughout so the output carries no color at all
// -- a color press plate would come back empty. Text on `primary` is white, so
// primary has to stay dark enough for that to read.
#let color-palette = (
  primary: rgb("#1d6fb8"),
  secondary: rgb("#dddddd").darken(15%),
  boxeq: rgb("#dddddd"),
  header: black,
)

#let bw-palette = (
  primary: luma(20%),
  secondary: luma(74%), // matches the color palette's value, minus the hue
  boxeq: luma(87%),
  header: black,
)

#let palette = if is-bw { bw-palette } else { color-palette }

// =============================================================================
//  Content helpers
// =============================================================================

// Where a figure's image comes from, per variant. This shadows Typst's own
// `image` for everyone who imports this file -- the master and every generated
// chapter -- so that the achromatic edition reads a desaturated copy of the same
// figure without a single markdown file, or a single generated .typ, having to
// know which edition is being built. One translation still serves all three PDFs.
//
// The palette handles every rule, tint and heading, but an image is a file Typst
// embeds as it finds it: a matplotlib plot in matplotlib's blues would put a
// color plate back on the press for one figure, and the author page's headshot
// would do the same. tools/grayimages.py writes the mirror this points at, which
// is why `./build.sh bw` runs it first -- a bare `typst compile --input
// variant=bw` on a clean tree will not find the files.
//
// A path from anywhere else -- an external URL, or something outside
// chapters/images/ -- passes through untouched, because there is no gray copy of
// it to point at. And because `image` is now an ordinary function here, a set or
// show rule has to name the element: `#set std.image(width: 90%)`, the way the
// master does. Typst says so plainly if you forget ("only element functions can
// be used in set rules").
#let image-root = "/chapters/images/"
#let gray-image-root = "/build/images-bw/"

#let image-path(path) = {
  if is-bw and path.starts-with(image-root) {
    gray-image-root + path.slice(image-root.len())
  } else {
    path
  }
}

#let image(path, ..args) = std.image(image-path(path), ..args)

// A figure's title (the markdown table's header row, tools/README.md "Figures")
// never reaches a reader next to the image on its own: bookly's `ls-caption`
// exists so the *same* caption call answers two questions differently --
// `states.in-outline.get()` is true only while #listoffigures is generating an
// entry, so a figure's caption can show its short title there and something
// longer under the image itself. bookly's own answer for "under the image" is
// the long description alone; this book wants the title too, bold and on its
// own line above it, so this replaces `ls-caption` rather than wrapping it --
// the outline branch is copied here unchanged, not delegated, since `ls-caption`
// has no hook for changing only the other one.
#let fig-caption(long, short) = context if states.in-outline.get() {
  short
} else {
  [#strong[#short]#linebreak()#long]
}

// Argument sink for bookly's callout boxes, spread into the call as
// `#info-box(..box-color)[...]` by the ` ```info-box ` transform in md2typst.py.
//
// bookly's boxes carry their own hardcoded colors -- blue for info, green for
// tip, orange for warning -- from the theme rather than from the `colors:`
// palette the master hands it, so an unqualified `#info-box[...]` puts blue on
// the page even in the achromatic build. Overriding only there keeps the B&W
// edition's press plate empty while leaving the color editions exactly as bookly
// draws them, one identifying hue per box type.
#let box-color = if is-bw { (color: palette.primary) } else { (:) }

// A pull quote: a line or two pulled out of the surrounding prose and set
// large and in italics, with no border, fill, or color -- unlike bookly's
// boxes, there is no chrome to override for the B&W edition, since plain body
// text color is already achromatic-safe. It sits in normal document flow
// (`v` for breathing room, not `place`), at whatever point the
// ` ```pull-quote ` fence occupies in the chapter's markdown, the same way an
// info-box does.
#let pull-quote(body) = {
  v(3em, weak: true)
  pad(x: 0.8em,
    align(center,
      text(size: 1.5em, style: "italic")[#body]
    )
  )
  v(3em, weak: true)
}

// The LaTeX wordmark, kicked-up A and dropped E and all. Typst has no built-in
// for it, so the letters are placed by hand inside a fixed-width box: `place`
// takes them out of the flow, and the box reserves the 2.55em they occupy so the
// text after it does not overlap. The offsets are tuned to New Computer Modern,
// which is also the book's body font, so the `set text` only matters if the
// wordmark is ever used somewhere the font has been changed out from under it.
//
// From markdown, this is reached automatically: md2typst.py rewrites any plain
// "LaTeX" in prose to `#latex` (see expand_str there), so writing the word
// correctly is enough. The raw span, `` `#latex`{=typst} ``, still works too,
// for the rare case that needs it explicitly.
#let latex = {
  set text(font: "New Computer Modern")
  box(width: 2.55em, {
    [L]
    place(top, dx: 0.3em, text(size: 0.7em)[A])
    place(top, dx: 0.7em)[T]
    place(top, dx: 1.26em, dy: 0.22em)[E]
    place(top, dx: 1.8em)[X]
  })
}
