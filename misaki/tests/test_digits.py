"""Digit groups in running text: thousands written with spaces, and phone numbers, in misaki.digits and in English."""

import pytest

from misaki.digits import join_grouped_thousands, plain_hyphens, read_arxiv_ids, read_phone_numbers, read_ranges

WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


class TestJoinGroupedThousands:
    @pytest.mark.parametrize("space", [" ", "\u00a0", "\u2007", "\u2009", "\u202f"])
    def test_any_typographic_space(self, space):
        assert join_grouped_thousands(f"25{space}000 people") == "25000 people"

    def test_several_groups_and_a_decimal(self):
        assert join_grouped_thousands("1 000 000 and 25 000.5") == "1000000 and 25000.5"

    def test_end_of_sentence(self):
        assert join_grouped_thousands("There were 25 000.") == "There were 25000."

    @pytest.mark.parametrize("text", ["2014 500 people", "040 123456", "0.123 456", "1 2 3"])
    def test_not_thousands(self, text):
        assert join_grouped_thousands(text) == text


class TestPlainHyphens:
    def test_variants_become_ascii(self):
        assert plain_hyphens("well\u2010known 11\u2011year\u2011old") == "well-known 11-year-old"

    def test_dashes_stay(self):
        assert plain_hyphens("12\u201315, 12\u201215, a \u2014 b") == "12\u201315, 12\u201215, a \u2014 b"


class TestReadPhoneNumbers:
    @pytest.mark.parametrize("text, expected", [
        ("040 123456", "zero four zero one two three four five six"),
        ("+44 20 7946 0958", "plus four four two zero seven nine four six zero nine five eight"),
        ("555-123-4567", "five five five one two three four five six seven"),
    ])
    def test_phone_numbers(self, text, expected):
        assert read_phone_numbers(f"Call {text} now.", WORDS) == f"Call {expected} now."

    @pytest.mark.parametrize("text, expected", [
        ("040 123 4567", "zero four zero one two three four five six seven"),
        ("555-123-4567", "five five five one two three four five six seven"),
    ])
    def test_phone_number_ending_the_sentence(self, text, expected):
        assert read_phone_numbers(f"Call {text}.", WORDS) == f"Call {expected}."

    @pytest.mark.parametrize("text", ["from 1990-1995", "pages 12-15", "on 2026-12-19", "at 12:30", "at 09:05",
                                      "Python 3.11", "25000 people"])
    def test_not_phone_numbers(self, text):
        assert read_phone_numbers(text, WORDS) == text


class TestReadRanges:
    @pytest.mark.parametrize("text, expected", [
        ("from 1990-1995", "from 1990 to 1995"),
        ("pages 12-15 today", "pages 12 to 15 today"),
        ("pages 12-15.", "pages 12 to 15."),
        ("1990\u20131995", "1990 to 1995"),
        ("1990 \u2013 1995", "1990 to 1995"),
        ("1.5-2.5 litres", "1.5 to 2.5 litres"),
        ("open 12:30-13:00", "open 12:30 to 13:00"),
        ("open 9:00\u201317:00", "open 9:00 to 17:00"),
    ])
    def test_ranges(self, text, expected):
        assert read_ranges(text, "to") == expected

    @pytest.mark.parametrize("text", ["call 040-123456", "555-123-4567", "on 2026-12-19", "A4-12 format", "3-fold",
                                      "12:30-13", "1:30:00-2:00:00"])
    def test_not_ranges(self, text):
        assert read_ranges(text, "to") == text


class TestEnglishClockTimes:
    @pytest.mark.parametrize("text, expected", [
        ("12:15", "twelve fifteen"),
        ("9:05", "nine oh five"),
        ("09:05", "nine oh five"),
        ("9:00", "nine o'clock"),
        ("13:00", "thirteen hundred"),
        ("13:45", "thirteen forty-five"),
        ("24:00", "twenty-four hundred"),
    ])
    def test_clock_times(self, text, expected):
        from misaki.en import read_clock_times
        assert read_clock_times(f"at {text} today") == f"at {expected} today"

    @pytest.mark.parametrize("text", ["1:30:00", "3.14", "24:15", "9:60", "ratio 3:1"])
    def test_not_clock_times(self, text):
        from misaki.en import read_clock_times
        assert read_clock_times(text) == text


@pytest.fixture(scope="module")
def g2p():
    from misaki import en, espeak
    return en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False))


