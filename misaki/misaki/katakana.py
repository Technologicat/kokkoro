"""English words in katakana, as Japanese says a loanword or a name: for Latin words in Japanese text that no
Japanese dictionary knows.

- **A table of readings**, `data/ja_readings.tsv`, for words a model gets wrong and that matter (`listed_reading`),
  which the caller checks before Japanese's own dictionaries.
- **The word's English pronunciation** (`english_katakana`), for a word none of those knows, from misaki's English pronouncing dictionary, or espeak-ng's for a word
  it lacks, turned into katakana by `e2k`'s phoneme model (P2K), trained on English loanwords' katakana. The English
  phonemes are what a loanword's katakana follows ("Python": パイソン, where its spelling would suggest ピソン).

A word of capitals the English dictionary does not know is no word to guess at ("SQL" aside, an acronym): `None`, and
the caller spells it.
"""

import csv
import functools
import importlib.resources
import json

from . import data
from .token import MToken

__all__ = ["ARPABET", "to_arpabet", "listed_reading", "english_phonemes", "english_katakana"]

# misaki's English phonemes as ARPAbet, CMUdict's notation, which `e2k`'s phoneme model reads. A vowel takes the
# stress of the mark before its syllable (ˈ 1, ˌ 2, none 0). The diphthongs are misaki's capitals: A eɪ, I aɪ, W aʊ, Y
# ɔɪ, O oʊ (American), Q əʊ (British).
_VOWELS = {"ə": "AH", "ʌ": "AH", "ᵊ": "AH", "i": "IY", "u": "UW", "ɑ": "AA", "ɔ": "AO", "ɛ": "EH", "ɪ": "IH", "ᵻ": "IH",
           "ʊ": "UH", "æ": "AE", "a": "AE", "ɒ": "AA", "ɜ": "ER", "A": "EY", "I": "AY", "W": "AW", "Y": "OY", "O": "OW",
           "Q": "OW"}
_CONSONANTS = {"b": "B", "d": "D", "f": "F", "h": "HH", "j": "Y", "k": "K", "l": "L", "m": "M", "n": "N", "p": "P",
               "s": "S", "t": "T", "v": "V", "w": "W", "z": "Z", "ɡ": "G", "g": "G", "ŋ": "NG", "ɹ": "R", "r": "R",
               "ʃ": "SH", "ʒ": "ZH", "ð": "DH", "θ": "TH", "ʤ": "JH", "ʧ": "CH", "ɾ": "T", "T": "T", "ʔ": "T"}
# Every symbol `to_arpabet` writes. `e2k` drops a symbol it does not know without a word, so the two must agree.
ARPABET = frozenset(_CONSONANTS.values()) | {f"{v}{s}" for v in set(_VOWELS.values()) for s in "012"}


def to_arpabet(phonemes):
    """misaki's English `phonemes` as a list of ARPAbet symbols: "pˈIθˌɑn" is P AY1 TH AA2 N. An r-colored schwa, *ə*
    or *ɜ* before an *ɹ* that no vowel follows, is ER ("dˈɑləɹz": D AA1 L ER0 Z). Length marks and anything else
    unknown are left out."""
    out, stress, i = [], 0, 0
    while i < len(phonemes):
        c = phonemes[i]
        if c == "ˈ":
            stress = 1
        elif c == "ˌ":
            stress = 2
        elif c in _VOWELS:
            vowel = _VOWELS[c]
            after = phonemes[i + 1:i + 3]
            if c in "əɜ" and after[:1] == "ɹ" and after[1:2] not in _VOWELS:
                vowel, i = "ER", i + 1
            out.append(f"{vowel}{stress}")
            stress = 0
        elif c in _CONSONANTS:
            out.append(_CONSONANTS[c])
        i += 1
    return out


@functools.cache
def _readings():
    with (importlib.resources.files(data) / "ja_readings.tsv").open(encoding="utf-8") as f:
        return {row["word"]: row["reading"] for row in csv.DictReader(f, delimiter="\t")}


def listed_reading(word):
    """`word`'s katakana from the table of readings, `data/ja_readings.tsv`, which comes before any dictionary; None if
    it is not listed."""
    return _readings().get(word)


@functools.cache
def _lexicon():
    """misaki's American English pronouncing dictionary, gold and silver, read from its files: not through
    `misaki.en`, whose import brings spaCy, transformers and torch (some 800 MB) for its tagger and neural fallback."""
    tables = []
    for name in ("us_gold.json", "us_silver.json"):
        with (importlib.resources.files(data) / name).open(encoding="utf-8") as f:
            tables.append(json.load(f))
    return tables


@functools.cache
def _models():
    """espeak-ng's English and `e2k`'s phoneme model, loaded at the first word that needs them; None if `e2k` is not
    installed."""
    try:
        from e2k import P2K
    except ImportError:
        return None
    from .espeak import EspeakFallback
    return EspeakFallback(british=False), P2K()


def english_phonemes(word):
    """The word's phonemes from misaki's English dictionary, gold or silver, as written, in lowercase or capitalized;
    None if it has no entry. An entry by part of speech gives its default."""
    for table in _lexicon():
        entry = table.get(word) or table.get(word.lower()) or table.get(word.capitalize())
        if isinstance(entry, dict):
            entry = entry.get("DEFAULT") or next((v for v in entry.values() if v), None)
        if entry:
            return entry
    return None


def english_katakana(word):
    """`word` in katakana, as Japanese says it, from its English pronunciation by `e2k`; None for capitals no English
    dictionary knows (an acronym, for the caller to spell), and when `e2k` is not installed."""
    models = _models()
    if models is None:
        return None
    espeak, p2k = models
    phonemes = english_phonemes(word)
    if phonemes is None:
        if word.isupper():
            return None
        phonemes, _ = espeak(MToken(text=word, tag="NNP", whitespace=""))
    symbols = to_arpabet(phonemes or "")
    return p2k(symbols) if symbols else None
