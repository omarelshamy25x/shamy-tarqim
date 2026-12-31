"""Tests for the Arabic punctuation, the spacing rules and the checker."""

import os
import subprocess
import sys

import pytest

import shamy_tarqim
from shamy_tarqim import (
    ARABIC_COMMA,
    ARABIC_QUESTION,
    ARABIC_SEMICOLON,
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

ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def _run(*args, **kwargs):
    """Run the CLI as UTF-8 in both directions, whatever the platform default is."""
    kwargs.pop("text", None)
    return subprocess.run(*args, env=ENV, encoding="utf-8", errors="replace", **kwargs)


# --- the marks -------------------------------------------------------------


def test_the_arabic_marks_are_the_documented_code_points():
    assert ARABIC_COMMA == "\u060c"
    assert ARABIC_SEMICOLON == "\u061b"
    assert ARABIC_QUESTION == "\u061f"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("\u0645\u0631\u062d\u0628\u0627, \u0643\u064a\u0641", "مرحبا، كيف"),
        ("\u0644\u0627\u061f \u0644\u0645\u0627\u0630\u0627;", "لا؟ لماذا؛"),
        ("\u0623\u0643\u0644, \u0634\u0631\u0628, \u0646\u0627\u0645", "أكل، شرب، نام"),
    ],
)
def test_a_latin_mark_next_to_arabic_text_is_replaced(text, expected):
    assert to_arabic(text) == expected


def test_english_punctuation_is_left_alone():
    line = "hello, world; is it?"
    assert to_arabic(line) == line


def test_an_english_sentence_keeps_the_commas_between_its_own_words():
    line = "he said hello, and left \u0645\u0631\u062d\u0628\u0627"
    assert to_arabic(line) == line


def test_a_mark_right_after_an_arabic_word_converts_even_mid_sentence():
    # The rule is adjacency, not the language of the whole line.
    assert to_arabic("he said \u0645\u0631\u062d\u0628\u0627, and left") == "he said مرحبا، and left"


def test_every_mark_can_be_converted_when_the_language_is_known():
    assert to_arabic("a, b; c?", require_arabic=False) == "a، b؛ c؟"


def test_the_conversion_goes_back_the_other_way():
    assert to_latin("\u0645\u0631\u062d\u0628\u0627\u060c \u0643\u064a\u0641 \u062d\u0627\u0644\u0643\u061f") == "مرحبا, كيف حالك?"


def test_a_round_trip_returns_the_original():
    line = "قال: أنا بخير, شكرا; وأنت?"
    assert to_latin(to_arabic(line)) == line


def test_a_mark_at_the_start_of_arabic_text_converts():
    assert to_arabic("?\u0645\u0631\u062d\u0628\u0627") == "؟مرحبا"


@pytest.mark.parametrize("value", ["no", "False", 0, 1, None])
def test_a_require_arabic_that_is_not_a_bool_is_rejected(value):
    with pytest.raises(TypeError):
        to_arabic("hello, world", require_arabic=value)


def test_to_latin_rejects_a_require_arabic_that_is_not_a_bool():
    with pytest.raises(TypeError):
        to_latin("مرحبا، كيف", require_arabic="no")


def test_fix_rejects_a_require_arabic_that_is_not_a_bool():
    with pytest.raises(TypeError):
        fix("مرحبا , كيف", require_arabic="no")


# --- spacing ---------------------------------------------------------------


def test_a_space_before_punctuation_is_removed():
    assert fix_spacing("مرحبا ، كيف") == "مرحبا، كيف"


def test_a_missing_space_after_punctuation_is_added():
    assert fix_spacing("مرحبا،كيف") == "مرحبا، كيف"


@pytest.mark.parametrize("mark", ["،", "؛", "؟", "!"])
def test_a_tab_after_punctuation_becomes_one_space(mark):
    text = "مرحبا%s\tكيف" % mark
    assert fix_spacing(text) == "مرحبا%s كيف" % mark
    codes = [item["code"] for item in problems(text)]
    assert codes == ["missing-space-after-punctuation"]


def test_a_tab_after_a_closing_bracket_becomes_one_space():
    assert fix_spacing("(نص)\tكيف") == "(نص) كيف"


