"""English words in katakana for Japanese text (misaki.katakana): misaki's English phonemes as ARPAbet, which e2k's
phoneme model reads, and the table of readings."""

import importlib.resources

import pytest

from misaki import data, katakana


@pytest.mark.parametrize("phonemes, arpabet", [
    ("pˈIθˌɑn", ["P", "AY1", "TH", "AA2", "N"]),  # stress on the vowel after the mark; misaki's diphthong capitals
    ("dˈɑləɹz", ["D", "AA1", "L", "ER0", "Z"]),  # an r-coloured schwa is ER
    ("ɹˈAvᵊn", ["R", "EY1", "V", "AH0", "N"]),
    ("kˈOvˌɪd", ["K", "OW1", "V", "IH2", "D"]),
])
def test_to_arpabet(phonemes, arpabet):
    assert katakana.to_arpabet(phonemes) == arpabet


def test_every_symbol_of_the_english_lexicon_is_mapped():
    # A symbol the map lacks would be left out of the word without a sound.
    chars = set()
    for table in katakana._lexicon():
        for entry in table.values():
            chars.update(*(s for s in (entry.values() if isinstance(entry, dict) else [entry]) if s))
    assert chars <= set(katakana._VOWELS) | set(katakana._CONSONANTS) | {"ˈ", "ˌ"}


def test_every_symbol_written_is_one_e2k_reads():
    # e2k drops a symbol not in its table without a word, so the map must write only symbols it knows.
    e2k = pytest.importorskip("e2k")
    assert katakana.ARPABET <= set(e2k.P2K().in_table)


def test_the_table_of_readings_is_sorted_without_duplicates():
    rows = (importlib.resources.files(data) / "ja_readings.tsv").read_text(encoding="utf-8").splitlines()[1:]
    words = [row.split("\t")[0] for row in rows]
    assert len(words) == len(set(words))
    assert words == sorted(words, key=lambda w: (w.casefold(), w))
