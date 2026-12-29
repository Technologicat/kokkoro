# Kokkoro

Kokoro TTS, now also in Finnish and German

![100% Python](https://img.shields.io/github/languages/top/Technologicat/kokkoro)
![supported language versions](https://img.shields.io/pypi/pyversions/kokkoro)
![supported implementations](https://img.shields.io/pypi/implementation/kokkoro)
![CI status](https://img.shields.io/github/actions/workflow/status/Technologicat/kokkoro/ci.yml?branch=main)
[![codecov](https://codecov.io/gh/Technologicat/kokkoro/branch/main/graph/badge.svg)](https://codecov.io/gh/Technologicat/kokkoro)
![version on PyPI](https://img.shields.io/pypi/v/kokkoro)
![PyPI package format](https://img.shields.io/pypi/format/kokkoro)
![license](https://img.shields.io/pypi/l/kokkoro)
![open issues](https://img.shields.io/github/issues/Technologicat/kokkoro)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](http://makeapullrequest.com/)

**An Apache-licensed Finnish TTS with 54 voices**: [Kokoro](https://github.com/hexgrad/kokoro) speaking Finnish, as
well as English, German and Japanese. Kokoro is a small, fast text-to-speech model (82M parameters); Kokkoro adds a
Finnish model that speaks with all of Kokoro's voices, and German from [kikiri-tts](https://github.com/semidark/kikiri-tts).

**Text read as it is said**: numbers, units, dates and names, in all four languages, Japanese's reading reworked; and
word timestamps in all four, where Kokoro gives them in English only.

**This repository is the whole stack**: the inference code, the training code and its scripts, and the recipe that
trained the Finnish model, from the original dataset packages to the checkpoint. The checkpoint itself is on
Hugging Face, at [Technologicat/Kokkoro-82M](https://huggingface.co/Technologicat/Kokkoro-82M).

We use [semantic versioning](https://semver.org/).

For my stance on AI contributions, see the [collaboration guidelines](https://github.com/Technologicat/substrate-independent/blob/main/collaboration.md).

## Contents

- [Languages and voices](#languages-and-voices)
- [Installation](#installation)
- [Usage](#usage)
- [What is in the repository](#what-is-in-the-repository)
- [Training your own](#training-your-own)
- [What differs from upstream](#what-differs-from-upstream)
- [Reporting a misreading](#reporting-a-misreading)
- [Guidelines](#guidelines)
- [Etymology](#etymology)
- [Licence](#licence)
- [Acknowledgements](#acknowledgements)

## Languages and voices

- **Finnish** (`lang_code='fi'`): all 54 of Kokoro's voices, through a Finnish model fine-tuned from Kokoro. A voice
  keeps its name in every language: `af_heart` speaking Finnish is still Heart.
  - By ear, 35 of the voices are clean, 3 nearly so (`ef_dora`, `ff_siwis`, `hm_omega`), and 16 have slight
    artifacts, heard most on a long *s*. The list, with each voice's sample, is on the
    [model card](https://huggingface.co/Technologicat/Kokkoro-82M#the-finnish-voices).
- **German** (`lang_code='de'`): kikiri-tts's two voices, `df_victoria` and `dm_martin`, each a model of its own.
  kikiri-tts's names for them, `kikiri-german-victoria` and `kikiri-german-martin`, work too.
- **English, Japanese, and Kokoro's other languages** (Spanish, French, Hindi, Italian, Brazilian Portuguese, Mandarin
  Chinese): Kokoro's own model and voices, unchanged.

Korean and Vietnamese have G2P support (through misaki, see [Installation](#installation)) but no voices.

## Installation

```bash
pip install kokkoro
```

Python 3.11 to 3.15. English, German and Finnish need nothing more. For Kokoro's other languages, an extra:

```bash
pip install "kokkoro[ja]"   # Japanese; also zh (Mandarin Chinese), ko (Korean), vi (Vietnamese)
```

Japanese also needs unidic's dictionary, about 770 MB, which downloads on first use, or ahead of time with `kokoro
--download ja` (see [Usage](#usage)).

**Kokkoro replaces the `kokoro` and `misaki` packages.** It installs both, under their original names, so code written
for Kokoro runs unchanged; uninstall PyPI's `kokoro` and `misaki` first, if present. Their `__version__` is
Kokkoro's.

On first use, spaCy downloads its language model, and the model weights download from Hugging Face; to fetch the
weights all at once instead, see [Usage](#usage).

## Usage

As with Kokoro:

```python
from kokoro import KPipeline

pipeline = KPipeline(lang_code="a")  # American English
for result in pipeline("Hello there, how are you?", voice="af_heart"):
    audio = result.audio  # 24 kHz
```

For Finnish, `lang_code="fi"`, with any of Kokoro's voices. For German, `lang_code="de"`, with
`df_victoria` or `dm_martin`.

**Accents.** Kokoro speaks with an accent when a voice of another language reads the text: in an English pipeline,
`ff_siwis` speaks English with a French accent, `jf_alpha` with a Japanese one. Kokoro has one multilingual model, so
there the accent is the voice's, and the "Language mismatch" warning is expected.

Kokkoro adds accents from a language with a model of its own. Finnish speaks with a fine-tuned model, and
`KPipeline(lang_code="a", accent="fi")` reads English with it, in any of Kokoro's voices: it sounds recognizably like a
Finn speaking English. The phonemes are English's, from the English G2P, so the English is pronounced properly; the
accent is the model's. The Finnish models read English fast; `speed=0.9` in the call (`-s 0.9` in the CLI) sounds best,
and slower sounds artificial.

Models and voices download when they are first used. To fetch everything some languages can need in one go, say at
install time, rather than when a voice is first heard:

```bash
kokoro --download fi de en-us
```

or from Python, `kokoro.catalogue.download(["fi", "de", "en-us"])`. For Japanese (`ja`), that includes unidic's
dictionary.

The downloads go through `huggingface_hub`, which by default sends usage telemetry: the torch version in its request
headers, and `hf_xet`'s own telemetry for files stored with Xet. To switch it off, set
`HF_HUB_DISABLE_TELEMETRY=1` in the environment before `kokoro` is imported, since `huggingface_hub` reads it once,
at import. Kokkoro leaves that to the application using it.

## What is in the repository

| Folder | What it is | From |
|---|---|---|
| `kokoro/` | the inference package | [semidark/kokoro](https://github.com/semidark/kokoro), a fork of [hexgrad/kokoro](https://github.com/hexgrad/kokoro) |
| `misaki/` | the G2P (text to phonemes) package | [semidark/misaki](https://github.com/semidark/misaki), a fork of [hexgrad/misaki](https://github.com/hexgrad/misaki) |
| `StyleTTS2/` | the training code | [semidark/StyleTTS2](https://github.com/semidark/StyleTTS2), a fork of [yl4579/StyleTTS2](https://github.com/yl4579/StyleTTS2) |
| `recipes/de_DE/` | the German recipe | [kikiri-tts](https://github.com/semidark/kikiri-tts) |
| `recipes/fi_FI/` | the Finnish recipe *(to come)* | Kokkoro |
| `tools/` | tools for fine-tuning: voicepack extraction, inference tests, voice samples | kikiri-tts, Kokkoro |

Each vendored part was brought in with its history (`git subtree`), and carries its own licence file.

## Training your own

From a checkout, with [PDM](https://pdm-project.org/):

```bash
git clone https://github.com/Technologicat/kokkoro.git
cd kokkoro
pdm lock --python "==3.11.*"
pdm lock --python ">=3.12,<3.16,!=3.14.1" --append
pdm install -G recipes   # or: -G train
```

The two `pdm lock` lines take a couple of minutes. A PDM lock holds one version of each package for every Python it
covers, so the Pythons are locked in two parts:

- **3.11 apart from the rest**, because numpy 2.5 needs 3.12; one lock for both would hold numpy 2.4, which has no
  wheels for 3.15.
- **Without 3.14.1**, which torchvision excludes. A plain `pdm lock` has to cover it, finds no torchvision that
  installs there, and backtracks through every release for tens of minutes.

| Group | What it adds | Who needs it |
|---|---|---|
| `train` | the training code's dependencies, and UTMOSv2 (a predicted listener score) for measuring the result | anyone training, with their data already in StyleTTS2's list format |
| `recipes` | `train`, plus the data pipeline's: alignment, audio processing, speaker embeddings | anyone running a recipe from the dataset packages |

To fine-tune further from the Finnish model rather than train from the datasets, its training checkpoints are on
Hugging Face, in the model repository's `train/`: StyleTTS 2's networks, which `load_checkpoint` loads with
`load_only_params=True`.

The Finnish guide is [`recipes/fi_FI/README.md`](recipes/fi_FI/README.md): the stages from the dataset packages to
the model file, as the release was trained (its scripts are on their way from the workbench). kikiri-tts's own guide,
for German, is in
[`recipes/de_DE/docs/TRAINING_GUIDE.md`](https://github.com/Technologicat/kokkoro/blob/main/recipes/de_DE/docs/TRAINING_GUIDE.md).

## What differs from upstream

Every change to a vendored part, with the pull request offered upstream where there is one.

**StyleTTS2** (against [semidark/StyleTTS2](https://github.com/semidark/StyleTTS2)):

- Training pauses and resumes mid-epoch, on SIGTERM or Ctrl+C.
- With several speakers, the first joint training step no longer crashes ([#6](https://github.com/semidark/StyleTTS2/pull/6)).
- Joint training's parts switch on and off one at a time; Stage 2 checkpoints load their weights, which they silently
  did not ([#5](https://github.com/semidark/StyleTTS2/pull/5)), and can keep their predictor encoder ([#7](https://github.com/semidark/StyleTTS2/pull/7)).
- The pitch extractor stays in eval mode ([#8](https://github.com/semidark/StyleTTS2/pull/8)).
- Micro-batches: a batch trained in parts, cropped as the full batch would be, and looking like the full batch from
  outside ([#12](https://github.com/semidark/StyleTTS2/pull/12)).
- The spectral norms converge after every load.
- Autograd's anomaly detection is a config switch, off by default, with a cheaper check for a loss that is not finite
  in its place (offered in a comment on [#3](https://github.com/semidark/StyleTTS2/pull/3)).
- A decoder pass that nothing learns from runs without a graph: 26% less GPU memory at batch 12.
- Every checkpoint loads with `weights_only=True`.
- A checkpoint's network loads from safetensors too (`netfile.py`, which also writes one), for fine-tuning from it.
- A batch of one clip keeps its batch dimension (offered in a comment on [#4](https://github.com/semidark/StyleTTS2/pull/4)).
- Named parts of the decoder can be kept fixed.
- A step the SLM adversary skips still counts ([#11](https://github.com/semidark/StyleTTS2/pull/11)).
- The SLM adversary collects at least two clips, so joint training runs at a batch of two ([#13](https://github.com/semidark/StyleTTS2/pull/13)).

**kikiri-tts**: sorted into `recipes/de_DE/` and `tools/`, and its paths changed to match (its `NOTICE` lists each
move); the voicepack extractor loads safely and converges the spectral norms ([kikiri-tts#48](https://github.com/semidark/kikiri-tts/pull/48)).

**kokoro and misaki**: packaged together as Kokkoro, for Python 3.11 to 3.15; their `__version__` is Kokkoro's;
misaki's transformer-based English G2P and its Hebrew are dropped (their dependencies do not install on the newer
Pythons).

- **A voice catalogue** (`kokoro/catalogue.py`): a voice keeps its Kokoro name in every language, and the pipeline
  loads the model the catalogue gives it for the language: Finnish with Kokkoro's Finnish model, the German
  `df_victoria` and `dm_martin` (kikiri-tts's voices, also under kikiri's names) each with its own. A model is
  downloaded when a voice first needs it, and the "Language mismatch" warning is quiet for every voice in Finnish,
  and for German's two in German.
  - **Every model and voicepack comes from [Kokkoro-82M](https://huggingface.co/Technologicat/Kokkoro-82M)**, as
    safetensors, Kokoro's own languages from its mirror of Kokoro-82M. A pipeline given another repository
    (`repo_id='hexgrad/Kokoro-82M-v1.1-zh'`) loads from that repository, as upstream does.
  - **An accent from another language's model**: `KPipeline(lang_code='a', accent='fi')` reads English with the
    Finnish models, as `--accent F` does in the CLI. Kokoro's own accents, from a voice of another language, work as
    upstream.
- **Weights in safetensors as well as PyTorch's pickles**, model files and voicepacks alike (`kokoro/weights.py`,
  which also converts a `.pth` or `.pt` to safetensors). A model file now loads strictly, and kikiri-tts's files load
  too: Kokoro's loader fell back to skipping whatever tensor did not match, which would have left those layers
  untrained, and kikiri names its weights differently (weight norm under PyTorch's newer names).
- **Finnish**, as `lang_code='fi'`, by misaki's Finnish G2P (`misaki/fi.py`, its rules in the module's docstring):
  - **The language code** is `F` inside (`f` being French's). A code is lowercased only when it is not a known one,
    so `F` stays Finnish, and `'A'` still means American English.
  - **Written out before it is spoken**: numbers, dates, clock times, units and abbreviations, then phonemized with
    espeak-ng.
  - **Numbers in the case the sentence needs**, from spaCy's parse (`3 kaupassa`: *kolmessa kaupassa*):
    - A sign (`-5 °C`: *miinus viisi astetta*).
    - A decimal, in both of its parts (`-12,3 asteeseen`: *miinus kahteentoista pilkku kolmeen asteeseen*).
    - A measure before a noun, as its attribute (`5 A sulake`: *viiden ampeerin sulake*).
    - A clock time after *kello on* (`Kello on 9.30`: *yhdeksän kolmekymmentä*).
  - **Stressed as a native speaker stresses it**, where espeak gives every word a primary stress:
    - A hyphenated word as a compound (*ˈee-ˌuu*).
    - A unit after a number at a secondary stress (*kahdentoista kˌilometrin matka*).
    - Each part of a numeral with a stress of its own (*ˈyhdeksänsataa ˈyhdeksänkymmentä ˈseitsemän*).
    - A year's thousands part at a secondary one, after *vuosi* in any of its cases (*vuonna tˌuhat ˈyhdeksänsataa…*,
      *vuodesta*, *vuosina*), and in the second year of a pair (*vuosina 1990–1995*).
    - The negation verb at a primary one (*ˈen ˈusko*), which espeak leaves out.
  - **Boundary gemination** (*rajageminaatio*), the next consonant long after a connegative verb, a second person
    imperative, a nominal like *huone* (*huone kylmeni*: *huonekkylmeni*), an adverb like *tänne*, or an allative
    (*rannalle*), and before a clitic (*huonekkin*); the nominals and adverbs from Kotus's word list
    (`data/fi_gemination.tsv`), and the first names in *-lle*, which are not allatives, from DVV's
    (`data/fi_lle_names.tsv`).
  - **Names and loanwords as a Finn says them**, from a table (`data/fi_names.tsv`, and `data/fi_overrides.tsv` for
    sounds no spelling reaches): US and UK cities, countries, loanwords, IT and gaming words, with their case endings
    in the reading's vowel harmony (*Leicesterissä*: *lesterissä*).
  - **Foreign spellings as a Finn reads them**: *ch* as *tš* (*Chicago*), with *sch*, *cch*, *tch*, *chr* and *tech*
    apart; *gui* as *gi*; and a final *h* kept, as `x` (*Bach*).
  - **Company forms spelled, as said** (`Nokia Oyj:n`: *oo-yy-jiin*).
  - **Prices as said**, in the currency and its subunit (`12,50 €`: *kaksitoista euroa viisikymmentä senttiä*).
  - **Word tokens with timestamps**, as English has them (`Result.tokens`): a token is a word as written, or a
    stretch the normalizer rewrote (`12 €`), with the phonemes of what is said for it (`misaki/align.py`). The
    pipeline takes the token path for any G2P that returns tokens, and chunks Finnish as it chunks English, at
    sentence ends within the model's 510 phonemes. German has them too (`misaki/de.py`'s `DEG2P`), an override
    being the token of the words it covers.
- **Japanese**, by misaki's Japanese G2P (`misaki/ja.py`, and its tokenizer, `misaki/cutlet.py`):
  - **Punctuation** reaches the phonemes: 、。？！, and a comma pauses.
  - **Everyday readings**: 私 as *watashi* and 良い as *ii*, not *watakushi* and *yoi*.
  - **Word tokens with timestamps** (`Result.tokens`), as in Finnish and German: a number with its counter is one token
    as written (`12時15分`). A token's whitespace is that of its phonemes, Japanese text having none, so
    `Result.graphemes`, which the pipeline joins from the tokens' texts and whitespace, has spaces between words
    (`今日 は 12時15分 に …`); each token's own text is exact. Long text is chunked at 。 within the model's limit, where
    it was cut every 400 characters.
  - **A particle before a number stays a particle** ("気圧は1013hPa": *wa*, then the number): cutlet's dictionary
    lookup no longer joins it to the number's reading across the space the number reader puts there.
  - **Latin words read as Japanese reads them**, in katakana (`misaki/katakana.py`):
    - **From a table of readings** first (`misaki/data/ja_readings.tsv`): words that matter, and names that are not
      English, among them the largest towns of Finland, Germany, Austria and Switzerland ("Jyväskylä": ユヴァスキュラ,
      "München" and "Munich": ミュンヘン).
    - **From a Japanese dictionary**, UniDic's or pyopenjtalk's ("iPhone": アイフォーン, "NATO": ナトー); a word in
      lowercase that English knows goes to English first ("am", which a Japanese dictionary reads as AM).
    - **From its English pronunciation**, by [e2k](https://pypi.org/project/e2k/)'s model ("Raven": レーブン). A
      name from another language not in the table is read as if English (a Finnish or German name, say): the table is
      for those.
    - **Capitals that none of those knows are spelled** by their letters' names ("QFT": キューエフティー).
  - **Wave dashes after a kana**, however many ("うわあ〜〜〜"), as one long vowel.
  - **A number read with its counter**, through pyopenjtalk: "12時15分" is *jūni-ji jūgo-fun*, "12月1日"
    *jūni-gatsu tsuitachi*. Thousands commas, decimal points, units, ISO dates, clock times and phone numbers too, and
    a range between numbers as から ("3〜5人": *san kara go nin*).

And in how misaki reads numbers:

- **Thousands written with spaces** ("25 000", the SI style), including the narrow no-break space typography uses,
  are read as one number, in English, German, Finnish and Japanese.
- **Phone numbers are read digit by digit** ("040 123456", "+44 20 7946 0958", "555-123-4567"), by one reader that
  English, German and Finnish share. Ranges and dates ("1990-1995", "2026-12-19") are left alone.
- **Ranges are read with the language's word**: "12-15" is *twelve to fifteen* and *zwölf bis fünfzehn*. Time spans
  too: "12:30-13:00" is *twelve thirty to thirteen hundred*, and *zwölf Uhr dreißig bis dreizehn Uhr*.
- **English reads dates as they are spoken**, each variant in its own order: "12/19/2026" is *December nineteenth,
  twenty twenty-six* in American English, and "19/12/2026" *the nineteenth of December twenty twenty-six* in British.
  - **The order is the variant's**: American English writes the month first (12/19/2026, also with periods), British
    the day first, as most of the world does. So **"05/12/2026" is May 12 in American text and 5 December in
    British**, and Kokkoro reads it in the pipeline's variant: *May twelfth* with `en-us`, *the fifth of December*
    with `en-gb`. The text cannot tell them apart, so text written in the other variant's order is read as the wrong
    date. Where the first number cannot be a month (19/12/2026 in American text), it is the day, in either variant.
    ISO's 2026-12-19 is unambiguous, and read the same way in both; Finnish, German and Japanese read it too.
  - **Only with a four-digit year**: "19/12/26" and "12/19" are left alone, as likely scores or fractions.
- **English reads clock times as they are spoken**: "12:15" *twelve fifteen*, "9:05" *nine oh five*, "9:00" *nine
  o'clock*, "13:00" *thirteen hundred*.
- **Units are read in words** in English, German, Finnish and Japanese, through a parser the languages share.
  - **What it reads**: SI units with their prefixes, and composite units ("9.81 m/s²", *nine point eight one meters per
    second squared*); angles in any notation (degrees, minutes and seconds); temperatures (°C, °F, kelvins); imperial
    units, *mph* and *kph*, and feet and inches written with primes ("6'3\"": *six feet three inches*).
  - **A four-digit number before a unit is a quantity**, not a year ("1013 hPa": *one thousand thirteen
    hectopascals*).
  - **In German**, a unit's parts join as one word, as German compounds do ("30 N·m": *dreißig Newtonmeter*; "5
    kWh/m²": *fünf Kilowattstunden pro Quadratmeter*), and one is *ein* or *eine* by its gender ("1 h": *eine
    Stunde*).
  - **In Japanese**, each factor of a denominator comes after 毎, a length's square and cube take 平方 and 立方, and a
    counter is read with its number ("9.81m/s²": メートル毎秒毎秒; "3m²": 平方メートル; "3min": *sanpun*); a compass
    direction comes before the angle ("45° N": 北緯45度).
  - **A lone `L` after a number is read as litres**, except before another number, where it is a staircase
    (`Kotikatu 5 L 12`). Which of the two `Kotikatu 5 L` is, is left to the reader.
- **Compass directions after an angle**, and a comma between a latitude and its longitude: "60°10′N 24°56′E" is
  *sixty degrees ten arcminutes north, twenty-four degrees fifty-six arcminutes east*, and in Finnish *…pohjoista
  leveyttä, …itäistä pituutta*.
- **arXiv identifiers**, in every language Kokkoro reads numbers in, its year and month each as the language says a
  year: "2612.19433" is *twenty-six twelve dot one nine four three three*, *kaksi kuusi kaksitoista piste yksi yhdeksän
  neljä kolme kolme*, *sechsundzwanzig zwölf Punkt …*, *にじゅうろく じゅうに テン …*.
- **Chemical formulas**, in English, Finnish, German and Japanese, with their counts written as subscripts or as plain
  digits: "H₂O" is *aitch two oh*, in German *Ha zwei O*, in Japanese エイチツーオー, "C₈H₁₀N₄O₂" *see eight aitch ten en
  four oh two*; one without a count is recognized by its symbols ("NaCl": *än-aa see-äl*).
- **The sentence dash**, in Finnish and German, a spaced en-dash (*ajatusviiva*, *Gedankenstrich*) or a spaced
  hyphen between words, is written as the em-dash, which the model pauses at; espeak drops both.
- **German large numbers**: one of each is treated as singular ("eine Million", "eine Billion"), and the scale is
  German's long scale (Billiarde 10^15, Trillion 10^18).

## Reporting a misreading

Kokkoro goes the extra mile to get numbers, units and abbreviations right. It writes them out before it speaks them,
by hand-written rules, and a rule meets only the cases someone thought of. If it reads something wrong, please
[open an issue](https://github.com/Technologicat/kokkoro/issues), with:

- **the text as written**;
- **what Kokkoro said**: a recording, or the phonemes, from `pipeline.g2p(text)[0]`;
- **what a native speaker says**.

A missing or wrongly read Finnish abbreviation can also go straight into a table in `misaki/misaki/data/`, as a pull
request. Which one, you can tell by saying the abbreviation aloud:

- **You say its letters, or the abbreviation itself as a word** (`EU`: *ee-uu*; `NATO`: *nato*): `fi_readings.tsv`,
  its reading and the stem a case ending attaches to (`EU:n`: *ee-uun*).
- **You say the words it stands for** (`KD`: *kristillisdemokraatit*): `fi_expansions.tsv`, the words in every case,
  which real words need, inflecting irregularly.
  - Keep in mind that an expansion is global, and that abbreviations collide often. Reading `IT` as *ii-tee* is safe,
    as it reads the same whether the context is information technology or anti-aircraft defence (*ilmatorjunta*);
    expanding it to *informaatioteknologia* would break the other.

The tables are in alphabetical order; [`misaki/misaki/data/README.md`](https://github.com/Technologicat/kokkoro/blob/main/misaki/misaki/data/README.md) has the columns.

## Guidelines

No voice recognizable as a real person is made into a usable voice, or shipped. The Finnish model speaks with the
voices Kokoro published. The German voices are kikiri-tts's, published there.

## Etymology

*Kokkoro* is [one edit](https://en.wikipedia.org/wiki/Edit_distance) away from *Kokoro*. The doubled consonant is
Finnish's length contrast, the one that tells *tuli*, fire, from *tulli*, customs. Inside the name is *kokko*, the
bonfire of Finnish midsummer.

Kokoro and its G2P, misaki, are named after anime characters, as their documentation says. *Kokkoro* is an anime
character's name too, which keeps the family's convention.

## Licence

Kokkoro is under the [Apache License 2.0](https://github.com/Technologicat/kokkoro/blob/main/LICENSE); [`NOTICE`](https://github.com/Technologicat/kokkoro/blob/main/NOTICE) names every part's origin and licence. The
vendored parts keep their own licences, in their folders:

| Part | Licence |
|---|---|
| `kokoro/`, `misaki/` | Apache 2.0 |
| `recipes/de_DE/`, and the two scripts in `tools/` that come from it | Apache 2.0 (kikiri-tts, © 2026 semidark) |
| `StyleTTS2/` | MIT |

Model weights: Kokoro's are Apache 2.0, and so is the Finnish model.

## Acknowledgements

- [Kokoro](https://github.com/hexgrad/kokoro) and [misaki](https://github.com/hexgrad/misaki), by hexgrad.
- [kikiri-tts](https://github.com/semidark/kikiri-tts), by semidark: Kokoro fine-tuning for German, and the training
  setup Kokkoro builds on.
- StyleTTS 2: Yinghao Aaron Li, Cong Han, Vinay S. Raghavan, Gavin Mischler and Nima Mesgarani, *StyleTTS 2: Towards
  Human-Level Text-to-Speech through Style Diffusion and Adversarial Training with Large Speech Language Models*,
  NeurIPS 2023 ([arXiv:2306.07691](https://arxiv.org/abs/2306.07691)).
- The Finnish model is trained on [Common Voice](https://commonvoice.mozilla.org/) 27.0 (Finnish),
  [LibriVox](https://librivox.org/)'s Finnish recordings, and [VoxPopuli](https://github.com/facebookresearch/voxpopuli)
  (Finnish). *(Full credits in the model card.)*
