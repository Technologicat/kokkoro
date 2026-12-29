"""Finnish G2P: the text normalized, then phonemized by espeak-ng.

The Finnish model was trained on text that went through three steps, and inference repeats them:

1. Numbers written out in words.
2. Abbreviations respelled.
3. espeak-ng's Finnish, with each hyphenated word given the stress of a compound.

In training, a speech recognizer's hearing picked among the readings a number allows. Here the rules below pick one.

**Numbers** (`normalize_text_fi`, in this order):

- Digit groups:
  - Thousands written with spaces are joined (`25 000`).
  - Phone numbers are read digit by digit (`040 123 4567`).
  - A range's dash is read *viiva* (`12-15`: *kaksitoista viiva viisitoista*), rather than as a span from one to the
    other (*kahdestatoista viiteentoista*).

- Dates, as `19.12.2026`, `19.12.` and `2026-12-19`, read as *yhdeksästoista joulukuuta
  kaksituhattakaksikymmentäkuusi*:
  - The day is an ordinal, the month by its name, both in the nominative.
  - A date written with the month's name (`19. joulukuuta 2026`) reads the same.

- Clock times, after *klo* or *kello* (`klo 12.15`, `klo 9`), or written with a colon (`12:15`):
  - Up to two short words may stand between *kello* and the time: `kello on 9.30`, `kello oli jo 9.30`,
    `kello on n. 9.30` (*noin*).
  - `12.15` reads *kaksitoista viisitoista*.
  - `12.00` reads *kaksitoista*.
  - `12.05` reads *kaksitoista nolla viisi*.

- A number with a unit after it (`km`, `kg`, `h`, ..., and `%`, `€`, `$`, `£`, `¥`) is read in the unit's case,
  by precedence:
  - The case an ending written on the unit gives (`5 km:ssä`: *viidessä kilometrissä*).
  - The genitive, before the words in `GENITIVE_AFTER` and `GENITIVE_AFTER_STEMS` (`50 km päässä`:
    *viidenkymmenen kilometrin päässä*).
  - Otherwise the partitive (*kaksi euroa*), or the nominative after exactly 1 (*yksi euro*).
  - The SI units come with their prefixes (`misaki.units`, read with `BASE_FORMS` and `PREFIX_WORDS`; `4 GHz`:
    *neljä gigahertsiä*), lengths with their squares and cubes (`5 mm²`: *viisi neliömillimetriä*). `A`, `B` and
    `K` only with a prefix, being too ambiguous alone (`Kotikatu 5 A`).
  - A composite unit, of units joined by `·`, `*`, a space or `/`, with exponents (`²`, `^2`, `⁻¹`), in the formal
    names (`5 kg m/s²`: *viisi kilogrammametriä per sekunti toiseen*):
    - The numerator is one compound, its last part in the measure's case.
    - The denominator follows *per*, in the nominative (`kg/m³`: *kilogrammaa per kuutiometri*); a negative
      exponent puts its factor there (`50 s⁻¹`: *viisikymmentä per sekunti*).
    - An exponent not on a length is read after the word (*toiseen*, *kolmanteen*), and ends the compound: the
      last one takes the case, the others stay in the nominative (`5 A² s`: *viisi ampeeri toiseen sekuntia*).
    - The everyday ones in the `UNITS` table keep their own reading (`m/s`: *metriä sekunnissa*).

- Every other number is written out by num2words, in a case found from spaCy's parse, by precedence:
  - An explicit ending (`33:een`, `33a`).
  - Agreement with the noun after it (`3 kaupassa`: *kolmessa kaupassa*),
    - but nominative before a partitive singular (*kolmekymmentä prosenttia*).
  - Otherwise nominative, which covers a number after its noun (*vuonna kaksituhattaneljätoista*).

- Numbers that agree with each other:
  - The second of two numbers joined by *ja* or *tai* takes the first one's case.
  - A range's first number takes the case of its second (`2-5 viikon kuluttua`: *kahden viiva viiden viikon
    kuluttua*).

- Shapes of numbers:
  - Below 10 000, a number is one word (*kaksituhattayksi*), as Finnish writes it.
    - Spoken, each of its parts (thousands, hundreds, tens, ones; a teen as one) has a stress of its own (*ˈyhdeksänsataa
      ˈyhdeksänkymmentä ˈseitsemän*),
    - but a year's thousands part a secondary one (`vuonna 1995`: *tˌuhat ˈyhdeksänsataa ˈyhdeksänkymmentä ˈviisi*).
      A year is a date's, one after *vuosi* in any of its cases (*vuonna*, *vuodesta*, *vuoteen*), one before
      *-luku* (`1990-luvulla`) or *eaa.* or *jaa.*
  - Four-digit years are read whole, not by halves.
  - A decimal inflects in both of its parts, its fraction after *pilkku* (`-12,3 asteeseen`: *miinus kahteentoista
    pilkku kolmeen asteeseen*); its leading zeros stay nominative, each a *nolla* (`3,008 asteeseen`: *kolmeen pilkku
    nolla nolla kahdeksaan asteeseen*).
  - A half too: `1,5` is *yksi pilkku viisi*, not *puolitoista*, the formal reading, as for every number.
  - An arXiv identifier as it is said: its year and month each as a year is said, from 10 to 20 and a round decade
    as a number, any other digit by digit (`2612.19433`: *kaksi kuusi kaksitoista piste yksi yhdeksän neljä kolme
    kolme*; `1503.…`: *viisitoista nolla kolme piste…*).
  - A sign is a word before the number (`-5 °C`: *miinus viisi astetta*; `+3`: *plus kolme*), the minus written
    as a hyphen or as U+2212.
  - A number, a period and a lowercase word is an ordinal (`5. kerroksessa`: *viidennessä*).
  - A number before a hyphenated word joins the word, in the nominative (`11-vuotiaana`: *yksitoistavuotiaana*).

**Abbreviations**:

- Written ones read as their words (`esim.`: *esimerkiksi*, `jne.`: *ja niin edelleen*), from `WRITTEN`.
  - Those meaningful only before a number (`n. 50`: *noin*), from `BEFORE_NUMBER`.
  - Those read only right after a number, being words of their own too (`200 eaa.`: *ennen ajanlaskun alkua*),
    from `AFTER_NUMBER`.

- Acronyms are two or more capitals, with or without a case ending and its colon (`EU`, `EUn`, `EU:n`):
  - From the table in `data/fi_readings.tsv`, which gives each a reading, and the stem a case ending attaches
    to.
  - Not in the table, two letters: spelled letter by letter.
  - Not in the table, three or more:
    - Read as a word when it is easy to say as one (`NATO`): a vowel, at most one consonant at the start, no three
      consonants in a row, not ending in two.
    - Spelled letter by letter otherwise (`SDP`: *äs-dee-pee*).
  - A few are read as the words they stand for, in the case their ending gives (`KD:n`: *kristillisdemokraattien*),
    from `data/fi_expansions.tsv`; but not as the first part of a compound (`KD-puu`: *koo-dee-puu*).

- Company forms after a name, `Oy`, `Oyj`, `Ky`, `Ay` and `ry`, in either capitalization, spelled as acronyms, as
  they are said (`Nokia Oyj:n`: *oo-yy-jiin*).

**Names and loanwords**, first, from `data/fi_names.tsv`: read as a Finn says them (`Chicago`: *tšikago*, `Route 66`:
*ruut kuusi kuusi*), case endings and all (`Chicagosta`: *tšikagosta*):

- The ending as written, said in the harmony of the reading: the reading's last vowel not *e* or *i* decides, front if
  there is none (`Leicesterissa`: *lesterissä*, `Gloucesterissa`: *glosterissa*), unless the table says otherwise
  (`Norwichissa`: *noritšissä*).
- A silent vowel written, a consonant said: the ending takes a linking *i* (`iPhonen`: *aifounin*).
- After a linking *i*, the stem in its strong grade where the syllable after the *i* is open (`iMacia`: *aimäkkiä*),
  for a row that gives one, and as read where it is closed (`iMacille`: *aimäkille*).
- A name in phonemes, for a sound no respelling reaches (`Arizona`: `ˈarɪzˌona`), from `data/fi_overrides.tsv`:
  espeak's reading of the ending kept after the table's phonemes for the stem.
- Not in an all-capitals word, an acronym (`GUI`), unless the table writes the name so (`1UP`).

**Foreign spellings**, which no Finnish word has, respelled as a Finn reads them in a borrowed word or a name, but not
in an acronym (`GUI`):

- *ch* is *tš* (`chili`, `nacho`, `Chicago`: *tšili*, *natšo*, *tšikago*), except:
  - *sch* is *š* (`kitsch`: *kitš*).
  - *cch* is *kk* (`gnocchi`: *gnokki*).
  - *tch* is *tš*, one sound (`ketchup`: *ketšup*).
  - *chr* is *kr* (`Christer`: *Krister*).
  - *tech* is *tek* (`hi-tech`: *hi-tek*).
- *gui* is *gi* (`Guinea`: *Ginea*).
- *mouth* is *möth*, an English place name's, reduced as in English, its ending in front vowels (`Bournemouthissa`:
  *bournemöthissä*).
- A *-ville* is read as written, as espeak reads it, with no silent end (`Jacksonville`).

**The sentence dash**, a spaced en-dash between words (*ajatusviiva*), or a spaced hyphen as it is often typed, is
written as the em-dash, which Kokoro's vocabulary has: espeak drops both, and the model would not pause there.

**Stress and sounds**, fixed in what espeak-ng writes:

- espeak stresses every part of a hyphenated word as primary (*ee-uu*). Finnish gives a compound's later parts a
  secondary stress, so every primary stress after the first is demoted.
- The negation verb (*en*, *et*, *ei*, *emme*, *ette*, *eivät*) is given a primary stress, which espeak leaves out or
  makes secondary.
- A word-final *h* is said as `x` (`Bach`, `huoh`: `bˈax`, `hˈuox`).
- Boundary gemination (*rajageminaatio*): the next word's first consonant is said long (`en usko sitä`:
  `ˈusko sːˈitæ`), after:
  - A connegative verb, as spaCy's parse marks it (*usko* after *en*, *tee* after *älä*, but not *älä* itself).
  - A second person singular imperative (*tule*), as espeak already does after some.
  - A nominal in *-e* of Kotus's inflection classes 48 and 49 (*huone*, *askare*), or a compound ending in one
    (*olohuone*), from `data/fi_gemination.tsv`; which also lists those that do not, overriding espeak (*penne*).
  - An indeclinable in *-lle*, *-nne*, *-tse* or *-kse* (*lähelle*, *tänne*, *ohitse*, *taakse*), and *kyse* and
    *toiste*, from the same table.
  - An allative, any word in *-lle* (`menin rannalle kävellen`), except:
    - A nominative in *-lle* from the table (*nalle*, *farfalle*, *kellokalle*).
    - A first name in *-lle* (*Ville*, *Isabelle*), from `data/fi_lle_names.tsv`. One that is a Finnish word too
      (*Mille*: *mille*) is the name only when capitalized in the middle of a sentence.

  Not across punctuation. Before a clitic, the clitic's consonant is doubled instead (`huonekin`: *huonekkin*).

**Two invisible characters inside the module**, which tell `FIG2P` how to stress what the normalizer wrote:
- **U+2063 (`_SECONDARY_MARK`)** marks a word that belongs to a number and is said without a stress of its own, so that
  `FIG2P` can give it a secondary stress and tell it from the same word written in the text:
  - The words spoken for a range's dash and a decimal point (*viiva*, *pilkku*): "kaksi viiva kolme", not "kaksi
    VIIVA kolme".
  - The first word of a unit after a number: "kaksitoista kilometrin matka", not "kaksitoista KILOMETRIN matka".
  - A year's thousands part (below).
- **U+200B (`_PART_MARK`)**, the zero-width space, joins the parts of a numeral, which Finnish writes as one word, so
  that `FIG2P` can give espeak each part as a word to stress.

Neither leaves the module: `normalize_text_fi` strips both from what it returns, and `FIG2P` before espeak sees the
text; a zero-width space already in the text is removed first. Code that adds a rule writing either operator word between numbers must use `VIIVA` and `PILKKU`, or the regexes
that look for a range's first number will not match.
"""

