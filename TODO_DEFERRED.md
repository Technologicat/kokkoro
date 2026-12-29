# Deferred TODOs

Work noticed and deliberately put off: each item says what it is, what it would cost where that is known, and what
blocks it.

<!-- New items go below this line. -->

## Foreign names read in their own language, in every language, Finnish first

*Cluster: misaki · Cost: M · Gate: none; for 1.3.0 · Filed: 2026-12-29*

The maintainer's, 2026-12-29: in Finnish, *John* is read as in English, *dzhon*. It is not covered: today it comes out
*jˈohn*, *Jacques* *jˈakques*, *Yuki* *ˈyukɪ*.

- **Common English, German, Japanese and French first names**, each from a list; the readings table has the rows'
  shape already.
- **Japanese names need only two letters mapped**: *y* to Finnish *j*, and *j* to *dž*. They still need a list, to know
  which words are Japanese names.
- **A source for the lists, and a rule, not a hand-written row per name** (the maintainer, 2026-12-29: 100 a language
  misses often, and 1,000 checked one by one is too many). The DVV statistics do not help: they hold the foreign names
  Finnish residents carry (*John*, *Jacques*, *Jürgen*, *Kenji* are all there), but not a name's language.
  - **The rule**: a name through its own language's G2P (misaki's English, kikiri-tts's German, espeak's French), and a
    small table per language from its phonemes to Finnish's (*dʒɒn*: *dʒon*). Phonemes come out, which the maintainer
    reviews by reading them, as with the other tables, and point-checks.
  - **The lists**: English, the US Social Security baby names (public domain), by frequency. French, INSEE's *Fichier
    des prénoms* (Etalab's open licence, attribution in `NOTICE`). German, Wikidata's given names (CC0), ranked by how
    many Wikipedias have a page on the name. Japanese, unidic's given names and their readings, romanized: the
    Japanese extra downloads unidic already.
  - **unidic, checked 2026-12-29** (3.1.0, as the `unidic` package downloads it):
    - **Its licence allows a derived list**: GPL, LGPL or BSD 3-clause at the user's choice. Under BSD, the copyright
      notice (the UniDic Consortium, 2011–2021) and the licence go in `NOTICE`.
    - **The names can be read out of the binary `sys.dic`**, its feature strings being plain text: 13,144 distinct
      readings of given names (`名詞,固有名詞,人名,名`) and 12,267 of surnames (`…,姓`), in katakana.
    - **It has no frequency**, and many are rare: Buddhist and historical readings (*キョクナン*, *ジャクチュウ*), a few
      Korean (*ヒョンチ*). A ranking could come from MeCab's word cost in the same file's token table, which is lower
      for a commoner word (parsing its binary layout, not tried), or from Wikidata. **Both are to be built and
      compared**, and the one whose ranking holds up kept (the maintainer, 2026-12-29).
    - **Romanizing**: cutlet, which the Japanese G2P uses already, writes Hepburn from katakana.
  - **Filters**: a name that is a Kotus word (*Ken*) drops out, and where a list meets DVV's commonest names
    (*Anna*, *Kim*, *Max*), by hand, since such a name may be read in Finnish.
- **And in every language of Kokkoro's, not only Finnish** (the maintainer, 2026-12-29): a Finnish name in an English,
  German or Japanese text (*Jyväskylä*, *Juha*), and the other languages' names in each other's. Finnish comes first,
  being Kokkoro's focus. The rule's shape carries over: a name through its own language's G2P, and a table from those
  phonemes to the reading language's; the lists are shared.
  - **Finnish names need lists of their own for this, surnames too**: DVV's first-name statistics, already used here,
    and, presumably, its surname statistics, published beside them (not yet checked). Finnish's own G2P gives the
    readings, so a list need only say which words are Finnish names.
- **Surnames too, in every language** (the maintainer, 2026-12-29): they turn up in text as often as first names, and
  Japanese's alone would be the odd one out. unidic has Japanese's; the others need their own lists, the US Census
  surname list for English, say, and Wikidata's family names for German and French (not yet checked).
- **Japanese needs more rules than *y* and *j***. What is done already, probed 2026-12-29: espeak's Finnish reads *sh*
  as ʃ, and *n* before *p* as *m* (*kanpai*: *kˈampai*); the foreign-spellings rules read *ch* as *tš*; *ts* stays.
  - **Decided: *n* before *b* as *m***, *shinbun* said *shimbun*, as a Finn reads it (the maintainer, 2026-12-29).
    Hepburn writes it either way; espeak keeps the *n* (*ʃˈinbun*).
  - **Decided: *z* voiced**, as it always is in Japanese (the maintainer, 2026-12-29), where espeak's Finnish reads it
    *ts* (*Ginza*: *ɡˈintsa*). Whether as [dz] where Japanese has the affricate, word-initially and after *n*
    (*Ginza*: [ɡindza]), is a finer point still open.
  - **Decided: long vowels as *oo***, from a macron, *ou* or *oh* (*Satō*, *Satou*, *Satoh*), and ***w* kept as *w***,
    where it does not hurt (the maintainer, 2026-12-29).
  - **A devoiced vowel** (*Daisuke*, said *daiske*): since the names are read by rule anyway, they can be said as in
    Japanese. pyopenjtalk marks a devoiced vowel with a capital (大輔: `d a i s U k e`, 北川: `k I t a g a w a`), so a
    list from unidic's readings has the devoicing for free. Open: drop the vowel, keep it, or drop only some (the *u*
    after *s*, say, as in *-suke*, while *Ktagawa* may go too far for a Finnish ear).

