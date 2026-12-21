"""German G2P: text normalization + espeak-ng phonemization.

normalize_text_de() expands numbers, dates, times, currency, and
abbreviations so espeak-ng receives clean spelled-out text.

DEG2P wraps normalize_text_de() + EspeakG2P for use in KPipeline.
"""

from typing import List, Optional, Tuple
import bisect
import importlib.resources
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from . import align
from . import data
from . import units
from .chem import read_formulas
from .digits import (join_grouped_thousands, plain_hyphens, read_arxiv_ids, read_phone_numbers, read_ranges,
                     sentence_dashes)
from .token import MToken

# ── cardinal numbers ─────────────────────────────────────────────────────────

_ONES = [
    "",
    "ein",
    "zwei",
    "drei",
    "vier",
    "fünf",
    "sechs",
    "sieben",
    "acht",
    "neun",
    "zehn",
    "elf",
    "zwölf",
    "dreizehn",
    "vierzehn",
    "fünfzehn",
    "sechzehn",
    "siebzehn",
    "achtzehn",
    "neunzehn",
]
_TENS = [
    "",
    "",
    "zwanzig",
    "dreißig",
    "vierzig",
    "fünfzig",
    "sechzig",
    "siebzig",
    "achtzig",
    "neunzig",
]
_LARGE_SCALES = [
    (1_000_000_000_000_000_000, "eine Trillion", "Trillionen"),
    (1_000_000_000_000_000, "eine Billiarde", "Billiarden"),
    (1_000_000_000_000, "eine Billion", "Billionen"),
    (1_000_000_000, "eine Milliarde", "Milliarden"),
    (1_000_000, "eine Million", "Millionen"),
]


def _int_to_de(n, standalone=True):
    """Convert integer to German words.

    standalone=True returns "eins" for 1, standalone=False returns "ein"
    (used in composition: einhundert, eintausend).
    """
    if n < 0:
        return "minus " + _int_to_de(-n)
    if n == 0:
        return "null"
    if n == 1:
        return "eins" if standalone else "ein"
    if n < 20:
        return _ONES[n]
    if n < 100:
        ones, tens = n % 10, n // 10
        if ones:
            return _ONES[ones] + "und" + _TENS[tens]
        return _TENS[tens]
    if n < 1_000:
        h, r = n // 100, n % 100
        return _ONES[h] + "hundert" + (_int_to_de(r, standalone=False) if r else "")
    if n < 1_000_000:
        t, r = n // 1_000, n % 1_000
        prefix = _int_to_de(t, standalone=False) if t != 1 else "ein"
        return prefix + "tausend" + (_int_to_de(r, standalone=False) if r else "")

    for divisor, singular, plural in _LARGE_SCALES:
        if n >= divisor:
            scale_count, r = divmod(n, divisor)
            word = singular if scale_count == 1 else _int_to_de(scale_count, standalone=False) + " " + plural
            return word + (" " + _int_to_de(r, standalone=False) if r else "")

    return _int_to_de(n)


# ── ordinals ─────────────────────────────────────────────────────────────────

_ORD_IRREG = {1: "erst", 2: "zweit", 3: "dritt", 7: "siebt", 8: "acht"}


def _ordinal_stem_de(n):
    """Ordinal stem without inflection suffix."""
    if n in _ORD_IRREG:
        return _ORD_IRREG[n]
    stem = _int_to_de(n, standalone=False) + ("t" if n < 20 else "st")
    if n == 100 or n == 1000:
        stem = stem.replace("ein", "", 1)
    return stem


def _ordinal_with_suffix_de(n, suffix):
    return _ordinal_stem_de(n) + suffix


# ── years ────────────────────────────────────────────────────────────────────


def _year_de(n):
    """German year pronunciation: 1985 -> neunzehnhundertfünfundachtzig."""
    if 1100 <= n <= 1999:
        c, r = n // 100, n % 100
        return (
            _int_to_de(c, standalone=False)
            + "hundert"
            + (_int_to_de(r, standalone=False) if r else "")
        )
    return _int_to_de(n)


