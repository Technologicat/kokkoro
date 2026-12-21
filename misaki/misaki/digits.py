"""Digit groups and dashes in running text, for the languages' text normalizers: the hyphen's typographic variants
made plain, thousands written with spaces joined, phone numbers read digit by digit, and a range's dash read as the
language's word, and a sentence dash written as the em-dash."""

import re

__all__ = ["plain_hyphens", "join_grouped_thousands", "read_phone_numbers", "read_arxiv_ids", "read_ranges",
           "sentence_dashes"]

# The hyphen (U+2010) and the non-breaking hyphen (U+2011), which typesetting uses for a hyphen that must not break a
# line: hyphens in meaning, written as the ASCII one.
_HYPHENS_RE = re.compile("[\u2010\u2011]")


def plain_hyphens(text):
    """Replace the hyphen's typographic variants with the ASCII hyphen-minus, which the other rules look for."""
    return _HYPHENS_RE.sub("-", text)


# The spaces typography puts between digit groups: no-break (U+00A0), figure (U+2007), thin (U+2009) and narrow
# no-break (U+202F).
_TYPOGRAPHIC_SPACE_RE = re.compile(r"(?<=\d)[\u00a0\u2007\u2009\u202f](?=\d)")

# Thousands separated by spaces ("25 000", "1 000 000"): a leading group of one to three digits, not starting with a
# zero, then groups of exactly three. So a year beside a count ("2014 500") stays two numbers, and a phone number
# ("040 123456") is left alone, a number not starting with a zero. Not after a digit, comma or period, so the end of
# a decimal fraction is not taken for a number of its own.
_GROUPED_THOUSANDS_RE = re.compile(r"(?<![\d,.])[1-9]\d{0,2}(?: \d{3})+(?!\d)")


def join_grouped_thousands(text):
    """Join thousands written with spaces into one number: "25 000" becomes "25000".

    Any of the spaces typography uses between digit groups counts, and is first replaced by a plain one.
    """
    text = _TYPOGRAPHIC_SPACE_RE.sub(" ", text)
    return _GROUPED_THOUSANDS_RE.sub(lambda m: m.group(0).replace(" ", ""), text)


# A phone number, for a language that has no range rule of its own to run first: digit groups separated by spaces or
# hyphens, either two or more starting with "0" or "+" ("040 123456", "+44 20 7946 0958"), or three or more
# ("555-123-4567"). So a range ("1990-1995", "12-15") is not one: two groups, and no leading zero. Nor is an ISO
# date ("2026-12-19"), which has three. A period after it may end the sentence; one before a digit is part of
# something else.
_PHONE_NUMBER_RE = re.compile(r"(?<![\w.:+])(?!\d{4}-\d{2}-\d{2}(?![\w-]))"
                              r"(?:(?:\+|0)\d{0,4}(?:[ -]\d{2,6})+|\d{2,4}(?:[ -]\d{2,6}){2,})(?![\w:]|\.\d)")


def read_phone_numbers(text, digit_words, *, plus="plus"):
    """Write out phone numbers digit by digit, with `digit_words` (the words for 0 to 9, in order).

    A leading "+" is read as `plus`. Run `join_grouped_thousands` first, so that thousands are not read as a phone
    number.
    """
    def read(match):
        number = match.group(0)
        words = [plus] if number.startswith("+") else []
        words += [digit_words[int(d)] for d in number if d.isdigit()]
        return " ".join(words)
    return _PHONE_NUMBER_RE.sub(read, text)


# An arXiv identifier ("2612.19433", "arXiv:0905.1234v2"): the year and the month, a period, and a four- or five-digit
# number, optionally a version. Specific enough to read wherever it stands: the month is 01-12, and no number has a
# thousands group of four or five digits. Bounded by Latin letters and digits only, so that Japanese, written without
# spaces, may stand right beside it ("IDは2612.19433です").
_ARXIV_RE = re.compile(r"(?<![A-Za-z0-9_.:])(arXiv:)?(\d{2})(0[1-9]|1[0-2])\.(\d{4,5})(?:v(\d+))?"
                       r"(?![A-Za-z0-9_]|\.\d)")


def read_arxiv_ids(text, year_words, digit_words, *, point, version):
    """Write out arXiv identifiers as they are said: the year and the month each by `year_words` (two digits ->
    words, as the language says a year: "26" as *twenty-six*, *kaksi kuusi*), `point` for the period, the rest
    digit by digit with `digit_words` (the words for 0 to 9, in order), and a version by `version` (an int -> words).

    Run it before `read_phone_numbers` and `read_ranges`, which would take the digits for their own."""
    def read(m):
        prefix, year, month, number, maybe_version = m.groups()
        words = [year_words(year), year_words(month), point] + [digit_words[int(d)] for d in number]
        if maybe_version:
            words.append(version(int(maybe_version)))
        return (prefix or "") + " ".join(words)
    return _ARXIV_RE.sub(read, text)


# A range of two numbers, or of two clock times, joined by a hyphen, a figure dash or an en dash ("1990-1995",
# "12–15", "1,5-2,5", "12:30-13:00"), with or without spaces around the dash. Not a phone number or a date: neither
# number may start with a zero ("040-123456"), and the range may not continue with another dash ("555-123-4567",
# "2026-12-19"), nor be part of a longer token ("A4-12").
_NUMBER = r"(?!0\d)\d+(?:[.,]\d+)*"
_TIME = r"\d{1,2}:\d{2}"
_DASH = r" ?[-\u2012\u2013] ?"  # a hyphen, a figure dash or an en dash
_RANGE_RE = re.compile(rf"(?<![\w.,:+\-\u2012\u2013])(?:({_TIME}){_DASH}({_TIME})|({_NUMBER}){_DASH}({_NUMBER}))"
                       rf"(?![\w\-\u2012\u2013:]|[.,]\d)")


def read_ranges(text, word):
    """Write the dash of a range of numbers or clock times as the language's word for it ("bis", "to"): "1990-1995"
    becomes "1990 bis 1995", for the numbers and times to be written out afterwards.

    Run `read_phone_numbers` first in a language that uses it, since a range rule does not know a phone number.
    """
    def read(match):
        start, end = (match.group(1), match.group(2)) if match.group(1) else (match.group(3), match.group(4))
        return f"{start} {word} {end}"
    return _RANGE_RE.sub(read, text)


# An en-dash or a hyphen with a space on either side and a word on either side of those: the sentence dash, as Finnish
# and German write it, or as it is typed.
_SENTENCE_DASH_RE = re.compile(r"(?<=\S)( +)[-\u2013]( +)(?=\S)")


def sentence_dashes(text):
    """Write a sentence dash, a spaced en-dash or hyphen between words, as the em-dash: espeak drops both, and Kokoro's
    vocabulary has only the em-dash ("näki sen – huone" and "näki sen - huone" become "näki sen — huone").

    Run `read_ranges` first, since a spaced dash between numbers is a range's.
    """
    return _SENTENCE_DASH_RE.sub("\\1\u2014\\2", text)
