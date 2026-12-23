# Kokkoro's tables

How Kokkoro's Finnish G2P (`misaki/fi.py`) reads an abbreviation aloud, and how its Japanese reads a Latin word
(`ja_readings.tsv`, at the end). The other files here are misaki's, for its other languages.

Which table an abbreviation goes in, you can tell by saying it aloud:

- **You say its letters, or the abbreviation itself as a word**: `fi_readings.tsv`.
- **You say the words it stands for**: `fi_expansions.tsv`.
  - Keep in mind that an expansion is global, and that abbreviations collide often. Reading `IT` as *ii-tee* is safe,
    as it reads the same whether the context is information technology or anti-aircraft defence (*ilmatorjunta*);
    expanding it to *informaatioteknologia* would break the other.

An abbreviation in neither is spelled letter by letter; one of three letters or more is read as a word instead, if
it is easy to say as one (`NATO`).

Both tables are tab-separated, one abbreviation per row, in alphabetical order, case-insensitively; a test checks the
order and that no abbreviation is there twice.

## `fi_readings.tsv`

| Column | What |
|---|---|
| `abbreviation` | as written, in capitals (`EU`) |
| `reading` | how it is said, letters joined by hyphens (`ee-uu`) or as a word (`sepa`) |
| `stem` | what a case ending written after it attaches to (`ee-uu`, so `EU:n` reads *ee-uun*) |

## `fi_expansions.tsv`

| Column | What |
|---|---|
| `abbreviation` | as written (`KD`) |
| `nominative` … `abessive` | the words it stands for, in each of twelve cases (`kristillisdemokraatit`, `kristillisdemokraattien`, …), which an ending written after it selects (`KD:n`) |

An expansion is not used as the first part of a compound: `KD-puu` reads *koo-dee-puu*.

## `ja_readings.tsv`

The katakana Japanese reads a Latin word in (`misaki/katakana.py`), checked before Japanese's own dictionaries and the
English model: for words those get wrong and that matter, and for names that are not English, which the model reads as
if they were. Tab-separated, in alphabetical order, case-insensitively; a test checks the order and duplicates.

| Column | What |
|---|---|
| `word` | as written (`Python`, `Jyväskylä`) |
| `reading` | in katakana (`パイソン`, `ユヴァスキュラ`) |

Finland's thirty largest towns are listed, and the largest cities of Germany, Austria and Switzerland, with the English
names of those that have one (Munich, Vienna), their names as Japanese Wikipedia writes them: its lists of Finnish and of
German cities, and its articles on the others.

## `fi_gemination.tsv`

Which words make the next word's first consonant long (*huone kylmeni*: *huonekkylmeni*), for Finnish's boundary
gemination. Made from Kotus's word list, *Nykysuomen sanalista*, by `scripts/make_fi_gemination.py`, which says how;
regenerate it rather than editing it by hand.

| Column | What |
|---|---|
| `word` | a word ending in *-e*, as Kotus lists it (`huone`) |
| `geminates` | `yes` for the nominals of Kotus's inflection classes 48 and 49, its indeclinables in *-lle*, *-nne*, *-tse* and *-kse* (`lähelle`), and *kyse* and *toiste*; `no` for a word ending in one of the nominals that inflects otherwise (`penne`), which would otherwise be taken for a compound of it |
| `ends_compounds` | `yes` for the nominals, which a compound may end in |

A word not in the table geminates if it ends in a word whose `ends_compounds` is `yes`, of four letters or more
(`olohuone`).

It also lists the nominatives ending in *-lle* that do not geminate (`nalle`, `kellokalle`), a word in *-lle* being
otherwise taken for an allative, which does.

Contains data from *Nykysuomen sanalista*, © Kotimaisten kielten keskus (Kotus), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):
<https://kotus.fi/sanakirjat/kielitoimiston-sanakirja/nykysuomen-sana-aineistot/nykysuomen-sanalista/>.

## `fi_lle_names.tsv`

The first names that end in *-lle* (`Ville`, `Isabelle`), which are nominatives, so that the G2P does not take them for
allatives, after which the next consonant is said long. Made from DVV's first-name statistics by
`scripts/make_fi_lle_names.py`; regenerate it rather than editing it by hand.

| Column | What |
|---|---|
| `name` | a first name, the last part of a hyphenated one (`Ville` of `Aki-Ville`) |
| `also_a_word` | `yes` if it is a Finnish word too (`Mille`: *mille*, the allative of *mikä*), as found in Common Voice's Finnish sentences; such a name is read as one only when capitalized in the middle of a sentence |

Contains data from DVV's first-name statistics, *Väestötietojärjestelmän suomalaisten nimiaineistot*, © Digi- ja
väestötietovirasto (DVV), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):
<https://www.avoindata.fi/data/en/dataset/none/resource/08c89936-a230-42e9-a9fc-288632e234f5>.

## `fi_names.tsv` and `fi_overrides.tsv`

Names and loanwords, read as a Finn says them, case endings and all (`Chicagosta`: *tšikagosta*), before the rest of
the Finnish G2P. A row is a reading in `fi_names.tsv`, in Finnish letters, and an override in `fi_overrides.tsv`, in
phonemes, for a sound no respelling reaches (`z`, `θ`, German's `x`). Alphabetical, case-insensitively; a name is in
one table only.

| Column | What |
|---|---|
| `name` | as written (`Chicago`, `Route 66`, `ketchup`), matched case-insensitively, but not in an all-capitals word unless written so here (`1UP`) |
| `reading` | how it is said, in Finnish letters (`tšikago`); *sh* and *zh* may stand for *š* and *ž* (`dzh` for *dž*). In `fi_overrides.tsv`, the reading espeak is given, its ending read after the table's phonemes |
| `strong` | a stem in its strong grade, for an ending after a linking *i* in an open syllable (`mäkki`, so `iMacia` reads *aimäkkiä*) |
| `harmony` | `front` or `back`, where the ending's vowels are not as the reading's last vowel other than *e* or *i* says (`Norwich`) |
| `phonemes` | in `fi_overrides.tsv`, what is said (`ˈarɪzˌona`); for a reading of more words, each word's, separated by spaces, or `-` for a word read as written (`θrˈiː -`), a word being the same in every row it is in |

Contains data from *Nykysuomen sanalista* (Kotus, CC BY 4.0, as above), the loanwords with *ch* among its lemmas, and
the Finnish names of countries and territories from the Unicode Common Locale Data Repository (CLDR 49, through Babel),
licensed under the [Unicode License v3](https://www.unicode.org/license.txt).
