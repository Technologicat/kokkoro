"""Digit groups in running text, for the languages' text normalizers: thousands written with spaces, and phone
numbers read digit by digit."""

import re

__all__ = ["join_grouped_thousands", "read_phone_numbers"]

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
# date ("2026-12-19"), which has three.
_PHONE_NUMBER_RE = re.compile(r"(?<![\w.:+])(?!\d{4}-\d{2}-\d{2}(?![\w-]))"
                              r"(?:(?:\+|0)\d{0,4}(?:[ -]\d{2,6})+|\d{2,4}(?:[ -]\d{2,6}){2,})(?![\w.:])")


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
