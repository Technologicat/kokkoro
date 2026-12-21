---
license: apache-2.0
language:
- fi
- en
- de
- es
- fr
- hi
- it
- pt
- ja
- zh
tags:
- text-to-speech
- kokoro
- styletts2
- finnish
pipeline_tag: text-to-speech
base_model: hexgrad/Kokoro-82M
---

# Kokkoro-82M

**An Apache-licensed Finnish TTS with 54 voices**: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) speaking
Finnish, as well as English and German. These are the model weights of [Kokkoro](https://github.com/Technologicat/kokkoro),
which downloads them from here as a voice first needs them.

- **Finnish**: all 54 of Kokoro's voices, through a Finnish model fine-tuned from Kokoro-82M. A voice keeps its name in
  every language: `af_heart` speaking Finnish is still Heart.
- **German**: kikiri-tts's two voices, `df_victoria` and `dm_martin`, each a model of its own, mirrored here.
- **English, and Kokoro's other languages**: Kokoro-82M's own model and voices, mirrored here unchanged.

Everything is in [safetensors](https://huggingface.co/docs/safetensors). The mirrored files are the originals
converted, tensor for tensor.

## Usage

```bash
pip install kokkoro
```

```python
from kokoro import KPipeline

pipeline = KPipeline(lang_code="fi")
for result in pipeline("Hyvää huomenta! Kello on 9.30.", voice="af_heart"):
    audio = result.audio  # 24 kHz
```

Kokkoro writes numbers out before they are spoken, in English, German, Finnish and Japanese: clock times, ranges,
phone numbers, units and chemical formulas among them, and counters in Japanese. In Finnish, dates and common
abbreviations too, and all of it in the case the sentence needs. In all four, it gives word tokens with timestamps
(`Result.tokens`), as Kokoro does in English.

The models and voices download when first used; to fetch everything some languages need in one go, say at install
time:

```bash
kokoro --download fi de en-us
```

## Files

| Folder | What | Size |
|---|---|---|
| `fi/` | The Finnish model, `kokkoro-fi-v1_0`; and its epoch 8 (`-ep8`), which `am_echo` and `am_michael` speak with, more cleanly by ear | 2 × 312 MB |
| `kokoro/` | Kokoro-82M v1.0's model, for English and Kokoro's other languages | 312 MB |
| `de/` | kikiri-tts's German models, victoria and martin | 2 × 312 MB |
| `voices/` | Kokoro's 54 voicepacks, and kikiri's two as `df_victoria` and `dm_martin` | 28 MB |
| `train/` | The Finnish model's training checkpoints, for fine-tuning further (below) | 2 × 0.7 GB |

Kokkoro fetches single files, so it never downloads `train/`. To download the repository whole without it:

```bash
hf download Technologicat/Kokkoro-82M --exclude "train/*"
```

## The Finnish voices

Heart and Echo, reading *Kello on 9.30. Mökille on 12 km:n matka, jonka pyörällä ajaa 40 min:ssa, ja perillä odottaa
3 l kuumaa teetä.* ("It is 9:30. It is 12 km to the cottage, a 40-minute ride by bike, and 3 l of hot tea awaits at the
other end."):

`af_heart` <audio controls src="https://huggingface.co/Technologicat/Kokkoro-82M/resolve/main/samples/af_heart.flac"></audio>

`am_echo` <audio controls src="https://huggingface.co/Technologicat/Kokkoro-82M/resolve/main/samples/am_echo.flac"></audio>

The voices are Kokoro's own, which are synthetic. How each speaks Finnish, by ear, with each voice linked to its
reading of the same text:

- **Clean** (35): [`af_alloy`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_alloy.flac),
  [`af_aoede`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_aoede.flac),
  [`af_heart`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_heart.flac),
  [`af_kore`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_kore.flac),
  [`af_nicole`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_nicole.flac),
  [`af_nova`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_nova.flac),
  [`af_sarah`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_sarah.flac),
  [`af_sky`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_sky.flac),
  [`am_echo`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_echo.flac),
  [`am_michael`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_michael.flac),
  [`am_onyx`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_onyx.flac),
  [`am_santa`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_santa.flac),
  [`bf_isabella`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bf_isabella.flac),
  [`bm_daniel`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bm_daniel.flac),
  [`bm_fable`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bm_fable.flac),
  [`bm_george`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bm_george.flac),
  [`bm_lewis`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bm_lewis.flac),
  [`em_alex`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/em_alex.flac),
  [`hf_alpha`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/hf_alpha.flac),
  [`hf_beta`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/hf_beta.flac),
  [`if_sara`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/if_sara.flac),
  [`im_nicola`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/im_nicola.flac),
  [`jf_alpha`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/jf_alpha.flac),
  [`jf_gongitsune`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/jf_gongitsune.flac),
  [`jf_nezumi`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/jf_nezumi.flac),
  [`jf_tebukuro`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/jf_tebukuro.flac),
  [`jm_kumo`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/jm_kumo.flac),
  [`pf_dora`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/pf_dora.flac),
  [`zf_xiaoni`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zf_xiaoni.flac),
  [`zf_xiaoxiao`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zf_xiaoxiao.flac),
  [`zf_xiaoyi`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zf_xiaoyi.flac),
  [`zm_yunjian`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zm_yunjian.flac),
  [`zm_yunxi`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zm_yunxi.flac),
  [`zm_yunxia`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zm_yunxia.flac),
  [`zm_yunyang`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zm_yunyang.flac). Some of them
  sound band-limited, like an old phone line.
- **Nearly clean** (3): [`ef_dora`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/ef_dora.flac),
  [`ff_siwis`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/ff_siwis.flac),
  [`hm_omega`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/hm_omega.flac).
- **With slight artifacts** (16), heard most on a long *s*:
  [`af_bella`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_bella.flac),
  [`af_jessica`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_jessica.flac),
  [`af_river`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/af_river.flac),
  [`am_adam`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_adam.flac),
  [`am_eric`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_eric.flac),
  [`am_fenrir`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_fenrir.flac),
  [`am_liam`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_liam.flac),
  [`am_puck`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/am_puck.flac),
  [`bf_alice`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bf_alice.flac),
  [`bf_emma`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bf_emma.flac),
  [`bf_lily`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/bf_lily.flac),
  [`em_santa`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/em_santa.flac),
  [`hm_psi`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/hm_psi.flac),
  [`pm_alex`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/pm_alex.flac),
  [`pm_santa`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/pm_santa.flac),
  [`zf_xiaobei`](https://huggingface.co/Technologicat/Kokkoro-82M/blob/main/samples/zf_xiaobei.flac).

## Training checkpoints

`train/` holds the networks of the two training checkpoints the Finnish files come from, as
[StyleTTS 2](https://github.com/yl4579/StyleTTS2) saves them at stage 2: every module, the discriminators included,
without the optimizer's state. Kokkoro's StyleTTS 2 loads them with `load_checkpoint(..., load_only_params=True)`, to
fine-tune from. To train a Finnish model of your own from the datasets instead, Kokkoro has the recipe.

## Training data

The Finnish model starts from [kikiri-tts's German base](https://huggingface.co/kikiri-tts/kikiri-german-base-51speakers-synthetic),
a StyleTTS 2 Stage 1 checkpoint that kikiri-tts built from Kokoro-82M's weights, so it is fine-tuned from Kokoro-82M by
way of German. It is trained on:

- **[Common Voice](https://commonvoice.mozilla.org/) Scripted Speech 27.0, Finnish** (`cv-corpus-27.0-2026-09-11`),
  CC0-1.0. Its terms forbid attempting to determine the identity of its speakers, and re-hosting or re-sharing it.
- **[LibriVox](https://librivox.org/)'s Finnish recordings**: 16 complete books and the Finnish pieces of 11
  collections, downloaded on 2026-12-08. LibriVox's recordings are in the public domain in the USA.
- **[VoxPopuli](https://github.com/facebookresearch/voxpopuli), Finnish** (`facebook/voxpopuli`, configuration `fi`),
  CC0. © European Union, 2009–2020 – Source: European Parliament.

None of the training data is redistributed here or in Kokkoro.

## Reporting a misreading

If Kokkoro reads a number, a unit or an abbreviation wrong, please
[report it](https://github.com/Technologicat/kokkoro#reporting-a-misreading).

## Licence

Apache License 2.0 (`LICENSE`), for the Finnish model and for the mirrored files alike; `NOTICE` names the sources.

## Acknowledgements

- [Kokoro](https://github.com/hexgrad/kokoro) and its model [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M),
  by hexgrad.
- [kikiri-tts](https://github.com/semidark/kikiri-tts), by semidark: Kokoro fine-tuning for German, and the training
  setup Kokkoro builds on; its German models are
  [kikiri-german-victoria](https://huggingface.co/kikiri-tts/kikiri-german-victoria) and
  [kikiri-german-martin](https://huggingface.co/kikiri-tts/kikiri-german-martin).
- StyleTTS 2: Yinghao Aaron Li, Cong Han, Vinay S. Raghavan, Gavin Mischler and Nima Mesgarani, *StyleTTS 2: Towards
  Human-Level Text-to-Speech through Style Diffusion and Adversarial Training with Large Speech Language Models*,
  NeurIPS 2023 ([arXiv:2306.07691](https://arxiv.org/abs/2306.07691)).
- The speakers of Common Voice, LibriVox and VoxPopuli.
