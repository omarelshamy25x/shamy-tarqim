"""The punctuation Arabic actually uses, and the spacing rules that go with it.

Arabic has its own comma ``،``, semicolon ``؛`` and question mark ``؟``. Most text that is
typed on a phone or pasted from a Latin document carries the ASCII ``;`` and ``?`` instead,
and the Arabic comma is left as a Latin one. The two sets do not render the same: a Latin
question mark inside an Arabic line reads as a mistake to any Arabic reader.

This module converts between the two sets, but only where the punctuation sits next to Arabic
text, so a line that is mostly English with one Arabic name in it keeps its own punctuation.
"""

from __future__ import annotations

import re

#: The Arabic comma, semicolon and question mark.
ARABIC_COMMA = "\u060c"
ARABIC_SEMICOLON = "\u061b"
ARABIC_QUESTION = "\u061f"

#: Latin punctuation to its Arabic counterpart.
TO_ARABIC = {",": ARABIC_COMMA, ";": ARABIC_SEMICOLON, "?": ARABIC_QUESTION}

#: The same table, read the other way.
TO_LATIN = {value: key for key, value in TO_ARABIC.items()}

#: Punctuation that never takes a space before it, in either set.
NO_SPACE_BEFORE = ",;?.:!%" + ARABIC_COMMA + ARABIC_SEMICOLON + ARABIC_QUESTION + "\u066a"

#: Closing brackets and paired quotes, which never take a space before them.
CLOSERS = ")]}\u00bb\u201d\u2019"

#: Opening brackets and quotes, which never take a space after them.
OPENERS = "([{<\u00ab\u201c\u2018"

#: Bracket and quote pairs, as (left, right). Used to check that they balance.
PAIRS = {
    "(": ")",
    "[": "]",
    "{": "}",
    "\u00ab": "\u00bb",
    "\u201c": "\u201d",
    "\u2018": "\u2019",
}

#: The Unicode BidiMirroring counterparts for the bracket characters.
MIRROR = {
    "(": ")", ")": "(",
    "[": "]", "]": "[",
    "{": "}", "}": "{",
    "<": ">", ">": "<",
    "\u00ab": "\u00bb", "\u00bb": "\u00ab",
    "\u2039": "\u203a", "\u203a": "\u2039",
}

_ARABIC_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))


_DIGITS = frozenset("0123456789\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")
_NUMBER_SEPS = frozenset(",.\u066b\u066c")


def _is_number_separator(text: str, index: int) -> bool:
    return (
        0 < index < len(text) - 1
        and text[index] in _NUMBER_SEPS
        and text[index - 1] in _DIGITS
        and text[index + 1] in _DIGITS
    )


def _is_number_separator_across_tabs(text: str, index: int) -> bool:
    """True when ``text[index]`` separates two numbers across a run of spaces/tabs.

    ``1,250`` and ``1, 250`` are both left alone, so ``1,\\t250`` is too: the
    mark is a number separator when a digit sits before it and the first
    non-space character after the run is a digit.
    """
    if not (0 < index < len(text) - 1 and text[index] in _NUMBER_SEPS and text[index - 1] in _DIGITS):
        return False
    following = index + 1
    while following < len(text) and text[following] in " \t":
        following += 1
    return following > index + 1 and following < len(text) and text[following] in _DIGITS


def is_arabic(char: str) -> bool:
    """True when ``char`` is an Arabic letter or mark."""
    code = ord(char)
    for low, high in _ARABIC_RANGES:
        if low <= code <= high:
            return True
    return False


def has_arabic(text: str) -> bool:
    """True when ``text`` contains at least one Arabic character."""
    return any(is_arabic(char) for char in text)


def _neighbour_is_arabic(text: str, index: int) -> bool:
    """True when Arabic text sits on either side of ``index``, spaces skipped."""
    left = index - 1
    while left >= 0 and text[left].isspace():
        left -= 1
    if left >= 0 and is_arabic(text[left]):
        return True
    right = index + 1
    while right < len(text) and text[right].isspace():
        right += 1
    return right < len(text) and is_arabic(text[right])


# A mark can also hold a token together: the colon in ``https://``, the full stop in
# ``notes.txt``. The shapes below are the tokens whose marks are never punctuation. They are
# named one by one, so a mark that is in none of them (``Hello,world``) is still repaired.