## Finnish: boundary gemination inside a compound

*Cluster: misaki · Cost: M · Gate: none; for 1.3.0 · Filed: 2026-12-29*

The maintainer's, 2026-12-29. *Puhesyntetisaattori* is said *puhessyntetisaattori*, with a geminated s at the
internal boundary, and today comes out *pˈuhesˌyntetɪsˌaːtːorɪ*; likewise *perhesuhde*. Gemination now works only
across a word boundary.

- **The geminating word is already known**: *puhe* and *perhe* are in `fi_gemination.tsv` (class 48).
- **What is missing is the split, and Kotus gives it, espeak does not.** espeak's secondary stress is rhythm as well as
  a boundary: *puhesyntetisaattori* has two, on the y and on the a, and only the first is a boundary (the maintainer,
  2026-12-29).
  - **Kotus lists a compound with no inflection class** (*puhesyntetisaattori*, *kansallispuisto*), and no boundary
    either. One split into a geminating word and a listed word finds about 2,100 (*puhe|miehistö*, *tiede|keskus*,
    *osake|salkku*), checked 2026-12-29.
  - **So a generated table, as `fi_gemination.tsv` is**, of compounds and their boundaries.
- **Only before a consonant.** Before a vowel (*kone|insinööri*), Finnish has a glottal stop rather than a long
  consonant: not this item.
- **Matching an inflected compound, its last part's stem graded** (*vaatekauppa*, *vaatekaupassa*): the prefix wins,
  as probed on Common Voice's sentences (2026-12-29). The key was a compound's first part and its second without the
  last two letters; the lemma was spaCy's `fi_core_news_sm`.
  - **Both found 145 words**, the prefix alone 158 more, and the lemma alone 7.
  - **The prefix's own were right in a sample of 40**, by the agent's reading. Most were compounds of compounds,
    whose lemma Kotus does not list (*asevientipolitiikka*, *aluepolitiikkavaliokunnan*), or a lemma spaCy got wrong.
    The boundary comes out right even under another compound's key (*puhekierroksen*, under *puhekieli*). The verbs
    count too: *allekirjoittaa*, *koollekutsuminen*.
  - **The lemma's own were a stem the key cut too long**: *aluepoliittista*, whose key is *aluepoliittine*.
  - **So the prefix, with the lemma as a fallback**, or a key cut shorter. False positives are the thing to watch for
    in either: a word that starts like a compound and is not one.
- **A compound of three parts or more is split recursively** (the maintainer, 2026-12-29), each part a listed word,
  since a geminating part need not come first: *vaali|puhe|tilaisuus* geminates at its second boundary.

## Finnish: names with an abbreviation inside, verbs from names, and one language's letters per word

*Cluster: misaki · Cost: M · Gate: none; for the version after 1.2.0 · Filed: 2026-12-23*

The maintainer's, 2026-12-23:

