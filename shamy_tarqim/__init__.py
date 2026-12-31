"""shamy-tarqim: the punctuation Arabic uses, and the spacing around it.

Arabic has its own comma ``،``, semicolon ``؛`` and question mark ``؟``. Text typed on a phone
or pasted from a Latin document usually carries ``,`` ``;`` ``?`` instead, which reads as a
mistake to an Arabic reader. This library converts the marks next to Arabic text, leaves the
punctuation of English text alone, tidies the spaces around punctuation, and reports what is
wrong without changing anything.

    >>> from shamy_tarqim import fix
    >>> fix("مرحبا , كيف حالك ?")
    'مرحبا، كيف حالك؟'
"""

from __future__ import annotations

from ._punct import (
    ARABIC_COMMA,
    ARABIC_QUESTION,
    ARABIC_SEMICOLON,
    MIRROR,
    PAIRS,
    fix,
    fix_spacing,
    has_arabic,
    is_arabic,
    mirror,
    problems,
    to_arabic,
    to_latin,
    unbalanced,
)

__version__ = "0.1.1"

__all__ = [
    "fix",
    "fix_spacing",
    "to_arabic",
    "to_latin",
    "problems",
    "unbalanced",
    "mirror",
    "has_arabic",
    "is_arabic",
    "ARABIC_COMMA",
    "ARABIC_SEMICOLON",
    "ARABIC_QUESTION",
    "MIRROR",
    "PAIRS",
]