@pytest.mark.parametrize("run", [" \t", "\t ", " \t ", " \t\t"])
def test_a_space_tab_run_after_punctuation_is_fixed_and_reported(run):
    # The order of the spaces and tabs must not matter: fix_spacing()
    # squeezes every such run to one space, so problems() reports every
    # one of them, not only a run that happens to start with the tab.
    text = "مرحبا،%sكيف" % run
    assert fix_spacing(text) == "مرحبا، كيف"
    assert [item["code"] for item in problems(text)] == ["missing-space-after-punctuation"]
    assert problems(fix_spacing(text)) == []


@pytest.mark.parametrize("text, expected", [("(نص)\tكيف", "(نص) كيف"), ("(نص) \tكيف", "(نص) كيف"), ("[نص]\tكيف", "[نص] كيف"), ("«نص»\tكيف", "«نص» كيف")])
def test_a_tab_after_a_closing_bracket_or_quote_is_reported(text, expected):
    # fix_spacing() already turned this tab into one space; the reporter
    # stayed silent, so a caller could not detect it in --check.
    assert fix_spacing(text) == expected
    assert [item["code"] for item in problems(text)] == ["missing-space-after-punctuation"]
    assert problems(expected) == []


def test_no_space_after_a_closing_bracket_is_neither_fixed_nor_reported():
    # The narrower decision from #14, kept: only the tab is normalised.
    # fix_spacing() does not insert a space after a closer, so the
    # reporter must not claim one is missing.
    assert fix_spacing("(نص)كيف") == "(نص)كيف"
    assert problems("(نص)كيف") == []


def test_a_tab_before_a_closer_is_only_reported_as_space_before():
    text = "قال «نص،\t»"
    assert fix_spacing(text) == "قال «نص،»"
    assert [item["code"] for item in problems(text)] == ["space-before-punctuation"]


def test_a_tab_after_a_decimal_point_is_left_alone():
    assert fix_spacing("3.\t14") == "3.\t14"
    assert problems("3.\t14") == []


def test_a_space_tab_run_after_punctuation_keeps_the_indentation():
    assert fix_spacing("  مرحبا، \tكيف") == "  مرحبا، كيف"


def test_a_tab_between_words_is_left_alone():
    # Only the tab after punctuation is normalised; a tab between words may be
    # deliberate, for example inside a table cell.
    assert fix_spacing("مرحبا\tكيف") == "مرحبا\tكيف"
    assert problems("مرحبا\tكيف") == []


@pytest.mark.parametrize("text", ["1,\t250", "12,\t250", "1,\t2", "3,\t14", "1,\t250,000"])
def test_a_tab_after_a_number_separator_is_left_alone(text):
    # 1,250 and 1, 250 are both left alone, so a tab between two digits is too,
    # and the reporter stays quiet there for the same reason.
    assert fix_spacing(text) == text
    assert problems(text) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [("5, \t250", "5, 250"), ("1,  \t250", "1, 250"), ("1,\t 250", "1, 250"), ("12,\t\t34", "12, 34"), ("1,\t\t250", "1, 250")],
)
def test_a_space_tab_run_after_a_number_separator_is_still_squeezed(text, expected):
    # Only the single tab is exempt; a run of spaces/tabs is squeezed as usual,
    # and the reporter still stays quiet about the separator itself.
    assert fix_spacing(text) == expected
    assert problems(text) == []


def test_a_tab_after_punctuation_keeps_the_indentation():
    assert fix_spacing("  مرحبا،\tكيف") == "  مرحبا، كيف"
    assert fix_spacing("\tمرحبا،\tكيف") == "\tمرحبا، كيف"


def test_runs_of_spaces_are_squeezed():
    assert fix_spacing("مرحبا    كيف") == "مرحبا كيف"


def test_a_space_before_a_closing_bracket_is_removed():
    assert fix_spacing("(نص )") == "(نص)"


def test_a_space_after_an_opening_bracket_is_removed():
    assert fix_spacing("( نص )") == "(نص)"
    assert fix_spacing("نص [ نص ]") == "نص [نص]"
    assert fix_spacing("(نص تاني)") == "(نص تاني)"


def test_a_space_after_an_opening_bracket_is_reported():
    codes = [item["code"] for item in problems("( نص )")]
    assert codes == ["space-after-opening-bracket", "space-before-punctuation"]