# ── month names ──────────────────────────────────────────────────────────────

_MONTHS = [
    "",
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]

# ── currency ─────────────────────────────────────────────────────────────────

_CURRENCY = {"€": "Euro", "$": "Dollar", "£": "Pfund", "¥": "Yen"}


def _currency_repl(sym, num):
    word = _CURRENCY.get(sym, sym)
    cleaned = num.replace(".", "").replace(",", ".")
    try:
        val = Decimal(cleaned)
    except InvalidOperation:
        return sym + num
    cents_total = int((val * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    euros, cents = divmod(cents_total, 100)
    if cents == 0:
        return _int_to_de(euros, standalone=False) + " " + word
    return _int_to_de(euros, standalone=False) + " " + word + " und " + _int_to_de(cents, standalone=False) + " Cent"


# ── letters ──────────────────────────────────────────────────────────────────

# The letters' names, as espeak reads them written as words: a formula's elements are spelled with them ("H2O": Ha
# zwei O). "Enn", not "En", which espeak reads with a long vowel.
_LETTER_NAMES = {"A": "A", "B": "Be", "C": "Ze", "D": "De", "E": "E", "F": "Eff", "G": "Ge", "H": "Ha", "I": "I",
                 "J": "Jott", "K": "Ka", "L": "Ell", "M": "Emm", "N": "Enn", "O": "O", "P": "Pe", "Q": "Ku", "R": "Err",
                 "S": "Ess", "T": "Te", "U": "U", "V": "Fau", "W": "We", "X": "Ix", "Y": "Ypsilon", "Z": "Zett"}


# ── units ────────────────────────────────────────────────────────────────────

# The words for the units misaki.units recognizes, by its names: (singular, plural). A noun of measure keeps its
# singular after a number ("fünf Meter", "zwei Grad"), so most plurals are the singular.
_UNIT_WORDS = {
    "meter": ("Meter", "Meter"), "gram": ("Gramm", "Gramm"), "second": ("Sekunde", "Sekunden"),
    "ampere": ("Ampere", "Ampere"), "kelvin": ("Kelvin", "Kelvin"), "mole": ("Mol", "Mol"),
    "candela": ("Candela", "Candela"), "hertz": ("Hertz", "Hertz"), "newton": ("Newton", "Newton"),
    "pascal": ("Pascal", "Pascal"), "joule": ("Joule", "Joule"), "watt": ("Watt", "Watt"),
    "coulomb": ("Coulomb", "Coulomb"), "volt": ("Volt", "Volt"), "farad": ("Farad", "Farad"), "ohm": ("Ohm", "Ohm"),
    "siemens": ("Siemens", "Siemens"), "weber": ("Weber", "Weber"), "tesla": ("Tesla", "Tesla"),
    "henry": ("Henry", "Henry"), "lumen": ("Lumen", "Lumen"), "lux": ("Lux", "Lux"),
    "becquerel": ("Becquerel", "Becquerel"), "gray": ("Gray", "Gray"), "sievert": ("Sievert", "Sievert"),
    "liter": ("Liter", "Liter"), "watt-hour": ("Wattstunde", "Wattstunden"),
    "electronvolt": ("Elektronenvolt", "Elektronenvolt"), "byte": ("Byte", "Byte"), "bit": ("Bit", "Bit"),
    "calorie": ("Kalorie", "Kalorien"), "bar": ("Bar", "Bar"), "hour": ("Stunde", "Stunden"),
    "minute": ("Minute", "Minuten"), "hectare": ("Hektar", "Hektar"), "decibel": ("Dezibel", "Dezibel"),
    "degree": ("Grad", "Grad"), "arcminute": ("Bogenminute", "Bogenminuten"),
    "arcsecond": ("Bogensekunde", "Bogensekunden"),
    "degree-celsius": ("Grad Celsius", "Grad Celsius"), "degree-fahrenheit": ("Grad Fahrenheit", "Grad Fahrenheit"),
    "foot": ("Fuß", "Fuß"), "yard": ("Yard", "Yards"), "mile": ("Meile", "Meilen"), "ounce": ("Unze", "Unzen"),
    "pound": ("Pfund", "Pfund"), "gallon": ("Gallone", "Gallonen"), "inch": ("Zoll", "Zoll"),
}
# The feminine ones, whose "one" is "eine" ("eine Stunde", "eine Kilowattstunde").
_FEMININE_UNITS = {"second", "watt-hour", "calorie", "hour", "minute", "arcminute", "arcsecond", "mile", "ounce",
                   "gallon", "candela"}
_UNIT_PREFIXES = {
    "quetta": "Quetta", "ronna": "Ronna", "yotta": "Yotta", "zetta": "Zetta", "exa": "Exa", "peta": "Peta",
    "tera": "Tera", "giga": "Giga", "mega": "Mega", "kilo": "Kilo", "hecto": "Hekto", "deca": "Deka", "deci": "Dezi",
    "centi": "Zenti", "milli": "Milli", "micro": "Mikro", "nano": "Nano", "pico": "Piko", "femto": "Femto",
    "atto": "Atto", "zepto": "Zepto", "yocto": "Yokto", "ronto": "Ronto", "quecto": "Quekto",
    "kibi": "Kibi", "mebi": "Mebi", "gibi": "Gibi", "tebi": "Tebi", "pebi": "Pebi", "exbi": "Exbi", "zebi": "Zebi",
    "yobi": "Yobi", "robi": "Robi", "quebi": "Quebi",
}
# A length's square and cube, joined before it (Quadratmeter); any other power after the word (Sekunde zum Quadrat).
_LENGTH_POWER_WORDS = {2: "Quadrat", 3: "Kubik"}
_DIRECTIONS = {"N": "nördlicher Breite", "S": "südlicher Breite", "E": "östlicher Länge", "O": "östlicher Länge",
               "W": "westlicher Länge"}

# A number and a unit expression after it: the number as German writes it ("1.000", "9,81"). Not after a currency
# sign, and not "am" (an dem: "die 3 am besten") nor "as", which are words after a number before they are attometers
# and attoseconds.
_UNIT_MEASURE_RE = re.compile(rf"(?<![\w.,$£€¥])(\d{{1,3}}(?:\.\d{{3}})+(?:,\d+)?|\d+(?:,\d+)?) ?(?!(?:am|as)\b)"
                              rf"({units.EXPRESSION})" + units.EXPRESSION_END)


def _joined(word, after):
    """`after` joined to `word` as the next part of a compound: "Kilo" and "Meter" make "Kilometer"."""
    return word + after[0].lower() + after[1:] if word else after


def _power_words(exponent):
    return "zum Quadrat" if exponent == 2 else f"hoch {_int_to_de(exponent)}"


def _unit_words(factors, *, plural):
    """The words of a unit's numerator or denominator, `factors`: their names as one compound, the last in the plural
    if `plural` ("Newtonmeter", "Kilowattstunden"). A power other than a length's square or cube is read after its
    word, and ends the compound there ("Ampere zum Quadrat Sekunden")."""
    words, current = [], ""
    for k, factor in enumerate(factors):
        singular, plural_word = _UNIT_WORDS[factor.base]
        word = plural_word if plural and k == len(factors) - 1 else singular
        prefix = _UNIT_PREFIXES.get(factor.prefix, "")
        length_power = factor.base in units.LENGTHS and factor.exponent in _LENGTH_POWER_WORDS
        if length_power:
            prefix = _LENGTH_POWER_WORDS[factor.exponent] + prefix.lower()  # "Quadratkilo"
        current = _joined(current, _joined(prefix, word))
        if factor.exponent != 1 and not length_power:
            words.append(f"{current} {_power_words(factor.exponent)}")
            current = ""
    return " ".join([*words, current] if current else words)


def _read_units(text):
    """Write out a unit after a number in words, and the number with it if it is a whole one ("5 km": "fünf
    Kilometer", "1 h": "eine Stunde", "9,81 m/s²": "9,81 Meter pro Sekunde zum Quadrat", the decimal left for the
    number rules). The unit is plural unless the number is exactly 1."""
    def read(match):
        number, expression = match.groups()
        maybe_unit, used = units.parse_longest(expression, spaced=match.string[match.start(2) - 1] == " ",
                                               after=match.string[match.end():])
        if maybe_unit is None:
            return match.group(0)
        rest = expression[used:]  # "5 m ist", the unit is "m"
        words = _unit_words(maybe_unit.numerator, plural=number != "1")
        if maybe_unit.denominator:
            words += " pro " + _unit_words(maybe_unit.denominator, plural=False)
        if number == "1":
            number = "eine" if maybe_unit.numerator[-1].base in _FEMININE_UNITS else "ein"
        elif "," not in number:
            number = _int_to_de(int(number.replace(".", "")))  # a four-digit one is a quantity, not a year
        return f"{number} {words}{rest}"
    return _UNIT_MEASURE_RE.sub(read, units.read_directions(units.normalize(text), _DIRECTIONS))


def _render_full_date(day, month, year, suffix):
    if day < 1 or day > 31 or month < 1 or month > 12:
        return None
    return _ordinal_with_suffix_de(day, suffix) + " " + _MONTHS[month] + " " + _year_de(year)


# ── text normalization ───────────────────────────────────────────────────────


def normalize_text_de(text):
    """Normalize German text for TTS: expand numbers, dates, times, currency, abbreviations."""
    if not text:
        return text

    # 1. Quotes -> ASCII
    text = text.replace("\u201e", '"').replace("\u201c", '"')  # „ "
    text = text.replace("\u2018", "'").replace("\u2019", "'")  # ' '
    text = text.replace("\u00ab", '"').replace("\u00bb", '"')  # « »
    text = text.replace("\u2039", '"').replace("\u203a", '"')  # ‹ ›

    # 2. Non-breaking whitespace
    text = re.sub(r"[^\S \n]", " ", text)
    text = plain_hyphens(text)
    # An ISO date (2026-12-19) as German writes one (19.12.2026), for the date rules below, before the ranges and the
    # phone numbers would take its numbers.
    text = re.sub(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])",
                  lambda m: f"{int(m.group(3))}.{int(m.group(2))}.{m.group(1)}"
                  if 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31 else m.group(0), text)
    text = read_formulas(text, lambda c: _LETTER_NAMES[c.upper()], _int_to_de)  # before the numbers
    text = join_grouped_thousands(text)  # before the phone numbers, which they would otherwise look like

    # 3. Abbreviations
    text = re.sub(r"\bDr\.(?=\s)", "Doktor", text)
    text = re.sub(r"\bProf\.(?=\s)", "Professor", text)
    text = re.sub(r"\bHr\.(?=\s)", "Herr ", text)
    text = re.sub(r"\bFr\.(?=\s[A-ZÄÖÜ])", "Frau", text)
    text = re.sub(r"\bDipl\.\s*-?\s*Ing\.", "Diplom-Ingenieur", text)
    text = re.sub(r"\bStr\.(?=\s)", "Straße", text)
    text = re.sub(r"\bNr\.(?=\s*\d)", "Nummer", text)
    text = re.sub(r"\bTel\.(?=\s)", "Telefon", text)
    text = re.sub(r"\bAbt\.(?=\s)", "Abteilung", text)
    text = re.sub(r"\bgem\.(?=\s)", "gemäß", text, flags=re.IGNORECASE)
    text = re.sub(r"\bAbs\.(?=\s*\d)", "Absatz", text)
    text = re.sub(r"\bGmbH\b", "Gesellschaft mit beschränkter Haftung", text)
    text = re.sub(r"\bAG\b(?=[\s,.]|$)", "Aktiengesellschaft", text)
    text = re.sub(r"\bz\.\s*B\.", "zum Beispiel", text, flags=re.IGNORECASE)
    text = re.sub(r"\bd\.\s*h\.", "das heißt", text, flags=re.IGNORECASE)
    text = re.sub(r"\bu\.\s*a\.", "unter anderem", text, flags=re.IGNORECASE)
    text = re.sub(r"\bbzw\.", "beziehungsweise", text, flags=re.IGNORECASE)
    text = re.sub(r"\busw\.", "und so weiter", text, flags=re.IGNORECASE)
    text = re.sub(r"\betc\.", "et cetera", text, flags=re.IGNORECASE)
    text = re.sub(r"\bca\.", "circa", text, flags=re.IGNORECASE)
    text = re.sub(r"\bvgl\.", "vergleiche", text, flags=re.IGNORECASE)
    text = re.sub(r"\binkl\.", "inklusive", text, flags=re.IGNORECASE)
    text = re.sub(r"\bexkl\.", "exklusive", text, flags=re.IGNORECASE)
    text = re.sub(r"\bggf\.", "gegebenenfalls", text, flags=re.IGNORECASE)
    text = re.sub(r"\bi\.\s*d\.\s*R\.", "in der Regel", text, flags=re.IGNORECASE)
    text = re.sub(r"\bo\.\s*ä\.", "oder ähnliches", text, flags=re.IGNORECASE)
    text = re.sub(r"\bu\.\s*U\.", "unter Umständen", text, flags=re.IGNORECASE)
    # Month abbreviations
    for abbr, full in [
        ("Jan", "Januar"),
        ("Feb", "Februar"),
        ("Mär", "März"),
        ("Apr", "April"),
        ("Jun", "Juni"),
        ("Jul", "Juli"),
        ("Aug", "August"),
        ("Sep", "September"),
        ("Okt", "Oktober"),
        ("Nov", "November"),
        ("Dez", "Dezember"),
    ]:
        text = re.sub(rf"\b{abbr}\.(?=\s)", full, text)
    text = re.sub(r"§§\s*(?=\d)", "Paragrafen ", text)
    text = re.sub(r"§\s*(?=\d)", "Paragraf ", text)

    # 3a. Phone numbers, digit by digit, before the ranges (which do not know a phone number), and before the years
    # and plain numbers would read a group of digits as a number of its own
    digit_words = [_int_to_de(d) for d in range(10)]
    # An arXiv identifier, its year and month as a year is said ("26": sechsundzwanzig, "09": null neun)
    text = read_arxiv_ids(text, lambda s: _int_to_de(int(s)) if int(s) >= 10 else f"null {digit_words[int(s)]}",
                          digit_words, point="Punkt", version=lambda n: f"V {_int_to_de(n)}")
    text = read_phone_numbers(text, digit_words)

    # 3b. Numeric ranges ("1990-1995", "Seiten 12-15"), before the years and the phone numbers, which would
    # each take their half
    text = read_ranges(text, "bis")


    # 4. Currency (symbol before or after amount)
    csym = r"[€$£¥]"
    text = re.sub(
        rf"({csym})\s*(\d[\d.,]*)",
        lambda m: _currency_repl(m.group(1), m.group(2)),
        text,
    )
    text = re.sub(
        rf"(\d[\d.,]*)\s*({csym})",
        lambda m: _currency_repl(m.group(2), m.group(1)),
        text,
    )

    # 4a. Units after a number, the number written out with them where it is whole
    text = _read_units(text)

    # 5. Times (HH:MM)
    def _time_repl(m):
        h, mi = int(m.group(1)), int(m.group(2))
        if h > 24 or mi > 59 or (h == 24 and mi):  # 24:00 is the end of a day
            return m.group(0)
        return _int_to_de(h) + " Uhr" + (" " + _int_to_de(mi) if mi else "")

    text = re.sub(r"\b(\d{1,2}):(\d{2})\b(?:\s*Uhr\b)?", _time_repl, text)

    # 6. Full dates (DD.MM.YYYY) with simple case-aware ordinal inflection.
    def _date_with_prefix_repl(m):
        prefix = m.group(1)
        day, month, year = int(m.group(2)), int(m.group(3)), int(m.group(4))
        suffix = 'en' if prefix.casefold() in {'am', 'im', 'vom', 'zum', 'den'} else 'e'
        rendered = _render_full_date(day, month, year, suffix)
        if rendered is None:
            return m.group(0)
        return prefix + ' ' + rendered

    def _date_repl(m):
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        rendered = _render_full_date(day, month, year, 'er')
        if rendered is None:
            return m.group(0)
        return rendered

    text = re.sub(r"\b(vom|am|im|zum|den|der)\s+(\d{1,2})\.(\d{1,2})\.(\d{4})\b", _date_with_prefix_repl, text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", _date_repl, text)

    # 7. Ordinals in common article contexts and general mid-sentence ordinals.
    text = re.sub(
        r"\b([Aa]m)\s+(\d+)\.\s",
        lambda m: m.group(1) + " " + _ordinal_stem_de(int(m.group(2))) + "en ",
        text,
    )
    text = re.sub(
        r"(?<!\d)(\d+)\.\s",
        lambda m: _ordinal_stem_de(int(m.group(1))) + "e ",
        text,
    )

    # 8. Standalone years (1100-2099)
    def _year_repl(m):
        n = int(m.group(1))
        return _year_de(n) if 1100 <= n <= 2099 else _int_to_de(n)

    text = re.sub(r"\b(\d{4})\b(?![.,]\d)", _year_repl, text)  # not the whole part of a decimal ("1000,50")

    # 9. German-format numbers: 1.234.567 or 1.234,56
    def _grouped_num_repl(m):
        cleaned = m.group(0).replace(".", "").replace(",", ".")
        try:
            val = float(cleaned)
        except ValueError:
            return m.group(0)
        if val == int(val):
            return _int_to_de(int(val))
        ip, fp = cleaned.split(".")
        return (
            _int_to_de(int(ip)) + " Komma " + " ".join(_int_to_de(int(d)) for d in fp)
        )

    text = re.sub(r"\b\d{1,3}(?:\.\d{3})+(?:,\d+)?\b", _grouped_num_repl, text)

    # Decimal comma (3,14)
    def _decimal_repl(m):
        ip, fp = m.group(1), m.group(2)
        return (
            _int_to_de(int(ip)) + " Komma " + " ".join(_int_to_de(int(d)) for d in fp)
        )

    text = re.sub(r"\b(\d+),(\d+)\b", _decimal_repl, text)

    text = re.sub(r"\s*%", " Prozent", text)

    # Plain integers. Keep any invalid HH:MM text that survived the time pass unchanged.
    remaining_time_re = re.compile(r"\b\d{1,2}:\d{2}\b(?:\s*Uhr\b)?")

    def _plain_int_repl(m):
        start = max(0, m.start() - 3)
        end = min(len(text), m.end() + len(":00 Uhr"))
        for time_match in remaining_time_re.finditer(text, start, end):
            if time_match.start() <= m.start() and m.end() <= time_match.end():
                return m.group(0)
        return _int_to_de(int(m.group(1)))

    text = re.sub(r"\b(\d+)\b", _plain_int_repl, text)
    text = sentence_dashes(text)  # after the ranges, a spaced dash between numbers being a range's

    # 10. Whitespace cleanup
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    return text


# ── pronunciation overrides ──────────────────────────────────────────────────
#
# A small lexicon layer on top of espeak-de. espeak mispronounces English /
# brand / tech terms (GitHub, PyTorch, CUDA, ...) and a few foreign-origin
# German words. These overrides supply hand-written phonemes that bypass espeak
# and go straight to the model. Phonemes use the same symbol convention espeak's
# output is mapped to (see misaki.espeak.EspeakG2P.e2m), e.g. capital A/I/W/O/Y
# for diphthongs.
#
# Lookup keys are matched after normalize_for_lookup(): casefold, NFKD, strip
# combining marks, and fold "+"->"plus", "&"->"and", "@"->"at". This lets
# "Disney+" match "disneyplus" without any multi-word logic.


_LOOKUP_REPLACEMENTS = {"+": "plus", "&": "and", "@": "at"}

# Punctuation that attaches tightly to the preceding phoneme fragment.
_TRAILING_PUNCT = frozenset(".,!?;:%)]}»”")

# Word-ish tokens for override matching. Captures internal "-"/"'" (espeak-ng,
# zero-shot) and a trailing "+" (Disney+) so single tokens with joiners match
# their normalized override key. Space-separated multi-word brands are not
# matched here by design.
_OVERRIDE_WORD_RE = re.compile(
    r"[0-9A-Za-zÀ-ÖØ-öø-ÿß]+(?:['\-][0-9A-Za-zÀ-ÖØ-öø-ÿß]+)*\+?"
)


def normalize_for_lookup(text: str) -> str:
    """Collapse a word to its override-lookup key.

    Casefolds, applies NFKD and drops combining marks (so "Moët" -> "moet"),
    folds a few joiner symbols to words ("+" -> "plus"), and keeps only
    alphanumerics. Spaces and other punctuation are dropped, so "Prime Video"
    collapses to "primevideo".
    """
    text = unicodedata.normalize("NFKD", text.casefold())
    parts = []
    for char in text:
        if unicodedata.category(char) == "Mn":
            continue
        replacement = _LOOKUP_REPLACEMENTS.get(char)
        if replacement is not None:
            parts.append(replacement)
            continue
        if char.isalnum():
            parts.append(char)
    return "".join(parts)


def _load_overrides():
    """Load de_overrides.json and build the normalized lookup table.

    Priority on key collisions: brand > en > de_foreign (first writer wins).
    Returns (lookup, aliases) where lookup maps normalized keys to phonemes and
    aliases maps one normalized key to another.
    """
    with (importlib.resources.files(data) / "de_overrides.json").open(encoding="utf-8") as r:
        raw = json.load(r)
    lookup = {}
    for section in ("brand", "en", "de_foreign"):
        for key, value in raw.get(section, {}).items():
            lookup.setdefault(normalize_for_lookup(key), value)
    aliases = {
        normalize_for_lookup(k): normalize_for_lookup(v)
        for k, v in raw.get("aliases", {}).items()
    }
    return lookup, aliases


_OVERRIDES, _OVERRIDE_ALIASES = _load_overrides()
_MAX_OVERRIDE_TOKENS = 4


def _resolve_override(text: str) -> Optional[str]:
    key = normalize_for_lookup(text)
    if not key:
        return None
    key = _OVERRIDE_ALIASES.get(key, key)
    return _OVERRIDES.get(key)


def override_for(word: str) -> Optional[str]:
    """Return override phonemes for a single word, or None if not overridden."""
    return _resolve_override(word)


def _find_phrase_override(text: str, matches, start_index: int):
    max_end = min(len(matches), start_index + _MAX_OVERRIDE_TOKENS)
    for end_index in range(max_end, start_index, -1):
        start = matches[start_index].start()
        end = matches[end_index - 1].end()
        phonemes = _resolve_override(text[start:end])
        if phonemes is not None:
            return end_index - 1, phonemes
    return None, None


# ── G2P class ────────────────────────────────────────────────────────────────


class DEG2P:
    """German G2P: normalize text then phonemize via espeak-ng."""

    def __init__(self):
        from .espeak import EspeakG2P

        self.espeak = EspeakG2P(language="de")

    def _espeak_phonemes(self, text) -> str:
        if not text or not text.strip():
            return ""
        ps, _ = self.espeak(text)
        return ps or ""

    @staticmethod
    def _render(parts) -> str:
        # Join phoneme fragments with single spaces, but attach leading
        # punctuation (e.g. a fragment that is just "!") tightly to the
        # previous fragment, matching plain-espeak spacing.
        rendered = ""
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if not rendered:
                rendered = part
            elif part[0] in _TRAILING_PUNCT:
                rendered += part
            else:
                rendered += " " + part
        return rendered

    def __call__(self, text) -> Tuple[str, List[MToken]]:
        """The phonemes of `text`, and its word tokens: each a word as written, or a stretch the normalizer rewrote
        (`12 €`), with the phonemes of what is said for it."""
        normalized = normalize_text_de(text)

        # Stretches of the text, each with its phonemes: an override's from the table, everything between overrides
        # phonemized by espeak. With no override, the whole text is one stretch, as espeak alone gives it.
        stretches = []  # (start, end, phonemes, whether an override)
        cursor = 0
        matches = list(_OVERRIDE_WORD_RE.finditer(normalized))
        i = 0
        while i < len(matches):
            match = matches[i]
            end_index, phonemes = _find_phrase_override(normalized, matches, i)
            if phonemes is None:
                i += 1
                continue
            preceding = normalized[cursor:match.start()]
            if preceding.strip():
                stretches.append((cursor, match.start(), self._espeak_phonemes(preceding), False))
            stretches.append((match.start(), matches[end_index].end(), phonemes, True))
            cursor = matches[end_index].end()
            i = end_index + 1
        trailing = normalized[cursor:]
        if trailing.strip():
            stretches.append((cursor, len(normalized), self._espeak_phonemes(trailing), False))

        phonemes = self._render(ps for _, _, ps, _ in stretches)
        return phonemes, self._tokens(text, normalized, stretches, phonemes)

    def _tokens(self, text, normalized, stretches, phonemes):
        """The tokens of `text`, from the phonemes of the stretches of its normalized form: each word of that is said
        as the phonemes of the stretches it holds, an override's going to the first word it covers. One token for the
        whole text if espeak's words cannot be paired with a stretch's, or the words' phonemes do not join back to
        `phonemes`."""
        spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", normalized)]
        starts = [a for a, _ in spans]
        per_word = [[] for _ in spans]

        def word_at(position):
            return bisect.bisect_right(starts, position) - 1

        for start, end, ps, override in stretches:
            if override:
                per_word[word_at(start)].append(ps)
                continue
            # A stretch's words, which may be parts of the text's (the comma of "Hallo," after an override).
            fragments = [(start + m.start(), m.group()) for m in re.finditer(r"\S+", normalized[start:end])]
            split = align.split_said(ps.split(" ") if ps else [], [1] * len(fragments),
                                     lambda k: len(self._espeak_phonemes(fragments[k][1]).split()))
            if split is None:
                break
            for (position, _), said in zip(fragments, split):
                k = word_at(position)
                said = " ".join(said)
                # Punctuation in a word with nothing said yet goes to the last word said, as `_render` attaches it:
                # the period of "Louis Vuitton.", whose phonemes went to "Louis".
                if said and said[0] in _TRAILING_PUNCT and not any(per_word[k]):
                    k = max((j for j in range(k) if any(per_word[j])), default=k)
                per_word[k].append(said)
        else:
            said = ["".join(parts) for parts in per_word]
            if " ".join(p for p in said if p) == phonemes:
                return align.tokens(text, [normalized[a:b] for a, b in spans], said)
        return [MToken(text=text.strip(), tag="", whitespace="", phonemes=phonemes)] if phonemes else []
