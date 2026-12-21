"""Units of measurement after a number, for the languages' text normalizers: which symbols are units, and what a
unit expression is made of. Each language reads the result in its own words.

A unit expression is one or more units, each with an optional SI prefix and an optional exponent (`²`, `³`, `^2`,
`⁻¹`, or a digit after the symbol, as `m2`), joined by products (`·`, `*`, a space) and one division (`/`), whose
denominator may be in parentheses: `km`, `mm²`, `kg m/s²`, `J/(mol K)`, `s⁻¹`.
"""

import re
from dataclasses import dataclass

__all__ = ["BASES", "ALIASES", "WORDLIKE", "ANGLES", "PREFIXES", "BINARY_PREFIXES", "BINARY", "UNPREFIXED", "LENGTHS",
           "PREFIXED_ONLY", "SPACED_ALONE", "LETTER_BEFORE_NUMBER",
           "Factor", "Unit",
           "EXPRESSION", "EXPRESSION_END", "expand_aliases", "normalize", "read_directions", "parse", "parse_longest"]

# The bases, symbol -> name. The names are identifiers for the languages' vocabularies, not words to read.
BASES = {
    # SI base units, and the derived ones with names of their own
    "m": "meter", "g": "gram", "s": "second", "A": "ampere", "K": "kelvin", "mol": "mole", "cd": "candela",
    "Hz": "hertz", "N": "newton", "Pa": "pascal", "J": "joule", "W": "watt", "C": "coulomb", "V": "volt",
    "F": "farad", "Ω": "ohm", "S": "siemens", "Wb": "weber", "T": "tesla", "H": "henry", "lm": "lumen", "lx": "lux",
    "Bq": "becquerel", "Gy": "gray", "Sv": "sievert",
    # outside the SI, in use with it
    "l": "liter", "L": "liter", "Wh": "watt-hour", "eV": "electronvolt", "B": "byte", "bit": "bit", "cal": "calorie", "bar": "bar",
    "h": "hour", "min": "minute", "ha": "hectare", "dB": "decibel",
    # angles
    "\u00b0": "degree", "\u2032": "arcminute", "\u2033": "arcsecond",  # °, ′ (prime), ″ (double prime)
    # temperatures
    "\u00b0C": "degree-celsius", "\u00b0F": "degree-fahrenheit",
    # imperial and US customary
    "ft": "foot", "yd": "yard", "mi": "mile", "oz": "ounce", "lb": "pound", "lbs": "pound", "gal": "gallon",
    "inch": "inch",  # its symbol, in, is a word; feet and inches (6'3") are written with it by `normalize`
}
# TODO: the are (a, 100 m²) is left out: its symbol is also annum, and the English article ("5 a day"), and with a
# prefix it would spell da (deca) and ma (maanantai). Hectare (ha) is read.
# Not read either, being words after a number: in (inch: "5 in the box"), pt (pint, or a typographic point), st (stone,
# street, saint). The prime and double prime are read as arcminute and arcsecond, not as foot and inch.
# Symbols written for a whole expression: miles and kilometers per hour.
ALIASES = {"mph": "mi/h", "kph": "km/h", "Nm": "N\u00b7m"}
# Symbols that are also words after a unit, so a product joined by spaces alone is not read with them in it
# ("5 kg ha ha", laughter; "5 m as well"). And the angles, which no unit is multiplied with ("45° N", north).
WORDLIKE = {"ha", "as", "am", "pm", "bar", "bit", "dam"}
ANGLES = {"degree", "arcminute", "arcsecond"}
# The SI prefixes, symbol -> name, quecto to quetta. \u00b5 is the micro sign and \u03bc the Greek mu; both are written.
PREFIXES = {"Q": "quetta", "R": "ronna", "Y": "yotta", "Z": "zetta", "E": "exa", "P": "peta", "T": "tera",
            "G": "giga", "M": "mega", "k": "kilo", "h": "hecto", "da": "deca", "d": "deci", "c": "centi",
            "m": "milli", "\u00b5": "micro", "\u03bc": "micro", "n": "nano", "p": "pico", "f": "femto", "a": "atto",
            "z": "zepto", "y": "yocto", "r": "ronto", "q": "quecto"}
# The IEC binary prefixes, for bytes and bits (KiB, Mibit).
BINARY_PREFIXES = {"Ki": "kibi", "Mi": "mebi", "Gi": "gibi", "Ti": "tebi", "Pi": "pebi", "Ei": "exbi", "Zi": "zebi",
                   "Yi": "yobi", "Ri": "robi", "Qi": "quebi"}
BINARY = {"B", "bit"}
# Bases that take no prefix: the hour and the minute, which are divided by ("km/h"); the hectare, itself a hecto-are;
# the decibel, itself a deci-bel, whose symbol would otherwise be read as a decibyte; angles, temperatures, and the
# imperial units.
UNPREFIXED = {"h", "min", "ha", "dB", "\u00b0", "\u2032", "\u2033", "\u00b0C", "\u00b0F",
              "ft", "yd", "mi", "oz", "lb", "lbs", "gal", "inch"}