@pytest.mark.parametrize("opener, closer", [("«", "»"), ("“", "”"), ("‘", "’")])
@pytest.mark.parametrize("space", [" ", "\t"])
def test_closing_quote_spacing_agrees_with_the_checker(opener, closer, space):
    text = "قال %s%sنص%s%s ثم سكت" % (opener, space, space, closer)
    expected = "قال %sنص%s ثم سكت" % (opener, closer)
    assert fix_spacing(text) == expected
    assert fix(text) == expected
    assert fix_spacing(expected) == expected
    assert problems(expected) == []
    assert problems(text) == [
        {
            "code": "space-after-opening-bracket",
            "index": text.index(opener),
            "message": "no space after %r" % opener,
        },
        {
            "code": "space-before-punctuation",
            "index": text.index(closer),
            "message": "no space before %r" % closer,
        },
    ]


@pytest.mark.parametrize("text", ["س > 5", 'قال " نص "', 'قال "نص"'])
def test_comparisons_and_ascii_quotes_keep_their_spacing(text):
    assert fix_spacing(text) == text
    assert problems(text) == []


def test_punctuation_inside_quotes_does_not_gain_a_space_before_the_closer():
    assert fix("قال « نص ! »") == "قال «نص!»"
    assert problems(fix("قال « نص ! »")) == []


def test_lines_are_kept_and_trailing_spaces_stripped():
    assert fix_spacing("سطر   \nسطر تاني") == "سطر\nسطر تاني"


@pytest.mark.parametrize("indent", ["  ", "    ", "\t", "\t  "])
def test_leading_indentation_is_kept_as_it_is(indent):
    text = "مرحبا\n%sكيف حالك" % indent
    assert fix_spacing(text) == text
    assert fix(text) == text


def test_indentation_on_the_first_line_is_kept_too():
    text = "    مرحبا بكم"
    assert fix_spacing(text) == text
    assert fix(text) == text


def test_a_nested_list_keeps_its_indentation():
    text = "قائمة:\n  - الأول\n  - الثاني\n    - فرعي"
    assert fix(text) == text
    assert fix_spacing(text) == text


def test_an_indented_code_block_stays_valid_python():
    snippet = "def greet():\n    return 'مرحبا'"
    fixed = fix(snippet)
    assert fixed == snippet
    namespace = {}
    exec(compile(fixed, "<test>", "exec"), namespace)
    assert namespace["greet"]() == "مرحبا"


def test_indentation_is_kept_while_runs_between_words_are_squeezed():
    assert fix("    مرحبا    كيف") == "    مرحبا كيف"
    assert fix_spacing("    مرحبا    كيف") == "    مرحبا كيف"


def test_indentation_is_kept_and_trailing_spaces_still_stripped():
    text = "    سطر   \n        سطر تاني   "
    expected = "    سطر\n        سطر تاني"
    assert fix_spacing(text) == expected
    assert fix(text) == expected


def test_fixing_twice_changes_nothing_with_indentation():
    text = "قائمة:\n  - الأول\n\n    مرحبا    كيف   "
    once = fix(text)
    assert fix(once) == once


def test_spacing_changes_no_mark_only_the_space():
    assert fix_spacing("مرحبا , كيف") == "مرحبا, كيف"


def test_fix_does_both():
    assert fix("مرحبا , كيف حالك ?") == "مرحبا، كيف حالك؟"


def test_fix_leaves_clean_text_alone():
    line = "أهلا بكم، كيف حالكم؟"
    assert fix(line) == line


def test_fix_does_not_eat_a_sentence_final_period():
    assert fix("انتهى الكلام .") == "انتهى الكلام."


# --- mirroring and brackets ------------------------------------------------


def test_brackets_mirror_for_the_other_direction():
    assert mirror("(a) [b] {c}") == ")a( ]b[ }c{"


def test_angle_quotes_mirror_too():
    assert mirror("\u00ab\u0646\u0635\u00bb") == "»نص«"


def test_text_without_brackets_is_unchanged_by_mirroring():
    assert mirror("مرحبا بكم") == "مرحبا بكم"


def test_a_balanced_line_has_no_bracket_problem():
    assert unbalanced("(a [b] c) «d»") == []


def test_an_unclosed_bracket_is_reported_with_its_position():
    assert unbalanced("(a") == [(0, "(")]