import csv
import functools
import importlib.resources
import re
from typing import List, Tuple

from num2words import num2words

from . import align
from . import data
from . import units
from .chem import read_formulas
from .digits import (join_grouped_thousands, plain_hyphens, read_arxiv_ids, read_phone_numbers, read_ranges,
                     sentence_dashes)
from .token import MToken

__all__ = ["normalize_text_fi", "FIG2P"]

# A word that belongs to a number and has no stress of its own, marked with an invisible separator (U+2063) while the
# text is normalized, so that `FIG2P` can tell it from the same word written in the text ("pilkku puuttuu") and give it
# a secondary stress: the words spoken for a range's dash and a decimal point ("kaksi viiva kolme"), and the first
# word of a unit after a number ("kaksitoista kilometrin matka").
_SECONDARY_MARK = "\u2063"
# Between the parts of a numeral, which Finnish writes as one word (*tuhat|yhdeksänsataa|yhdeksänkymmentä|viisi*), so
# that `FIG2P` can give espeak each part as a word of its own, to stress: a zero-width space (U+200B), a place a word
# may break.
_PART_MARK = "\u200b"
VIIVA = "viiva" + _SECONDARY_MARK
PILKKU = "pilkku" + _SECONDARY_MARK


def _secondary(words):
    """`words` with its first word marked for a secondary stress (`_SECONDARY_MARK`)."""
    first, sep, rest = words.partition(" ")
    return first + _SECONDARY_MARK + sep + rest

DIGIT_WORDS = ("nolla", "yksi", "kaksi", "kolme", "neljä", "viisi", "kuusi", "seitsemän", "kahdeksan", "yhdeksän")

MONTHS = ("tammikuuta", "helmikuuta", "maaliskuuta", "huhtikuuta", "toukokuuta", "kesäkuuta", "heinäkuuta",
          "elokuuta", "syyskuuta", "lokakuuta", "marraskuuta", "joulukuuta")
_MONTH_WORD_RE = re.compile(r"(?:tammi|helmi|maalis|huhti|touko|kesä|heinä|elo|syys|loka|marras|joulu)kuu",
                            re.IGNORECASE)

# Letter names as said in a spelled acronym, W reduced to vee.
LETTER_NAMES = {"A": "aa", "B": "bee", "C": "see", "D": "dee", "E": "ee", "F": "äf", "G": "gee", "H": "hoo",
                "I": "ii", "J": "jii", "K": "koo", "L": "äl", "M": "äm", "N": "än", "O": "oo", "P": "pee",
                "Q": "kuu", "R": "är", "S": "äs", "T": "tee", "U": "uu", "V": "vee", "W": "vee",
                "X": "äks", "Y": "yy", "Z": "tset", "Å": "oo", "Ä": "ää", "Ö": "öö"}
# A consonant-final letter name before a case ending: the consonant doubled, then ä (ECR:n, *ee-see-ärrän*).
LETTER_STEMS = {"äf": "äffä", "äl": "ällä", "äm": "ämmä", "än": "ännä", "är": "ärrä", "äs": "ässä", "äks": "äksä",
                "tset": "tseta"}
_VOWELS = "aeiouyäö"

# Written abbreviations, read as the words they stand for. A key's first letter matches in either case, and the
# reading's follows it ("Esim." reads *Esimerkiksi*).
WRITTEN = {
    "esim.": "esimerkiksi", "mm.": "muun muassa", "jne.": "ja niin edelleen", "ym.": "ynnä muuta",
    "yms.": "ynnä muuta sellaista", "tms.": "tai muuta sellaista", "ns.": "niin sanottu", "nk.": "niin kutsuttu",
    "ts.": "toisin sanoen", "vrt.": "vertaa", "ks.": "katso", "ko.": "kyseinen", "em.": "edellä mainittu",
    "vs.": "versus", "yht.": "yhteensä", "klo": "kello", "puh.": "puhelin", "pvm.": "päivämäärä",
    "pvm": "päivämäärä", "nro": "numero", "n:o": "numero", "ap.": "aamupäivällä", "ip.": "iltapäivällä",
    "eKr.": "ennen Kristusta", "jKr.": "jälkeen Kristuksen", "tri": "tohtori", "prof.": "professori",
    "dos.": "dosentti", "hra": "herra", "rva": "rouva", "nti": "neiti",
    "engl.": "englanniksi", "ruots.": "ruotsiksi",
    "suom.": "suomeksi", "lyh.": "lyhenne", "P.S.": "pee-äs",
}

# The written abbreviations that can end a sentence, whose period may also be the sentence's ("..., jne. Sitten").
# Any other is taken to go on, even before a capital ("esim. EU:n").
SENTENCE_FINAL = {"jne.", "ym.", "yms.", "tms.", "eKr.", "jKr."}

# Abbreviations that mean something else, or nothing, unless a number follows ("n. 50": *noin viisikymmentä*).
BEFORE_NUMBER = {"n.": "noin", "ca.": "noin", "v.": "vuonna", "s.": "sivu", "ss.": "sivut"}

# Abbreviations read only right after a number, since they are also words of their own (*jaa*, "share", and an
# interjection).
AFTER_NUMBER = {"eaa.": "ennen ajanlaskun alkua", "e.a.a.": "ennen ajanlaskun alkua", "EAA": "ennen ajanlaskun alkua",
                "jaa.": "jälkeen ajanlaskun alun", "j.a.a.": "jälkeen ajanlaskun alun", "JAA": "jälkeen ajanlaskun alun"}

# Units, and the symbols read like them, after a number: their nominative, partitive, genitive, illative and
# essive singular, and words that follow in every case ("km/h": *kilometriä tunnissa*). The other cases are built
# on the genitive's stem, in the partitive's vowel harmony.
#
# The SI units with their prefixes, and composite units, are recognized by `misaki.units` and read with
# `BASE_FORMS` and `PREFIX_WORDS`; this table holds the rest, and overrides those where everyday speech reads a unit
# otherwise (`kg`: *kilo*, not *kilogramma*; `m/s`: *metriä sekunnissa*, not *per sekunti*).
UNITS = {
    "%": ("prosentti", "prosenttia", "prosentin", "prosenttiin", "prosenttina", ""),
    "€": ("euro", "euroa", "euron", "euroon", "eurona", ""),
    "$": ("dollari", "dollaria", "dollarin", "dollariin", "dollarina", ""),
    "£": ("punta", "puntaa", "punnan", "puntaan", "puntana", ""),
    "¥": ("jeni", "jeniä", "jenin", "jeniin", "jeninä", ""),
    "snt": ("sentti", "senttiä", "sentin", "senttiin", "senttinä", ""),
    "km/h": ("kilometri", "kilometriä", "kilometrin", "kilometriin", "kilometrinä", " tunnissa"),
    "mi/h": ("maili", "mailia", "mailin", "mailiin", "mailina", " tunnissa"),
    "m/s": ("metri", "metriä", "metrin", "metriin", "metrinä", " sekunnissa"),
    "m/s²": ("metri", "metriä", "metrin", "metriin", "metrinä", " sekunnissa toiseen"),
    "m/s2": ("metri", "metriä", "metrin", "metriin", "metrinä", " sekunnissa toiseen"),
    "kg": ("kilo", "kiloa", "kilon", "kiloon", "kilona", ""),
    "h": ("tunti", "tuntia", "tunnin", "tuntiin", "tuntina", ""),
    "min": ("minuutti", "minuuttia", "minuutin", "minuuttiin", "minuuttina", ""),
    "vrk": ("vuorokausi", "vuorokautta", "vuorokauden", "vuorokauteen", "vuorokautena", ""),
    "kk": ("kuukausi", "kuukautta", "kuukauden", "kuukauteen", "kuukautena", ""),
    "kpl": ("kappale", "kappaletta", "kappaleen", "kappaleeseen", "kappaleena", ""),
    "°C": ("aste", "astetta", "asteen", "asteeseen", "asteena", ""),
    "°": ("aste", "astetta", "asteen", "asteeseen", "asteena", ""),
    "milj.": ("miljoona", "miljoonaa", "miljoonan", "miljoonaan", "miljoonana", ""),
    "mrd.": ("miljardi", "miljardia", "miljardin", "miljardiin", "miljardina", ""),
}

