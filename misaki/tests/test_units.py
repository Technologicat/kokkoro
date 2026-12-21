"""Unit expressions after a number (misaki.units): what is recognized, and the factors it is made of."""

import re

import pytest

from misaki import units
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
    ("3 Qm", Unit((Factor("quetta", "meter"),))),        # the full range of prefixes
    ("2 qg", Unit((Factor("quecto", "gram"),))),
    ("5 dam", Unit((Factor("deca", "meter"),))),         # centi, deci, deca and hecto on any base
    ("3 hs", Unit((Factor("hecto", "second"),))),
    ("5 GiB", Unit((Factor("gibi", "byte"),))),          # the binary prefixes, on bytes and bits
    ("20 dB", Unit((Factor("", "decibel"),))),           # decibel, not decibyte
    ("5 ha", Unit((Factor("", "hectare"),))),
    ("5 s⁰", Unit((Factor("", "second", 0),))),          # a superscript zero
    ("5 m^10", Unit((Factor("", "meter", 10),))),        # an exponent of more than one digit
    ("5 ft", Unit((Factor("", "foot"),))),
    ("60 mph", Unit((Factor("", "mile"),), (Factor("", "hour"),))),  # a symbol for a whole expression
    ("15″", Unit((Factor("", "arcsecond"),))),           # the double prime: arcseconds, not inches
])
def test_parse(text, expected):
    assert parsed(text) == expected


@pytest.mark.parametrize("text", [
    "Kotikatu 5 A 12",  # a capital from A to P alone: a staircase, or thousands for K
    "Kotikatu 5 B",
    "Kotikatu 5 C 12",
    "Kotikatu 5 N",
    "Tulos 5K",
    "Sain 5 ha ha ha",  # a repeated symbol joined by spaces: laughter
    "Kasvoi 5 m as",    # a symbol that is also a word
    "Suunta 45° N",     # an angle, which no unit is multiplied with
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


def test_binary_prefixes_only_on_bytes_and_bits():
    assert parsed("5 Kim") is False


def test_a_capital_reads_with_a_prefix():
    assert parsed("5 mA") == Unit((Factor("milli", "ampere"),))
    assert parsed("230 V") == Unit((Factor("", "volt"),))  # outside A to P, read alone


def test_expand_aliases():
    from misaki.units import expand_aliases
    assert expand_aliases("at 60 mph and 100 kph") == "at 60 mi/h and 100 km/h"
    assert expand_aliases("the kph unit") == "the kph unit"  # only after a number


def test_a_space_is_a_product():
    assert parsed("30 N m") == Unit((Factor("", "newton"), Factor("", "meter")))
    assert parsed("30 Nm") == Unit((Factor("", "newton"), Factor("", "meter")))


def test_parse_longest():
    from misaki.units import parse_longest
    assert parse_longest("m as") == (Unit((Factor("", "meter"),)), 1)
    assert parse_longest("ha ha ha") == (None, 0)  # laughter, whole
    assert parse_longest("N m") == (Unit((Factor("", "newton"), Factor("", "meter"))), 3)


@pytest.mark.parametrize("text", ["45° 30′ 15″", "45°30′15″", "45° 30' 15\"", "45°30'15\""])
def test_normalize_angles(text):
    from misaki.units import normalize
    assert normalize(f"at {text} now") == "at 45° 30′ 15″ now"


@pytest.mark.parametrize("text, expected", [
    ("He was 6'3\" tall.", "He was 6 ft 3 inch tall."),   # feet and inches have no degrees
    ("at 60°10′N", "at 60° 10′ N"),                         # a direction apart, as a word
    ("She said \"5\" twice.", "She said \"5\" twice."),     # a quotation mark, not inches
    ("A 5' board", "A 5' board"),                           # a lone ASCII prime: not read
])
def test_normalize_primes(text, expected):
    from misaki.units import normalize
    assert normalize(text) == expected


def test_a_spaced_k_is_kelvins():
    from misaki.units import parse
    assert parse("K", spaced=True) == Unit((Factor("", "kelvin"),))
    assert parse("K", spaced=False) is None   # "5K", thousands
    assert parse("A", spaced=True) is None    # a staircase, spaced or not


def test_a_latitude_before_a_longitude_ends_in_a_comma():
    from misaki.units import read_directions
    words = {"N": "north", "E": "east"}
    assert read_directions("at 60° N 24° E.", words) == "at 60° north, 24° east."
    assert read_directions("at 60° N.", words) == "at 60° north."            # alone: no pause to make
    assert read_directions("at 60° N and more", words) == "at 60° north and more"


@pytest.mark.parametrize("language, bases, prefixes", [
    ("en", "UNIT_WORDS", None),
    ("fi", "BASE_FORMS", "PREFIX_WORDS"),
    ("de", "_UNIT_WORDS", "_UNIT_PREFIXES"),
    ("ja", "_JA_UNIT_WORDS", "_JA_UNIT_PREFIXES"),
])
def test_every_language_has_words_for_every_unit(language, bases, prefixes):
    # A unit or prefix the parser knows and a language's table lacks is a KeyError when it is read, so the tables are
    # checked whole rather than unit by unit. English's prefixes are its names as they are (kilo, milli).
    module = pytest.importorskip(f"misaki.{language}")
    assert set(units.BASES.values()) <= set(getattr(module, bases))
    if prefixes:
        assert set(units.PREFIXES.values()) | set(units.BINARY_PREFIXES.values()) <= set(getattr(module, prefixes))


@pytest.mark.parametrize("expression, after, read", [
    ("L", "", True),
    ("L", " maitoa", True),
    ("L/min", "", True),
    ("mL", " 12", True),  # with a prefix, a unit whatever follows
    ("L", " 12", False),  # a staircase and its flat: "Kotikatu 5 L 12"
])
def test_the_litres_l_is_a_staircase_before_a_number(expression, after, read):
    maybe_unit, _ = units.parse_longest(expression, spaced=True, after=after)
    assert (maybe_unit is not None) == read