- **A word with a run of capitals in it splits there**, the run read as an acronym (*CivitAI*: *sivit-aa-ii*, *OpenAI*:
  *open-aa-ii*), anywhere in the word, not only at its end (*XMLHttpRequest*: *XML* + *Http* + *Request*). It agrees with
  the rows it overlaps (*macOS*: *mäk-oo-äs*, *ChatGPT*: *chat-gee-pee-tee*).
  - **A run of one capital too** (*DeepL*: *diip-el*, English throughout, though a Finn may well say the mixed
    *diip-äl*, likely the commoner), and a lowercase part of one letter by its name (*iOS*, *eBay*: *ii-bei*).
  - **Digits** (*GPT-4o*: *gee-pee-tee-neljä-oo*, *Web3*: *web-kolme*).
  - **Not where a capital starts a word rather than an acronym** (*PlayStation*, *YouTube*), which keep their rows.
- **A word is read in one language's letters throughout**: *ii-oo-äs* (Finnish) or *ai-ou-es* (English), *ii-phone* or
  *aifoun*, never a mix (*ai-phone* sounds wrong to a native ear). So the letters of a split's acronym follow the rest
  of the word's reading.
- **A verb made from a name**, matched by its stem at the start of a word, with any verb ending after it: *googlata*,
  *guuglata* (*googlasin*, *googlaamalla*). A new kind of row; each must be checked against Kotus that no Finnish word
  starts so.
- **Rows**: *HuggingFace* and *Hugging Face*, *haggingfeis*; *CivitAI*, if the rule does not give it.

## One format for the readings, expansions and overrides of every language

*Cluster: misaki · Cost: M · Gate: after 1.2.0; for 1.3.0 · Filed: 2026-12-23*

**Start with a survey, not a format** (the maintainer, 2026-12-23): whether one format makes sense at all, given what
is known so far. Languages differ in structure, so their tables may want different columns: Finnish's for its many
cases (a stem, a strong grade, harmony) are Finnish's anyway. What makes sense in any case is three tables per
language, with the roles below; their columns may differ by language.