# The bases, by name, whose square and cube have names of their own in the languages (square meter, neliömetri).
LENGTHS = {"meter"}
# Bases not read alone, without a prefix, being too ambiguous: a single capital from A to P is as likely a staircase
# in an address ("Kotikatu 5 C 12", commonly A to D, rarely up to P) or a school class as a unit, and "5 K" is as often
# five thousand as five kelvins. Read with a prefix, or in a composite unit ("J/(mol K)").
PREFIXED_ONLY = {"A", "B", "C", "F", "H", "J", "K", "N"}
# Of those, the ones read alone after all when written apart from the number, as SI writes a unit ("300 K", kelvins),
# and not solid with it ("5K", thousands).
SPACED_ALONE = {"K"}
# Bases read alone, the litre's L being as common solid with its number as apart ("1.5L", "2 L"), but not before a
# number, where the letter is a staircase with its flat ("Kotikatu 5 L 12").
LETTER_BEFORE_NUMBER = {"L"}


@dataclass(frozen=True)
class Factor:
    """One unit of an expression: its prefix's name ("" for none), its base's name, and its exponent (not negative; a
    negative one puts the factor in the denominator)."""
    prefix: str
    base: str
    exponent: int = 1


@dataclass(frozen=True)
class Unit:
    """A unit expression, as the factors of its numerator and denominator, in the order written."""
    numerator: tuple
    denominator: tuple = ()

    @property
    def is_single(self):
        """Whether this is one unit with no exponent: `km`, not `km²` or `m/s`."""
        return len(self.numerator) == 1 and not self.denominator and self.numerator[0].exponent == 1


def _atoms():
    """Every unit symbol, prefixed or not, -> (prefix name, base name)."""
    out = {}
    for base, base_name in BASES.items():
        prefixes = {} if base in UNPREFIXED else {**PREFIXES, **(BINARY_PREFIXES if base in BINARY else {})}
        for prefix, prefix_name in prefixes.items():
            out[prefix + base] = (prefix_name, base_name)
    # The bases last, so that where a prefixed symbol spells a base (d and B, dB), the base wins.
    out.update({base: ("", base_name) for base, base_name in BASES.items()})
    return out


_ATOMS = _atoms()
_ATOM_SYMBOLS = "|".join(re.escape(a) for a in sorted([*_ATOMS, *ALIASES], key=len, reverse=True))
# superscript minus, zero, one, two, three, four to nine
_SUPERSCRIPTS = {"\u207b": "-", "\u2070": "0", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2074": "4",
                 "\u2075": "5", "\u2076": "6", "\u2077": "7", "\u2078": "8", "\u2079": "9"}
_SUPERSCRIPT_DIGITS = "\u2070\u00b9\u00b2\u00b3\u2074-\u2079"
_EXPONENT = f"(?:\\^-?\\d+|\u207b?[{_SUPERSCRIPT_DIGITS}]+|[2-9])"
_ATOM = rf"(?:{_ATOM_SYMBOLS}){_EXPONENT}?"
_TIMES = "[ \u00b7*\u22c5]"  # a space, a middle dot, an asterisk or a dot operator
_PRODUCT = rf"{_ATOM}(?:{_TIMES}{_ATOM})*"

# A unit expression, as a regex to build a language's pattern of a number and its unit on. Follow it with a lookahead
# that refuses a letter, an exponent or an operator, so that the longest expression is taken whole.
EXPRESSION = rf"{_PRODUCT}(?:/(?:\({_PRODUCT}\)|{_PRODUCT}))?"
EXPRESSION_END = f"(?![\\w\u207b{_SUPERSCRIPT_DIGITS}/\u00b7*\u22c5^])"

_ATOM_RE = re.compile(rf"({_ATOM_SYMBOLS})({_EXPONENT})?")


def _exponent(written):
    """The integer a written exponent stands for ("²", "^2", "2", "⁻¹", "⁰"); 1 for none."""
    if not written:
        return 1
    return int("".join(_SUPERSCRIPTS.get(c, c) for c in written.lstrip("^")))


_ALIAS_RE = re.compile(rf"(?<=\d)( ?)({'|'.join(ALIASES)})(?![\w/])")


def expand_aliases(text):
    """Write a symbol that stands for a whole unit expression as that expression, after a number: "60 mph" becomes
    "60 mi/h", so that a language reads it as it reads the expression."""
    return _ALIAS_RE.sub(lambda m: m.group(1) + ALIASES[m.group(2)], text)


# An angle in degrees, minutes and seconds, the marks in Unicode (′ ″) or ASCII (' "), with or without spaces
# ("45°30'15\""), or feet and inches, which have no degrees ("6'3\""). One pattern, so that scanning from the left an
# angle is taken whole before its minutes and seconds could be taken for feet and inches.
_N = r"\d+(?:[.,]\d+)?"
_PRIMES_RE = re.compile(rf"(?<![\w.,])(?:(?P<deg>{_N}) ?\u00b0 ?(?P<min>{_N}) ?['\u2032](?: ?(?P<sec>{_N}) ?[\"\u2033])?"
                        rf"|(?P<ft>\d+) ?['\u2032] ?(?P<inch>{_N}) ?[\"\u2033])(?P<letter>(?=[A-Za-z]))?")
