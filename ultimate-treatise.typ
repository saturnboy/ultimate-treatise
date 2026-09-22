// =============================================================================
//  Ultimate Treatise -- book master file
//
//  Holds the style definitions and pulls in the chapters. Chapter prose lives
//  in chapters/*.md and is translated to build/chapters/*.typ by
//  tools/md2typst.py; this file only ever reads the generated output, never the
//  markdown.
//
//  Build:  ./build.sh          canonical color PDF, US Letter
//          ./build.sh bw       black & white, US Letter
//          ./build.sh book     7x10 textbook trim, print-ready
//          ./build.sh all      all three
// =============================================================================

// The output variant, the page geometry, the palette, the book's identity and the
// house content helpers, all shared with the generated chapters -- which cannot
// see anything defined in this file, only what they can import. helpers.typ says
// why. bookly comes through it too: helpers.typ imports the package and Typst
// re-exports what a module imported with `*`, so the version is written in exactly
// one place.
#import "helpers.typ": *

// The cover, in its own file so that the EPUB can render it without translating a
// single chapter (build.sh compiles cover.typ directly for that). An `#import`
// takes only the binding, so the page it renders standalone does not leak in here.
#import "cover.typ": cover-page

// =============================================================================
//  Document style
// =============================================================================

#show: bookly.with(
  title: book-title,
  author: book-author,
  theme: obook,
  lang: "en",
  tufte: false,
  colors: palette,
  // From helpers.typ, so that cover.typ sets the same type when it renders the
  // cover on its own for the EPUB.
  fonts: book-fonts,
  config-options: (
    paper-size: paper-size,
    open-right: open-right,
    alt-margins: false,
    par-indent: false,
  ),
  title-page: cover-page,
)

// The real page geometry. bookly's themes set `paper` but never width/height or
// margin, and this sits closer to the content than their show rule does, so it
// wins. Must come after the show rule above.
#set page(..geometry)

// =============================================================================
//  Element styles
// =============================================================================
// Figures are authored as one-column markdown tables (see tools/README.md), so
// the width cannot ride along in the markdown without leaking brace syntax into
// the plain-text reading. 90% of the measure is the house size; override a single
// figure with `{width=40%}` on its image. A `set` rule rather than a `show` rule,
// because bookly already has several `show figure` rules and stacking another on
// top of them risks undoing its caption and numbering work.
//
// `std.image`, not `image`: helpers.typ shadows the latter with the per-variant
// path wrapper that sends the achromatic build to the desaturated mirror, and a
// set rule needs the element function itself. The rule still reaches every image
// the wrapper builds.
#set std.image(width: 90%)

// A figure is authored with two captions -- a short one from the table's header
// row, a long one from its last (tools/README.md, "Figures") -- and
// `fig-caption` (helpers.typ) shows both here, title bold above description,
// and saves the short one alone for #listoffigures. Neither bookly nor Typst's
// own figure sets an alignment for it, so it falls back to the figure's own
// centering, the same rule that centers the image above it. A caption reads as
// body prose, not a piece of art, so it keeps the book's ordinary ragged-right
// setting instead -- centered suits one short line and looks accidental once
// the description runs to two or three.
#show figure.caption: it => align(left, it)

// bookly styles headings, lists and tables but has no rule for `quote`, so a
// markdown blockquote lands on Typst's default: a symmetric indent that, next to
// an already-indented text block, reads as a stray paragraph instead of a
// quotation. Give it a rule down the left edge, italics a touch smaller than the
// body, and air above and below. An attribution, when one is supplied, sits
// right-aligned beneath the body -- markdown has no syntax for one, so
// md2typst.py lifts a `--- Name` line out of the blockquote and passes it here as
// `attribution:`.
//
// The rule color comes from `palette`, so the B&W build gets the gray version
// for free and stays achromatic.
#show quote.where(block: true): it => block(
  width: 100%,
  above: 1.4em,
  below: 1.4em,
  inset: (left: 1em, y: 0.5em),
  stroke: (left: 2pt + palette.primary),
)[
  #set text(size: 0.95em, style: "italic", fill: luma(25%))
  #it.body
  #if it.attribution != none {
    v(0.4em)
    align(right)[
      #text(size: 0.9em, style: "normal", fill: luma(40%))[
        #sym.dash.em #it.attribution
      ]
    ]
  }
]

// A cross-reference inside the book: `[Huck it or work it?](#huck-or-not)` in the
// markdown, which md2typst.py turns into a Typst label on the heading and a
// `#link(<3-offense:huck-or-not>)` to it (tools/README.md, "Section anchors").
//
// bookly's theme colors a link only when `it.dest` is a string, so a URL gets the
// palette and a *label* destination falls through untouched -- an internal
// reference would print as body text and give a reader nothing to aim at. This
// gives it the same treatment a URL gets, from the same palette, which is also what
// keeps it out of the achromatic build's way: `primary` is luma(20%) there, so the
// reference reads as ordinary text on paper and stays clickable on a screen.
#show link: it => if type(it.dest) == label {
  text(fill: palette.primary, it)
} else {
  it
}

// =============================================================================
//  Front matter
// =============================================================================
#show: front-matter

// Advance praise, the page a trade book opens on: right after the title page and
// before the dedication, no page number, no heading in the table of contents.
//
// The blurbs are prose, so they live with the prose: chapters/book-praise.md, one
// attributed blockquote each. `export: book-praise` in that file's front matter
// has md2typst.py bind the translated content to the name imported below rather
// than lay it out as a chapter, which is what leaves this page free to arrange it.
// The EPUB reads the same markdown, so the two editions cannot drift.
#import "build/chapters/book-praise.typ": book-praise

