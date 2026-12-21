"""Chemical formulas in running text, for the languages' text normalizers: "H₂O", "CO2", "C₈H₁₀N₄O₂", read as each
element's symbol spelled out and the count after it ("hoo kaksi oo", "H two O").

A formula is a run of element symbols, each with an optional count, in subscript digits or plain ones. It needs a
count, or else two symbols or more ending in one of two letters ("NaCl", "HCl", "KBr") or in a hydroxide ("NaOH").
So "CO", "He" and "COVID" are left alone, and so is "A4", A being no element; and so are the words that end in a
single capital, as an organization's abbreviation does ("TaY") or a unit ("GeV"), and "NaN", read as a word. A code
that happens to be a formula ("B12", "H1N1") is read the same way, letters and numbers, which is how it is read
anyway.
"""

import re

__all__ = ["ELEMENTS", "read_formulas"]

ELEMENTS = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb "
    "Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg "
    "Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og"
).split()

# The subscript digits, ₀ to ₉.
_SUBSCRIPTS = str.maketrans("\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089", "0123456789")
_SYMBOL = "|".join(sorted(ELEMENTS, key=len, reverse=True))  # two letters first: Co before C
_COUNT = "[0-9\u2080-\u2089]+"
# What a formula may not touch: a Latin letter (accented ones too: "äH2O" is no formula), a digit, an underscore or a
# subscript. Not any word character, which would take Japanese kana and kanji for letters of the same word: "水はH2Oです"
# has a formula in it.
_WORD_EDGE = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f0-9_\u2080-\u2089"  # Latin-1's × and ÷ are no letters
_FORMULA_RE = re.compile(rf"(?<![{_WORD_EDGE}])(?:(?:{_SYMBOL})(?:{_COUNT})?)+(?![{_WORD_EDGE}])")
_PART_RE = re.compile(rf"({_SYMBOL})({_COUNT})?")


def read_formulas(text, letter_word, number_words, *, before_period="", joiner="-"):
    """Write out chemical formulas: each element's letters by `letter_word` (a letter -> its name), a two-letter
    symbol's names joined by `joiner` (a hyphen, by default), and each count by `number_words` (an int -> words), all
    separated by spaces.

    `before_period` goes between a formula ending in a letter and a period right after it: a space, for a G2P that
    would take the letter and the period for an initial and swallow the period ("H two O." in English).
    """
    def read(m):
        formula = m.group(0)
        symbols = re.findall(_SYMBOL, formula)
        if not (re.search(_COUNT, formula)
                or (len(symbols) > 1 and (len(symbols[-1]) == 2 or symbols[-2:] == ["O", "H"]))):
            return formula
        words = []
        for symbol, maybe_count in _PART_RE.findall(formula):
            words.append(joiner.join(letter_word(c) for c in symbol))
            if maybe_count:
                words.append(number_words(int(maybe_count.translate(_SUBSCRIPTS))))
        spoken = " ".join(words)
        ends_in_a_letter = not maybe_count  # the last symbol's: a letter's name and a period look like an initial
        return spoken + before_period if ends_in_a_letter and m.string[m.end():m.end() + 1] == "." else spoken
    return _FORMULA_RE.sub(read, text)