Each language keeps its tables in a format of its own: Finnish its readings and expansions (`fi_readings.tsv`,
`fi_expansions.tsv`), Japanese its readings in katakana (`ja_readings.tsv`), German its phonetic overrides
(`de_overrides.json`, phonemes past espeak). Three kinds of table, then, each wanted by every language: **readings**
(said in the language's own spelling), **expansions** (the words an abbreviation stands for) and **overrides**
(phonemes given as they are). One format for each kind, across the languages, and a language having all three.

The Finnish names table of the foreign-names item is these: a row in Finnish letters a reading, a row in phonemes
(`z`, `θ`, `x`, *Gettysburg*) an override; it is built so, that this is a change of format rather than a rebuild.

**What the tables cover, in every language** (the maintainer, 2026-12-23): Finnish's has US and UK cities, countries
with foreign spellings, historical scientists and artists, loanwords with *ch*, and IT and gaming words, which is far
from complete. Still to come, roughly by how often a text meets them; the examples named here are in already (the
maintainer's readings, 2026-12-23), the categories not:

- **Brands and companies**: *Google*, *YouTube*, *Netflix*, *McDonald's*, *Coca-Cola*.
- **Everyday tech words**: *Wi-Fi*, *Bluetooth*, *email*, *ChatGPT*, *GitHub*, *JavaScript*.
- **More places**: US states, Canadian and Australian cities (*Vancouver*, *Melbourne*), European cities in their own
  spelling (*Bordeaux*, *Köln*); not those Finnish names itself (*Lontoo*, *Kalifornia*).
- **Contemporary people**: politicians, tech figures (*Musk*), artists.
- **Pop culture and sports**: *The Beatles*, *Star Wars*, *Pokémon*; clubs (*Manchester United*), terms (*play-off*).
- **Food and drink in a foreign spelling**: *croissant*, *cappuccino*, *latte*.

German and Japanese want the same categories in their own readings; English has most through misaki's lexicon.

## More Finnish acronyms in the readings table

*Cluster: misaki · Cost: S · Gate: none · Filed: 2026-12-23*

An acronym the table lacks is read by shape: as a word if easy to say as one, else letter by letter, and a guess at
either can be wrong (*GUI* read as *gi* until the foreign spellings learned to skip acronyms). Which common ones are
missing is found by running Common Voice's Finnish sentences through the workbench's abbreviation inventory, against
`data/fi_readings.tsv`, and the maintainer reading the list.

## How Kokkoro reads Finnish, as a document

*Cluster: docs · Cost: M · Gate: the foreign-names item first, so that it describes what ships · Filed: 2026-12-23*

The rules are listed in `misaki/fi.py`'s module docstring; what is not written down anywhere public is why each has
its shape, and what did not work: *ts* is no fallback for *ʧ*, `ç` after *r* grows a vowel, the model drops a final *h*
and `x` keeps it, *sh* cannot be a rule (546 of the 104,742 lemmas of Kotus's *Nykysuomen sanalista 2024* contain
*sh*, nearly all an *s* and an *h* across a compound boundary, as in *alushousut*), boundary gemination after a
connegative, a nominal, an allative, and a first name in *-lle* not (*Mirabelle*), with Kotus's and DVV's lists
deciding which. A Markdown document, `misaki/FINNISH.md` say, *How Kokkoro reads Finnish*, with the listening results
as a native speaker's findings: the maintainer's idea, as material for a blog post on what it takes to make a TTS
speak natural Finnish. The evidence is in the workbench's `listening/` and `samples/`.

Before it cites the vowel harmony of a loan's ending (the last vowel that is not *e* or *i* decides, applied to the
reading, not the spelling: *Oaklandissä*, *Gloucesterissa*), check it against the literature on harmony in Finnish
loans, Ringen & Heinämäki (1999) among others, as recalled: the rule was settled by ear (2026-12-23), the paper not
yet read.

## Finnish: foreign names read by Finnish rules

*Cluster: docs · Cost: none left · Gate: the document item, above · Filed: 2026-12-21*

**Shipped in 1.2.0.** The spelling rules, the final *h*, the negation verb's stress, boundary gemination, and the names
table with its matcher (`data/fi_names.tsv`, `data/fi_overrides.tsv`), from the maintainer's reviewed tables in the
workbench (`listening/kokkoro-*-names.tsv`, `-ch-words.tsv`). What follows is kept as the record of why each rule has
its shape, the source for *How Kokkoro reads Finnish, as a document*; remove the item once that is written. Work still
open is in the items above it.

Found in the listening of 1.2.0 against 1.1.0 (2026-12-23), for the table:

- **Apple's *i* goes in with the rows, not before them**: *ai phone*, the rule alone, sounds wrong to a native ear,
  where *ii phone*, espeak's, and *aifoun* are both acceptable. The rule was taken out until *Phone* has its row.
- ***ketchupia* is *ketchuppia***, the strong grade, as *rokkia* and *aimäkkiä*: a stem for its row.

espeak's Finnish reads a foreign name letter by letter, by Finnish rules, and no dictionary comes before it as UniDic
does for Japanese: "Jakarta" *jakarta*, "John" *john* with its *h*, "George" *ge-or-ge*, "Chicago" *khikago*.
The target is how a Finn reads such a name aloud in a Finnish text, and that is neither the letters by Finnish rules
nor the English pronunciation, but something between (the maintainer, 2026-12-21):

- **"Chicago" is *chikago***, with English's *ʧ* and the rest read as written. Finnish has no *ʧ*, but most Finns
  can say it, and anyone who also speaks English does.
- **"Gettysburg" reads as written.**
- **"Springfield" is *springfiild*.**

So the table holds a Finnish reading per name, borrowing an English sound only where Finns borrow it. An older speaker
without English may approximate further, "Chicago" as *tsikago* or even *tsikako*; that is not the target.

**The Finnish model still says *ʧ***, though its training lists hold none (by ear, 2026-12-21): *Tšikagoon*, respelled
and read by espeak as `tʃ`, sounds right, as does a single `ʧ` given as phonemes; *Tsikagoon* sounds wrong, so *ts* is
no fallback. *Springfiildiin* sounds better than espeak's reading. The same check for the voiced sounds:

- **`ʤ`: respelled *dž***, which espeak reads as `dʒ`, sounds best (*Džakartaan*); the single `ʤ` is worse.
- **`ʒ`: *ž*** (*Brežnev*, *Žukov*, as a Finnish text writes them), read by espeak as `ʒ`.
- **`z`: the model says it, but espeak's Finnish turns every *z* into *ts*** (*zoo* `tsˈoː`), so no respelling reaches
  it. A row needing `z` (*Arizona*, where *aritsona* is wrong, though some Finns say it) needs another way in: a row
  given in phonemes, or a respelling letter the loader turns into `z` after espeak. Per row only: in Finnish's own
  loanwords *ts* is right (*zoo* is *tsoo*, as in Ähtäri Zoo).

The plan, agreed 2026-12-21:

- **The table is in Finnish respelling**, as `data/fi_readings.tsv` is for abbreviations: `Chicago` *tšikago*. espeak's
  Finnish reads *tš*, *š* and *dž* as `tʃ`, `ʃ` and `dʒ`, so the respelling reaches the English sounds.
  - **The table may write *sh* and *zh* for *š* and *ž***, which a Finnish keyboard lacks; the loader converts them
    before espeak reads the respelling. espeak alone reads *sh* as `ʃ` only word-initially and after a consonant
    (*sheffiild*, *bursh*), and as *s* + *h* between vowels (*näshvil* `nˈæshvɪl`).
  - **The conversion applies to the table's respellings only, never to running text.** In a Finnish word *s* and *h*
    meet across a compound boundary (*kurssihinta*), and converting there would mispronounce it.
  - **Rows only where espeak goes wrong.** Boston, Dallas and Denver read correctly as written.
  - **Neither English G2P nor rules.** misaki's English lexicon has Chicago as *shikaago*, which is not the target. A
    rule like *ie* → *ii* would hit Finnish words (*tie*, *mies*).
- **The new code is the match with a case ending**: a name takes its ending directly, with no colon (*Chicagoon*,
  *Bostonissa*), so the name is matched at the start of a word, and espeak reads the ending.
- **The first block is the largest US and UK cities**, 88 of them, reviewed by the maintainer (2026-12-23): *nyy-joork*,
  *siättle*, *hjuuston*, *fiiniks*, *vošington* (or *wošington*: espeak reads *w* as *v*), *edinböörg*, *keimbridž*,
  *pittsböörg*, *haliwuud*, *njyykäsl* (*njyy*, less Finnish-ized than New York's *nyy*), and so on. A British name
  read unlike its spelling is approximated from the British reading: *lester*, *noritš*, *grenitš*, *worik*, *gloster*,
  *wuster*. Open: Gettysburg's
  respelling. People's names, brands and places beyond the US and UK can follow in the same table: Jakarta is
  *džakarta*.
  - **Country names**, from CLDR's Finnish names, reviewed by the maintainer (2026-12-23): most are Finnish words and
    read right; the rest want rows, mostly long vowels (*fäärsaaret*, *gröönlanti*, *martiniik*), *gui* as *gi*
    (*Guinea* *ginea*, a rule: the *u* only keeps the *g* hard, as in French and Spanish; Kotus's one *gui* lemma,
    *beguine*, agrees; *gue* has no such rule, *guerilla* being *gerilla* but *denguekuume* read as written), and a
    real `z` (*kazakstan*, *uzbekistan*, *ažerbaidžan*). Some keep a Finnish reading of the
    letters, *h* and all (*bhutan*, *lesotho*, *thaimaa*), as espeak already gives them.
  - **A *-ville* is read as written, with no silent end** (*džäksonville*, *näšville*, *luuisville*): a rule, not rows.
  - **The English *th* (`θ`) is kept in some names, by row**: espeak's Finnish reads *th* as *t* and *h*, so `θ`
    takes the same way past espeak as `z`. By ear (2026-12-23), the model says it: Bath needs it (*baath* loses its
    *h*), Portsmouth is better with it, and Plymouth is better as *plimöth*, read by espeak.
  - **`w` is not needed**: espeak reads a respelling's *w* as *v*, which sounds as natural (*haliwuud*, by ear).
- **Beyond places: IT and gaming vocabulary** (the maintainer's examples, 2026-12-21, for the table and for discussion):
  - **Already right**: *cache* as *kakhe* (*cachemissiltä*, *kakhemissiltä*: espeak's *ch* as *kh* is right here),
    *Linux* *linuks*, *Nintendo*, a Japanese name, as written.
  - **Rows**: *Windows* *windous* (now *vindovs*), *Mac* *mäk* and *macOS* *mäk-oo-äs* (now *mak*), *XBox* *äks-boks*
    (now *äks-bee-oks*), *PlayStation* *pleisteisson*, a Finnish word since 1995 (now read letter by letter), and
    *PlayStation 5 Pro* *pleisteisson viisi proo*; *iPhone* *aifoun*, as in English (now *ii phone*).
  - **Apple's lowercase *i* is *ai***, a rule rather than rows: a word of a lowercase *i* and then a capital (*iPhone*
    *aifoun*, *iMac* *aimäk*). No Finnish word is written so. The rest of the word is read as it would be alone, so
    *Mac* is *mäk* in both, and *Phone* needs a row of its own.
  - **An ending can change the stem**: *iMaciin* is *aimäkkiin* (the maintainer, 2026-12-21), where reading *mäk* and
    then the ending would give *mäkiin*. A loanword ending in a consonant inflects as *rock* does (*rokki*,
    *rokkiin*), with consonant gradation, so a row needs its stem as well as its reading, as `fi_readings.tsv`'s
    rows have, and the strong or the weak grade chosen by the ending: *aimäkin*, *aimäkkiä*, *aimäkkiin*, as
    *rokin*, *rokkia*, *rokkiin* (confirmed by the maintainer).
  - ***PS5 Pro* is *pee-äs viisi proo***, the abbreviation read as letters: espeak already reads *PS5* so, and *Pro*
    is the rule below.
  - ***Pro* is *proo***, with a long *o*, as a word of its own anywhere: in any product name, and in *pro gradu*
    (*proo gradu*). espeak's Finnish reads it short (`prˈo`). A word rather than a name, so a row matched as a
    whole word, with its case endings, not as the start of one (*profiili*).
  - **Tokens with a digit**, a different mechanism, nearer `fi_readings.tsv`'s reading and stem: *1UP-sienen* is
    *wan-ap -sienen*, as in English (now *yksi uu-pee*; *wan-up* is heard too, but English needs no special case);
    *1P* and *2P* are *ykköspelaaja* and *kakkospelaaja*, inflected (*1P:n vuoro*, *ykköspelaajan vuoro*; now
    *yksi pee:än*, the colon left in the phonemes).
- **A rule for *ch***, agreed 2026-12-23: espeak's Finnish reads every *ch* as *kh*, which is right for almost
  nothing. Checked against the 112 *ch* lemmas of Kotus's *Nykysuomen sanalista* (CC BY 4.0), each reviewed by the
  maintainer, and the 56 *ch* tokens of Common Voice's Finnish sentences. The rule gives the right *ch*; many words
  still want a row for their vowels (*chat* *tšät*, *sandwich* *sändwitš*, *franchising* *fräntšaising*, *zucchini*
  *zukkiini*, *Chile* *tšiile*), and seven are words the maintainer does not know (*abachi*, *chia*, *cherimoya*…):
  those stay with the rule.
  - ***tš* by default**, anywhere in a word: *chili*, *chips*, *ketchup*, *sandwich*, *nacho*, and names (*Chile*,
    *Chicago*, *Chávez*).
  - **By spelling**: *cch* → *kk* (*gnocchi*, *zucchini*), *chr* → *kr* (*Christer*), *sch* → *š* (*kitsch*,
    *schäfer*), *tech* → *tek* (*hi-tech* *haitek*).
  - **Rows for the rest**, most of them French with *š* (*chanson*, *charmi*, *chic*, *quiche*, *crème fraîche* *kreem
    freiš*, *château-* *šatoo-*), and *chianti*, *Machiavelli* with *k*, *sacher* *dzahher*, *chorizo* *khoridzo*
    (a real `z`, as in Arizona), *voucher* *vouššer*. A row taken from Kotus's list carries its attribution.
  - **German names borrow German's *ch***, `x` and `ç` (*Bach*, *Sacher*, *Kirchhoff*, *Heinrich*; the maintainer,
    2026-12-23), and *Sacher* takes the `z` route too. By ear: `x`, given as phonemes, is clearer than a respelled
    *h* (*Bach*); `ç` is not worth it, the respelled *h* serving (*Kirchhoff*, *Heinrich*) where `ç` after *r* grows a
    vowel (*kirihoffin*).
  - **The model loses a word-final *h***: it merges into a following *h* (*Heinrich Heine*, *hainrihaine*) and is
    dropped before anything else (*hainri böll*), by ear (2026-12-23). `x` for it keeps it with no pause; a comma
    keeps it with one; `ç` and a glottal stop do not. Of Kotus's lemmas, 36 end in *h*: 29 interjections (*huoh*,
    *pah*, *äh*), *ajatollah* and *mullah*, and five the *ch* and *sh* rules reach first. `x` suits the interjections
    as well as `h` does, by ear, so the rule is a word-final `h` → `x` everywhere, after espeak.
  - ***sacherkakkua* is stressed as if *zach HERKAKKUA***; `zˈahher kˌakːua` fixes it, by ear: Finnish `hh` for `x`,
    and *kakkua* as a word of its own at a secondary stress.
- **espeak turns a word-final *-burg* into *-burj*** (`gettysburg` → `ɡˈetːysburj`, `pitsburg` too), though not
  inflected (`gettysburgissa`) and not after a long vowel (*edinböörg*, *pittsböörg*). Gettysburg, read as written,
  needs a way around it: a respelling that avoids it, or a row given in phonemes.

## A test text long enough to be chunked

*Cluster: recipe · Cost: S · Gate: none · Filed: 2026-12-21*

The Finnish guide's test texts (`recipes/fi_FI/README.md`, *The test texts*) all fit one chunk: the longest, the Lorentz
sentence, is 390 phonemes of the model's 510. None tests the seam where the pipeline splits a long text, the end of
one chunk heard against the start of the next. A passage from a scientific full text, long enough to be split, would:
chosen, heard, and added to the guide with what it listens for.

## Measure spaCy's larger Finnish models, as an option

*Cluster: misaki · Cost: M · Gate: none · Filed: 2026-12-21*

Finnish number expansion takes the grammatical case from `fi_core_news_sm`'s parse, and heuristics work around where
it gets the case wrong. It also cannot tell *vuosi*, the past tense of *vuotaa*, from the noun "year" (*Putki vuosi
koko vuoden*; the `TODO` at `_YEAR_BEFORE_RE` in `misaki/fi.py`).

- **Measure `fi_core_news_md` and `fi_core_news_lg`** against `sm`, in the workbench's environment: Kokkoro's Finnish
  tests with each model swapped in, the cases `sm` is known to get wrong, the time to parse, and the memory each
  takes. Memory counts as much as speed: a TTS usually runs beside other models, and every GB it does not take is left
  for them (the maintainer, 2026-12-21).
- **`sm` with the heuristics stays the default.** If a larger model helps, it is optional, used when installed and
  never load-bearing.

## A demo page in the browser, through ONNX and kokoro.js

*Cluster: inference · Cost: M (export), S-M (page) · Gate: after 1.1 · Filed: 2026-12-21*

A page anyone can open to hear the voices speak Finnish, without installing a Python environment. `kokoro/kokoro.js`
(hexgrad's `kokoro-js`) runs Kokoro in the browser: the model through transformers.js from an ONNX repository
(`onnx-community/Kokoro-82M-v1.0-ONNX`), phonemization through the `phonemizer` npm package (espeak-ng compiled to
WebAssembly), hard-wired to English.

- **First, two checks**, before anything is built:
  - Export the Finnish model to ONNX (`kokoro/examples/export.py`). The export goes through `disable_complex=True`,
    which is `CustomSTFT`, the subject of the two xfailed tests (see *kokoro's CustomSTFT differs from
    torch.stft*).
  - Whether the `phonemizer` package's espeak-ng build has Finnish.
- **Then**: the ONNX model in that repository's layout on Hugging Face, a small fork of the JavaScript glue taking
  `fi`, and an `index.html`.
- **The page reads Finnish as espeak does**, without Kokkoro's normalizer or stress rules: numbers as espeak reads
  them, a primary stress on every word. It shows how the voices sound, not how Kokkoro reads, and says so.

## Numbers in Kokoro's other languages

*Cluster: misaki · Cost: L (about M per language) · Gate: after v1 · Filed: 2026-12-21*

Kokkoro writes numbers out in English, German, Finnish and Japanese; Kokoro's other languages read digits as upstream
does, by espeak-ng (Spanish, French, Italian, Brazilian Portuguese, Hindi) or misaki's own normalizer (Chinese). The
shared readers (`digits.py`, `units.py`, `chem.py`) take their words from the language, so the work per language is
mostly word tables and a few rules.

- **Measure first**: a probe sentence per feature (units, phone numbers, ranges, clock times, thousands, decimals,
  arXiv identifiers) through each language's G2P as it stands, to list what espeak already reads (Spanish already
  says "12 euros" and "9:30" as words) and what it does not.
- **The Romance languages as one group**: Spanish, French, Italian, Brazilian Portuguese.
  - Unit names, the range word, the decimal word, and digit words, from num2words.
  - Grammatical gender: each unit needs its gender in the table (*un kilómetro*, *una hora*, *veintiún kilómetros*),
    and num2words gives the masculine by default. Gender from a dictionary, not from memory.
  - French writes thousands with spaces, which the thousands reader already handles.
  - Clock times have conventions of their own (*y media*, *moins le quart*).
- **Hindi on its own**: lakh and crore grouping, and Devanagari digits beside Latin ones. See what espeak and
  num2words do first.
- **Chinese is probably done upstream**: misaki's `zh_normalization` comes from PaddleSpeech's text normalizer
  (dates, times, phone numbers, measures, percentages). Install the `zh` extra and test before building anything.
- **Judging the results**: the maintainer is not a listener for these languages. The written-out text is checked
  against num2words and the language's own rules, in tests; how it sounds, by a proxy (synthesize, transcribe with
  Whisper, compare with the text), labelled as one. A native speaker reviewing the pull request is the real check, so
  the README should say such reviews are welcome.

