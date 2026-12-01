---
name: fix-quotes
description: Fold curly/smart quotes in chapters/*.md back to ASCII " and ', and turn ASCII "...", "->" and "<-" into the real ellipsis and arrow characters. Use when the book's markdown has smart quotes in it -- pasted from a browser, or typed in an editor with substitution on -- or as a pre-build/pre-commit check that the typography is still as the book wants it.
---

# fix-quotes

The book's quotes and dashes are plain ASCII on purpose: Typst curls the quotes at
render time, so the source stays diffable and free of invisible characters
(`tools/README.md`, transform 1). Smart quotes that get pasted in look identical
in the source, which is why they need a tool rather than an eye. Ellipses and
arrows go the other way: the book wants the real `…`, `→` and `←`, not ASCII
stand-ins.

## Run it

```sh
python3 tools/fixquotes.py                    # fix chapters/**/*.md
python3 tools/fixquotes.py --dry-run          # report, write nothing
python3 tools/fixquotes.py chapters/3-offense.md
```

The default target is every `chapters/**/*.md`; positional paths narrow it. Under
`--dry-run` the exit status is 1 when there is work to do, so it can gate a build.

`tools/lint.py` imports the same `fold()` and reports the same quotes with line
numbers, as one check among several — so `./build.sh lint` will tell you when this
skill has work to do.

## What it does and does not touch

- Folds the four double and four single curly forms to `"` and `'`.
- Turns `...` into `…`, `->` into `→` and `<-` into `←`. Four or more dots, `-->`,
  `<--` and `<->` are left alone.
- Leaves code alone — a curly quote, `...` or `->` inside a code span, a fenced
  block or inline math was put there to be shown. The exceptions are the
  `info-box` / `tip-box` / `warning-box` / `pull-quote` fences, which hold prose and
  are fixed like any paragraph.
- Leaves dashes, primes and guillemets alone, and prints a `note:` line counting the
  ones it saw. `--` is the ASCII form Typst already folds, and Typst sets `20"` as
  an inch mark on its own.

## Then

1. Report the per-file counts the script printed, and pass on its `note:` line if
   there is one — those are the author's call, not the script's.
2. Rebuild so the rendered quotes can be checked: `./build.sh`. Skip this if the
   run folded nothing.
3. If a fold looks wrong in context — a quotation inside a quotation, an inch mark
   the author wants as a real prime — say so rather than fixing the prose.
