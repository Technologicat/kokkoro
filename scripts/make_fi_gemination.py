"""Make `misaki/misaki/data/fi_gemination.tsv` from Kotus's word list, *Nykysuomen sanalista* (CC BY 4.0).

    python scripts/make_fi_gemination.py nykysuomensanalista2024.txt misaki/misaki/data/fi_gemination.tsv

The list is downloadable from Kotus, https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/
nykysuomen-sanalista/, as tab-separated UTF-8 text with the columns `Hakusana`, `Homonymia`, `Sanaluokka` and
`Taivutustiedot`.

The table has a row per nominal ending in *-e* whose next word's first consonant is said long (*huone kaatui*:
*huonekkaatui*): those of Kotus's inflection classes 48 (*huone*, *perhe*, *terve*) and 49 (*askare*, *mantere*). And
a row per word the G2P would otherwise take for a compound of one, ending in one of them but inflecting otherwise
(*penne*, *lähelle*): every Kotus lemma ending in *-e* outside those classes and 50 and 51, compounds whose last part
is of one of them.
"""

import argparse
import csv
import pathlib

from misaki.fi import GEMINATION_MIN_SUFFIX

GEMINATING_CLASSES = ("48", "49")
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
    geminating = sorted({r["Hakusana"] for r in rows if _class(r) in GEMINATING_CLASSES and r["Hakusana"].endswith("e")})
    suffixes = {w for w in geminating if len(w) >= GEMINATION_MIN_SUFFIX}
    not_geminating = sorted({r["Hakusana"] for r in rows
                             if r["Hakusana"].endswith("e") and _class(r) not in ("", *GEMINATING_CLASSES, *COMPOUND_CLASSES, NONSTANDARD_CLASS)
                             and any(r["Hakusana"].endswith(s) and r["Hakusana"] != s for s in suffixes)})
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write("word\tgeminates\n")
        for word, geminates in sorted([(w, "yes") for w in geminating] + [(w, "no") for w in not_geminating],
                                      key=lambda row: row[0].lower()):
            f.write(f"{word}\t{geminates}\n")
    print(f"{target}: {len(geminating)} geminating, {len(not_geminating)} not")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source", type=pathlib.Path, help="Kotus's word list")
    parser.add_argument("target", type=pathlib.Path, help="the table to write")
    args = parser.parse_args()
    main(args.source, args.target)
