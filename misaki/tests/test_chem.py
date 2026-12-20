"""Chemical formulas (misaki.chem.read_formulas): element symbols spelled, counts read, subscript or plain."""

import pytest

from misaki.chem import read_formulas


def read(text):
    return read_formulas(text, str.upper, str)  # letters as capitals and counts as digits, to see the structure


@pytest.mark.parametrize("text, expected", [
    ("C₈H₁₀N₄O₂", "C 8 H 10 N 4 O 2"),  # subscripts
    ("C8H10N4O2", "C 8 H 10 N 4 O 2"),  # plain digits, as typed
    ("H2O", "H 2 O"),                   # a count of one is not written
    ("Ag2O", "A-G 2 O"),                # a two-letter symbol: its letters hyphen-joined
    ("Co2", "C-O 2"),                   # cobalt, two letters, against CO2's carbon and oxygen
    ("CO2", "C O 2"),
    ("NaCl", "N-A C-L"),                # no count: two symbols, one of two letters
    ("HCl", "H C-L"),
    ("NaOH", "N-A O H"),                # ending in a hydroxide
])
def test_formula(text, expected):
    assert read(f"is {text} now") == f"is {expected} now"


@pytest.mark.parametrize("text", [
    "CO",      # no count, and no symbol of two letters
    "NaN",     # not a number, read as a word: it ends in a single capital
    "TaY",     # an organization's abbreviation, as a university's often is
    "GeV",     # a unit
    "A4",      # A is no element
    "He",      # an element alone, or a word
    "COVID",   # letters that are not all element symbols
])
def test_not_a_formula(text):
    assert read(f"is {text} now") == f"is {text} now"