// The dedication, for the same reason and by the same mechanism: prose lives
// with the prose. chapters/dedication.md is plain markdown rather than a flat
// TOML string precisely so it can run to more than one line -- a hard break
// (trailing `\`) or a blank line between paragraphs both survive the trip
// through pandoc and Typst, which a TOML string cannot represent at all.
#import "build/chapters/dedication.typ": book-dedication

// The blurbs are left-aligned on a narrow measure with the source flush right
// under each one, which is the convention -- centering six ragged quotes turns
// the page into a diamond. Everything is luma(), so the achromatic build gets
// this page for free rather than by way of the palette.
//
// Guarded on the content being empty, so deleting the blurbs costs nothing: no
// heading, no page, no stray blank leaf ahead of the dedication.
#if book-praise != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #v(12%)
  #text(size: 0.85em, tracking: 0.22em, fill: luma(45%))[PRAISE FOR]
  #v(0.7em)
  #text(size: 1.5em, fill: luma(15%))[#book-title]
  #v(1.1em)
  #line(length: 20%, stroke: 0.6pt + luma(65%))
  #v(2em)
  #block(width: 82%)[
    #set align(left)
    // A blurb, which is the quote rule above with the page's own answers to the
    // same questions: no rule down the left edge, and the source under the blurb
    // rather than under a block of prose. Being the inner rule, this is the one
    // that fires here; the chapters keep the other.
    //
    // The quotation marks come from the markdown, not from here. Every quotation
    // in this book is written with them -- the chapter epigraphs too -- so a page
    // that added its own would print two pairs.
    //
    // width: 100% matters: a block sized to its content would right-align the
    // source inside the *blurb's* width, so a one-line blurb would leave its
    // source stranded mid-page instead of flush with all the others.
    #show quote.where(block: true): it => block(width: 100%, below: 1.6em)[
      #text(size: 1.02em, fill: luma(12%))[#it.body]
      #if it.attribution != none {
        v(0.35em)
        align(right)[
          #text(size: 0.88em, style: "italic", fill: luma(40%))[
            #sym.dash.em #it.attribution
          ]
        ]
      }
    ]
    #book-praise
  ]
  #pagebreak(weak: true)
]

// A dedication is set by convention: no heading, no page number, and sitting in
// the upper third rather than dead center -- optical centering, the same reason
// the book trim gives the bottom margin more room than the top. It gets a page to
// itself, so the table of contents is pushed past it. Emphasis is the author's --
// chapters/dedication.md's own markdown, not a style forced on it here.
//
// Guarded on the content being empty, same as the praise page above: deleting
// chapters/dedication.md's body costs nothing, not even a stray blank page.
#if book-dedication != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #v(28%)
  #text(size: 1.05em, fill: luma(30%))[#book-dedication]
  #pagebreak(weak: true)
]

#tableofcontents
#listoffigures
// #listoftables

// =============================================================================
//  Main matter
// =============================================================================
#show: main-matter

// The order of these includes is the order of the book.
#include "build/chapters/1-intro.typ"
#include "build/chapters/2-jumpstart.typ"
#include "build/chapters/3-offense.typ"
#include "build/chapters/4-defense.typ"
#include "build/chapters/5-player-performance.typ"
#include "build/chapters/6-coaching.typ"
#include "build/chapters/7-team-building.typ"

// =============================================================================
//  Back matter
// =============================================================================
// bookly's back-matter drops the running header and the footer, so what follows
// carries no page number -- the convention for an author page, which is the last
// leaf of the book and, in a bound copy, what a reader turning past the end lands
// on before the back cover.
#show: back-matter

// Recommended reading, the back-matter mirror of the advance-praise page:
// prose lives with the prose, chapters/recommended-reading.md, bound with
// `export:` and placed by hand here for the same reason the praise page is --
// no heading in the table of contents, no page number, sitting on its own
// page right before the author blurb rather than inside the chapter flow.
#import "build/chapters/recommended-reading.typ": recommended-reading

// Guarded on the content being empty, same as the praise and dedication pages:
// deleting chapters/recommended-reading.md's body costs nothing, not even a
// stray blank page.
#if recommended-reading != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #v(12%)
  #text(size: 0.85em, tracking: 0.22em, fill: luma(45%))[RECOMMENDED READING]
  #v(0.7em)
  #line(length: 20%, stroke: 0.6pt + luma(65%))
  #v(2em)
  #text(size: 1.05em, fill: luma(30%))[#recommended-reading]
  #pagebreak(weak: true)
]

// The author page: headshot, credit line, and the blurb, all of it prose in
// chapters/author-blurb.md. `numbered: false` there keeps it out of the chapter
// numbering; the heading still reaches the table of contents, which is where a
// reader looks for it.
//
// The headshot is written as the one-column figure table (see tools/README.md),
// because that is how markdown attaches a caption to an image -- but a photograph
// with a credit line under it is not a figure of the book's argument. So it is
// kept out of the list of figures, and the caption is reduced to its own text:
// otherwise the credit reads "Figure 1 -- © 2024 Justin Shacklette".
//
// The caption is handled with a `show` rule rather than `set figure(numbering:
// none)` because the generated page is wrapped in bookly's chapter-nonum, whose
// own `show figure: set figure(supplement: ..., numbering: ...)` sits closer to
// the content and wins. `outlined` is nobody else's field, so a `set` carries it.
// Both sit after `back-matter`, so they reach the author page and nothing before.
#set figure(outlined: false)
#show figure.caption: it => it.body

// The page opens on a recto in the `book` edition for the same reason chapters
// do, so the headshot cannot land on the back of the last page of text.
#pagebreak(weak: true, to: if open-right { "odd" })
#include "build/chapters/author-blurb.typ"
