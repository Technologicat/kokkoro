"""Unit expressions after a number (misaki.units): what is recognized, and the factors it is made of."""

import re

import pytest

from misaki.units import EXPRESSION, EXPRESSION_END, Factor, Unit, parse

MEASURE = re.compile(rf"\d+ ?({EXPRESSION}){EXPRESSION_END}")


def parsed(text):
    """The `Unit` of the first measure in `text`, None if it is declined, or False if no expression matched."""
    m = MEASURE.search(text)
    return parse(m.group(1)) if m else False


@pytest.mark.parametrize("text, expected", [
    ("5 km", Unit((Factor("kilo", "meter"),))),
    ("5 mm²", Unit((Factor("milli", "meter", 2),))),
    ("5 m2", Unit((Factor("", "meter", 2),))),
    ("3 \u00b5m", Unit((Factor("micro", "meter"),))),   # the micro sign
    ("3 \u03bcm", Unit((Factor("micro", "meter"),))),   # the Greek mu
    ("1013 hPa", Unit((Factor("hecto", "pascal"),))),
    ("5 min", Unit((Factor("", "minute"),))),
    ("5 mA", Unit((Factor("milli", "ampere"),))),
    ("5 kg m/s²", Unit((Factor("kilo", "gram"), Factor("", "meter")), (Factor("", "second", 2),))),
    ("75 J/(mol K)", Unit((Factor("", "joule"),), (Factor("", "mole"), Factor("", "kelvin")))),
    ("50 s⁻¹", Unit((), (Factor("", "second"),))),
    ("5 m^-2", Unit((), (Factor("", "meter", 2),))),
    ("30 N·m", Unit((Factor("", "newton"), Factor("", "meter")))),
    ("100 km/h", Unit((Factor("kilo", "meter"),), (Factor("", "hour"),))),
])
def test_parse(text, expected):
    assert parsed(text) == expected


@pytest.mark.parametrize("text", [
    "Kotikatu 5 A 12",  # a bare A, B or K alone: a staircase, or thousands
    "Kotikatu 5 B",
    "Tulos 5 K",
    "Arvot 5 m s ja",   # units joined by a space alone, with no operator or exponent, may be words
])
def test_declined(text):
    assert parsed(text) is None


def test_a_word_after_a_unit_is_not_part_of_it():
    assert parsed("Matka 5 m on pitkä") == Unit((Factor("", "meter"),))


def test_single():
    assert parsed("5 km").is_single
    assert not parsed("5 km²").is_single
    assert not parsed("5 m/s").is_single


def test_no_prefix_on_hour_and_minute():
    assert parsed("5 kh") is False
    assert parsed("5 kmin") is False