## Swedish

*Cluster: languages · Cost: L · Gate: a dataset with suitable terms; after v1 · Filed: 2026-12-21*

A Swedish model, by the Finnish recipe: espeak's Swedish for G2P, fine-tuned from Kokoro-82M on open data (Common
Voice has Swedish; its validated hours and the release's terms are not yet checked). The hard part is the pitch accent
(accent 1 against accent 2, *anden* "the duck" against *anden* "the spirit"), which espeak marks only roughly.

The fallback, if the accent will not come out right, is Finland Swedish (*finlandssvenska*, `sv-FI`), which has no
tonal word accent. It would be useful in its own right: Swedish is Finland's second official language.

## kokoro's CustomSTFT differs from torch.stft

*Cluster: kokoro · Cost: ? · Gate: none · Filed: 2026-12-19*

Two of kokoro's own tests fail, upstream as well as here, under torch 2.11 and 2.16 alike:
`test_stft_reconstruction` (CustomSTFT's output differs from `torch.stft` beyond `rtol=1e-3, atol=1e-3`) and
`test_different_window_sizes` (window sizes 1024 and 2048 return 15872 samples for 16000 in; 512 returns all
16000). CustomSTFT is the path Kokoro uses for ONNX export (`disable_complex=True`); ordinary inference uses
TorchSTFT. Both tests are marked `xfail(strict=True)`, so a fix shows as their passing. Whether the fault is in CustomSTFT or in the tests' tolerances
is not known.

## German: money with "Euro" spelled out

*Cluster: misaki · Cost: S · Gate: none · Filed: 2026-12-19*

misaki's German normalizer reads an amount as money only with the € sign: "1000,50 €" becomes *eintausend Euro und
fünfzig Cent*, but "3,50 Euro" becomes *drei Komma fünf null Euro* (measured 2026-12-19).

## German with Kokoro's own voices

*Cluster: languages · Cost: S to evaluate · Gate: none · Filed: 2026-12-19*

German has two voices, kikiri-tts's `df_victoria` and `dm_martin`, each a single-speaker model of its own. Finnish
works differently: one model speaks with every one of Kokoro's 54 voicepacks. Whether German can do the same is
untested, through either of two models: base Kokoro with espeak's German phonemes (no new model, but its acoustics were
learned from English), or kikiri-tts's German Stage 1 base with Kokoro's voicepacks (German acoustics, but Stage 1
only, its prosody not trained for German). A first look is a short listening set, a few voices through each model on
a few German sentences.

kikiri-tts's 51-speaker German base does not by itself give 51 voices: it ships one voicepack, Victoria's, and its
speakers exist only in its training data, a synthetic dataset.

## Declined

- **Telling a name in *-lle* from an allative by the rest of the text** (*Janelle* the name, or *Jane*'s allative, by
  which the text is about): the G2P is given a sentence at a time, as Raven sends them, since Kokoro speaks better so
  and the next sentence can be rendered while this one is spoken. (Declined 2026-12-23.)
- **Another mark in the phonemes for a Finnish comma** (`;`, ` — `, `…`), which the model runs through: by ear, none
  makes the difference (`samples/2026-12-23-kokkoro-comma-pause` in the workbench). `…` alone gave a pause, in the
  shortest sentence, and went wrong in a list (*Tuli… tuuli…*); in a long one the comma was the most natural. It is
  Kokoro's with short sentences, not the mark's. (Declined 2026-12-23.)
