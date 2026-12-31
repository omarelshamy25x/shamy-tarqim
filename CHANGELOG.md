# Changelog

## Unreleased

### Packaging

- The sdist now carries the changelog, CONTRIBUTING, CITATION.cff and the tests, so a reader who
  builds from source can run the suite and read what changed. Until now it was the package and
  the README.
- The suite has a coverage gate (98%, and the package is at 100% of lines), in a CI job on Linux
  where coverage can follow the CLI's subprocesses. Three branches the tests never reached are
  covered now: empty input, `--to-arabic` and `--spacing-only`.
- A `CITATION.cff`, so GitHub and Zenodo can read the citation instead of guessing at it, and a
  `Documentation` link in the package metadata pointing at the new reference.

### Docs

- The API reference is built with pdoc and published to GitHub Pages on every push to main,
  the same way the other libraries in the family do it: https://omarelshamy25x.github.io/shamy-tarqim/

## 0.1.1 - 2027-01-01

- `to_arabic`, `fix_spacing`, `fix` and `problems` leave the marks inside a link, an email
  address, a file path and a time alone, so `https://example.com` no longer becomes
  `https: //example. com` (#10, fix and tests from AngelP17 in #17).
- `fix_spacing` keeps the indentation at the start of a line, so a code block or a nested
  list keeps its left margin (#11, #13).
- `fix_spacing` removes spaces before paired closing quotes (`»`, `”`, `’`), and `problems`
  reports spaces or tabs before closing brackets and quotes as `space-before-punctuation`.
- `fix_spacing` removes a space after an opening bracket, and `problems` reports it as `space-after-opening-bracket`.

## 0.1.0 - 2026-12-06

- `to_arabic` and `to_latin` convert `,` `;` `?` and `،` `؛` `؟` in both directions, only
  where the mark sits next to Arabic text unless `require_arabic=False`.
- `fix_spacing` removes spaces before punctuation and closing brackets, adds the missing space
  after punctuation, squeezes runs of spaces and strips trailing whitespace.
- `fix` does the conversion and the spacing in one call.
- `problems` reports Latin punctuation next to Arabic, bad spacing and unbalanced brackets
  without changing the text; the `--check` flag prints it and exits 1 when it finds something.
- `unbalanced` checks bracket nesting; `mirror` swaps brackets for the opposite direction.
- A command line for all of it.
