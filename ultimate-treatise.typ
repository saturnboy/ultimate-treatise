// =============================================================================
//  Ultimate Treatise -- book master file
//
//  Style definitions, front and back matter, and one #include per chapter.
//  Chapter prose lives in chapters/*.md; tools/md2typst.py translates it to
//  build/chapters/*.typ, and this file reads only that output. Build with
//  ./build.sh (see its help for the targets).
// =============================================================================

// Variant, geometry, palette, identity and house helpers. Generated chapters
// cannot see anything defined here, only what they import, so it all lives in
// helpers.typ. It re-exports bookly too, which keeps the version in one place.
#import "helpers.typ": *

// In its own file so the EPUB can render the cover without any chapters.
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
  fonts: book-fonts,
  config-options: (
    paper-size: paper-size,
    open-right: open-right,
    alt-margins: false,
    par-indent: false,
  ),
  title-page: cover-page,
)

// bookly's themes set `paper` but never width/height or margin. This must come
// after the show rule above to win.
#set page(..geometry)

// =============================================================================
//  Element styles
// =============================================================================
// House figure width, so the markdown needn't carry it; override one figure with
// `{width=40%}`. A `set`, not a `show`, to leave bookly's caption and numbering
// rules alone. `std.image` because helpers.typ shadows `image` with the
// per-variant path wrapper; the rule still reaches every image the wrapper builds.
#set std.image(width: 90%)

// `fig-caption` (helpers.typ) shows the long and short captions together. Left
// aligned: centering suits one short line, not a multi-line description.
#show figure.caption: it => align(left, it)

// bookly has no `quote` rule, and Typst's default indent reads as a stray
// paragraph. This gives a left rule and slightly smaller italics. md2typst.py
// passes a `--- Name` line as `attribution:`, set right-aligned below. The rule
// color comes from `palette`, so B&W stays achromatic.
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

// Section cross-references (`[text](#slug)`) arrive as links to a label.
// bookly colors only string destinations, so a label link would print as plain
// body text. Give it the palette, as a URL gets; in B&W `primary` is gray.
#show link: it => if type(it.dest) == label {
  text(fill: palette.primary, it)
} else {
  it
}

// =============================================================================
//  Front matter
// =============================================================================
#show: front-matter

// Title for a page that is not a chapter. A real level-1 heading, so it matches
// the chapter openings, table of contents and author page. Unnumbered, and out of
// the table of contents unless `outlined`. Left-aligned because the box is wider
// than the text block and would bleed off both sides of a centered flow.
#let page-title(title, outlined: false) = align(
  left,
  heading(level: 1, numbering: none, outlined: outlined, title),
)

// Front and back pages are prose in chapters/*.md with `export:` in their front
// matter. md2typst.py binds the content to a name instead of laying it out, so
// the master places each page itself (the EPUB reads the same files). Each page
// is guarded on its content being empty: emptying the file removes the page.
#import "build/chapters/book-praise.typ": book-praise
#import "build/chapters/dedication.typ": book-dedication

// Advance praise: left-aligned on a narrow measure, source flush right under each
// blurb. Centering ragged quotes makes a diamond.
#if book-praise != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #page-title[Praise]
  #v(1em)
  #block(width: 82%)[
    #set align(left)
    // The inner quote rule: no left rule, source under the blurb. The quotation
    // marks come from the markdown, so adding them here would print two pairs.
    // `width: 100%` keeps a one-line blurb's source flush right with the rest.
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

// The dedication sits in the upper third (optical centering) on a page of its
// own. Emphasis is the author's, from the markdown.
#if book-dedication != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #page-title[Dedication]
  #v(20%)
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
// bookly's back-matter drops the running header and footer, so these pages carry
// no page number.
#show: back-matter

#import "build/chapters/recommended-reading.typ": recommended-reading
#import "build/chapters/acknowledgements.typ": acknowledgements

// Listed in the table of contents, like the author page.
#if recommended-reading != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #page-title(outlined: true)[Recommended Reading]
  #v(1em)
  // Its sections are headings too; unnumbered, or they'd continue as "8.1".
  #set heading(numbering: none)
  #text(size: 1.05em, fill: luma(30%))[#recommended-reading]
  #pagebreak(weak: true)
]

#if acknowledgements != [] [
  #set page(header: none, footer: none, numbering: none)
  #set align(center)
  #page-title[Acknowledgements]
  #v(1em)
  #text(size: 1.05em, fill: luma(30%))[#acknowledgements]
  #pagebreak(weak: true)
]

// The author page (chapters/author-blurb.md) stays in the table of contents.
// Its headshot is a one-column figure table so markdown can caption it, but it
// isn't a figure of the book's argument: keep it out of the list of figures and
// show the caption as a bare credit line rather than "Figure 1 -- ...".
//
// A `show` rule for the caption, not `set figure(numbering: none)`: the page is
// wrapped in bookly's chapter-nonum, whose own figure rule sits closer and wins.
// `outlined` is nobody else's field, so a `set` carries it. Both come after
// `back-matter`, so they reach only this page.
#set figure(outlined: false)
#show figure.caption: it => it.body

// Open on a recto in the `book` edition, as chapters do.
#pagebreak(weak: true, to: if open-right { "odd" })
#include "build/chapters/author-blurb.typ"
