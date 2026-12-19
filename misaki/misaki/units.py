"""Units of measurement after a number, for the languages' text normalizers: which symbols are units, and what a
unit expression is made of. Each language reads the result in its own words.

A unit expression is one or more units, each with an optional SI prefix and an optional exponent (`²`, `³`, `^2`,
`⁻¹`, or a digit after the symbol, as `m2`), joined by products (`·`, `*`, a space) and one division (`/`), whose
denominator may be in parentheses: `km`, `mm²`, `kg m/s²`, `J/(mol K)`, `s⁻¹`.
"""

import re
from dataclasses import dataclass

__all__ = ["BASES", "PREFIXES", "PREFIXES_FOR", "UNPREFIXED", "LENGTHS", "PREFIXED_ONLY",
           "Factor", "Unit",
           "EXPRESSION", "EXPRESSION_END", "parse"]

# The bases, symbol -> name. The names are identifiers for the languages' vocabularies, not words to read.
BASES = {"m": "meter", "g": "gram", "l": "liter", "s": "second", "W": "watt", "Wh": "watt-hour", "Hz": "hertz",
         "B": "byte", "V": "volt", "A": "ampere", "J": "joule", "N": "newton", "Pa": "pascal", "K": "kelvin",
         "mol": "mole", "Ω": "ohm", "h": "hour", "min": "minute"}
# The SI prefixes, symbol -> name. \u00b5 is the micro sign and \u03bc the Greek mu; both are written.
PREFIXES = {"k": "kilo", "M": "mega", "G": "giga", "T": "tera", "m": "milli", "\u00b5": "micro", "\u03bc": "micro",
            "n": "nano", "p": "pico"}
# Prefixes used with some bases only: centi and deci with lengths and volumes, hecto with pressure (hPa).
PREFIXES_FOR = {"m": {"c": "centi", "d": "deci"}, "l": {"c": "centi", "d": "deci"}, "Pa": {"h": "hecto"}}
# Bases that take no prefix: the hour and the minute, which are not SI units but are divided by ("km/h").
UNPREFIXED = {"h", "min"}
# The bases, by name, whose square and cube have names of their own in the languages (square meter, neliömetri).
LENGTHS = {"meter"}
# Bases not read alone, without a prefix, being too ambiguous: "5 A" and "5 B" are more likely a staircase in an
# address ("Kotikatu 5 A 12") or a school class than amperes or bytes, and "5 K" is as often five thousand as five
# kelvins. All three are read with a prefix, or in a composite unit ("J/(mol K)").
PREFIXED_ONLY = {"A", "B", "K"}


@dataclass(frozen=True)
class Factor:
    """One unit of an expression: its prefix's name ("" for none), its base's name, and its exponent (positive; a
    negative one puts the factor in the denominator)."""
    prefix: str
    base: str
    exponent: int = 1


@dataclass(frozen=True)
class Unit:
    """A unit expression, as the factors above and below the line, in the order written."""
    above: tuple
    below: tuple = ()

    @property
    def is_single(self):
        """Whether this is one unit with no exponent: `km`, not `km²` or `m/s`."""
        return len(self.above) == 1 and not self.below and self.above[0].exponent == 1


def _atoms():
    """Every unit symbol, prefixed or not, -> (prefix name, base name)."""
    out = {}
    for base, base_name in BASES.items():
        prefixes = {} if base in UNPREFIXED else {**PREFIXES, **PREFIXES_FOR.get(base, {})}
        for prefix, prefix_name in {"": "", **prefixes}.items():
            out[prefix + base] = (prefix_name, base_name)
    return out


_ATOMS = _atoms()
_ATOM_SYMBOLS = "|".join(re.escape(a) for a in sorted(_ATOMS, key=len, reverse=True))
# superscript minus, one, two, three, four to nine
_SUPERSCRIPTS = {"\u207b": "-", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2074": "4", "\u2075": "5",
                 "\u2076": "6", "\u2077": "7", "\u2078": "8", "\u2079": "9"}
_EXPONENT = "(?:\\^-?[1-9]|\u207b?[\u00b9\u00b2\u00b3\u2074-\u2079]|[2-9])"
_ATOM = rf"(?:{_ATOM_SYMBOLS}){_EXPONENT}?"
_TIMES = "[ \u00b7*\u22c5]"  # a space, a middle dot, an asterisk or a dot operator
_PRODUCT = rf"{_ATOM}(?:{_TIMES}{_ATOM})*"

# A unit expression, as a regex to build a language's pattern of a number and its unit on. Follow it with a lookahead
# that refuses a letter, an exponent or an operator, so that the longest expression is taken whole.
EXPRESSION = rf"{_PRODUCT}(?:/(?:\({_PRODUCT}\)|{_PRODUCT}))?"
EXPRESSION_END = "(?![\\w\u00b2\u00b3\u207b\u00b9\u2074-\u2079/\u00b7*\u22c5^])"

_ATOM_RE = re.compile(rf"({_ATOM_SYMBOLS})({_EXPONENT})?")


def _exponent(written):
    """The integer a written exponent stands for ("²", "^2", "2", "⁻¹"); 1 for none."""
    if not written:
        return 1
    return int("".join(_SUPERSCRIPTS.get(c, c) for c in written.lstrip("^")))


def parse(expression):
    """The `Unit` an expression matched by `EXPRESSION` stands for, or None when it should not be read as one.

    None for a bare base in `PREFIXED_ONLY` standing alone, and for units joined by spaces alone with no exponent,
    which may be words that only look like units ("5 m on").
    """
    has_operator = any(c in expression for c in "/\u00b7*\u22c5")
    numerator, _, denominator = expression.partition("/")
    factors_above, factors_below, any_exponent = [], [], False
    for part, below in ((numerator, False), (denominator.strip("()"), True)):
        for atom in re.split(rf"{_TIMES}+", part):
            if not atom:
                continue
            symbol, written = _ATOM_RE.fullmatch(atom).groups()
            prefix, base = _ATOMS[symbol]
            exponent = _exponent(written)
            any_exponent = any_exponent or written is not None
            factor = Factor(prefix, base, abs(exponent))
            (factors_below if below != (exponent < 0) else factors_above).append(factor)
    unit = Unit(tuple(factors_above), tuple(factors_below))
    if len(factors_above) + len(factors_below) > 1 and not (has_operator or any_exponent):
        return None
    if unit.is_single and expression in PREFIXED_ONLY:
        return None
    return unit
