# CLAUDE.md

Kokkoro: Kokoro TTS speaking Finnish, as well as English and German. One repository holds the whole stack, the
inference code, the training code and the recipes; the Finnish model's weights are on Hugging Face,
[Technologicat/Kokkoro-82M](https://huggingface.co/Technologicat/Kokkoro-82M). What it is and how to use it is in
`README.md`; this file is how to work on it.

## Layout

Four vendored parts side by side, each a `git subtree` with its full upstream history (remotes `upstream-kokoro`,
`upstream-misaki`, `upstream-StyleTTS2`, `upstream-kikiri-tts`, all `semidark/…`):

- `kokoro/`: the inference package, at `kokoro/kokoro/`.
- `misaki/`: the G2P package, at `misaki/misaki/`.
- `StyleTTS2/`: the training code, a folder of scripts rather than a package, with our patch stack as commits on top.
- `recipes/de_DE/`: kikiri-tts's German recipe, in kikiri's own layout. Its subtree prefix is gone (its two general
  scripts moved to `tools/`), so a later kikiri change is carried over by hand; its `NOTICE` maps the paths.

semidark's `kokoro` and `misaki` are forks of hexgrad's, ahead by kikiri's German work and behind by nothing as of
2026-12-21. The remotes `hexgrad-kokoro` and `hexgrad-misaki` are there to notice if that changes:
`git rev-list --count upstream-misaki/main..hexgrad-misaki/main` after a fetch. Remotes are local configuration, so a
fresh clone adds them by hand: `upstream-<part>` is `https://github.com/semidark/<part>.git` for `kokoro`, `misaki`,
`StyleTTS2` and `kikiri-tts`, and `hexgrad-<part>` is `https://github.com/hexgrad/<part>.git` for the first two.

Ours: `recipes/fi_FI/` (to build), `tools/`, `tests/`, `scripts/`, `huggingface/` (the model card and its `NOTICE`),
and modules inside the vendored packages:

- `kokoro/kokoro/`: `catalogue.py` (which model and voicepack each voice speaks with, per language), `weights.py`
  (safetensors, strict loading).
- `misaki/misaki/`: `fi.py`, `align.py`, `digits.py`, `units.py`, `chem.py`, and the Finnish tables in `data/`.
- `StyleTTS2/netfile.py`.

The wheel holds `kokoro` and `misaki`, installed under their upstream names so that code written for Kokoro runs
unchanged; their `__version__` is Kokkoro's.

## Style

- **The vendored parts keep their upstreams' style**; ruff and CI's pycodestyle step exclude them. Our modules
  inside them follow the house style: check those with `flake8 --config ~/.config/flake8 <files>`, since nothing in
  CI does. A flake8 complaint about an upstream line beside ours is upstream's, and stays.
- **Every change to a vendored part is listed in the README**, under *What differs from upstream*, with the pull
  request offered upstream where there is one.

## Environment

- `.venv/`, built by PDM (`pdm install`). The README has the lock recipe that does not stall (`pdm lock --python
  "==3.11.*"`, then `--append` for the rest).
- **`pdm.lock` is not tracked**: Kokkoro is a library. After a dependency edit, `pdm lock --update-reuse`.
- The `ja`, `zh`, `ko` and `vi` extras are installed locally only as needed; Hugging Face's CLI is `.venv/bin/hf`, from `huggingface_hub`, a runtime dependency.

## Tests and CI

- `python -m pytest`: Kokkoro's tests and the vendored packages' own (`testpaths`). Two of kokoro's are
  `xfail(strict=True)`, its CustomSTFT ones (see `TODO_DEFERRED.md`).
- **CI installs none of the language extras**, so a test must not build a Japanese, Chinese, Korean or Vietnamese
  pipeline; use a language that goes through espeak (Spanish, say). To check before pushing, block those imports
  and run the tests (the `ci-setup` skill has the recipe).
- **The docs are checked in CI**: `tests/test_docs.py` runs spiritlevel over every tracked Markdown file, links and
  tables of contents, `huggingface/README.md` included. Run it before pushing a Markdown change. A link to a file
  that lives only on Hugging Face (the card's samples) must be absolute.
- Two workflows, `CI` (lint, the test matrix, the training stack's install, and on a tag the build and publish) and
  `Coverage`. Watch with `ci-watch`, in the background.

## Releases

- **Tags are `vX.Y.Z`, annotated**, and a tag push publishes to PyPI (`publish` in `ci.yml`, trusted publishing).
  Tag the commit CI passed, by its hash, not `HEAD`.
- **Release names come from the Kalevala**, and pun on what the release did. 1.0.0 was *Mieleni minun tekevi*, its
  opening line. The changelog heading is `## X.Y.Z — *Title* — YYYY-MM-DD`; the GitHub release title
  `X.Y.Z — Title`.
- **The model repository is a release of its own.** Its files are built outside this repository and uploaded with
  `hf upload`; the card is `huggingface/README.md`, uploaded on its own when only it changes.
- **The mirror pins what was tested.** Kokoro's own languages load from Kokkoro-82M's copy of Kokoro-82M v1.0, so an
  upstream update is a decision, per language: Finnish learned to speak with v1.0's voicepacks.

## What is never published

- **This repository is public, and so is everything committed to it.** The datasets, the training runs and the
  listening work live in the maintainer's private workbench, a repository beside this one (`../finnish-voice-lab`),
  which has no public remote. Nothing here names its runs, its paths or the machines; a commit message describes the
  change, not the run that found it.
- **No training data is redistributed**, and no speaker of it is identified. A voicepack made from one real speaker
  is for calibration only and is never shipped: the voices Kokkoro ships are Kokoro's own, which are synthetic, and
  kikiri-tts's.
- **Moving the workbench's scripts here** (the recipe, the fine-tuning tools) passes them through that filter
  first: hard-coded paths become arguments, and the dataset release (Common Voice 27.0) becomes a config value.

## Listening is the maintainer's

Whether Finnish speech sounds right is judged by ear, by a native speaker. A change to how Finnish is read or
stressed is heard before it ships: the listening sets are made in the workbench, by scripts committed there. An
automatic measure (a transcription error rate, a predicted opinion score) is a proxy, and is labelled as one.

## Upstream

Fixes to the vendored parts go upstream as pull requests to `semidark/…` when small, one fix per PR, in upstream's
style, from a branch made in a worktree from upstream's head. The maintainer reviews the draft and the diff before
anything is posted. The body says what goes wrong, what the fix changes and how it was checked, carries the line
"The change is AI-authored (Claude Opus 5.5) and human-reviewed." naming the model that wrote it, and ends with the
joint footer `—*Technologicat & Claude Opus 5.5*`. No link to the Claude Code session.

## What is next

1. **Word tokens beyond English, as 1.1.0: Finnish, German, and Japanese if it is reasonable.** Word timestamps and
   per-word phonemes are what defines Kokoro (the maintainer, 2026-12-21); these three are the languages the
   maintainer can listen to. Only English yields per-word
   tokens today (`Result.tokens`, each with its text, phonemes and timestamps; the `lang_code in 'ab'` branch of `KPipeline.__call__`); every other language
   yields one phoneme string per chunk. Raven needs the tokens: lipsync takes their phonemes and times, and subtitle
   timing matches their text against the subtitle, and with word metadata requested Raven raises on a result
   without tokens. So `FIG2P` returns misaki `MToken`s, as English's G2P does, and Finnish takes the token path:
   - **A token's text is the word as written, its phonemes those of what is said**, English's convention: "12" is
     one token, with the phonemes of *kaksitoista*, and an abbreviation likewise.
   - **The pipeline's non-English branch discards what the G2P returns** (`ps, _ = self.g2p(chunk)`), so a language
     needs both its G2P and that branch fixed.
   - **Finnish and German** run our normalizer before espeak, so the text is word by word before it is phonemized.
     German's `DEG2P` returns no tokens yet.
   - **Japanese**: misaki's `pyopenjtalk` path builds tokens; the `cutlet` path Kokkoro uses has a `TODO` for them.
   - Spanish, French, Hindi, Italian and Brazilian Portuguese go straight through `EspeakG2P`; Chinese returns no
     tokens either. Later, if at all.
2. **The recipe.** The Finnish recipe, `recipes/fi_FI/`, and the workbench's fine-tuning tools as a package, with
   example configs and a manual for each. The plan, with the scripts sorted into recipe, tools and workbench-only, is
   in the workbench's `briefs/monorepo.md`; read it first.