def test_a_mismatched_pair_is_reported():
    assert unbalanced("([)]") == [(0, "("), (2, ")")]


# --- the checker -----------------------------------------------------------


def test_a_latin_mark_next_to_arabic_is_reported():
    codes = [item["code"] for item in problems("مرحبا, كيف")]
    assert "latin-punctuation" in codes


def test_a_space_before_punctuation_is_reported():
    codes = [item["code"] for item in problems("مرحبا ، كيف")]
    assert "space-before-punctuation" in codes


def test_a_missing_space_after_punctuation_is_reported():
    codes = [item["code"] for item in problems("مرحبا،كيف")]
    assert "missing-space-after-punctuation" in codes


def test_a_clean_line_reports_nothing():
    assert problems("أهلا بكم، كيف حالكم؟") == []


def test_findings_carry_an_index_and_a_message():
    found = problems("مرحبا, كيف")
    assert found
    for item in found:
        assert isinstance(item["index"], int)
        assert item["message"]


# --- language detection ----------------------------------------------------


def test_arabic_letters_are_recognised():
    assert is_arabic("\u0645")
    assert not is_arabic("m")
    assert has_arabic("\u0645\u0631\u062d\u0628\u0627")
    assert not has_arabic("hello")


# --- the package -----------------------------------------------------------


def test_the_docstring_examples_run():
    import doctest

    failures = doctest.testmod(shamy_tarqim)
    assert failures.failed == 0


