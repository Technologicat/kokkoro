"""Make `misaki/misaki/data/fi_lle_names.tsv` from DVV's first-name statistics (CC BY 4.0).

    python scripts/make_fi_lle_names.py etunimitilasto-2026-08-04-dvv.xlsx misaki/misaki/data/fi_lle_names.tsv \
        --sentences validated_sentences.tsv unvalidated_sentences.tsv

The statistics are downloadable from avoindata.fi, *Väestötietojärjestelmän suomalaisten nimiaineistot*
(https://www.avoindata.fi/data/en/dataset/none/resource/08c89936-a230-42e9-a9fc-288632e234f5): the first names of
Finland's living citizens, each borne by five or more, Finnish and foreign alike.

The table has a row per first name ending in *-lle* (*Ville*, *Isabelle*), the last part of a hyphenated one
(*Aki-Ville*) taken alone. Such a name is a nominative, while a word ending in *-lle* is otherwise an allative, after
which the next consonant is said long; the G2P reads a name as not geminating. Its `also_a_word` column says whether
the name is a Finnish word too (*Mille*: *mille*, the allative of *mikä*), as found by `--sentences`: tab-separated
files of Finnish sentences in a `sentence` column (Common Voice's), where a word, unlike a name, turns up in
lowercase in the middle of a sentence.
"""

import argparse
import csv
import pathlib
import re
import xml.etree.ElementTree as ET
import zipfile

_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _strings(xlsx):
    """Every string in an xlsx file's shared-string table, where its text cells are."""
    with zipfile.ZipFile(xlsx) as z:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(f"{_MAIN}t")) for si in root.findall(f"{_MAIN}si")]


def _lowercase_words(paths):
    """The words found in lowercase, not at the start of a sentence, in the `sentence` column of `paths`."""
    csv.field_size_limit(10**9)
    words = set()
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                words.update(re.findall(r"(?<=\s)[^\W\d_A-ZÅÄÖ]\w*", row["sentence"]))
    return words


def main(xlsx, target, sentences):
    names = {s.split("-")[-1] for s in _strings(xlsx) if re.fullmatch(r"[^\W\d_][\w'-]*", s)}
    names = sorted({n for n in names if n[:1].isupper() and n.lower().endswith("lle")}, key=str.lower)
    words = _lowercase_words(sentences)
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write("name\talso_a_word\n")
        for name in names:
            f.write(f"{name}\t{'yes' if name.lower() in words else 'no'}\n")
    print(f"{target}: {len(names)} names, {sum(n.lower() in words for n in names)} also words")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("xlsx", type=pathlib.Path, help="DVV's first-name statistics")
    parser.add_argument("target", type=pathlib.Path, help="the table to write")
    parser.add_argument("--sentences", nargs="+", type=pathlib.Path, default=[],
                        help="tab-separated files of Finnish sentences, in a `sentence` column")
    args = parser.parse_args()
    main(args.xlsx, args.target, args.sentences)
