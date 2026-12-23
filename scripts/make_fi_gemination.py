"""Make `misaki/misaki/data/fi_gemination.tsv` from Kotus's word list, *Nykysuomen sanalista* (CC BY 4.0).

    python scripts/make_fi_gemination.py nykysuomensanalista2024.txt misaki/misaki/data/fi_gemination.tsv

The list is downloadable from Kotus, https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/
nykysuomen-sanalista/, as tab-separated UTF-8 text with the columns `Hakusana`, `Homonymia`, `Sanaluokka` and
`Taivutustiedot`.

The table has a row per word ending in *-e* whose next word's first consonant is said long (*huone kylmeni*:
*huonekkylmeni*):

- The nominals of Kotus's inflection classes 48 (*huone*, *perhe*, *terve*) and 49 (*askare*, *mantere*).
- Its indeclinables (class 99) in *-lle*, *-nne*, *-tse* and *-kse* (*lähelle*, *tänne*, *ohitse*, *taakse*).
- Two more by ear, *kyse* and *toiste*.

A word ending in *-lle* is otherwise taken for an allative, which geminates (*rannalle kävellen*), so there is a row
per nominative in *-lle* that does not (*nalle*, *farfalle*), and per Kotus compound of one (*kellokalle*); these are
matched as whole words, a compound of *nalle* being rarer than an allative in *-nnalle*.

The nominals may also end a compound (`ends_compounds`), a word not in the table that ends in one of four letters or
more being taken for a compound of it (*olohuone*). So there is also a row per word that ends in one but inflects
otherwise (*penne*), saying it does not geminate: every other Kotus lemma ending in *-e* that ends in one, outside
classes 50 and 51, compounds whose last part geminates.
"""

import argparse
import csv
import pathlib

from misaki.fi import GEMINATION_MIN_SUFFIX

GEMINATING_CLASSES = ("48", "49")
INDECLINABLE_CLASS = "99"
GEMINATING_INDECLINABLE_ENDINGS = ("lle", "nne", "tse", "kse")
# Indeclinables a native speaker's ear says geminate, which no ending covers (2026-12-23).
GEMINATING_WORDS = {"kyse", "toiste"}
COMPOUND_CLASSES = ("50", "51")
# Kotus's non-standard spellings (*enään*, *kuullostaa*, *kansantiede*), which inflect as the standard ones do: a class
# that says nothing about how.
NONSTANDARD_CLASS = "100"


def _class(row):
    """A row's inflection class, as a number in a string ("48" of "48*A", "50" of "51, 50"), or "" if none."""
    return row["Taivutustiedot"].split(",")[0].split("*")[0].strip("() ")


def main(source, target):
    with open(source, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    e_final = [r for r in rows if r["Hakusana"].endswith("e")]
    # The nominals, which may also end a compound (*olohuone*); the rest are matched as whole words only.
    nominals = {r["Hakusana"] for r in e_final if _class(r) in GEMINATING_CLASSES}
    words = {r["Hakusana"] for r in e_final if r["Hakusana"] in GEMINATING_WORDS
             or (_class(r) == INDECLINABLE_CLASS and " " not in r["Hakusana"]
                 and r["Hakusana"].endswith(GEMINATING_INDECLINABLE_ENDINGS))} - nominals
    suffixes = {w for w in nominals if len(w) >= GEMINATION_MIN_SUFFIX}
    not_geminating = {r["Hakusana"] for r in e_final
                      if r["Hakusana"] not in nominals | words
                      and _class(r) not in ("", *COMPOUND_CLASSES, NONSTANDARD_CLASS)
                      and any(r["Hakusana"].endswith(s) and r["Hakusana"] != s for s in suffixes)}
    # Nominatives in -lle, which are not allatives, and Kotus's compounds of them.
    lle = {r["Hakusana"] for r in rows if r["Hakusana"].endswith("lle")
           and _class(r) not in ("", *GEMINATING_CLASSES, INDECLINABLE_CLASS, *COMPOUND_CLASSES, NONSTANDARD_CLASS)}
    # A compound is of the longest word it ends in: *hyökkäyskannalle* of *kannalle*, which geminates, not of *nalle*.
    def longest_end(word, candidates):
        return max((len(w) for w in candidates if word.endswith(w) and word != w), default=0)
    lle |= {r["Hakusana"] for r in rows if _class(r) == ""
            and longest_end(r["Hakusana"], lle) > longest_end(r["Hakusana"], nominals | words)}
    not_geminating |= lle - nominals - words
    table = ([(w, "yes", "yes") for w in nominals] + [(w, "yes", "no") for w in words]
             + [(w, "no", "no") for w in not_geminating])
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write("word\tgeminates\tends_compounds\n")
        for row in sorted(table, key=lambda row: row[0].lower()):
            f.write("\t".join(row) + "\n")
    print(f"{target}: {len(nominals)} geminating nominals, {len(words)} other geminating words, "
          f"{len(not_geminating)} not geminating")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source", type=pathlib.Path, help="Kotus's word list")
    parser.add_argument("target", type=pathlib.Path, help="the table to write")
    args = parser.parse_args()
    main(args.source, args.target)
