"""Units of measurement after a number, for the languages' text normalizers: which symbols are units, and what a
unit expression is made of. Each language reads the result in its own words.

A unit expression is one or more units, each with an optional SI prefix and an optional exponent (`²`, `³`, `^2`,
`⁻¹`, or a digit after the symbol, as `m2`), joined by products (`·`, `*`, a space) and one division (`/`), whose
denominator may be in parentheses: `km`, `mm²`, `kg m/s²`, `J/(mol K)`, `s⁻¹`.
"""

import re
from dataclasses import dataclass

__all__ = ["BASES", "PREFIXES", "BINARY_PREFIXES", "BINARY", "UNPREFIXED", "LENGTHS", "PREFIXED_ONLY",
           "Factor", "Unit",
           "EXPRESSION", "EXPRESSION_END", "parse"]

# The bases, symbol -> name. The names are identifiers for the languages' vocabularies, not words to read.
BASES = {
    # SI base units, and the derived ones with names of their own
    "m": "meter", "g": "gram", "s": "second", "A": "ampere", "K": "kelvin", "mol": "mole", "cd": "candela",
    "Hz": "hertz", "N": "newton", "Pa": "pascal", "J": "joule", "W": "watt", "C": "coulomb", "V": "volt",
    "F": "farad", "Ω": "ohm", "S": "siemens", "Wb": "weber", "T": "tesla", "H": "henry", "lm": "lumen", "lx": "lux",
    "Bq": "becquerel", "Gy": "gray", "Sv": "sievert",
    # outside the SI, in use with it
    "l": "liter", "Wh": "watt-hour", "eV": "electronvolt", "B": "byte", "bit": "bit", "cal": "calorie", "bar": "bar",
    "h": "hour", "min": "minute", "ha": "hectare", "dB": "decibel",
}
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
# and the decibel, itself a deci-bel, whose symbol would otherwise be read as a decibyte.
UNPREFIXED = {"h", "min", "ha", "dB"}
# The bases, by name, whose square and cube have names of their own in the languages (square meter, neliömetri).
LENGTHS = {"meter"}
# Bases not read alone, without a prefix, being too ambiguous: a single capital from A to P is as likely a staircase
# in an address ("Kotikatu 5 C 12", commonly A to D, rarely up to P) or a school class as a unit, and "5 K" is as often
# five thousand as five kelvins. Read with a prefix, or in a composite unit ("J/(mol K)").
PREFIXED_ONLY = {"A", "B", "C", "F", "H", "J", "K", "N"}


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
_ATOM_SYMBOLS = "|".join(re.escape(a) for a in sorted(_ATOMS, key=len, reverse=True))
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


def parse(expression):
    """The `Unit` an expression matched by `EXPRESSION` stands for, or None when it should not be read as one.

    None for a bare base in `PREFIXED_ONLY` standing alone, and for unit symbols joined by spaces alone with no
    exponent ("5 m s"), which may be a unit and a word that only looks like one.
    """
    has_operator = any(c in expression for c in "/\u00b7*\u22c5")
    written_numerator, _, written_denominator = expression.partition("/")
    numerator, denominator, any_exponent = [], [], False
    for part, in_denominator in ((written_numerator, False), (written_denominator.strip("()"), True)):
        for atom in re.split(rf"{_TIMES}+", part):
            if not atom:
                continue
            symbol, written = _ATOM_RE.fullmatch(atom).groups()
            prefix, base = _ATOMS[symbol]
            exponent = _exponent(written)
            any_exponent = any_exponent or written is not None
            factor = Factor(prefix, base, abs(exponent))
            (denominator if in_denominator != (exponent < 0) else numerator).append(factor)
    unit = Unit(tuple(numerator), tuple(denominator))
    if len(numerator) + len(denominator) > 1 and not (has_operator or any_exponent):
        return None
    if unit.is_single and expression in PREFIXED_ONLY:
        return None
    return unit
