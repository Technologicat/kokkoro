# Finnish abbreviation tables

How Kokkoro's Finnish G2P (`misaki/fi.py`) reads an abbreviation aloud. The other files here are misaki's, for its
other languages.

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
