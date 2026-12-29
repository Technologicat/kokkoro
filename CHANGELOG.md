# Changelog

## 1.2.1 (in progress)

- **Finnish says an acronym's case ending as the acronym is read**, whatever ending was written. Spelled letter by letter, *EU:iin*, inflected from *Euroopan unioniin*, is *ee-uuhun*, *HS:ssa* *hoo-ässässä*, and *EU:iinkin* *ee-uuhunkin*; read as a word, *NATO:on* is *natoon*. An acronym read as the words it stands for takes the written case on them, as before.

## 1.2.0 — *[Kahta'alta käytyämme](https://fi.wikisource.org/wiki/Kalevala_-_Ensimm%C3%A4inen_runo)* — 2026-12-23

- **`kokoro --download ja` also fetches unidic's dictionary**, which Japanese needs (about 770 MB), so that fetching everything ahead of time is one command for every language.
- **An accent: one language read with another's models**, as `KPipeline(lang_code="a", accent="fi")` or `kokoro -l a --accent F`: English with a Finnish accent.
- **Finnish reads names and loanwords as a Finn says them**, case endings and all, from a table: *Chicagosta* *tšikagosta*, *Route 66* *ruut kuusi kuusi*, *Leicesterissä* *lesterissä*.
  - US and UK cities, countries with foreign spellings, historical scientists and artists (*Shakespeare*, *Planck*), brands (*Google*, *YouTube*), loanwords with *ch* (*chanson*, *quiche*), IT and gaming words (*Windows*, *iPhone*, *PlayStation*).
  - The ending in the vowel harmony of the reading, and a stem's grade where it changes (*iMacia*: *aimäkkiä*).
  - Sounds no Finnish spelling reaches, given as phonemes: a voiced `z` (*Arizona*), `θ` (*Bath*), German's `x` (*Bach*).
- **Finnish reads foreign spellings as a Finn does**, where espeak read every *ch* as *kh*:
  - *ch* as *tš* (*chili*, *nacho*), with *sch*, *cch*, *tch*, *chr* and *tech* read as *š*, *kk*, *tš*, *kr* and *tek*.
  - *gui* as *gi* (*Guinea*), and an English place name's *-mouth* as *-möth* (*Bournemouth*).
- **Finnish keeps a word-final *h***, which the model dropped or ran into the next word (*Heinrich Böll*).
- **Finnish stresses the negation verb** (*en*, *ei*, …), which the model ran into the word after it.
- **Finnish geminates at word boundaries** (*rajageminaatio*): the next consonant is said long where Finnish says it so, which espeak did only after a few words.
  - After a connegative verb (*en usko sitä*: *uskos sitä*), a second person singular imperative (*tule tänne*), a nominal in *-e* such as *huone* (*huone kylmeni*: *huonekkylmeni*), and an adverb such as *tänne* or *lähelle*, from Kotus's word list.
  - After an allative (*menin rannalle kävellen*), but not after a first name in *-lle* (*Ville*, *Isabelle*), from DVV's list of names.
  - Before a clitic, the clitic's consonant doubled (*huonekin*: *huonekkin*).

## 1.1.0 — *[Kielelleni kerkiävät](https://fi.wikisource.org/wiki/Kalevala_-_Ensimm%C3%A4inen_runo)* — 2026-12-21

- **Finnish, German and Japanese yield word tokens**, with their phonemes and timestamps, as English does (`Result.tokens`).
  - A token is a word as written, or a stretch read out in words, such as `12 €` or `5 km:n`, with the phonemes of what is said for it.
  - Long Finnish, German and Japanese text is chunked as English is, at sentence ends within the model's limit.
  - In Japanese, `Result.graphemes` has spaces between words, a token's whitespace being that of its phonemes; each token's text is exact.
- **Japanese reads Latin words**, which reached the phonemes as Latin letters, in katakana: from a table of readings ("Python", the largest towns of Finland, Germany, Austria and Switzerland), a Japanese dictionary ("iPhone": アイフォーン, "NATO": ナトー), or the English pronunciation by e2k ("Raven": レーブン), else capitals spelled ("QFT"). The `ja` extra adds `e2k`.
- **German reads units in words**, which 1.0.0 claimed and left as symbols: "5 km" is *fünf Kilometer*, "9,81 m/s²" *neun Komma acht eins Meter pro Sekunde zum Quadrat*.
- **Japanese reads composite units and powers**, which it misread: "m²" is 平方メートル, "9.81m/s²" メートル毎秒毎秒, and "N·m" ニュートンメートル, where "N" alone was read as *normal*.
- **The litre's `L` is read**, as `l` was, in every language that reads units ("1.5L", "250 mL"); a lone `L` before a number stays a staircase letter ("Kotikatu 5 L 12").
- **German and Japanese read chemical formulas**, as English and Finnish do: "H2O" is *Ha zwei O*, and エイチツーオー, its counts in English as a Japanese study guide reads them (counts of ten and more by extension; a native speaker's correction is welcome).
- **English reads dates**, in each variant's order: "12/19/2026" is *December nineteenth, twenty twenty-six* in American English, "19/12/2026" *the nineteenth of December* in British.
- **German reads ISO dates** ("2026-12-19") as it reads "19.12.2026".
- **Finnish reads a price as it is said**: "12,50 €" is *kaksitoista euroa viisikymmentä senttiä*, where it was read as a decimal.
- **A Finnish year after any case of *vuosi*, singular or plural, is read as a year**, its thousand at a secondary stress (*vuodesta tˌuhat…*), as only *vuonna* had it; so is the second year of a pair (*vuosina 1990–1995*, *vuosien 1990 ja 1995*).
- **A sentence dash pauses**, in Finnish and German: a spaced en-dash or hyphen between words is read as the em-dash, where it was silent.
- **Japanese reads thousands written with spaces** ("25 000円") as one number, as English, German and Finnish do.
- **A Japanese particle before a number is said apart from it**: "気圧は1013hPa" ran *wa* into the number's reading, and one voice paused inside the number instead.

## 1.0.0 — *[Mieleni minun tekevi](https://en.wikipedia.org/wiki/Kalevala)* — 2026-12-21

First release. What it changes against Kokoro 0.9.4 and misaki 0.9.4, part by part, is in the README, under [What differs from upstream](https://github.com/Technologicat/kokkoro#what-differs-from-upstream).

- **Kokoro speaks Finnish**: a Finnish model fine-tuned from Kokoro-82M, with all 54 of Kokoro's voices, as `lang_code='fi'`.
- **And German**, with kikiri-tts's two voices, `df_victoria` and `dm_martin`.
- **One package, `kokkoro`, installs `kokoro` and `misaki` under their own names**, so that code written for Kokoro runs unchanged.
  - Python 3.11 to 3.15.
  - Replaces PyPI's `kokoro` and `misaki`; uninstall those first.
- **A voice keeps its name in every language**, and the pipeline loads the model that the language needs.
  - Every model and voicepack downloads from [Kokkoro-82M](https://huggingface.co/Technologicat/Kokkoro-82M) on Hugging Face, as safetensors.
  - `kokoro --download fi de en-us` fetches what languages need ahead of time.
- **Numbers, units and abbreviations are read aloud** in English, German and Finnish, and Japanese numbers with their counters.
  - In Finnish, in the case the sentence needs.
- **The training stack ships too**: StyleTTS 2 with fixes offered upstream, and kikiri-tts's German recipe.