# TODO: a lone ASCII ' or " after a number ("5'", "0.8\"") is not read, being more often a quotation mark than a
# minute or a second of arc, or a foot or an inch; so an astronomy table in ASCII marks reads its numbers bare. The
# Unicode primes alone (5′, 0.8″) are read as minutes and seconds of arc.


def normalize(text):
    """Write unit notations in the form `parse` reads, after a number: aliases ("60 mph" as "60 mi/h", by
    `expand_aliases`); an angle as "45° 30′ 15″", whatever its spacing or marks; and feet and inches ("6'3\"") as
    "6 ft 3 inch"."""
    def primes(m):
        if m.group("deg"):
            words = f"{m.group('deg')}\u00b0 {m.group('min')}\u2032"
            if m.group("sec"):
                words += f" {m.group('sec')}\u2033"
        else:
            words = f"{m.group('ft')} ft {m.group('inch')} inch"
        return words + (" " if m.group("letter") is not None else "")  # "15″N": the direction apart, as a word
    return _PRIMES_RE.sub(primes, expand_aliases(text))


# A compass direction right after an angle's mark ("45° N", "60° 10′ N"): a capital alone.
_DIRECTION_RE = re.compile("([\u00b0\u2032\u2033]) ?([A-Z])(?![\\w])")


def read_directions(text, words):
    """Write a compass direction right after an angle in words, by `words` (a letter -> its words): "45° N" becomes
    "45° pohjoista leveyttä". Run `normalize` first, which writes angles in one notation. A letter not in `words`
    ("°F", "°C") is left as it is. A direction followed by another number, a latitude before its longitude, gets a
    comma, for the pause between them."""
    def read(m):
        if m.group(2) not in words:
            return m.group(0)
        pause = "," if re.match(r"\s+\d", m.string[m.end():]) else ""
        return f"{m.group(1)} {words[m.group(2)]}{pause}"
    return _DIRECTION_RE.sub(read, text)


def parse(expression, *, spaced=False, before_noun=False):
    """The `Unit` an expression matched by `EXPRESSION` stands for, or None when it should not be read as one.

    `spaced` says whether a space came between the number and the expression, `before_noun` whether a noun the
    measure is the attribute of comes after it ("5 A sulake"). None for a bare base in `PREFIXED_ONLY` standing alone,
    unless it is before a noun, or in `SPACED_ALONE` and spaced; and for symbols joined by spaces alone that repeat one
    ("5 ha ha ha"), or include one in `WORDLIKE` or an angle, which may be a unit and a word that only looks like
    one. Otherwise a space is a product, as in "30 N m".
    """
    expression = ALIASES.get(expression, expression)
    if any(alias in re.split(rf"{_TIMES}|[/()]", expression) for alias in ALIASES):
        return None  # an alias inside a composite unit ("mph/s"): not one of the symbols it stands for
    has_operator = any(c in expression for c in "/\u00b7*\u22c5")
    written_numerator, _, written_denominator = expression.partition("/")
    numerator, denominator, symbols = [], [], []
    for part, in_denominator in ((written_numerator, False), (written_denominator.strip("()"), True)):
        for atom in re.split(rf"{_TIMES}+", part):
            if not atom:
                continue
            symbol, written = _ATOM_RE.fullmatch(atom).groups()
            symbols.append(symbol)
            prefix, base = _ATOMS[symbol]
            exponent = _exponent(written)
            factor = Factor(prefix, base, abs(exponent))
            (denominator if in_denominator != (exponent < 0) else numerator).append(factor)
    unit = Unit(tuple(numerator), tuple(denominator))
    if len(symbols) > 1 and not has_operator:
        if (len(set(symbols)) < len(symbols) or WORDLIKE.intersection(symbols)
                or any(f.base in ANGLES for f in numerator + denominator)):
            return None
    if (unit.is_single and expression in PREFIXED_ONLY and not before_noun
            and not (spaced and expression in SPACED_ALONE)):
        return None
    return unit


def parse_longest(expression, *, spaced=False, before_noun=False, after=""):
    """The `Unit` of the longest front part of `expression` that `parse` accepts, dropping symbols joined by a space
    from the end, and the length of that part; (None, 0) if none. A repeated symbol declines it whole: "ha ha ha" is
    laughter, not hectares followed by laughter. `after` is the text after `expression`: a base in
    `LETTER_BEFORE_NUMBER` alone, before a number, is declined too."""
    symbols = expression.split(" ")
    if len(symbols) > 1 and len(set(symbols)) < len(symbols):
        return None, 0
    for n in range(len(symbols), 0, -1):
        part = " ".join(symbols[:n])
        maybe_unit = parse(part, spaced=spaced, before_noun=before_noun)
        if maybe_unit is not None:
            if part in LETTER_BEFORE_NUMBER and re.match(r"\s*\d", expression[len(part):] + after):
                return None, 0
            return maybe_unit, len(part)
    return None, 0