# The words for the units `misaki.units` recognizes, by its names: their forms as in `UNITS`, without the words
# after.
# Spelled as they are said, which is what espeak reads: *njyytton*, *paskal*, *oomi*, *kulombi*, *siimens*, *veeber*,
# *henri*, *bekkerel*, *grei*, *siivert*, *faarenhait*.
BASE_FORMS = {
    "meter": ("metri", "metriä", "metrin", "metriin", "metrinä"),
    "gram": ("gramma", "grammaa", "gramman", "grammaan", "grammana"),
    "second": ("sekunti", "sekuntia", "sekunnin", "sekuntiin", "sekuntina"),
    "ampere": ("ampeeri", "ampeeria", "ampeerin", "ampeeriin", "ampeerina"),
    "kelvin": ("kelvin", "kelviniä", "kelvinin", "kelviniin", "kelvininä"),
    "mole": ("mooli", "moolia", "moolin", "mooliin", "moolina"),
    "candela": ("kandela", "kandelaa", "kandelan", "kandelaan", "kandelana"),
    "hertz": ("hertsi", "hertsiä", "hertsin", "hertsiin", "hertsinä"),
    "newton": ("njyytton", "njyyttonia", "njyyttonin", "njyyttoniin", "njyyttonina"),
    "pascal": ("paskal", "paskalia", "paskalin", "paskaliin", "paskalina"),
    "joule": ("joule", "joulea", "joulen", "jouleen", "joulena"),
    "watt": ("watti", "wattia", "watin", "wattiin", "wattina"),
    "coulomb": ("kulombi", "kulombia", "kulombin", "kulombiin", "kulombina"),
    "volt": ("voltti", "volttia", "voltin", "volttiin", "volttina"),
    "farad": ("faradi", "faradia", "faradin", "faradiin", "faradina"),
    "ohm": ("oomi", "oomia", "oomin", "oomiin", "oomina"),
    "siemens": ("siimens", "siimensiä", "siimensin", "siimensiin", "siimensinä"),
    "weber": ("veeber", "veeberiä", "veeberin", "veeberiin", "veeberinä"),
    "tesla": ("tesla", "teslaa", "teslan", "teslaan", "teslana"),
    "henry": ("henri", "henriä", "henrin", "henriin", "henrinä"),
    "lumen": ("lumen", "lumenia", "lumenin", "lumeniin", "lumenina"),
    "lux": ("luksi", "luksia", "luksin", "luksiin", "luksina"),
    "becquerel": ("bekkerel", "bekkereliä", "bekkerelin", "bekkereliin", "bekkerelinä"),
    "gray": ("grei", "greitä", "grein", "greihin", "greinä"),
    "sievert": ("siivert", "siivertiä", "siivertin", "siivertiin", "siivertinä"),
    "liter": ("litra", "litraa", "litran", "litraan", "litrana"),
    "watt-hour": ("wattitunti", "wattituntia", "wattitunnin", "wattituntiin", "wattituntina"),
    "electronvolt": ("elektronivoltti", "elektronivolttia", "elektronivoltin", "elektronivolttiin",
                     "elektronivolttina"),
    "byte": ("tavu", "tavua", "tavun", "tavuun", "tavuna"),
    "bit": ("bitti", "bittiä", "bitin", "bittiin", "bittinä"),
    "calorie": ("kalori", "kaloria", "kalorin", "kaloriin", "kalorina"),
    "bar": ("baari", "baaria", "baarin", "baariin", "baarina"),
    "hour": ("tunti", "tuntia", "tunnin", "tuntiin", "tuntina"),
    "minute": ("minuutti", "minuuttia", "minuutin", "minuuttiin", "minuuttina"),
    "hectare": ("hehtaari", "hehtaaria", "hehtaarin", "hehtaariin", "hehtaarina"),
    "decibel": ("desibeli", "desibeliä", "desibelin", "desibeliin", "desibelinä"),
    "degree": ("aste", "astetta", "asteen", "asteeseen", "asteena"),
    "arcminute": ("kaariminuutti", "kaariminuuttia", "kaariminuutin", "kaariminuuttiin", "kaariminuuttina"),
    "arcsecond": ("kaarisekunti", "kaarisekuntia", "kaarisekunnin", "kaarisekuntiin", "kaarisekuntina"),
    "degree-celsius": ("aste", "astetta", "asteen", "asteeseen", "asteena"),
    "degree-fahrenheit": ("faarenhaitaste", "faarenhaitastetta", "faarenhaitasteen", "faarenhaitasteeseen",
                          "faarenhaitasteena"),
    "foot": ("jalka", "jalkaa", "jalan", "jalkaan", "jalkana"),
    "yard": ("jaardi", "jaardia", "jaardin", "jaardiin", "jaardina"),
    "mile": ("maili", "mailia", "mailin", "mailiin", "mailina"),
    "ounce": ("unssi", "unssia", "unssin", "unssiin", "unssina"),
    "pound": ("pauna", "paunaa", "paunan", "paunaan", "paunana"),
    "gallon": ("gallona", "gallonaa", "gallonan", "gallonaan", "gallonana"),
    "inch": ("tuuma", "tuumaa", "tuuman", "tuumaan", "tuumana"),
}
PREFIX_WORDS = {"quetta": "kvetta", "ronna": "ronna", "yotta": "jotta", "zetta": "tsetta", "exa": "eksa",
                "peta": "peta", "tera": "tera", "giga": "giga", "mega": "mega", "kilo": "kilo", "hecto": "hehto",
                "deca": "deka", "deci": "desi", "centi": "sentti", "milli": "milli", "micro": "mikro", "nano": "nano",
                "pico": "piko", "femto": "femto", "atto": "atto", "zepto": "tsepto", "yocto": "jokto",
                "ronto": "ronto", "quecto": "kvekto",
                "kibi": "kibi", "mebi": "mebi", "gibi": "gibi", "tebi": "tebi", "pebi": "pebi", "exbi": "eksbi",
                "zebi": "tsebi", "yobi": "jobi", "robi": "robi", "quebi": "kvebi"}
# Compass directions after an angle, by the international letters. The Finnish ones (P, E, I, L) are not read: E
# would be both etelä and the international east, and reading only some of them would be the worse gap.
DIRECTIONS = {"N": "pohjoista leveyttä", "S": "eteläistä leveyttä", "E": "itäistä pituutta", "W": "läntistä pituutta"}

# A length's square and cube, as the first part of its compound (*neliömetri*).
LENGTH_POWER_WORDS = {2: "neliö", 3: "kuutio"}


# Words after a measure that take it in the genitive ("50 km päässä": *viidenkymmenen kilometrin päässä*): whole
# postpositions, and the stems of adjectives in any of their forms (*mittainen*, *mittaisen*). Only whole words for
# the postpositions, since a prefix would also catch other words (*pääkaupungista*, *aikaa*). spaCy's parse does not
# find these reliably: it tags *päässä* a postposition after *kilometrin* and a noun after *kilometriä*.
GENITIVE_AFTER = {"päässä", "päähän", "päästä", "aikana", "ajan", "ajaksi", "verran", "jälkeen", "kuluttua",
                  "kuluessa", "sisällä", "sisään", "välein", "takia", "vuoksi", "edestä", "tuntumassa", "matka",
                  "matkan", "matkalla", "matkalle", "etäisyydellä", "etäisyydelle", "arvosta"}
GENITIVE_AFTER_STEMS = ("mittai", "pitui", "painoi", "ikäi", "levyi", "korkui", "syvyi", "kestoi", "arvoi")

CASES = ("nominative", "genitive", "partitive", "inessive", "elative", "illative", "adessive", "ablative",
         "allative", "essive", "translative", "abessive", "instructive", "comitative")
_SPACY_CASES = {"Nom": "nominative", "Gen": "genitive", "Par": "partitive", "Ine": "inessive", "Ela": "elative",
                "Ill": "illative", "Ade": "adessive", "Abl": "ablative", "All": "allative", "Ess": "essive",
                "Tra": "translative", "Abe": "abessive", "Ins": "instructive", "Com": "comitative"}
# Case endings after a number, longest first; a bare -n is the genitive, a vowel plus -n the illative (33:een).
_ENDING_CASES = [("ssa", "inessive"), ("ssä", "inessive"), ("sta", "elative"), ("stä", "elative"),
                 ("lla", "adessive"), ("llä", "adessive"), ("lta", "ablative"), ("ltä", "ablative"),
                 ("lle", "allative"), ("ksi", "translative"), ("tta", "abessive"), ("ttä", "abessive"),
                 ("ta", "partitive"), ("tä", "partitive"), ("na", "essive"), ("nä", "essive"),
                 ("a", "partitive"), ("ä", "partitive")]