# The Arabic ranges without their punctuation: letters, vowel marks and digits.
_ARABIC_CHARS = r"\u0620-\u0669\u066e-\u06d3\u06d5-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufefc"
_NAME_CHARS = r"0-9A-Za-z\u00c0-\u024f_\-"
_NAME = f"[{_NAME_CHARS}]+"
_NAME_START = f"(?<![{_NAME_CHARS}])"
_HOST = rf"{_NAME}(?:\.{_NAME})+"
# The rest of a link or a path runs up to a space, a quote or an angle bracket. A comma
# between two Arabic letters may be part of a page name. After anything else, an Arabic mark,
# or a Latin one with Arabic right behind it, is back in the sentence.
_SENTENCE_MARK = f"(?<![{_ARABIC_CHARS}])(?:[\u060c\u061b\u061f]|[,;!](?=[{_ARABIC_CHARS}]))"
_REST = rf'(?:(?!{_SENTENCE_MARK})[^\s<>"\u00ab\u00bb\u201c\u201d\u2018\u2019])*'

_TOKEN_SHAPES = (
    # https://example.com/docs?a=1
    rf"[A-Za-z][A-Za-z0-9+.\-]{{0,30}}://{_REST}",
    # mailto:omar@example.com
    rf"{_NAME_START}mailto:(?=[{_NAME_CHARS}]){_REST}",
    # omar@example.com
    rf"(?<![{_NAME_CHARS}.%+'])[{_NAME_CHARS}.%+']+@{_HOST}",
    # C:\Users\omar\notes.txt, C:/x/y.py, ~/a.toml, ./run.sh, \\server\a.txt, /usr/a.txt
    rf"(?<![\w./\\])(?:[A-Za-z]:[/\\]|~/|\.{{1,2}}[/\\]|\\\\|/(?=[{_NAME_CHARS}.]|[{_ARABIC_CHARS}{_NAME_CHARS}]+/)){_REST}",
    # example.com:8080/a?b=1
    rf"{_NAME_START}{_HOST}(?::[0-9]+)?(?:/|\?{_NAME}=){_REST}",
    # example.com, notes.txt, src/app.py:12
    rf"{_NAME_START}{_NAME}(?:(?:\.|[/\\](?:\.{{1,2}}[/\\])*\.?){_NAME})+(?::[0-9]+)*",
    # 12:30
    "[0-9\u0660-\u0669]+(?::[0-9\u0660-\u0669]+)+",
)
_TOKEN_RE = re.compile("|".join(_TOKEN_SHAPES))
_TOKEN_MARKS_RE = re.compile("[%s]" % re.escape(NO_SPACE_BEFORE + "()[]{}"))


def _hide_token(match) -> str:
    """The matched token with its marks replaced by letters, except the ones that end it."""
    token = match.group(0)
    end = len(token)
    spare = {closer: token.count(closer) - token.count(opener) for opener, closer in ("()", "[]", "{}")}
    while end and (token[end - 1] in NO_SPACE_BEFORE or spare.get(token[end - 1], 0) > 0):
        end -= 1
        if token[end] in spare:
            spare[token[end]] -= 1
    return _TOKEN_MARKS_RE.sub("x", token[:end]) + token[end:]


def _hide_tokens(text: str) -> str:
    """``text`` with the marks inside links, emails, paths and times replaced by letters.

    The result has the same length and the same spaces, so an index into it is an index into
    ``text``. :func:`to_arabic`, :func:`fix_spacing` and :func:`problems` all look for
    punctuation in this copy, which is what keeps the fixer and the checker in agreement.
    """
    return _TOKEN_RE.sub(_hide_token, text)


def _check_require_arabic(value: bool) -> None:
    if not isinstance(value, bool):
        raise TypeError("require_arabic must be a bool, got %s" % type(value).__name__)


