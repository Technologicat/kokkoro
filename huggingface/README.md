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

**[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) speaking Finnish**, as well as English and German: the model
weights of [Kokkoro](https://github.com/Technologicat/kokkoro), which downloads them from here as a voice first needs
them.

- **Finnish**: all 54 of Kokoro's voices, through a Finnish model fine-tuned from Kokoro-82M. A voice keeps its name in
  every language: `af_heart` speaking Finnish is still Heart.
- **English, and Kokoro's other languages**: Kokoro-82M's own model and voices, mirrored here unchanged.
- **German**: kikiri-tts's two voices, `df_victoria` and `dm_martin`, each a model of its own, mirrored here.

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

Kokkoro reads Finnish numbers, dates, times, units and common abbreviations aloud, in the case the sentence needs.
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

The voices are Kokoro's own, which are synthetic. How each speaks Finnish, by ear:

- **Clean** (35): `af_alloy`, `af_aoede`, `af_heart`, `af_kore`, `af_nicole`, `af_nova`, `af_sarah`, `af_sky`,
  `am_echo`, `am_michael`, `am_onyx`, `am_santa`, `bf_isabella`, `bm_daniel`, `bm_fable`, `bm_george`, `bm_lewis`,
  `em_alex`, `hf_alpha`, `hf_beta`, `if_sara`, `im_nicola`, `jf_alpha`, `jf_gongitsune`, `jf_nezumi`, `jf_tebukuro`,
  `jm_kumo`, `pf_dora`, `zf_xiaoni`, `zf_xiaoxiao`, `zf_xiaoyi`, `zm_yunjian`, `zm_yunxi`, `zm_yunxia`,
  `zm_yunyang`. Some of them sound band-limited, like an old phone line.
- **Nearly clean** (3): `ef_dora`, `ff_siwis`, `hm_omega`.
- **With slight artifacts** (16), heard most on a long *s*: `af_bella`, `af_jessica`, `af_river`, `am_adam`, `am_eric`,
  `am_fenrir`, `am_liam`, `am_puck`, `bf_alice`, `bf_emma`, `bf_lily`, `em_santa`, `hm_psi`, `pm_alex`, `pm_santa`,
  `zf_xiaobei`.

## Training checkpoints

`train/` holds the networks of the two training checkpoints the Finnish files come from, as
[StyleTTS 2](https://github.com/yl4579/StyleTTS2) saves them at stage 2: every module, the discriminators included,
without the optimizer's state. Kokkoro's StyleTTS 2 loads them with `load_checkpoint(..., load_only_params=True)`, to
fine-tune from. To train a Finnish model of your own from the datasets instead, Kokkoro has the recipe.

## Training data

The Finnish model is trained on:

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
