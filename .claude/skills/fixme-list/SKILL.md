---
name: fixme-list
description: Export every fixme marker (not TODO) across all of chapters/*.md into one fixme.md, each under a heading built from where it sits (chapter, then section path). Use when the user wants the list of what is left to write, to plan a writing pass, or to check what is still a stub.
---

# fixme-list

A draft chapter is full of `fixme` stubs, and `./build.sh lint` deliberately folds
them into a single warning per chapter. This is the full list instead: one file, one
section per marker, headed by where it is in the book.

## Run it

```sh
python3 tools/fixmelist.py              # write fixme.md at the repo root
python3 tools/fixmelist.py --stdout     # print it, write nothing
python3 tools/fixmelist.py -o notes.md  # write somewhere else
```

The output looks like:

```
# Fixme

## 3 Offense - Throwing - Forehands

fixme
```

- The first part is the chapter's file number and `# Title` (`author-blurb.md` has no
  number, so it is headed by its title); the rest are the headings above the marker,
  outermost first.
- Chapters are in book order: the master's `#include` list, then the front-matter pages.
- A marker is what lint counts as one: FIXME in either case (TODO is not one), outside fenced code.
- Under each heading is the source line, plus the term above it for a definition
  (`: fixme`).
- The file is regenerated whole each run; do not edit it by hand.

## Then

1. Report the count the script printed and where the file is.
2. If asked for a breakdown, summarize by chapter from the headings -- do not
   resolve the fixmes unless asked.