def _parts(n):
    """`n` (below 10 000) as the numbers its words are made of: thousands, hundreds, tens and ones, a teen as one
    (1995: 1000, 900, 90, 5; 2026: 2000, 20, 6; 13: 13)."""
    parts = [n // 1000 * 1000] if n >= 1000 else []
    if n % 1000 >= 100:
        parts.append(n % 1000 // 100 * 100)
    rest = n % 100
    if rest >= 20:
        parts += [rest // 10 * 10] + ([rest % 10] if rest % 10 else [])
    elif rest:
        parts.append(rest)
    return parts or [0]


def _numeral(n, case, to, year):
    n = int(n)
    if n >= 10000:
        return num2words(n, lang="fi", to=to, case=case)
    # One word, as Finnish writes it, its parts joined by `_PART_MARK`, so that `FIG2P` can stress each (an inflected
    # numeral is its parts inflected, joined: checked for every number below 10 000, in every case). A year's
    # thousands part is said without a stress of its own (tˌuhat ˈyhdeksänsataa ˈyhdeksänkymmentä ˈviisi).
    words = [num2words(part, lang="fi", to=to, case=case).replace(" ", "") for part in _parts(n)]
    if year and n >= 1000 and len(words) > 1:
        words[0] += _SECONDARY_MARK
    return _PART_MARK.join(words)


def _cardinal(n, case="nominative", *, year=False):
    """`n` in words, in `case`; with `year`, read as a year, its thousands part at a secondary stress."""
    return _numeral(n, case, "cardinal", year)


def _ordinal(n, case="nominative"):
    """`n` as an ordinal in words, in `case`."""
    return _numeral(n, case, "ordinal", False)


def _fraction(digits, case="nominative"):
    """A decimal fraction as said after *pilkku*: leading zeros one by one, in the nominative, and the rest as a number
    in `case` ("07": *nolla seitsemän*)."""
    zeros = len(digits) - len(digits.lstrip("0"))
    rest = digits[zeros:]
    return " ".join(["nolla"] * zeros + ([_cardinal(rest, case)] if rest else []))


def _decimal(whole, digits, case="nominative"):
    """A decimal in `case`, both of its parts inflected, the fraction after *pilkku* (`12,3`, illative: *kahteentoista
    pilkku kolmeen*). A half too, `1,5` as *yksi pilkku viisi*, not *puolitoista*: the formal reading, which every
    number here has, and which reads a measured value as written."""
    return f"{_cardinal(whole, case)} {PILKKU} {_fraction(digits, case)}"


def _keeps_period(text, end):
    """Whether a period consumed by a match ending at `end` also ended the sentence, and must be put back."""
    rest = text[end:]
    return not rest.strip() or (rest[0].isspace() and rest.lstrip()[0].isupper())


# --------------------------------------------------------------------------------
# Dates and clock times

def _date(day, month, year):
    words = f"{_ordinal(day)} {MONTHS[month - 1]}"
    return f"{words} {_cardinal(year, year=True)}" if year else words


_ISO_DATE_RE = re.compile(r"(?<![\w.:\-])(\d{4})-(\d{2})-(\d{2})(?![\w\-])")
_DATE_RE = re.compile(r"(?<![\w.,:])(\d{1,2})\.(\d{1,2})\.(\d{4})?(?![\w,]|\.\d)")


def _read_dates(text):
    def iso(m):
        year, month, day = (int(g) for g in m.groups())
        return _date(day, month, year) if 1 <= month <= 12 and 1 <= day <= 31 else m.group(0)

    def finnish(m):
        day, month = int(m.group(1)), int(m.group(2))
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return m.group(0)
        words = _date(day, month, m.group(3))
        return words + ("." if _keeps_period(m.string, m.end()) else "")

    return _DATE_RE.sub(finnish, _ISO_DATE_RE.sub(iso, text))


def _time(hours, minutes):
    h, mi = int(hours), int(minutes or 0)
    words = _cardinal(h)
    if mi:
        words += f" {_cardinal(mi)}" if mi >= 10 else f" nolla {_cardinal(mi)}"
    return words


def _valid_time(hours, minutes):
    h, mi = int(hours), int(minutes or 0)
    return h < 24 and mi < 60 or (h == 24 and mi == 0)


_TIME = r"(\d{1,2})(?:[.:](\d{2}))?"
# The words that may stand between "kello" and the time it tells.
_KLO_BETWEEN = r"(?: (?:on|oli|olisi|jo|nyt|vasta|noin|n\.)){0,2}"
_KLO_TIME_RE = re.compile(rf"\b([Kk]lo|[Kk]ello)({_KLO_BETWEEN}) {_TIME}(?: ?[-\u2013] ?{_TIME})?(?![\w:]|[.,]\d)")
_COLON_TIME_RE = re.compile(r"(?<![\w:.,])(\d{1,2}):(\d{2})(?![\w:]|[.,]\d)")


def _read_times(text):
    def klo(m):
        word, between, h1, m1, h2, m2 = m.groups()
        if not _valid_time(h1, m1) or (h2 and not _valid_time(h2, m2)):
            return m.group(0)
        word = "Kello" if word[0].isupper() else "kello"
        between = between.replace(" n.", " noin")
        words = f"{word}{between} {_time(h1, m1)}" + (f" {VIIVA} {_time(h2, m2)}" if h2 else "")
        # A time written with a period ("klo 12.15.") may end the sentence on that same period.
        return words

    def colon(m):
        return _time(*m.groups()) if _valid_time(*m.groups()) else m.group(0)

    return _COLON_TIME_RE.sub(colon, _KLO_TIME_RE.sub(klo, text))


# --------------------------------------------------------------------------------
# Written abbreviations and units

def _key_pattern(key):
    """`key` as a regex whose first letter matches in either case."""
    first = key[0]
    head = f"[{first.upper()}{first.lower()}]" if first.isalpha() else re.escape(first)
    return head + re.escape(key[1:])


_WRITTEN_RE = re.compile(r"(?<![\w.:])(" + "|".join(_key_pattern(k) for k in sorted(WRITTEN, key=len, reverse=True))
                         + r")(?!\w)")
_WRITTEN_KEYS = {k.lower(): v for k, v in WRITTEN.items()}
_SENTENCE_FINAL_KEYS = {k.lower() for k in SENTENCE_FINAL}
_BEFORE_NUMBER_KEYS = "|".join(_key_pattern(k) for k in sorted(BEFORE_NUMBER, key=len, reverse=True))
_BEFORE_NUMBER_RE = re.compile(rf"(?<![\w.:])({_BEFORE_NUMBER_KEYS}) (?=\d)")
_AFTER_NUMBER_RE = re.compile(r"(?<![\w,.:])(\d+) (" + "|".join(re.escape(k) for k in AFTER_NUMBER) + r")(?!\w)")
# A unit after a number, which may have a decimal part, and a case ending after a colon ("5 km:n").
# A range's first number comes along ("2 viiva 5 km", as `read_ranges` writes "2-5 km"), to agree with the second.
_UNIT_SYMBOLS = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
_UNIT_RE = re.compile(rf"(?<![\w,])(?:(\d+) {VIIVA} )?(\d+)(?:,(\d+))? ?({_UNIT_SYMBOLS})(?::([a-zäö]+))?(?![\w²³])")
_NEXT_WORD_RE = re.compile(r"\s+(\w+)")


def _capitalized_like(source, words):
    return words[0].upper() + words[1:] if source[0].isupper() else words


def _read_around_numbers(text):
    """The abbreviations in `BEFORE_NUMBER` and `AFTER_NUMBER`, while the numbers are still digits."""
    def before_number(m):
        key = m.group(1)
        return _capitalized_like(key, BEFORE_NUMBER[key.lower()]) + " "

    def after_number(m):  # the year in the nominative, whatever the words after it would make of it
        number, key = m.groups()
        words = f"{_cardinal(number, year=True)} {AFTER_NUMBER[key]}"
        return words + ("." if key.endswith(".") and _keeps_period(m.string, m.end()) else "")

    return _AFTER_NUMBER_RE.sub(after_number, _BEFORE_NUMBER_RE.sub(before_number, text))


def _read_written(text):
    def written(m):
        key = m.group(1)
        words = _capitalized_like(key, _WRITTEN_KEYS[key.lower()])
        final = key.lower() in _SENTENCE_FINAL_KEYS and _keeps_period(m.string, m.end())
        return words + ("." if final else "")
    return _WRITTEN_RE.sub(written, text)


def _unit_form(forms, case):
    """A unit's singular in `case`, from its `UNITS` entry; None for a case not built."""
    nominative, partitive, genitive, illative, essive, tail = forms
    stem, a = genitive[:-1], partitive[-1]
    built = {"nominative": nominative, "partitive": partitive, "genitive": genitive, "illative": illative,
             "essive": essive, "inessive": f"{stem}ss{a}", "elative": f"{stem}st{a}", "adessive": f"{stem}ll{a}",
             "ablative": f"{stem}lt{a}", "allative": f"{stem}lle", "translative": f"{stem}ksi",
             "abessive": f"{stem}tt{a}"}
    return built[case] + tail if case in built else None


# A number and a unit expression after it, with a case ending after a colon ("5 km:n", "5 N·m:n").
_MEASURE_RE = re.compile(rf"(?<![\w,])(?:(\d+) {VIIVA} )?(\d+)(?:,(\d+))? ?({units.EXPRESSION})(?::([a-zäö]+))?"
                         + units.EXPRESSION_END)


# The locative endings after a measure, which make it a distance or a rate rather than an attribute ("5 km
# pääkaupungista": *viisi kilometriä pääkaupungista*), judged from the word's ending, which is surer than spaCy's tag.
# The illative too ("5 km keskustaan"), but not by -een, which is as often the genitive of an e-stem (*sulakkeen*):
# so "5 km järveen" takes the genitive, and "16 A sulakkeeseen" the partitive, both wrongly.
_LOCATIVE_RE = re.compile("(?:ss|st|ll|lt)[aä]$|lle$|(?:aa|ää|ii|oo|uu|yy|öö)n$|h[aeiouyäö]n$")


def _before_noun(m):
    """Whether the word right after the measure matched by `m` is a noun the measure is the attribute of, by spaCy's
    parse (*viiden ampeerin sulakkeen*, *kymmenen metrin köyden*): not a partitive (*kymmenen metriä köyttä*, a
    quantity), nor one with a locative ending (*viisi kilometriä pääkaupungista*, a distance; *sata kilometriä
    tunnissa*, a rate)."""
    next_word = _NEXT_WORD_RE.match(m.string, m.end())
    if not next_word or _LOCATIVE_RE.search(next_word.group(1).lower()):
        return False
    token = next((t for t in _parse(m.string) if t.idx == next_word.start(1)), None)
    # The noun's own case is not asked beyond the partitive: spaCy tags "sulakkeen" as a comitative or an illative.
    return (token is not None and token.pos_ in ("NOUN", "PROPN") and not token.text.isupper()  # not "N", north
            and _token_case(token) != "partitive")


def _measure_case(m, ending, whole, decimals):
    """The case a measure takes: from an ending written on its unit; else the genitive before the words in
    `GENITIVE_AFTER` and `GENITIVE_AFTER_STEMS`, or before a noun it is the attribute of (`_before_noun`); else the
    partitive, or the nominative after exactly 1."""
    next_word = _NEXT_WORD_RE.match(m.string, m.end())
    if ending:
        case = _abbreviation_ending_case(ending) or "partitive"
    elif next_word and (next_word.group(1).lower() in GENITIVE_AFTER
                        or next_word.group(1).lower().startswith(GENITIVE_AFTER_STEMS)):
        case = "genitive"
    elif _before_noun(m):
        case = "genitive"
    else:
        case = "partitive"
    if case == "partitive" and decimals is None and whole == "1":
        case = "nominative"
    return case


def _measure_number(maybe_range_start, whole, decimals, case):
    """The number of a measure in words: nominative before a partitive or a nominative unit, else agreeing with it; a
    decimal too, in both of its parts; a range's first number like the second."""
    number_case = "nominative" if case in ("partitive", "nominative") else case
    words = _decimal(whole, decimals, number_case) if decimals is not None else _cardinal(whole, number_case)
    if maybe_range_start is not None:
        words = f"{_cardinal(maybe_range_start, number_case)} {VIIVA} {words}"
    return words


def _year_words(digits):
    """Two digits as a year is said, `vuonna -NN`: from 10 to 20 and a round decade as a number, any other digit by
    digit ("15": *viisitoista*; "20": *kaksikymmentä*; "26": *kaksi kuusi*; "09": *nolla yhdeksän*)."""
    n = int(digits)
    return _cardinal(n) if 10 <= n <= 20 or (n % 10 == 0 and n) else " ".join(DIGIT_WORDS[int(d)] for d in digits)


# A number's sign: a minus (the hyphen-minus or U+2212) or a plus, with no word, digit or closing bracket before it and
# a digit after ("-5 °C", "+3,5"). A range's hyphen and a phone number's are read before this runs.
_SIGN_RE = re.compile(r"(?<![\w)\]])([-\u2212+])(?=\d)")


def _read_signs(text):
    """A number's sign as a word: *miinus*, *plus*."""
    return _SIGN_RE.sub(lambda m: "plus " if m.group(1) == "+" else "miinus ", text)


def _read_measures(text):
    """A number and a unit expression after it (`km`, `mm²`, `kg m/s²`, `J/(mol K)`, `s⁻¹`) as words, in the formal
    names: the numerator one compound, its last part in the measure's case (*kilogrammametriä*); the denominator
    after *per*, in the nominative; a length's square and cube as *neliö-* and *kuutio-*, any other exponent as an
    ordinal after the word (*toiseen*). One the `UNITS` table reads is left to `_read_units`, and so is what
    `misaki.units.parse` declines."""
    def measure(m):
        maybe_range_start, whole, decimals, expression, ending = m.groups()
        spaced = m.string[m.start(4) - 1] == " "
        maybe_unit, used = (None, 0) if expression in UNITS else units.parse_longest(
            expression, spaced=spaced, before_noun=_before_noun(m), after=m.string[m.end():])
        if maybe_unit is None:
            return m.group(0)
        if used < len(expression):  # "5 m as well": the unit is "m", and the rest is text
            return _read_measures(m.string[m.start():m.start(4) + used]) + m.string[m.start(4) + used:m.end()]

        def factor(f):
            forms = tuple(PREFIX_WORDS.get(f.prefix, "") + word for word in BASE_FORMS[f.base])
            if f.base in units.LENGTHS and f.exponent in LENGTH_POWER_WORDS:
                return tuple(LENGTH_POWER_WORDS[f.exponent] + word for word in forms), 1
            return forms, f.exponent

        def compound(factors, case):
            # An exponent ends a compound, and is read after it: `A² s` is *ampeeri toiseen sekuntia*. The last
            # compound takes the case, the others stay in the nominative, as the last part of a single compound does.
            segments, current = [], []
            for f in factors:
                current.append(f)
                if f[1] != 1:
                    segments.append(current)
                    current = []
            if current:
                segments.append(current)
            words = []
            for k, segment in enumerate(segments):
                last_forms, exponent = segment[-1]
                word = "".join(forms[0] for forms, _ in segment[:-1])
                words.append(word + _unit_form(last_forms + ("",), case if k == len(segments) - 1 else "nominative"))
                if exponent != 1:
                    words.append(num2words(exponent, lang="fi", to="ordinal", case="illative"))
            return " ".join(words)

        numerator = [factor(f) for f in maybe_unit.numerator]
        denominator = [factor(f) for f in maybe_unit.denominator]
        case = _measure_case(m, ending, whole, decimals) if numerator else "nominative"
        if numerator and _unit_form(numerator[-1][0] + ("",), case) is None:
            case = "partitive"
        parts = [_measure_number(maybe_range_start, whole, decimals, case)]
        if numerator:
            parts.append(_secondary(compound(numerator, case)))
        if denominator:
            parts.append("per " + compound(denominator, "nominative"))
        return " ".join(parts)
    return _MEASURE_RE.sub(measure, text)


# A currency's subunit, in the forms `UNITS` gives a unit: a price with two decimals is read as both units ("12,50 €":
# *kaksitoista euroa viisikymmentä senttiä*), as a price is said. The yen has none.
SUBUNITS = {
    "€": ("sentti", "senttiä", "sentin", "senttiin", "senttinä", ""),
    "$": ("sentti", "senttiä", "sentin", "senttiin", "senttinä", ""),
    "£": ("penni", "penniä", "pennin", "penniin", "penninä", ""),
}


def _price(m, whole, cents, symbol, ending):
    """A price in its currency and the subunit, each part with its own number ("1,50 €": *yksi euro viisikymmentä
    senttiä*), in the case the measure takes; a part that is zero left out."""
    parts = []
    for number, forms in ((whole, UNITS[symbol]), (str(int(cents)), SUBUNITS[symbol])):
        if int(number) == 0:
            continue
        case = _measure_case(m, ending, number, None)
        parts.append(f"{_measure_number(None, number, None, case)} {_secondary(_unit_form(forms, case))}")
    return " ".join(parts) or f"{_cardinal(0)} {_secondary(_unit_form(UNITS[symbol], 'partitive'))}"


def _read_units(text):
    """A number and a unit after it as words, in the case `_measure_case` finds."""
    def unit(m):
        maybe_range_start, whole, decimals, symbol, ending = m.groups()
        if symbol in SUBUNITS and decimals is not None and len(decimals) == 2 and maybe_range_start is None:
            words = _price(m, whole, decimals, symbol, ending)
            return words + ("." if symbol.endswith(".") and not ending and _keeps_period(m.string, m.end()) else "")
        case = _measure_case(m, ending, whole, decimals)
        maybe_form = _unit_form(UNITS[symbol], case)
        if maybe_form is None:
            case, maybe_form = "partitive", _unit_form(UNITS[symbol], "partitive")
        words = f"{_measure_number(maybe_range_start, whole, decimals, case)} {_secondary(maybe_form)}"
        return words + ("." if symbol.endswith(".") and not ending and _keeps_period(m.string, m.end()) else "")
    return _UNIT_RE.sub(unit, text)


# --------------------------------------------------------------------------------
# Numbers

# A number token: an optional letter glued in front ("G20"), an optional decimal part, an optional case ending with
# or without its colon ("33:een", "33a"), and an optional period, which may end the sentence or mark an ordinal.
_NUMBER_RE = re.compile(r"(?<![\w,.:])([A-Za-zÅÄÖåäö]?)(\d+)(?:,(\d+))?(?::?([a-zäö]{1,6}))?(\.?)(?!\w|[.,]\d)")
_HYPHENATED_RE = re.compile(r"-[^\W\d_]")  # a compound's head after the number: "11-vuotiaana"
_ELIDED_RE = re.compile(r"- (?:ja|tai) ")  # "12- ja 13-vuotiaita"
_DECADE_RE = re.compile(r"-lu[kv]u")  # "1990-luvulla", "1800-luku"
# A number after "vuosi" in any of its cases, singular or plural, is a year: "vuonna 1995", "vuodesta 1892", "vuoden
# 2026 alussa", "vuosina 1990". Read as a year only changes a stress, for 1000 and up, so a small number after it
# ("vuoden 3 ensimmäisen kuukauden") is read as before.
# TODO: "vuosi" is also the past tense of "vuotaa", to leak ("säiliö vuosi 1000 litraa"), which this takes for a year
# too, giving the thousand a secondary stress. spaCy's small Finnish model tags that "vuosi" as the noun as well, so
# its parse cannot tell them apart; whether a larger or newer parser can is open.
_YEAR_BEFORE_RE = re.compile(r"\b[Vv]uo(?:si|den|tta|nna|dessa|desta|teen|della|delta|delle|deksi"
                             r"|det|sien|sia|sina|sissa|sista|siin|silla|silta|sille|siksi) $")
# What joins a second year to the first: a range's dash, "ja" or "tai" ("vuosina 1990 viiva 1995", "vuosien 1990 ja
# 1995 välillä").
_YEAR_JOINS = {f" {VIIVA} ", " ja ", " tai "}

_nlp = None


@functools.lru_cache(maxsize=4)  # the measures of one text ask for its parse once each
def _parse(text):
    """spaCy's Finnish parse of `text`; the model is loaded on first use, and downloaded if it is not installed."""
    global _nlp
    if _nlp is None:
        import spacy
        name = "fi_core_news_sm"
        if not spacy.util.is_package(name):
            spacy.cli.download(name)
        _nlp = spacy.load(name)
    # spaCy keeps an invisible mark inside the token of the word it is on, which then parses as another word ("astetta"
    # with the secondary-stress mark: a proper noun in the nominative); a space in its place keeps every offset where
    # it was.
    return _nlp(text.replace(_SECONDARY_MARK, " ").replace(_PART_MARK, " ").replace(_OVERRIDE_MARK, " "))


def _ending_case(ending):
    """The case, and whether it is an ordinal's, that a case ending written after a number gives; None if none."""
    ordinal = False
    if ending in ("s", "nen"):
        return "nominative", True
    for prefix in ("nne", "nte"):
        if ending.startswith(prefix):
            ending, ordinal = ending[len(prefix):], True
            break
    if re.fullmatch(r"h?[aeiouyäö]{1,2}n", ending):  # the illative: "3:een", "100:aan", "5:nteen"
        return "illative", ordinal
    if ending == "n":
        return "genitive", ordinal
    for suffix, case in _ENDING_CASES:
        if ending == suffix:
            return case, ordinal
    return None


def _token_case(token):
    case = token.morph.get("Case")
    return _SPACY_CASES.get(case[0]) if case else None


def _case_from_parse(token, doc):
    before = doc[token.i - 1] if token.i > 0 else None
    if (before is not None and before.pos_ == "CCONJ" and token.i > 1
            and any(c.isdigit() for c in doc[token.i - 2].text)):
        return _case_from_parse(doc[token.i - 2], doc)
    head = token.head
    if head is not token and head.i > token.i and head.pos_ in ("NOUN", "PROPN", "ADJ"):
        case = _token_case(head)
        if case == "partitive" and head.morph.get("Number") == ["Sing"]:
            return "nominative"
        if case:
            return case
    return "nominative"


def _case_at(doc, start):
    """The case for the number whose token starts at `start` in `doc`, by `_case_from_parse`."""
    token = next((t for t in doc if t.idx <= start < t.idx + len(t.text)), None)
    return _case_from_parse(token, doc) if token is not None else "nominative"


def _number_case(m, doc):
    """The case of the number token matched by `m`: the one an ending written on it gives, else `_case_at`'s."""
    maybe_ending_case = _ending_case(m.group(4)) if m.group(4) else None
    return maybe_ending_case[0] if maybe_ending_case else _case_at(doc, m.start())


def _read_numbers(text):
    matches = list(_NUMBER_RE.finditer(text))
    if not matches:
        return text
    doc = _parse(text)
    parts, last = [], 0
    year_end = None  # where the number before ended, if it was a year
    for i, m in enumerate(matches):
        prefix, whole, decimals, ending, period = m.groups()
        follows_a_year = year_end is not None and text[year_end:m.start()] in _YEAR_JOINS
        year_end = None
        after = text[m.end():]
        end = m.end()
        # A period before a lowercase word cannot end the sentence, so it marks an ordinal; any other is punctuation.
        ordinal_period = bool(period) and not (ending or decimals) and after[:1] == " " and after[1:2].islower()
        if decimals:
            words = _decimal(whole, decimals, _number_case(m, doc))
        elif ending and _ending_case(ending):
            case, ordinal = _ending_case(ending)
            words = (_ordinal if ordinal else _cardinal)(whole, case)
        elif ending:
            words = _cardinal(whole) + ending
        elif not period and _HYPHENATED_RE.match(after):
            # joined to its head, the hyphen dropped; a decade or a century (1990-luvulla) is a year
            words, end = _cardinal(whole, year=bool(_DECADE_RE.match(after))), m.end() + 1
        elif not period and _ELIDED_RE.match(after):
            words = _cardinal(whole)
        elif ordinal_period:
            # A date written with the month's name ("19. joulukuuta") keeps the day in the nominative.
            words = _ordinal(whole, "nominative" if _MONTH_WORD_RE.match(after[1:]) else _case_at(doc, m.start()))
        else:
            # A range's first number takes the case of its second ("2 viiva 5 viikon": *kahden viiva viiden*).
            maybe_next = matches[i + 1] if i + 1 < len(matches) else None
            is_range_start = maybe_next is not None and text[m.end():maybe_next.start()] == f" {VIIVA} "
            year = follows_a_year or bool(_YEAR_BEFORE_RE.search(text[:m.start()]))
            words = _cardinal(whole, _number_case(maybe_next if is_range_start else m, doc), year=year)
            year_end = m.end() if year else None
        if prefix:
            words = f"{LETTER_NAMES.get(prefix.upper(), prefix)} {words}"
        parts += [text[last:m.start()], words + ("" if ordinal_period else period)]
        last = end
    parts.append(text[last:])
    return "".join(parts)


# --------------------------------------------------------------------------------
# Acronyms

_ACRONYM_RE = re.compile(r"(?<![\w:])([A-ZÅÄÖ]{2,})(:?)([a-zäö]*)(?![\w:])")


def _load_acronyms():
    with (importlib.resources.files(data) / "fi_readings.tsv").open(encoding="utf-8") as f:
        return {r["abbreviation"]: (r["reading"], r["stem"]) for r in csv.DictReader(f, delimiter="\t")}


_ACRONYMS = _load_acronyms()


def _reads_as_word(acronym):
    """Whether an acronym not in the table is easy to say as a word: at least three letters, a vowel, at most one
    consonant at the start, no three consonants in a row, and not ending in two."""
    shape = "".join("V" if c.lower() in _VOWELS else "C" for c in acronym)
    return (len(acronym) >= 3 and "V" in shape and not shape.startswith("CC") and "CCC" not in shape
            and not shape.endswith("CC"))


def _acronym_reading(acronym):
    """(reading, stem) of an acronym: from the table, else as a word or spelled, by `_reads_as_word`."""
    if acronym in _ACRONYMS:
        return _ACRONYMS[acronym]
    if _reads_as_word(acronym):
        word = acronym.lower()
        return word, word if word[-1] in _VOWELS else word + "i"
    names = [LETTER_NAMES[c] for c in acronym]
    return "-".join(names), "-".join(names[:-1] + [LETTER_STEMS.get(names[-1], names[-1])])


def _inflected(reading, stem, ending):
    """`reading` with a case ending: on the stem, unless the ending already begins with what the stem adds.

    "OLAFin": stem *olafi*, ending "in", which already holds the i, so *olafin*. "ECRn": *ee-see-ärrä* + n.
    """
    if not ending:
        return reading
    extension = stem[len(reading):] if stem.startswith(reading) else ""
    if extension and ending.startswith(extension[0]):
        return reading + ending
    return stem + ending


# The case endings an acronym's reading takes, `A` standing for the vowel its harmony gives.
_SPOKEN_ENDINGS = {"inessive": "ssA", "elative": "stA", "adessive": "llA", "ablative": "ltA", "allative": "lle",
                   "translative": "ksi", "abessive": "ttA", "essive": "nA"}
# An illative as written after an acronym: with an h, or a long vowel. A short vowel and an n is a genitive on the
# linking vowel's stem (*OLAFin*, *ASEANin*).
_ACRONYM_ILLATIVE_RE = re.compile(r"h[aeiouyäö]{1,2}n|([aeiouyäö])\1n")
# Clitics after a case ending, one or more (*EU:hunkin*, *EU:iinkinköhän*), `A` and `O` standing for the vowels their
# harmony gives.
_ACRONYM_CLITICS_RE = re.compile(r"(?:kin|k[aä]{2}n|k[oö]|h[aä]n|p[aä])+")


def _reinflected(reading, stem, ending):
    """`reading` with the case `ending` gives, inflected as the reading is said, whatever ending was written: "EU:iin",
    inflected from *Euroopan unioniin*, is said *ee-uuhun*, as "EU:hun" is; "HS:ssa" is *hoo-ässässä*. Clitics after
    the case follow, in the reading's harmony (*EU:iinkinköhän*: *ee-uuhunkinkohan*). An ending that gives no case is
    put on as written (`_inflected`)."""
    maybe_word = _with_case(reading, stem, ending)
    if maybe_word is not None:
        return maybe_word
    # The longest case ending before a run of clitics; the nominative, an empty one, last.
    for i in range(len(ending) - 1, -1, -1):
        case_ending, clitics = ending[:i], ending[i:]
        if _ACRONYM_CLITICS_RE.fullmatch(clitics) and (not case_ending or _abbreviation_ending_case(case_ending)):
            word = _with_case(reading, stem, case_ending) or _inflected(reading, stem, case_ending)
            back = _harmony(word.rsplit("-", 1)[-1], None)
            return word + clitics.translate(_TO_BACK if back else _TO_FRONT)
    return _inflected(reading, stem, ending)


def _with_case(reading, stem, ending):
    """`reading` in the case `ending` gives, as the reading is said; None for an ending this does not rebuild, a
    nominative, a genitive or no case at all."""
    # "han" and "hän" are a clitic unless the stem ends in their vowel (*EU:han*: *ee-uuhan*, *USA:han*: *uues-aahan*).
    is_illative = (bool(_ACRONYM_ILLATIVE_RE.fullmatch(ending))
                   and not (ending in ("han", "hän") and stem[-1] != ending[1]))
    case = "illative" if is_illative else _abbreviation_ending_case(ending)
    if not (is_illative or case == "partitive" or case in _SPOKEN_ENDINGS):
        return None
    last = stem[-1]
    long = len(stem) >= 2 and stem[-2] == last
    if is_illative:  # a letter's name is a long syllable: *ee-uuhun*, *koohon*; else *natoon*, *ässään*
        return stem + (f"h{last}n" if long else f"{last}n")
    # Harmony by the last letter's name, a part of its own like a compound's: *koo-deellä*, *ee-uussa*.
    back = _harmony(stem.rsplit("-", 1)[-1], None)
    spoken = ("tA" if long else "A") if case == "partitive" else _SPOKEN_ENDINGS[case]
    return stem + spoken.replace("A", "a" if back else "ä")


def _load_expansions():
    """Acronyms read as the words they stand for, from `data/fi_expansions.tsv`: abbreviation -> {case: form}, in
    each case an ending written after one can give. Plural nouns, which a stem and an ending cannot build; a row
    names each case's form, so that one can be added without touching the code."""
    with (importlib.resources.files(data) / "fi_expansions.tsv").open(encoding="utf-8") as f:
        return {r.pop("abbreviation"): r for r in csv.DictReader(f, delimiter="\t")}


EXPANDED = _load_expansions()


def _abbreviation_ending_case(ending):
    """The case an ending written after an abbreviation or a unit gives ("KD:n", "PS:ssä", "KD:hen", "km:ssä");
    None if none."""
    if not ending:
        return "nominative"
    if re.fullmatch(r"h?[aeiouyäö]{1,2}n", ending):
        return "illative"
    if ending == "n":
        return "genitive"
    if re.fullmatch(r"t?([aä])\1?", ending):
        return "partitive"
    return next((case for suffix, case in _ENDING_CASES if ending == suffix), None)


# The forms of a company or an association after its name, as written in either capitalization ("Oy", "OY"); "ry"
# also in lowercase, as it is usually written, but not "ay", which begins *ay-liike*. Read as spelled acronyms, as
# they are said (`Nokia Oyj:n`: *oo-yy-jiin*), from `data/fi_readings.tsv`.
_COMPANY_RE = re.compile(r"(?<![\w:\-])(Oyj|OYJ|Oy|OY|Ky|KY|Ay|AY|ry|Ry|RY)(?::([a-zäö]+))?(?![\w:\-])")


def _read_company_forms(text):
    def company(m):
        reading, stem = _acronym_reading(m.group(1).upper())
        return _reinflected(reading, stem, m.group(2) or "")
    return _COMPANY_RE.sub(company, text)


def _read_acronyms(text):
    def acronym(m):
        # The first part of a compound ("KD-puu") keeps its reading.
        if m.group(1) in EXPANDED and m.string[m.end():m.end() + 1] != "-":
            maybe_words = EXPANDED[m.group(1)].get(_abbreviation_ending_case(m.group(3)))
            if maybe_words:  # a case the row leaves empty, or none, is spelled instead
                return maybe_words
        reading, stem = _acronym_reading(m.group(1))
        return _reinflected(reading, stem, m.group(3))
    return _ACRONYM_RE.sub(acronym, text)


# --------------------------------------------------------------------------------
# Names and loanwords

# A word read from the overrides table, marked after its stem so that `FIG2P` can put the table's phonemes in place of
# espeak's for the stem, the ending being espeak's: the invisible plus, U+2064.
_OVERRIDE_MARK = "\u2064"

_NEUTRAL_VOWELS, _BACK_VOWELS, _FRONT_VOWELS = "ei", "aou", "äöy"
_TO_FRONT, _TO_BACK = str.maketrans("aou", "äöy"), str.maketrans("äöy", "aou")


def _from_table(reading):
    """A reading as the tables write it, with *sh* and *zh* for *š* and *ž*, which a Finnish keyboard lacks (*dzh* for
    *dž*). Only in a table's readings: in a Finnish word, *s* and *h* meet across a compound boundary (*kurssihinta*)."""
    return reading.replace("sh", "š").replace("zh", "ž")


def _load_names():
    """`data/fi_names.tsv` and `data/fi_overrides.tsv`: name -> (reading, maybe a strong stem, maybe a harmony,
    maybe phonemes). A name is matched case-insensitively, but not in an all-capitals word, an acronym."""
    rows = {}
    with (importlib.resources.files(data) / "fi_names.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            rows[r["name"]] = (_from_table(r["reading"]), _from_table(r["strong"]) or None, r["harmony"] or None, None)
    with (importlib.resources.files(data) / "fi_overrides.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            rows[r["name"]] = (_from_table(r["reading"]), _from_table(r["strong"]) or None, r["harmony"] or None,
                               r["phonemes"])
    return rows


_NAMES = _load_names()
_NAMES_LOWER = {name.lower(): name for name in _NAMES}


def _overrides_by_word():
    """The phonemes of each word of an override's reading, which is what `FIG2P` sees: an override of more words gives
    phonemes for each, separated by spaces, or `-` for a word read as written (*3UP*: *thrii ap*, `θrˈiː -`). A word two
    rows give differently is an error in the tables."""
    by_word = {}
    for name, (reading, _, _, maybe_phonemes) in _NAMES.items():
        if not maybe_phonemes:
            continue
        words, said = reading.lower().split(), maybe_phonemes.split()
        if len(words) != len(said):
            raise ValueError(f"override {name!r}: {len(words)} words read, phonemes for {len(said)}")
        for word, phonemes in zip(words, said):
            if phonemes == "-":
                continue
            if by_word.setdefault(word, phonemes) != phonemes:
                raise ValueError(f"override {name!r}: {word!r} is {phonemes!r} here, {by_word[word]!r} in another row")
    return by_word


_OVERRIDES_BY_READING = _overrides_by_word()

# A name, the longest first, and what may follow it in the same word: an apostrophe or a colon (*Glasgow'ssa*), and
# the ending, checked by `_ENDING_RE`.
_NAME_RE = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(_NAMES, key=len, reverse=True))
                      + r")([:'’]?)([a-zäöy]*)(?!\w)(-(?=\w))?", re.IGNORECASE)

# What a written name's ending may be: a linking *i* after a consonant (*Norwichissa*), a case ending or an illative
# (*Chicagoon*, *Maciin*), a possessive suffix (*line-upinsa*), and a clitic. Anything else is no ending of the name's,
# so that *Bathroom* is not *Bath*.
_POSSESSIVES = ("ni", "si", "mme", "nne", "nsa", "nsä")
_ENDING_RE = re.compile(r"i?(?:n|t|a|ä|ta|tä|ssa|ssä|sta|stä|lla|llä|lta|ltä|lle|na|nä|ksi|tta|ttä|h?[aeiouyäö]n)?"
                        r"(?:" + "|".join(_POSSESSIVES) + r")?(?:kin|kaan|kään|pa|pä|han|hän|ko|kö)?")
_ILLATIVE_RE = re.compile(r"i?h?([aeiouyäö])n")


def _harmony(reading, maybe_harmony):
    """Whether endings after `reading` take back vowels: as the table says, else by the reading's last vowel that is not
    *e* or *i* (*oukländ*: front, *dover*: back), front if there is none (*lester*), as Finnish has it."""
    if maybe_harmony:
        return maybe_harmony == "back"
    last = next((c for c in reversed(reading.lower()) if c in _BACK_VOWELS + _FRONT_VOWELS), None)
    return last is not None and last in _BACK_VOWELS


def _spoken_ending(ending, back):
    """`ending`, as written after a name, in the harmony of its reading: *Norwichissa* is said *noritšissä*. An
    illative keeps its vowel, which copies the stem's."""
    if _ILLATIVE_RE.fullmatch(ending):
        return ending
    return ending.translate(_TO_BACK if back else _TO_FRONT)


def _strong_grade(ending):
    """Whether an ending after a linking *i* puts the stem in its strong grade: where the syllable after the *i* is open
    (*Macia*: *mäkkiä*, *Maciin*: *mäkkiin*), and before a possessive suffix, which takes the vowel stem (*line-upinsa*:
    *lain appinsa*), not where it is closed (*Macin*, *Macille*: *mäkin*, *mäkille*)."""
    rest = ending[1:]
    return ending.startswith("i") and bool(rest) and (
        rest[0] in _VOWELS or (len(rest) >= 2 and rest[0] not in _VOWELS and rest[1] in _VOWELS)
        or rest.startswith(_POSSESSIVES))


def _read_names(text):
    """`text` with the names and loanwords of the tables read as a Finn says them, endings and all: *Chicagosta*:
    *tšikagosta*. A name from the overrides table is marked (`_OVERRIDE_MARK`) after its reading."""
    def name(m):
        written, separator, ending, maybe_hyphen = m.groups()
        row = _NAMES_LOWER[written.lower()]
        if (written.isupper() and len(written) > 1 and not row.isupper()) or not _ENDING_RE.fullmatch(ending):
            return m.group(0)  # an acronym (*GUI*), unless the table writes it so (*1UP*); or no ending of the name's
        reading, maybe_strong, maybe_harmony, maybe_phonemes = _NAMES[row]
        if ending and reading[-1] not in _VOWELS and ending[0] not in _VOWELS and separator == ":":
            ending = "i" + ending  # after a colon, as after an abbreviation (*3UP:n*: *thrii apin*)
        elif ending and written[-1].lower() in _VOWELS and reading[-1] not in _VOWELS:
            # A silent vowel written, a consonant said: the ending takes a linking *i*, as after any consonant
            # (*iPhonen*: *aifounin*), and an illative is *-iin* (*iPhoneen*: *aifouniin*).
            ending = "iin" + ending[len(_ILLATIVE_RE.match(ending).group(0)):] if _ILLATIVE_RE.match(ending) else "i" + ending
        stem = reading
        if maybe_strong and _strong_grade(ending):
            stem, ending = maybe_strong, ending[1:]
        if ending:
            ending = _spoken_ending(ending, _harmony(reading, maybe_harmony))
        if maybe_phonemes:
            # Marked: each word the table gives phonemes for, and not one the strong stem changed (*thrii appi*).
            stem = " ".join(word + _OVERRIDE_MARK if phonemes != "-" and word.lower() == base.lower() else word
                            for word, base, phonemes in zip(stem.split(" "), reading.split(" "), maybe_phonemes.split()))
        # A hyphen after a reading of more words joins the next word to the whole name, not to its last word: *3UP-kuun*
        # is *thrii ap kuun*, three words, not *ap-kuun* stressed as a compound.
        after = (" " if " " in reading else "-") if maybe_hyphen else ""
        return _capitalized_like(written, stem) + ending + after
    return _NAME_RE.sub(name, text)


# --------------------------------------------------------------------------------
# Foreign spellings

# Spellings no Finnish word has, respelled as a Finn reads them in a borrowed word or a name, for espeak to read.
# espeak's Finnish reads *ch* as *kh*, which is right for almost none of them: Kotus's word list holds 112 lemmas
# with *ch*, every one a borrowing, and *tš* is the reading of most. Its one lemma with *gui*, *beguine*, agrees too.
# A word the rules misread (*chanson*, *chianti*) wants a row of its own.
#
# Tried in this order at each position, so that *sch*, *cch*, *tch*, *chr* and *tech* are not taken for *ch*.
_FOREIGN_SPELLINGS = {
    "sch": "š",  # German (*kitsch*, *schäfer*)
    "cch": "kk",  # Italian (*gnocchi*, *zucchini*)
    "tch": "tš",  # English, one sound (*ketchup*, *hatchback*)
    "chr": "kr",  # Greek, through Latin (*Christer*)
    "tech": "tek",  # *hi-tech*
    "ch": "tš",  # English and Spanish (*chili*, *nacho*, *Chicago*)
    "gui": "gi",  # French and Spanish: the *u* only keeps the *g* hard (*Guinea*)
}
_FOREIGN_SPELLING_RE = re.compile("|".join(_FOREIGN_SPELLINGS), re.IGNORECASE)

# An English place name's *-mouth*, with what may follow it in the same word.
_MOUTH_RE = re.compile(r"(?<![\w-])(\w*)mouth([:'’]?)([a-zäöy]*)(?!\w)", re.IGNORECASE)


def _read_mouth(text):
    """`text` with an English place name's *-mouth* reduced as in English, *-möth* (*Plymouth*, /ˈplɪməθ/), its ending
    in front vowels, as *-möth*'s *ö* takes (`Bournemouthissa`: *bournemöthissä*), by a native speaker's ear."""
    def mouth(m):
        before, separator, ending = m.groups()
        if not _ENDING_RE.fullmatch(ending):
            return m.group(0)
        return before + _capitalized_like(m.group(0)[len(before):], "möth") + separator + _spoken_ending(ending, back=False)
    return _MOUTH_RE.sub(mouth, text)


def _read_foreign_spellings(text):
    """`text` with its foreign spellings respelled, except in an all-capitals word, an acronym (`GUI`, `CHF`)."""
    def word(w):
        if w.group(0).isupper():
            return w.group(0)
        return _FOREIGN_SPELLING_RE.sub(lambda m: _capitalized_like(m.group(0), _FOREIGN_SPELLINGS[m.group(0).lower()]),
                                        w.group(0))
    return re.sub(r"\w+", word, text)


# --------------------------------------------------------------------------------

def normalize_text_fi(text):
    """`text` with its numbers, dates, times, units and abbreviations written out as Finnish words. Without the
    invisible mark for a secondary stress (U+2063) the module uses inside; `_normalize` keeps it."""
    return _normalize(text).replace(_SECONDARY_MARK, "").replace(_PART_MARK, "").replace(_OVERRIDE_MARK, "")


def _normalize(text):
    """`normalize_text_fi`, the words to stress secondarily marked (`_SECONDARY_MARK`)."""
    text = plain_hyphens(text).replace(_PART_MARK, "").replace(_OVERRIDE_MARK, "")  # no marks of ours in the text
    text = _read_names(text)  # first: before the numbers (*Route 66*), the foreign spellings and the acronyms
    text = _read_mouth(text)  # a name without a row, after the names, which have their own (*Plymouth*)
    text = read_formulas(text, lambda c: LETTER_NAMES[c.upper()], _cardinal)  # before the numbers and acronyms
    text = join_grouped_thousands(text)
    text = read_arxiv_ids(text, _year_words, DIGIT_WORDS, point="piste", version=lambda n: f"vee {_cardinal(n)}")
    text = read_phone_numbers(text, DIGIT_WORDS)
    text = _read_dates(text)
    text = _read_times(text)
    text = read_ranges(text, VIIVA)
    text = _read_times(text)  # the times a range had joined
    text = _read_signs(text)
    text = _read_around_numbers(text)
    text = units.normalize(text)  # "kph" as "km/h", which the table reads; angles; feet and inches
    text = units.read_directions(text, DIRECTIONS)
    text = _read_measures(text)
    text = _read_units(text)
    text = _read_company_forms(text)
    text = _read_written(text)  # after the units, so that "5 mm." is not taken for "mm." (muun muassa)
    text = _read_numbers(text)
    text = _read_foreign_spellings(text)  # before the acronyms, which it leaves alone, as they are read
    text = _read_acronyms(text)
    text = _geminate_clitics(text)
    return sentence_dashes(text)  # after the ranges, a spaced dash between numbers being a range's


# A hyphenated word ("ee-uu", "EU-maa"); a dash (two hyphens, or a hyphen beside a space) is punctuation.
_COMPOUND_RE = re.compile(r"(?<![\w-])\w+(?:-\w+)+(?![\w-])")


def _demoted(phonemes):
    """`phonemes` with every primary stress after the first made secondary."""
    k = phonemes.find("ˈ")
    return phonemes if k < 0 else phonemes[:k + 1] + phonemes[k + 1:].replace("ˈ", "ˌ")


# A word-final *h*, before any punctuation espeak keeps after it. The model drops it (*Heinrich Böll*: *hainri böll*)
# or merges it into a following *h* (*Heinrich Heine*: *hainrihaine*); `x` it says, with no pause. Finnish words
# hardly end in *h*, and its interjections (*huoh*, *pah*, *äh*) sound as natural with `x`, by ear.
_FINAL_H_RE = re.compile(r"h(?=[^\w\s]*(?:\s|$))")

# The negation verb, which espeak leaves unstressed (*en*, *ei*) or at a secondary stress (*emme*, *ette*); the
# model then runs it into the next word (*enusko*, or with a secondary stress *pah-en usko*). A primary stress sounds
# best, by ear.
_NEGATION = {"en", "et", "ei", "emme", "ette", "eivät"}

_PUNCTUATION = ".,!?;:…—\"'”’()"


# A final `h` not before another word's `h`: before one, it may be espeak's own gemination (`mˈilleh hæn`).
_FINAL_H_ALONE_RE = re.compile(r"h(?=[^\w\s]*(?:\s|$))(?![^\w\s]*\s+[ˈˌ]?h)")


def _spoken(word, phonemes):
    """`phonemes`, espeak's for the normalized word `word`, as the model should say them: a final `h` as `x`, if the
    word is written so, and the negation verb at a primary stress."""
    if word.strip(_PUNCTUATION).lower().endswith("h"):  # else an `h` there is espeak's gemination (*mille hän*)
        phonemes = _FINAL_H_RE.sub("x", phonemes)
    if word.strip(_PUNCTUATION).lower() in _NEGATION and "ˈ" not in phonemes:
        phonemes = "ˈ" + phonemes.replace("ˌ", "")
    return phonemes


# --------------------------------------------------------------------------------
# Boundary gemination (rajageminaatio)
#
# After some words, the next consonant is said long: *en usko sitä* as *en uskos sitä*, *huone kylmeni* as
# *huonekkylmeni*, and before a clitic *huonekin* as *huonekkin*. espeak's Finnish does it after a few words of its own
# (*tule*, *mene*, *terve*), and not after the rest; the model says it, by ear, as espeak writes it there, the next
# word's consonant long (`tule tːˈænne`), and before a clitic as a doubled consonant (*huoneppa*).

def _load_gemination():
    """`data/fi_gemination.tsv`, from Kotus's word list (CC BY 4.0), by `scripts/make_fi_gemination.py`: word ->
    (whether the next consonant after it is long, whether a compound may end in it). Its nominals of inflection classes
    48 and 49 (*huone*, *askare*), which may end a compound; its indeclinables in *-lle*, *-nne*, *-tse* and *-kse*
    (*lähelle*, *tänne*); and the words that end in a nominal but inflect otherwise (*penne*)."""
    with (importlib.resources.files(data) / "fi_gemination.tsv").open(encoding="utf-8") as f:
        return {r["word"]: (r["geminates"] == "yes", r["ends_compounds"] == "yes")
                for r in csv.DictReader(f, delimiter="\t")}


_GEMINATION = _load_gemination()

# The shortest word of the table a word not in it may end in to be taken for a compound of it (*olohuone*): shorter
# ones (*ase*, *koe*) end too many other words. `scripts/make_fi_gemination.py` lists the exceptions with this.
GEMINATION_MIN_SUFFIX = 4
_GEMINATION_SUFFIXES = {w for w, (_, ends_compounds) in _GEMINATION.items()
                        if ends_compounds and len(w) >= GEMINATION_MIN_SUFFIX}


def _load_lle_names():
    """`data/fi_lle_names.tsv`, from DVV's first-name statistics (CC BY 4.0), by `scripts/make_fi_lle_names.py`:
    a first name ending in *-lle*, lowercased -> whether it is a Finnish word too (*Mille*: *mille*)."""
    with (importlib.resources.files(data) / "fi_lle_names.tsv").open(encoding="utf-8") as f:
        return {r["name"].lower(): r["also_a_word"] == "yes" for r in csv.DictReader(f, delimiter="\t")}


_LLE_NAMES = _load_lle_names()


def _is_lle_name(word, sentence_initial):
    """Whether `word`, ending in *-lle*, is a first name (*Ville*, *Aki-Ville*), a nominative: one that is a word too
    only when capitalized in the middle of a sentence, *Mille nauroit?* being the pronoun's allative."""
    # TODO: A name that is also another name's allative (*Janelle*, of *Jane*) is read as the name: which it is, only
    # the topic of the text can say, and the G2P is given a sentence at a time, the model speaking better so.
    name = word.split("-")[-1]
    if name.lower() not in _LLE_NAMES:
        return False
    return not _LLE_NAMES[name.lower()] or (name[:1].isupper() and not sentence_initial)


def _geminates_after(word, sentence_initial=False):
    """Whether the next consonant after `word`, a word ending in *-e*, is said long: as the table says; for a word in
    *-lle* not in it, an allative, unless it is a first name; for any other, whether it is a compound of a word that
    does."""
    lowered = word.lower()
    if lowered in _GEMINATION:
        return _GEMINATION[lowered][0]
    if lowered.endswith("lle"):
        return not _is_lle_name(word, sentence_initial)
    return any(lowered[k:] in _GEMINATION_SUFFIXES for k in range(1, len(lowered) - GEMINATION_MIN_SUFFIX + 1))


# A word ending in *-e* with a clitic after it, which begins with a consonant.
_CLITIC_RE = re.compile(r"(?<![\w-])(\w+e)(pa|pä|kin|kaan|kään|ko|kö|han|hän)(?!\w)", re.IGNORECASE)


_SENTENCE_START_RE = re.compile(r"(?:^|[.!?…]\s+)$")


def _geminate_clitics(text):
    """`text` with a clitic's consonant doubled after a word that geminates (*huonekin*: *huonekkin*)."""
    def clitic(m):
        sentence_initial = bool(_SENTENCE_START_RE.search(text[:m.start()]))
        if _geminates_after(m.group(1), sentence_initial):
            return m.group(1) + m.group(2)[0] + m.group(2)
        return m.group(0)
    return _CLITIC_RE.sub(clitic, text)


def _geminating(word, token, sentence_initial):
    """Whether the next consonant after `word` is said long: a connegative verb (*usko* after *en*), a second person
    singular imperative (*tule*), a word the table says, or an allative; never across punctuation, which is a pause.
    `token` is spaCy's for the word, or None."""
    if not word or word[-1] in _PUNCTUATION:
        return False
    if token is not None:
        morph = token.morph
        if "Yes" in morph.get("Connegative"):
            return True
        if ("Imp" in morph.get("Mood") and "2" in morph.get("Person") and "Sing" in morph.get("Number")
                and "Neg" not in morph.get("Polarity")):  # *älä* does not; the connegative after it does
            return True
    return word.lower().endswith("e") and _geminates_after(word, sentence_initial)


# The first consonant of a word's phonemes, not long already (espeak's own gemination: `tːˈænne`).
_FIRST_CONSONANT_RE = re.compile(r"^([bdfɡhjklmnprstvʋŋʃʒθxçzw])(?!ː)")
_LONG_FIRST_CONSONANT_RE = re.compile(r"^([bdfɡhjklmnprstvʋŋʃʒθxçzw])ː")


def _not_geminating(word, sentence_initial):
    """Whether `word` is known not to geminate, whatever espeak does after it: a word the table says does not
    (*penne*), or a first name in *-lle* (*Isabelle*)."""
    lowered = word.lower()
    if lowered in _GEMINATION:
        return not _GEMINATION[lowered][0]
    return lowered.endswith("lle") and _is_lle_name(word, sentence_initial)


def _geminated(words, per_word):
    """`per_word`, the phonemes of the normalized `words`, with each word's first consonant long where the word before
    it geminates, and not where the word is known not to though espeak made it so (*penne*, *Isabelle*)."""
    doc = _parse(" ".join(words))
    starts, k = {}, 0
    for i, w in enumerate(words):
        starts[k] = i
        k += len(w) + 1
    tokens = [None] * len(words)
    for t in doc:
        if t.idx in starts:
            tokens[starts[t.idx]] = t
    out = list(per_word)
    for i in range(len(words) - 1):
        if not out[i + 1]:
            continue
        word = words[i].strip(_PUNCTUATION)
        maybe_first = _FIRST_CONSONANT_RE.match(out[i + 1])
        # espeak geminates a stop on the next word (`tˈule tːˈænne`), and a continuant on this one (`tˈulel lˈæhelle`).
        already = maybe_first is not None and out[i].endswith(maybe_first.group(1))
        sentence_initial = i == 0 or words[i - 1][-1:] in ".!?…"
        if _geminating(words[i], tokens[i], sentence_initial) and not already:
            out[i + 1] = _FIRST_CONSONANT_RE.sub(r"\1ː", out[i + 1])
        elif _not_geminating(word, sentence_initial) and words[i][-1:] not in _PUNCTUATION:
            out[i + 1] = _LONG_FIRST_CONSONANT_RE.sub(r"\1", out[i + 1])
            if already and word[-1:].lower() in _VOWELS:  # the consonant espeak added; the word ends in a vowel
                out[i] = out[i][:-1]
    return out


class FIG2P:
    """Finnish G2P: normalize the text, phonemize it with espeak-ng, stress hyphenated words as compounds, and give a
    secondary stress to the words that belong to a number: a range's dash and a decimal point (*viiva*, *pilkku*), and
    the first word of a unit after it."""

    def __init__(self):
        from .espeak import EspeakG2P

        self.espeak = EspeakG2P(language="fi")

    def _phonemize(self, text):
        return self.espeak(text)[0] if text.strip() else ""

    def __call__(self, text) -> Tuple[str, List[MToken]]:
        """The phonemes of `text`, and its word tokens: each a word as written, or a stretch the normalizer rewrote
        (`12 €`), with the phonemes of what is said for it."""
        normalized = _normalize(text)
        # The stem of a word from the overrides table, whose phonemes the table gives, else None; then the mark goes.
        overridden = [w.split(_OVERRIDE_MARK)[0] if _OVERRIDE_MARK in w else None for w in normalized.split()]
        normalized = normalized.replace(_OVERRIDE_MARK, "")
        # Each normalized word as the words espeak sees in it: a numeral's parts are words of their own, to stress.
        pieces = [[p for p in w.split(_PART_MARK) if p] for w in normalized.split()]
        plain = normalized.replace(_PART_MARK, " ").replace(_SECONDARY_MARK, "")
        # The whole text goes to espeak at once, which keeps what happens between words (*ärrän kanta*: -ŋ k-),
        # and its words are paired with the text's, to stress them and to cut the tokens.
        phonemes = self._phonemize(plain)
        if not phonemes:
            return "", []
        # espeak may write a different number of words than the text has: a dash it drops, digits it reads as
        # several words. Each word alone then says how many it writes for it.
        split = align.split_said(phonemes.split(" "), [len(p) for p in pieces],
                                 lambda k: len(self._phonemize(" ".join(pieces[k]).replace(_SECONDARY_MARK, "")).split()))
        if split is None:
            # Still unpaired: each hyphenated word is phonemized alone instead, losing only what happens at its edges,
            # and the whole text is one token.
            if any(_SECONDARY_MARK in w or _COMPOUND_RE.search(w) for p in pieces for w in p):
                phonemes = self._phonemize_apart(plain)
            # A final `h` is fixed from the phonemes alone, but not one before an `h`, which may be espeak's gemination;
            # the negation verb's stress needs the words paired.
            phonemes = _FINAL_H_ALONE_RE.sub("x", phonemes)
            return phonemes, [MToken(text=text.strip(), tag="", whitespace="", phonemes=phonemes)]
        words = [w.replace(_PART_MARK, "").replace(_SECONDARY_MARK, "") for w in normalized.split()]
        per_word = [" ".join(self._stressed(word, said)) for word, said in zip(pieces, split)]
        # The overrides first: the final *h* below would change espeak's reading of a stem (*baath*) before it is found.
        per_word = [self._overridden(stem, p) if stem else p for stem, p in zip(overridden, per_word)]
        per_word = [_spoken(w, p) for w, p in zip(words, per_word)]
        per_word = _geminated(words, per_word)
        return " ".join(p for p in per_word if p), align.tokens(text, words, per_word)

    def _overridden(self, stem, phonemes):
        """`phonemes`, espeak's for a word from the overrides table, with the table's phonemes in place of espeak's for
        its stem `stem` (a reading), the ending's kept: *Bathissa* as `bˈaːθ` + `ɪssa`. The stem's last sound is espeak's
        where it differs, being assimilated to the ending (*Kazakstankin*: `…staŋkɪn`). Where espeak's reading of the
        whole word does not begin with its reading of the stem, stress aside, the word is left as espeak read it."""
        override = _OVERRIDES_BY_READING[stem.lower()]
        said_stem = [c for c in self._phonemize(stem.lower()) if c not in "ˈˌ"]
        k = 0
        for n, c in enumerate(phonemes):
            if k == len(said_stem):
                return override + phonemes[n:]
            if c in "ˈˌ":
                continue
            if c != said_stem[k]:
                if k == len(said_stem) - 1 and override.endswith(said_stem[k]):
                    return override[:-1] + phonemes[n:]
                break
            k += 1
        else:
            if k == len(said_stem):
                return override
        return phonemes

    @staticmethod
    def _stressed(word, said):
        """`said`, espeak's words for the normalized word `word` (its pieces), with the stress fixed: a piece marked
        for a secondary stress has only secondary ones, a hyphenated piece every primary after the first demoted.
        Piece by piece when espeak wrote a word for each, else over the whole word."""
        if len(said) != len(word):
            word, said = ["".join(word)], [" ".join(said)] if said else []
        return [p.replace("ˈ", "ˌ") if _SECONDARY_MARK in w else
                _demoted(p) if _COMPOUND_RE.search(w.replace(_SECONDARY_MARK, "")) else p
                for w, p in zip(word, said)]

    def _phonemize_apart(self, text):
        """`text` phonemized with each hyphenated word apart from the rest, its later parts given a secondary
        stress, for when espeak's words for the whole text cannot be paired with the text's."""
        out, last = "", 0
        for m in _COMPOUND_RE.finditer(text):
            if text[last:m.start()].strip():
                out += self._phonemize(text[last:m.start()].strip()) + " "
            parts = [self._phonemize(part) for part in m.group(0).split("-")]
            out += parts[0] + "".join(part.replace("ˈ", "ˌ") for part in parts[1:])
            last = m.end()
            if last < len(text) and text[last].isspace():
                out += " "
        if text[last:].strip():
            out += self._phonemize(text[last:].strip())
        return out.strip()