def to_arabic(text: str, require_arabic: bool = True) -> str:
    """Replace Latin ``,`` ``;`` ``?`` with ``،`` ``؛`` ``؟``.

    With ``require_arabic`` (the default) a mark is only replaced when Arabic text sits next
    to it, so an English sentence keeps its own punctuation. Set it to ``False`` to convert
    every one of them, which is what you want for text you already know is Arabic. A mark
    inside a link, an email address or a path is never replaced.
    """
    _check_require_arabic(require_arabic)
    out = []
    hidden = _hide_tokens(text)
    for index, char in enumerate(text):
        replacement = TO_ARABIC.get(hidden[index])
        if replacement is None or _is_number_separator(text, index) or (require_arabic and not _neighbour_is_arabic(text, index)):
            out.append(char)
        else:
            out.append(replacement)
    return "".join(out)


def to_latin(text: str, require_arabic: bool = True) -> str:
    """Replace ``،`` ``؛`` ``؟`` with ``,`` ``;`` ``?``.

    The mirror of :func:`to_arabic`, for text that is going into a Latin document or a
    database column that only takes ASCII.
    """
    _check_require_arabic(require_arabic)
    out = []
    for index, char in enumerate(text):
        replacement = TO_LATIN.get(char)
        if replacement is None or (require_arabic and not _neighbour_is_arabic(text, index)):
            out.append(char)
        else:
            out.append(replacement)
    return "".join(out)


_MARKS = NO_SPACE_BEFORE + CLOSERS
_NO_SPACE_BEFORE_RE = re.compile(r"[ \t]+([%s])" % re.escape(_MARKS))
_SPACE_AFTER_RE = re.compile(r"([%s])(?=[^\s%s])" % (re.escape(NO_SPACE_BEFORE), re.escape(_MARKS)))
# A tab right after punctuation or a closing bracket is the spacing the docstring
# promises to normalise to one space. A tab between two words may be deliberate
# (a table cell, say), so only a tab in this position is touched.
_TAB_AFTER_RE = re.compile(r"([%s])\t[ \t]*(?=[^\s%s])" % (re.escape(_MARKS), re.escape(_MARKS)))
_NO_SPACE_AFTER_OPENER_RE = re.compile(r"([%s])[ \t]+" % re.escape(OPENERS))
_RUNS_RE = re.compile(r"[ \t]{2,}")


def fix_spacing(text: str) -> str:
    """Tidy the spaces around punctuation, without touching the words.

    Removes a space before punctuation or a closing bracket or quote and after an opener,
    puts exactly one space after
    punctuation when something follows it, squeezes runs of spaces between words, and strips
    trailing spaces at the end of each line. A run of spaces or tabs at the start of a line is
    indentation, not spacing between words, so it is kept exactly as it is. Newlines and the
    words themselves are left alone, and so are links, email addresses, paths and times.
    """
    lines = []
    for original, line in zip(text.split("\n"), _hide_tokens(text).split("\n")):
        line = line.rstrip()
        margin = len(line) - len(line.lstrip(" \t"))
        indent, line = line[:margin], line[margin:]
        line = _NO_SPACE_BEFORE_RE.sub(r"\1", line)
        line = _NO_SPACE_AFTER_OPENER_RE.sub(r"\1", line)
        line = _TAB_AFTER_RE.sub(
            lambda m: m.group(0) if _is_number_separator_across_tabs(line, m.start()) else m.group(1) + " ",
            line,
        )
        line = _SPACE_AFTER_RE.sub(lambda m: m.group(1) if _is_number_separator(line, m.start()) else m.group(1) + " ",line,)
        line = _RUNS_RE.sub(" ",line)
        # Only spaces and tabs were added or removed, so the other characters are still in
        # their order and the hidden marks can be put back.
        kept = (char for char in original if char not in " \t")
        lines.append(indent + "".join(char if char in " \t" else next(kept) for char in line))
    return "\n".join(lines)


def mirror(text: str) -> str:
    """Swap every bracket and angle quote for its mirror counterpart.

    This is what you do to a string that was laid out in one direction and is being shown in
    the other: the characters stay in place, but ``(`` becomes ``)`` so a right-to-left
    rendering still reads as a bracket opening where it should.
    """
    return "".join(MIRROR.get(char, char) for char in text)


