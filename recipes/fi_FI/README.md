# The Finnish recipe

How Kokkoro's Finnish model was trained, from the original dataset packages to the model file Kokkoro ships: to
reproduce it, or to train a Finnish voice of your own on other data.

**The scripts are on their way.** They are moving here from the maintainer's workbench, where the model was trained,
into `recipes/fi_FI/scripts/`, each with its paths made arguments and its settings put in `configs/`. Until they
arrive, this guide describes the procedure, and names each script as it will be here. Every script's docstring says
how to run it and what each of its settings is for; this guide says what the stages are, in what order, and what the
release used.

## Contents

- [What it makes](#what-it-makes)
- [What you need](#what-you-need)
- [The data](#the-data)
- [Guidelines](#guidelines)
- [Choosing the speakers](#choosing-the-speakers)
- [The stages](#the-stages)
  - [1. Pools of clips](#1-pools-of-clips)
  - [2. Checks and filtering](#2-checks-and-filtering)
  - [3. Trimming](#3-trimming)
  - [4. The training text](#4-the-training-text)
  - [5. The training set](#5-the-training-set)
  - [6. The mix](#6-the-mix)
  - [7. StyleTTS 2's lists](#7-styletts-2s-lists)
- [Training](#training)
- [Choosing the epoch, and the model file](#choosing-the-epoch-and-the-model-file)
- [Voices](#voices)

## What it makes

A Kokoro model file that speaks Finnish with Kokoro's own voices: every one of Kokoro's 54 voicepacks, unchanged. The
release, Kokkoro-82M's `fi/kokkoro-fi-v1_0.safetensors`, is this recipe's Stage 2 epoch 6, and
`fi/kokkoro-fi-v1_0-ep8.safetensors` its epoch 8, which two voices speak with.

The model starts from [kikiri-tts's German base](https://huggingface.co/kikiri-tts/kikiri-german-base-51speakers-synthetic),
a StyleTTS 2 Stage 1 checkpoint that is Kokoro-82M's weights with the decoder and text encoder trained on German. Its
PL-BERT and prosody predictor are Kokoro-82M's, unchanged.

## What you need

- **A GPU with 24 GB of memory.** The release was trained on an RTX 4090: Stage 1 at batch 4 (18.3 GB), Stage 2 at
  batch 3, on clips of at most 14 seconds. With less memory, shorten the clips or the batch; `fit_set.py`,
  `memory_fit.sh` and `train_bench.sh` measure what fits and how fast it runs. AMD GPUs work too, through ROCm
  (`train_launch.py` applies what each kind of GPU needs).
- **A checkout of Kokkoro**, with the `recipes` dependency group: `pdm install -G recipes`. Training runs from the
  checkout, Kokkoro's StyleTTS 2 being a folder of scripts rather than a package.
- **The datasets**, downloaded by you from their sources, under their terms (below). Nothing of them is redistributed
  here.
- **Disk**: tens of GB for the pools of clips, and 1–2 GB per saved checkpoint.

## The data

Three Finnish sources, each giving something the others do not:

- **[LibriVox](https://librivox.org/)'s Finnish recordings**: long, careful readings of books, aligned against the
  books' texts from [Project Gutenberg](https://www.gutenberg.org/). The release used 16 complete books and the Finnish
  pieces of 11 collections, downloaded on 2026-12-08 (`configs/librivox_books.json`). Public domain in the USA.
- **[VoxPopuli](https://github.com/facebookresearch/voxpopuli), Finnish** (`facebook/voxpopuli`, configuration `fi`):
  speeches in the European Parliament, mostly an oratory register. CC0; © European Union, 2009–2020 – Source:
  European Parliament.
- **[Common Voice](https://commonvoice.mozilla.org/) Scripted Speech, Finnish**: short read sentences, many speakers.
  CC0-1.0. The release used 27.0 (`cv-corpus-27.0-2026-09-11`); the recipe takes the release as a setting, since
  Mozilla withdraws each release when the next comes out. Its terms forbid attempting to determine the identity of its
  speakers and re-sharing the data, and from 28.0 on also using it "to clone or imitate any speaker's voice".

What the release's training set came to, after every stage below: 32 speakers (15 women, 17 men), 17,107 clips, 26.0
hours: LibriVox 3 readers and 15.3 h, VoxPopuli 13 speakers and 5.1 h, Common Voice 16 speakers and 5.5 h.

## Guidelines

Kokkoro's [guidelines](../../README.md#guidelines) apply to anything trained with this recipe: no voice recognizable as
a real person is made into a usable voice, or shipped. The model speaks with Kokoro's published voices. A voicepack made
from one training speaker's clips, a **speaker voicepack**, is made only to calibrate measurements (a ceiling to
compare the voices against), and is never shipped or published.

## Choosing the speakers

Which speakers train the model is decided by ear, and kept in a table, `configs/training_speakers.ods`, with one row
per speaker: `source`, `speaker` (the dataset's own id), `gender`, `register`, `weight`, `hours`, `hours_basis`, and a
`note`. The recipe ships it empty; fill it in for your data.

- **Find the candidates**, one clip each to listen to:
  - Common Voice: every speaker with at least five minutes of validated clips.
  - VoxPopuli: every speaker, by the clip that is clearest by a rough signal-to-noise estimate
    (`voxpopuli_extract.py`).
  - LibriVox: every reader, one clip **per book**: style follows the book as well as the reader.
- **Listen for**:
  - **Gender**, by ear: the datasets' labels are missing for some speakers and wrong for others, and VoxPopuli labels
    each clip, not each speaker.
  - **Register**: natural speech, reading aloud, or oratory. The release took speakers of a natural register or one
    in between, none of the loud oratory.
  - **Recording quality**: reverb, noise, pops, a chain that sounds too bright.
- **Weigh** each chosen speaker (`weight`): how much more or less of them the mix should hold than their hours alone
  would give. The release's weights were set by ear, from 0.5 to 1.5.

## The stages

From the dataset packages to StyleTTS 2's training lists. Each stage reads the previous stage's output; most are
resumable, keeping what they have already written.

### 1. Pools of clips

One pool per source, each a folder of WAVs with a `clips.tsv` naming each clip's speaker, recording and text:

- **LibriVox**: `librivox_fetch.sh` downloads the books (the 128 kbps originals, the 64 kbps copies where those fail).
  `librivox_align.py` cuts each book into clips at its pauses, aligned against its Gutenberg text by CTC segmentation
  ([Kürzinger et al. 2020](https://arxiv.org/abs/2007.09127)) over a Finnish wav2vec2 (`aligner.py`, the core the
  other aligning scripts share).
- **VoxPopuli**: `voxpopuli_candidates.py` extracts every clip of the chosen speakers. `split_sentences.py` splits
  clips longer than training can take at their sentences.
- **Common Voice**: `cv_pool.py` takes every validated clip of the chosen speakers.

### 2. Checks and filtering

`pool_checks.sh` runs the checks over a pool in order:

- **Two recognizers' error rates** against each clip's text: wav2vec2 (`clip_cer.py`) and Whisper
  (`clip_whisper_cer.py`).
- **An audit** (`clip_audit.py`): clipping, level, clicks at the edges, a start mid-word.
- **The filter** (`clip_filter.py`). A clip is kept when:
  - it lasts at least 1.5 s;
  - wav2vec2's character error is at most 30%;
  - Whisper's is at most 30%, unless Whisper's transcript has digits (Whisper writes numbers as digits, which the
    comparison counts as errors);
  - no clip of its recording is clipped (clipping comes from how a recording was made, so the whole recording goes);
  - its first 100 ms peak no more than a set level above its loudest speech, a click: 5 dB for VoxPopuli, 12 for
    LibriVox. Applied before trimming, since after it the first 100 ms already hold speech.

VoxPopuli needs two more steps, its transcripts being edited rather than verbatim:

- **Its text is chosen** (`text_referee.py`) between the official transcript and Whisper's, whichever is closer to what
  wav2vec2 heard; a tie keeps the official one.
- **Clips whose last word is cut off** are dropped (`edge_check.py`, then `clip_filter.py --last-word-logp -4.5`): every
  last word that fit the audio worse than −7 was cut off by the clip's end, half of those between −4 and −7, none above.

### 3. Trimming

`trim_to_text.py` trims each clip to the span of its own text, aligned against the clip: 0.15 s before the first letter
and 0.3 s after the last, never past the quietest point between the letter and the clip's edge, every cut faded.
Common Voice is trimmed at both edges (the silence around a sentence, and the click of a microphone switched on);
VoxPopuli at the start only, its end often holding speech its text leaves out.

### 4. The training text

The text each clip is phonemized from, as Kokkoro's Finnish G2P reads at inference:

- **Numbers in words** (`expand_numbers.py`), in the inflected form the speaker said: num2words writes the readings,
  spaCy's parse narrows the case, and a recognizer's hearing of the clip picks among what is left. At inference there is
  no recording, and the G2P's rules decide.
- **Abbreviations respelled** (`abbreviation_check.py`) from the table (`configs/abbreviations.ods`, drafted by
  `abbreviation_inventory.py`); a clip whose speaker read one otherwise is flagged.
- `training_text.py` writes each kept clip's text with both applied.

### 5. The training set

`training_set.py` writes every chosen speaker's clips, from all pools, as 24 kHz mono 16-bit WAVs:

- **At most 14 s** a clip: the longest that fits Stage 2 at batch 3 on 24 GB.
- **At one speech level**, −20 dB, by one gain per recording (a LibriVox section, a VoxPopuli sitting, a Common Voice
  clip), which evens out microphones while keeping the rise and fall between sentences of one reading; peaks kept below
  −1 dB full scale.
- **With a high shelf** for a speaker whose recording chain sounds too bright: `eq_match.py` fits the shelf against the
  other speakers and makes a blind A/B set to hear it, and `configs/speaker_eq.json` lists it. The release had two.

### 6. The mix

How much of each speaker an epoch holds, by temperature sampling within each gender: speaker *i* gets the share
*w<sub>i</sub> h<sub>i</sub><sup>α</sup>* / Σ *w<sub>j</sub> h<sub>j</sub><sup>α</sup>* of the gender's time, *h*
being its hours and *w* its weight, each gender the smaller gender's total. `mix_table.py` prints the shares for
several α; `mix_sample.py` draws the mix. The release: α = 0.7, no clip used more than three times; 15.6 hours an epoch,
of the set's 26.0.

### 7. StyleTTS 2's lists

`styletts_lists.py` phonemizes the training text with espeak-ng's Finnish, a hyphenated word stressed as a compound,
and writes the training and validation lists (two clips per speaker held back), and the out-of-distribution texts
Stage 2 reads (`ood_texts.py`: Common Voice sentences no clip of the set reads). On text whose numbers are already
written out, as the training text's are, this is what Kokkoro's Finnish G2P writes. *(To be checked when the script
moves.)*

## Training

Two stages, from the German base, with Kokkoro's StyleTTS 2, whose fixes are listed in the
[README](../../README.md#what-differs-from-upstream); among them, the pitch extractor stays in eval mode, and the release
was trained with that fix.
`train_start.sh` starts a stage detached, `train_pause.sh` pauses it with a resume checkpoint, `train_resume.sh`
continues it, and `stop_after_epoch.sh` stops a run after a given epoch.

- **Stage 1**: 10 epochs at batch 4, from the German base (`configs/stage1.yml`).
- **Stage 2**: 8 epochs at batch 3, saving every epoch, **without joint training** (`configs/stage2.yml`:
  `joint_epoch` past the last epoch). StyleTTS 2's joint training, with the speech-language-model adversary, made the
  voices metallic or warbly every time it was tried, at several settings; without it the voices stayed clean.
- **Learning rates** as kikiri-tts's German fine-tune: 1e-4, PL-BERT 1e-5. No diffusion model (`lambda_diff: 0`),
  Kokoro having none.

The release ran Stage 2 in resumed parts, epochs 1–3, 4, 5–7 and 8, with the same settings; one run of eight epochs is
the same schedule, though not bit for bit the same run.

## Choosing the epoch, and the model file

`styletts_to_kokoro.py` converts a Stage 2 checkpoint into a Kokoro model file. Which epoch to ship is decided by ear,
voice by voice: each voice reads the same test texts at each candidate epoch, and is heard for clarity, for a metallic
or warbly sound, and for pacing. The release takes epoch 6 for most voices, and epoch 8 for two; Kokkoro's voice catalogue (`kokoro/kokoro/catalogue.py`) records which.

## Voices

- **Kokoro's voices** need nothing done: their voicepacks load unchanged with the Finnish model, which inherits
  Kokoro-82M's style space by way of the German base.
- **A voicepack from clips**: `tools/extract_voicepack.py` (kikiri-tts's) runs the style encoders over a set of clips
  and averages them. Within the [guidelines](#guidelines): a voicepack of a training speaker is a speaker voicepack,
  for calibration only.
- **Blends**: a voicepack averaged over clips of several speakers of one gender (`blend_clips.py`) is a voice of no
  one in particular. The release tried them; they were warbly at every epoch heard, and none is shipped.
