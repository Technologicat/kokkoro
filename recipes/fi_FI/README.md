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
- [What the training teaches](#what-the-training-teaches)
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
  - [The test texts](#the-test-texts)
- [Voices](#voices)

## What it makes

A Kokoro model file that speaks Finnish with Kokoro's own voices: every one of Kokoro's 54 voicepacks, unchanged. The
release, Kokkoro-82M's `fi/kokkoro-fi-v1_0.safetensors`, is this recipe's Stage 2 epoch 6, and
`fi/kokkoro-fi-v1_0-ep8.safetensors` its epoch 8, which two voices speak with.

The model starts from [kikiri-tts's German base](https://huggingface.co/kikiri-tts/kikiri-german-base-51speakers-synthetic),
a StyleTTS 2 Stage 1 checkpoint that is Kokoro-82M's weights with the decoder and text encoder trained on German. Its
PL-BERT and prosody predictor are Kokoro-82M's, unchanged.

## What the training teaches

Fine-tuning teaches the model Finnish, not the voices of the people in the data: how Finnish sounds are made, its
vowels and consonants and the length contrast that tells *tuli*, fire, from *tulli*, customs; and how Finnish is
spoken, its rhythm, pitch and stress. Who is speaking comes from the voicepack given at inference. So the speakers in
the training data need not be evenly represented, and in the release they are not (three LibriVox readers hold half of
each epoch), which turned out not to matter: `af_nova` trained this way still sounds like `af_nova`, speaking Finnish.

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

Kokkoro's [guidelines](../../README.md#guidelines) apply to anything trained with this recipe. The model speaks with
Kokoro's published voices.

## Choosing the speakers

Which speakers train the model is decided by ear, and kept in a table, `configs/training_speakers.ods`, with one row
per speaker: `source`, `speaker` (the dataset's own id), `gender`, `register`, `weight`, `hours`, `hours_basis`, and a
`note`. The recipe ships it empty. For the release, the maintainer listened and an AI agent did the rest; the same
split works for anyone, and the steps below are written so that an agent can follow them with its user.

The verdicts are the listener's. The agent makes the listening sets, records each verdict in the listener's own words
(a notes file per source), turns the verdicts into the table by the rules below, and shows the table back for a check.

1. **The candidates**, one clip each, as a listening set per source:
   - **Common Voice**: every speaker with at least five minutes of validated clips (`cv_listen.py`).
   - **VoxPopuli**: every speaker, by their clearest clip by a rough signal-to-noise estimate (`voxpopuli_extract.py`).
   - **LibriVox**: every reader, one excerpt **per book**, since style follows the book as well as the reader
     (`librivox_excerpts.py`).
2. **The listener says, for each clip**:
   - **Gender**, by ear. The datasets' labels are missing for some speakers and wrong for others, and VoxPopuli labels
     each clip rather than each speaker.
   - **Register**: natural, in between, or a loud oratory one.
   - **Anything wrong with the recording**: reverb, noise, pops, clipping, a chain that sounds too bright.
3. **The table**: a speaker goes in when its register is natural or in between, and nothing heard rules it out. The
   release had no loud oratory. `hours` is the speaker's hours after the clip filter (stage 2 below) for LibriVox and
   VoxPopuli, and Common Voice's validated hours, which `hours_basis` records.
4. **The weights**, once the training set exists (stage 5): `speaker_listen.py` makes a set of one clip per speaker at
   the set's common level, and the listener's verdicts become each speaker's `weight`:
   - **1.5**: great audio and a nice voice.
   - **0.5**: reverb, poor audio, or a loud oratory sample.
   - **1** otherwise.

   A weight says how much more or less of a speaker the mix (stage 6) holds than their hours alone would give.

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
- **Clips whose last word is cut off** are dropped. `edge_check.py` scores how well each clip's last word fits the
  audio, as a log-probability, and `clip_filter.py --last-word-logp -4.5` drops every clip scoring below −4.5. The
  cutoff was set by listening to VoxPopuli clips across the range of scores: every clip scoring below −7 had its last
  word cut off by the clip's end; between −4 and −7, one of the two heard; above −4, none.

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
  other speakers and makes a blind A/B set to hear it, and `configs/speaker_eq.json` lists it. Two of the release's
  speakers needed one.

### 6. The mix

How much of each speaker an epoch holds:

- **The genders get equal time.** Each epoch holds as many hours of women as of men: as many as the gender with fewer
  hours has in all. The other gender's clips are subsampled.
- **Within a gender, by temperature sampling**: speaker *i* gets the share
  *w<sub>i</sub> h<sub>i</sub><sup>α</sup>* / Σ *w<sub>j</sub> h<sub>j</sub><sup>α</sup>* of the gender's time, *h*
  being its hours and *w* its weight. With α = 1 each speaker gets time in proportion to their hours; below 1, the
  speakers with few hours get more than their proportion, and those with many get less.

`mix_table.py` prints the shares for several α; `mix_sample.py` draws the mix. The release: α = 0.7, no clip used more
than three times. That evens out the sources too: LibriVox's three readers hold 59% of the set's hours, but 50% of each
epoch's; Common Voice holds 21% of the hours, but 33% of each epoch's. 15.6 hours an epoch,
of the set's 26.0.

### 7. StyleTTS 2's lists

`styletts_lists.py` phonemizes the training text with espeak-ng's Finnish, a hyphenated word stressed as a compound,
and writes the training and validation lists (two clips per speaker held back). On text whose numbers are already
written out, as the training text's are, this is what Kokkoro's Finnish G2P writes. *(To be checked when the script
moves.)*

It also writes the **out-of-distribution (OOD) texts**, from `ood_texts.py`: Common Voice sentences that no clip of the
set reads. They are for Stage 2's joint training: on half its steps, the model speaks one of these sentences, which has
no recording of its own. A discriminator built on a speech model (WavLM) hears that synthesized speech and the training
set's real recordings, and gives each a verdict, real or fake; it learns to tell them apart, while the model learns to
make its speech pass as real. That teaches the model to
generalize: to speak text unlike its training sentences as well as it reproduces the recordings. The
release turned joint training off (below), so it did not use them; StyleTTS 2 still requires the file.

## Training

Two stages, from the German base, with Kokkoro's StyleTTS 2, whose fixes are listed in the
[README](../../README.md#what-differs-from-upstream); among them, the pitch extractor stays in eval mode, and the release
was trained with that fix.

- **Stage 1 learns to reproduce a recording from its text**: the text encoder and the aligner that matches text to
  sound, the decoder that makes the audio, and the style encoder that hears a voice in a clip.
- **Stage 2 learns to speak from text alone**: PL-BERT and the prosody predictor, which choose each sound's duration,
  pitch and energy, with the decoder and style encoder trained further.

kikiri-tts's German recipe divides Stage 2 in two in turn: epochs 1–3 as above, then **joint training** from epoch 4.

The scripts that run a stage, on the training machine:

- `train_start.sh` starts a stage, detached.
- `train_pause.sh` pauses it, saving a resume checkpoint.
- `train_resume.sh` continues it from that checkpoint.
- `stop_after_epoch.sh` stops a run after a given epoch.

The release's settings:

- **Stage 1**: 10 epochs at batch 4, from the German base (`configs/stage1.yml`).
- **Stage 2**: 8 epochs at batch 3, saving every epoch, **without joint training**. StyleTTS 2's joint training is its
  adversarial part: the waveform discriminators, and the speech-model discriminator that reads the OOD texts. It made
  the voices metallic or warbly every time it was tried, at several settings; without it the voices stayed clean, and
  Stage 2 trains on the reconstruction losses alone (mel spectrogram, speech-model features, duration, pitch, energy).
  - **`joint_epoch`** in the config is the Stage 2 epoch, counted from 0, from which joint training runs. The release
    sets it to 999, past any epoch the run reaches, so it never starts (`configs/stage2.yml`).
- **Learning rates** as kikiri-tts's German fine-tune: 1e-4, PL-BERT 1e-5. No diffusion model (`lambda_diff: 0`),
  Kokoro having none.

The release ran Stage 2 in parts. Epochs 1–3 ran first, as kikiri-tts runs them, ending where its joint training would
start. From epoch 3's checkpoint several setups were tried, joint training at several settings among them, some with
adversary configurations the code no longer has; saving every epoch and resuming made that cheap. The path without
joint training continued in parts, epochs 4, 5–7 and 8, with the same settings throughout. One run of eight epochs with
those settings is the same schedule.

## Choosing the epoch, and the model file

`styletts_to_kokoro.py` converts a Stage 2 checkpoint into a Kokoro model file. Which epoch to ship is decided by ear,
voice by voice: each voice reads the same test texts at each candidate epoch, and is heard for clarity, for a metallic
or warbly sound, and for pacing. The release takes epoch 6 for most voices, and epoch 8 for two; Kokkoro's voice
catalogue (`kokoro/kokoro/catalogue.py`) records which.

### The test texts

Three texts, each listening for something a Finnish model can get wrong:

- **Length**: *Tuuli tuli tulliin. Kansa, kanssa. Mutta muta hidasti matkaa.*
  - "Tuuli came to customs. The nation's people did, too. But the mud slowed the journey."
  - Finnish tells words apart by how long a sound is held:
    - a vowel: *tuli*, fire; *tuuli*, wind, and also a name;
    - a consonant: *tuli*; *tulliin*, to customs; *kansa*, a people; *kanssa*, with;
    - a stop, *tt*: *mutta*, but; *muta*, mud. Its length is a longer silence before the release, rather than a sound
      held longer.
  - A speaker who has not learned length, human or model, blurs the pairs: foreigners learning Finnish often say both
    *tuli* and *tulli* with one and a half *l*'s.
- **Sibilants**: *Essi meni missin kanssa kissaa etsimään.*
  - "Essi went looking for the cat with the beauty queen."
  - A long *ss* in nearly every word, beside the short *s* of *etsimään*.
  - The warble the release's epochs were chosen against shows on *s*, and on the vowel after it.
- **Long running speech**: *Koska yksikään koe ei havainnut liikettä eetterin läpi, Hendrik Lorentz alkoi vuodesta
  tuhatkahdeksansataayhdeksänkymmentäkaksi kehittää sähködynamiikan teoriaa, joka perustui liikkumattomaan
  eetteriin, fysikaaliseen pituuskontraktioon ja "paikalliseen aikaan", jossa Maxwellin yhtälöt säilyttävät
  muotonsa kaikissa inertiaalikoordinaatistoissa.*
  - The Finnish of a sentence from Wikipedia's
    [History of special relativity](https://en.wikipedia.org/wiki/History_of_special_relativity): "The failure of any
    experiment to detect motion through the aether led Hendrik Lorentz, starting in 1892, to develop a theory of
    electrodynamics based on an immobile luminiferous aether, physical length contraction, and a "local time" in which
    Maxwell's equations retain their form in all inertial frames of reference."
  - Prosody held across a long sentence, long compounds, foreign names.
  - Its year is written out, as the lab wrote it, so that the G2P's number rules stay out of what is heard. From
    digits (*vuodesta 1892*), Kokkoro reads the same words, but stresses each part of the numeral, and gives the
    thousand a secondary stress, as it does for any year.

**What the release was heard on**, for transparency, should it make a difference: these texts were settled after it.

- **An earlier length test**, *Tuli, tuuli, tulli. Muta, mutta. Kansa, kanssa. Tuuli tuli tulliin.*, in every
  comparison from Stage 2's first epochs to the release candidates.
- **The long sentence above**, in two.
- **An earlier sibilant test**, *Kissa ja missi menivät messuille Essin kanssa.* ("The cat and the beauty queen went
  to the fair with Essi."): all 54 of Kokoro's voices read it on the release candidate, each kept or dropped by ear.
- **Three sentences with *kanssa*** in them, heard for one voice's echo on that word: *Kävin torilla Essin kanssa, ja
  sitten menimme kotiin.*, *Lähdin isän kanssa kalaan aamulla.*, *Tulin kotiin ystäväni kanssa.*

## Voices

- **Kokoro's voices** need nothing done: their voicepacks load unchanged with the Finnish model, which inherits
  Kokoro-82M's style space by way of the German base.
- **A voicepack from clips**: `tools/extract_voicepack.py` (kikiri-tts's) runs the style encoders over a set of clips
  and averages them, within the [guidelines](#guidelines).
- **Blends**: a voicepack averaged over clips of several speakers of one gender (`blend_clips.py`) is a voice of no
  one in particular. The release tried them; they were warbly at every epoch heard, and none is shipped.