def unbalanced(text: str) -> list:
    """Return the brackets in ``text`` that have no partner, in the order they appear.

    Each entry is a ``(index, char)`` pair. Nesting order is checked too, so ``([)]`` counts
    as two problems rather than none.
    """
    stack = []
    problems = []
    closing = {value: key for key, value in PAIRS.items()}
    for index, char in enumerate(text):
        if char in PAIRS:
            stack.append((index, char))
        elif char in closing:
            if stack and stack[-1][1] == closing[char]:
                stack.pop()
            else:
                problems.append((index, char))
    problems.extend(stack)
    problems.sort()
    return problems


def problems(text: str) -> list:
    """Report what is wrong with the punctuation in ``text``, without changing anything.

    Returns a list of dicts with ``code``, ``index`` and a short ``message``. The codes are
    ``latin-punctuation`` (an ASCII mark next to Arabic text), ``space-before-punctuation``,
    ``missing-space-after-punctuation``, ``space-after-opening-bracket`` and
    ``unbalanced-bracket``.

    ``space-before-punctuation`` also covers spaces before closing brackets and quotes.
    ``missing-space-after-punctuation`` also covers a tab, alone or in a run with spaces,
    after punctuation or a closing bracket or quote: that is not the one space
    :func:`fix_spacing` puts there, so it is reported until it is fixed.

    The marks inside a link, an email address, a path or a time are not punctuation, so they
    are never reported.
    """
    text = _hide_tokens(text)
    found = []
    for index, char in enumerate(text):
        if char in TO_ARABIC and not _is_number_separator(text, index) and _neighbour_is_arabic(text, index):
            found.append(
                {
                    "code": "latin-punctuation",
                    "index": index,
                    "message": "use %r instead of %r next to Arabic text" % (TO_ARABIC[char], char),
                }
            )
        if char in NO_SPACE_BEFORE + CLOSERS and index and text[index - 1] in " \t":
            found.append(
                {
                    "code": "space-before-punctuation",
                    "index": index,
                    "message": "no space before %r" % char,
                }
            )
        if char in NO_SPACE_BEFORE + CLOSERS and index + 1 < len(text) and not _is_number_separator(text, index):
            nxt = text[index + 1]
            if nxt in " \t":
                # A run containing a tab is not the one space fix_spacing()
                # puts here: it normalises a tab after punctuation or a
                # closing bracket or quote, and squeezes a space/tab run to
                # one space. Report such a run the same way a missing space
                # is reported, so the reporter and the fixer agree whatever
                # order the spaces and tabs come in. A run of spaces alone
                # is still left unreported, as before, and nothing is
                # reported when only a closer, the end of the line or the
                # rest of a number follows the run.
                following = index + 1
                while following < len(text) and text[following] in " \t":
                    following += 1
                missing = (
                    "\t" in text[index + 1 : following]
                    and following < len(text)
                    and not text[following].isspace()
                    and text[following] not in NO_SPACE_BEFORE + CLOSERS
                    and not _is_number_separator_across_tabs(text, index)
                )
            else:
                # No space at all. Only punctuation gains one from
                # fix_spacing(); a closing bracket hard against the next
                # word is left as it is, so it is not reported either.
                missing = (
                    char in NO_SPACE_BEFORE
                    and not nxt.isspace()
                    and nxt not in NO_SPACE_BEFORE + CLOSERS
                )
            if missing:
                found.append(
                    {
                        "code": "missing-space-after-punctuation",
                        "index": index,
                        "message": "a space belongs after %r" % char,
                    }
                )
        if char in OPENERS:
            following = index + 1
            has_space = following < len(text) and text[following] in " \t"
            while following < len(text) and text[following] in " \t":
                following += 1
            if has_space and following < len(text):
                found.append(
                    {
                        "code": "space-after-opening-bracket",
                        "index": index,
                        "message": "no space after %r" % char,
                    }
                )
    for index, char in unbalanced(text):
        found.append(
            {
                "code": "unbalanced-bracket",
                "index": index,
                "message": "%r has no partner" % char,
            }
        )
    found.sort(key=lambda item: (item["index"], item["code"]))
    return found


def fix(text: str, require_arabic: bool = True) -> str:
    """Convert the punctuation next to Arabic text and tidy the spacing around it."""
    _check_require_arabic(require_arabic)
    return fix_spacing(to_arabic(text, require_arabic=require_arabic))