def test_the_version_is_declared():
    """One version, in two places, and they have to agree: bumping is a release step."""
    import pathlib
    import re

    pyproject = (pathlib.Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    declared = re.search(r'(?m)^version = "([^"]+)"$', pyproject).group(1)
    assert shamy_tarqim.__version__ == declared


# --- command line ----------------------------------------------------------


def test_the_cli_fixes_by_default():
    out = _run([sys.executable, "-m", "shamy_tarqim", "\u0645\u0631\u062d\u0628\u0627 , \u0643\u064a\u0641"], capture_output=True, check=True)
    assert out.stdout.strip() == "مرحبا، كيف"


def test_the_cli_converts_to_latin():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--to-latin", "\u0645\u0631\u062d\u0628\u0627\u060c"], capture_output=True, check=True)
    assert out.stdout.strip() == "مرحبا,"


def test_the_cli_mirrors():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--mirror", "(a)"], capture_output=True, check=True)
    assert out.stdout.strip() == ")a("


def test_check_exits_zero_on_clean_text():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--check", "أهلا بكم، كيف حالكم؟"], capture_output=True)
    assert out.returncode == 0
    assert out.stdout.strip() == ""


def test_check_exits_one_and_names_the_problem():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--check", "مرحبا, كيف"], capture_output=True)
    assert out.returncode == 1
    assert "latin-punctuation" in out.stdout


def test_check_can_print_json():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--check", "--json", "مرحبا, كيف"], capture_output=True)
    assert out.returncode == 1
    assert '"code"' in out.stdout


def test_check_reports_a_space_before_a_closing_quote_until_fixed():
    text = "قال «نص »"
    out = _run(
        [sys.executable, "-m", "shamy_tarqim", "--check", text], capture_output=True
    )
    assert out.returncode == 1
    assert "space-before-punctuation" in out.stdout
    fixed = _run([sys.executable, "-m", "shamy_tarqim", text], capture_output=True, check=True)
    assert fixed.stdout.strip() == "قال «نص»"
    checked = _run(
        [sys.executable, "-m", "shamy_tarqim", "--check", fixed.stdout.strip()],
        capture_output=True,
    )
    assert checked.returncode == 0
    assert checked.stdout.strip() == ""


def test_the_cli_refuses_empty_input():
    """Piping nothing in is a mistake worth naming, not a silent success."""
    out = _run([sys.executable, "-m", "shamy_tarqim"], input="", capture_output=True)
    assert out.returncode == 2
    assert "nothing to work on" in out.stderr


def test_the_cli_converts_to_arabic_everywhere():
    """--to-arabic writes the Arabic marks even where the rule would leave the ASCII one."""
    out = _run([sys.executable, "-m", "shamy_tarqim", "--to-arabic", "\u0645\u0631\u062d\u0628\u0627, \u0643\u064a\u0641"], capture_output=True, check=True)
    assert out.stdout.strip() == "\u0645\u0631\u062d\u0628\u0627\u060c \u0643\u064a\u0641"


def test_the_cli_tidies_spaces_without_touching_the_marks():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--spacing-only", "\u0645\u0631\u062d\u0628\u0627 , \u0643\u064a\u0641"], capture_output=True, check=True)
    assert out.stdout.strip() == "\u0645\u0631\u062d\u0628\u0627, \u0643\u064a\u0641"


def test_the_cli_reads_standard_input():
    out = _run([sys.executable, "-m", "shamy_tarqim"], input="\u0645\u0631\u062d\u0628\u0627 , \u0643\u064a\u0641\n", capture_output=True, check=True)
    assert out.stdout.strip() == "مرحبا، كيف"

def test_numbers_keep_internal_separators():
    # ASCII numbers keep commas and decimal points intact
    assert fix("1,000") == "1,000"
    assert fix("1,000.50") == "1,000.50"
    assert fix("3,5") == "3,5"
    assert fix_spacing("1,000.50") == "1,000.50"

    # Numbers inside Arabic sentences: internal comma stays ASCII, word comma converts
    assert fix("مرحبا 1,000.50") == "مرحبا 1,000.50"
    assert fix("السعر 1,000.50, شكرا") == "السعر 1,000.50، شكرا"
    assert to_arabic("السعر 1,000, شكرا") == "السعر 1,000، شكرا"

    # Arabic-Indic digits and Arabic number separators (U+066B ٫ and U+066C ٬)
    assert fix("١٬٠٠٠") == "١٬٠٠٠"
    assert fix("١٬٠٠٠٫٥٠") == "١٬٠٠٠٫٥٠"
    assert fix("السعر ١٬٠٠٠٫٥٠، شكرا") == "السعر ١٬٠٠٠٫٥٠، شكرا"

    # Normal word punctuation still gets spaced and converted
    assert fix("مرحبا, كيف") == "مرحبا، كيف"
    assert fix("مرحبا,كيف") == "مرحبا، كيف"

    # problems() does not report errors on valid number separators
    assert problems("1,000.50") == []
    assert problems("السعر 1,000.50") == []
    assert problems("١٬٠٠٠٫٥٠") == []

    # Round-trip check requested by maintainer: problems(fix(text)) must be empty
    for sample in [
        "1,000.50",
        "مرحبا 1,000.50",
        "السعر 1,000.50, شكرا",
        "١٬٠٠٠٫٥٠",
        "مرحبا,كيف 3,5",
    ]:
        assert problems(fix(sample)) == []

# --- links, emails, paths and times ----------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        # The four cases from #10.
        "انظر إلى https://example.com/docs?a=1 للتفاصيل",
        "راسلني على omar@example.com",
        "افتح C:\\Users\\omar\\notes.txt",
        "شارك في github.com/omarelshamy25x/shamy-tarqim",
        # The same shapes on their own.
        "https://example.com",
        "a.b@example.com",
        "/usr/local/file.txt",
        "C:/x/y.py",
        "notes.txt",
        # Every mark a link can carry, and an Arabic page name.
        "https://example.com:8080/a,b;c!d%20e?f=1&g=a:b#h.i",
        "https://ar.wikipedia.org/wiki/القاهرة?action=raw",
        "https://ar.wikipedia.org/wiki/سانتا_مونيكا،_كاليفورنيا",
        "https://example.com/search?q=قهوة,شاي",
        "https://موقع.مصر/صفحة",
        "https://example.com/a)b",
        "example.com:8080/a?b=1,2",
        "example.com?a=1",
        "mailto:omar@example.com?subject=a,b",
        # Paths, including ones that start with a dot or hold an Arabic name.
        "افتح ./run.sh ثم ../lib/a.py",
        "انسخ ~/.config/app.toml",
        "افتح src/.env و src/app.py:12",
        "افتح a/../b.txt",
        "افتح C:\\مستندات\\ملف.pdf",
        "افتح /مجلد/ملف.txt",
        "افتح \\\\server\\share\\a.txt",
        "افتح ملف résumé.pdf",
        # Times and dates.
        "الاجتماع الساعة 12:30.",
        "الساعة ١٢:٣٠",
        "من 12:30:45 إلى 13:00",
        "التاريخ 2026/12/09",
        "بتاريخ 2026-12-09T12:30:00Z",
    ],
)
def test_a_link_an_email_a_path_and_a_time_are_left_alone(text):
    assert fix(text) == text
    assert fix(text, require_arabic=False) == text
    assert fix_spacing(text) == text
    assert problems(text) == []