class TestEnglishUnits:
    @pytest.mark.parametrize("text, expected", [
        ("5 km", "5 kilometers"), ("1 kg", "1 kilogram"), ("1.5 km", "1.5 kilometers"),
        ("9.81 m/s²", "9.81 meters per second squared"),
        ("1000 kg/m³", "one thousand kilograms per cubic meter"),
        ("5 mm²", "5 square millimeters"), ("4 GHz", "4 gigahertz"), ("2 TB", "2 terabytes"),
        ("100 km/h", "100 kilometers per hour"), ("1 m/s", "1 meter per second"),
        ("30 N·m", "30 newton meters"), ("75 J/(mol K)", "75 joules per mole kelvin"),
        ("50 s⁻¹", "50 per second"), ("1013 hPa", "one thousand thirteen hectopascals"),
        ("1999 m", "one thousand nine hundred ninety-nine meters"),  # a measure, not a year
        ("5 µF", "5 microfarads"), ("2 mH", "2 millihenries"), ("20 dB", "20 decibels"), ("5 GiB", "5 gibibytes"),
        ("5 s⁰", "5 seconds to the zeroth"),
        ("5 ft", "5 feet"), ("1 lb", "1 pound"), ("60 mph", "60 miles per hour"), ("70 °F", "70 degrees Fahrenheit"),
        ("45° 30′ 15″", "45 degrees 30 arcminutes 15 arcseconds"),
        ("30 N m", "30 newton meters"), ("30 Nm", "30 newton meters"), ("45° N", "45 degrees north"),
        ("300 K", "300 kelvins"), ("6'3\"", "6 feet 3 inches"), ("45°30'15\"", "45 degrees 30 arcminutes 15 arcseconds"),
    ])
    def test_units(self, text, expected):
        from misaki.en import read_units
        assert read_units(f"It is {text} now.") == f"It is {expected} now."

    @pytest.mark.parametrize("text", [
        "It costs $5m.",       # millions, after a currency sign
        "See you at 5 pm.",    # a time of day
        "Up at 5 am.",
        "Add 5 as well.",      # the word, not attoseconds
        "I got 5 ha ha ha!",   # laughter, not hectares
        "Apartment 5 A.",      # a staircase or a letter, not amperes
    ])
    def test_not_units(self, text):
        from misaki.en import read_units
        assert read_units(text) == text

    def test_through_the_g2p(self, g2p):
        assert g2p("It is 5 km away.")[0] == g2p("It is 5 kilometers away.")[0]


class TestEnglishFormulas:
    def test_formula_through_the_g2p(self, g2p):
        assert g2p("Caffeine is C₈H₁₀N₄O₂.")[0] == g2p("Caffeine is C eight H ten N four O two.")[0]
        # The space keeps the sentence's period, which a letter and a period would lose as an initial's.
        assert g2p("Silver oxide is Ag2O.")[0] == g2p("Silver oxide is A-G two O .")[0]


class TestEnglish:
    @pytest.mark.parametrize("text", ["There were 25 000 people.", "There were 25\u202f000 people."])
    def test_spaced_thousands_read_as_with_a_comma(self, g2p, text):
        assert g2p(text)[0] == g2p("There were 25,000 people.")[0]

    def test_range_read_with_to(self, g2p):
        assert g2p("Read pages 12-15 today.")[0] == g2p("Read pages 12 to 15 today.")[0]

    def test_range_with_a_non_breaking_hyphen(self, g2p):
        assert g2p("Read pages 12\u201115 today.")[0] == g2p("Read pages 12 to 15 today.")[0]

    def test_clock_time_and_time_span(self, g2p):
        assert g2p("Open 12:30-13:00 daily.")[0] == g2p("Open twelve thirty to thirteen hundred daily.")[0]

    def test_phone_number_read_digit_by_digit(self, g2p):
        assert g2p("Call 040 123456 now.")[0] == g2p("Call zero four zero one two three four five six now.")[0]


class TestArxivIdentifiers:
    @staticmethod
    def read(text):
        return read_arxiv_ids(text, lambda s: f"<{s}>", [str(d) for d in range(10)], point="dot", version=lambda n: f"v{n}")

    @pytest.mark.parametrize("text, expected", [
        ("ID 2612.19433.", "ID <26> <12> dot 1 9 4 3 3."),
        ("arXiv:0905.1234v2", "arXiv:<09> <05> dot 1 2 3 4 v2"),
        ("IDは2612.19433です", "IDは<26> <12> dot 1 9 4 3 3です"),  # Japanese right beside it
    ])
    def test_read(self, text, expected):
        assert self.read(text) == expected

    @pytest.mark.parametrize("text", ["1234.5678", "2613.12345", "12.30", "19.12.2026", "1.000", "2612.123"])
    def test_not_an_identifier(self, text):
        assert self.read(text) == text

    def test_english(self, g2p):
        assert g2p("It is 2612.19433 now.")[0] == g2p("It is twenty-six twelve dot one nine four three three now.")[0]


@pytest.mark.parametrize("text, american, british", [
    ("2026-12-19", "December nineteenth, 2026", "the nineteenth of December 2026"),  # ISO, in both
    ("12/19/2026", "December nineteenth, 2026", "the nineteenth of December 2026"),  # 19 can be no month
    ("19.12.2026", "December nineteenth, 2026", "the nineteenth of December 2026"),
    ("12/11/2026", "December eleventh, 2026", "the twelfth of November 2026"),  # the variant's order decides
])
def test_english_dates_in_each_variants_order(text, american, british):
    from misaki.en import read_dates
    assert read_dates(f"It was {text}.", british=False) == f"It was {american}."
    assert read_dates(f"It was {text}.", british=True) == f"It was {british}."


@pytest.mark.parametrize("text", ["Score 19/12/26.", "Pages 12/19.", "It was 13/13/2026.", "Call 555-123-4567."])
def test_english_leaves_numbers_without_a_four_digit_year_alone(text):
    from misaki.en import read_dates
    assert read_dates(text, british=False) == text == read_dates(text, british=True)
