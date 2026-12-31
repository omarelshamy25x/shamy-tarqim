# shamy-tarqim

[![PyPI version](https://img.shields.io/pypi/v/shamy-tarqim.svg)](https://pypi.org/project/shamy-tarqim/)
[![Python versions](https://img.shields.io/pypi/pyversions/shamy-tarqim.svg)](https://pypi.org/project/shamy-tarqim/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![tests](https://github.com/omarelshamy25x/shamy-tarqim/actions/workflows/tests.yml/badge.svg)](https://github.com/omarelshamy25x/shamy-tarqim/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-shamy%20hub-d7613c)](https://omarelshamy25x.github.io/shamy/)

The punctuation Arabic uses, and the spacing around it.

علامات الترقيم العربية والمسافات حولها.

Arabic has its own comma `،`, semicolon `؛` and question mark `؟`. Text typed on a phone or
pasted from a Latin document usually carries `,` `;` `?` instead, and a Latin question mark
inside an Arabic line reads as a mistake to an Arabic reader. This library converts the marks
that sit next to Arabic text, leaves English punctuation alone, tidies the spaces, and can
report what is wrong without changing anything.

```python
>>> from shamy_tarqim import fix, to_latin, problems
>>> fix("مرحبا , كيف حالك ?")
'مرحبا، كيف حالك؟'
>>> to_latin("مرحبا، كيف حالك؟")
'مرحبا, كيف حالك?'
>>> [item["code"] for item in problems("مرحبا,كيف")]
['latin-punctuation', 'missing-space-after-punctuation']
```

Pure Python, no dependencies, no network. Python 3.8 and up.

## Install

```
pip install shamy-tarqim
```

The other libraries in this family: shamy-arabic-nlp (normalization and Arabizi), shamy-huruf (spelling folding), shamy-tashkeel (vowel marks), shamy-tashih (typo repair), shamy-tarqim (punctuation), shamy-taqsim (clitics), shamy-arqam (digits and numbers), shamy-hijri (Umm al-Qura dates), shamy-waqt (relative time), shamy-jadwal (tables).

## What it does

`to_arabic(text)` turns `,` `;` `?` into `،` `؛` `؟`, but only where Arabic text sits next to
the mark. That adjacency rule is the whole design: it means a line that is mostly English with
one Arabic name in it keeps its own punctuation, and a line of Arabic gets Arabic marks.
`to_arabic(text, require_arabic=False)` converts every mark, for text you already know is
Arabic. `to_latin()` is the same thing in reverse, for text going into an ASCII column.

`fix_spacing(text)` removes a space before punctuation or a closing bracket or quote and after an
opening bracket or quote, puts exactly one
space after punctuation when something follows it, squeezes runs of spaces between words and
strips trailing spaces. A run of spaces or tabs at the start of a line is indentation: it is left
exactly as it is, so a code block or a nested list keeps its left margin. Newlines and words are
untouched. Paired closing quotes `»`, `”` and `’` follow the
same spacing rule as `)`, `]` and `}`. Comparison operators such as `>` and ambiguous ASCII
double quotes are left alone.

`fix(text)` does both, which is what most callers want.

A mark that holds a token together is not punctuation. `to_arabic`, `fix_spacing`, `fix` and
`problems` recognise these shapes and leave the marks inside them alone:

- a link: anything after `scheme://` or `mailto:`, and a dotted host with or without a port, a
  path or a query (`https://example.com/docs?a=1`, `github.com/user/repo`, `example.com:8080`);
- an email address (`omar@example.com`);
- a path that starts with a drive letter, `\\`, `/`, `~/`, `./` or `../`, and names joined by
  `/`, `\` or a full stop (`C:\Users\omar\notes.txt`, `src/app.py:12`, `notes.txt`);
- digits joined by a colon (`12:30`, `10:00:00`).

A mark at the end of the token still belongs to the sentence, and so does a comma, semicolon
or exclamation mark between a link and an Arabic word: `https://example.com,شكرا` becomes
`https://example.com، شكرا`.

`problems(text)` reports what is wrong without changing anything, as a list of dicts with
`code`, `index` and `message`. Codes are `latin-punctuation`,
`space-before-punctuation`, `missing-space-after-punctuation`, `space-after-opening-bracket`
and `unbalanced-bracket`. It is
what the `--check` flag prints, and it exits 1 when it finds something, so it works in CI.
`space-before-punctuation` also reports spaces or tabs before closing brackets and quotes, and
`missing-space-after-punctuation` also reports a tab (alone or in a run with spaces) after
punctuation or a closing bracket or quote, since that is not the one space `fix_spacing` puts
there.

`unbalanced(text)` and `mirror(text)` handle brackets: the first finds the ones without a
partner (checking nesting, so `([)]` is two problems), the second swaps each bracket for its
mirrored counterpart, which is what you do to text laid out in one direction and shown in the
other.

## What it does not do

- **It does not lay out bidirectional text.** It does not reorder words, insert directional
  marks, or implement the Unicode bidi algorithm. That is the renderer's job; this library
  only fixes the characters you hand it.
- **Adjacency is the rule, not the language of the sentence.** A comma directly after an
  Arabic word converts even inside an English sentence (`he said مرحبا, and left` becomes
  `he said مرحبا، and left`). That is deliberate: the mark sits in Arabic context. If you need
  a whole-line decision instead, pass `require_arabic=False` and call it only on lines you
  know are Arabic.
- **It does not repair prose.** No diacritics, no letter folding, no spelling. Those are
  separate jobs.
- **It does not check that a link is a link.** The shapes above are all it knows. Two Latin
  words joined by a full stop look like a host, so `left.Then` is left alone, and `1.First` with
  it. A token with another shape is treated as text and does get a space: `localhost:8080`,
  `git@host:path`, `std::vector`, a name that starts with a full stop (`.env`) and an Arabic
  file name on its own (`ملف.pdf`). After `scheme://`, a full stop, a colon or a question mark
  before an Arabic word is taken as part of the link, and so is a comma between two Arabic
  words. `to_latin` does not look for these shapes.
- **It does not know about markup.** A comma inside a code span that happens to sit next to
  Arabic will be converted like any other.

## Command line

```
shamy-tarqim "مرحبا , كيف حالك ?"     # fix the marks and the spacing
shamy-tarqim --check "مرحبا ,كيف"      # report problems; exit 1 if there are any
shamy-tarqim --check --json "..."      # the same findings as JSON
shamy-tarqim --to-latin "مرحبا، بكم"   # Arabic marks to ASCII
shamy-tarqim --to-arabic "a, b? c"     # every ASCII mark, whatever the language
shamy-tarqim --spacing-only "نص  ,نص"  # spaces only, no mark changes
shamy-tarqim --mirror "(نص)"           # mirrored brackets for the other direction
echo "مرحبا , كيف" | shamy-tarqim
```

## Contributing

Good first issues are labelled in the tracker. Tests are plain pytest, no network:

```
pip install -e .[test]
pytest
```

## License

MIT.