@pytest.mark.parametrize(
    "text, expected",
    [
        # The mark after a link belongs to the sentence.
        ("زوروا https://example.com/a?b=1, شكرا", "زوروا https://example.com/a?b=1، شكرا"),
        ("زوروا https://example.com/a?b=1 , شكرا", "زوروا https://example.com/a?b=1، شكرا"),
        ("زوروا https://example.com/a،شكرا", "زوروا https://example.com/a، شكرا"),
        ("زوروا https://example.com/a,شكرا", "زوروا https://example.com/a، شكرا"),
        ("زوروا (https://example.com/a),شكرا", "زوروا (https://example.com/a)، شكرا"),
        ("زوروا «https://example.com/a»,شكرا", "زوروا «https://example.com/a»، شكرا"),
        ("زوروا https://example.com/a_(b), شكرا", "زوروا https://example.com/a_(b)، شكرا"),
        ("زوروا https://example.com .", "زوروا https://example.com."),
        ("الموقع:https://example.com", "الموقع: https://example.com"),
        ("راسلني على omar@example.com,شكرا", "راسلني على omar@example.com، شكرا"),
        ("راسلني على omar@example.com.شكرا", "راسلني على omar@example.com. شكرا"),
        ("افتح C:\\a\\b.txt,ثم أغلقه", "افتح C:\\a\\b.txt، ثم أغلقه"),
        ("الموعد:12:30,لا تتأخر", "الموعد: 12:30، لا تتأخر"),
        ("مرحبا,كيف notes.txt ?", "مرحبا، كيف notes.txt?"),
    ],
)
def test_the_punctuation_around_a_link_is_still_fixed(text, expected):
    assert fix(text) == expected
    assert problems(text) != []
    assert problems(expected) == []


@pytest.mark.parametrize(
    "text, expected",
    [
        ("مرحبا,كيف", "مرحبا، كيف"),
        ("مرحبا , كيف", "مرحبا، كيف"),
        ("انتهى.شكرا", "انتهى. شكرا"),
        ("Hello,world", "Hello, world"),
        ("قال Hello,world ثم سكت", "قال Hello, world ثم سكت"),
        ("wait...what", "wait... what"),
        ("hello .world", "hello. world"),
        ("نعم/لا,ثم", "نعم/لا، ثم"),
    ],
)
def test_a_mark_between_words_is_still_punctuation(text, expected):
    assert fix(text) == expected
    assert problems(expected) == []


@pytest.mark.parametrize(
    "text, expected",
    [
        # The shape of a host or a file name, so not repaired.
        ("He left.Then he came back", "He left.Then he came back"),
        ("1.First", "1.First"),
        # Still inside the link, as far as the shape can tell.
        ("https://example.com.شكرا", "https://example.com.شكرا"),
        ("https://example.com/القاهرة,شكرا", "https://example.com/القاهرة,شكرا"),
        # Not one of the shapes, so the mark is still taken for punctuation.
        ("localhost:8080", "localhost: 8080"),
        ("git@host:path", "git@host: path"),
        ("std::vector", "std:: vector"),
        ("احذف .env", "احذف. env"),
        ("ملف.pdf", "ملف. pdf"),
    ],
)
def test_the_limits_the_readme_names(text, expected):
    assert fix(text) == expected
    assert problems(expected) == []


def test_the_brackets_of_a_link_do_not_hide_the_ones_around_it():
    assert problems("(https://example.com/a_(b))") == []
    assert [(item["code"], item["index"]) for item in problems("(https://example.com/a_(b)")] == [("unbalanced-bracket", 0)]


def test_check_is_silent_about_a_link():
    out = _run([sys.executable, "-m", "shamy_tarqim", "--check", "انظر إلى https://example.com/docs?a=1 للتفاصيل"], capture_output=True)
    assert out.returncode == 0
    assert out.stdout.strip() == ""
