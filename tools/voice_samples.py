#!/usr/bin/env python3
"""Voice samples: every voice of a language reading one text, for a model card or a listening comparison.

From the repository's root, with the `train` dependency group installed (for `soundfile`):

    python tools/voice_samples.py OUTDIR --lang fi
    python tools/voice_samples.py OUTDIR --lang fi --local path/to/Kokkoro-82M --voices af_heart af_nova
    python tools/voice_samples.py OUTDIR --lang de --text "Guten Morgen."

Each voice speaks with the model Kokkoro's voice catalogue gives it: by default downloaded from Hugging Face; with
`--local DIR`, from a folder laid out as the model repository is (`config.json`, `fi/…`, `voices/…`), which is how a
new or retrained model is sampled before it is published. Writes `OUTDIR/<voice>.flac` (or `.wav`) per voice, and
`OUTDIR/index.tsv`, a row per clip: its file, the voice and the text.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile

# Prefer the repository's kokoro over any pip-installed kokoro package
_repo_root = Path(__file__).resolve().parents[1]
_kokoro_package = _repo_root / "kokoro"
if _kokoro_package.exists() and str(_kokoro_package) not in sys.path:
    sys.path.insert(0, str(_kokoro_package))

from kokoro import KModel, KPipeline, catalogue  # noqa: E402 -- after the path it is found on

SAMPLE_RATE = 24000

# A demo text per language, read by default. Each shows off what the language's model must get right, and fits the
# culture behind the language: the Finnish one goes to a summer cottage, a mökki. Its numbers are given as digits, with
# units, and come out in the case the sentence needs (yhdeksän kolmekymmentä, kahdentoista kilometrin,
# neljässäkymmenessä minuutissa, kolme litraa), among long consonants and vowels (mökille, pyörällä, odottaa, kuumaa,
# teetä).
DEMO_TEXTS = {
    "F": "Kello on 9.30. Mökille on 12 km:n matka, jonka pyörällä ajaa 40 min:ssa, ja perillä odottaa 3 l kuumaa teetä.",
}


def main(outdir, *, lang, text=None, voices=None, local=None, audio_format="flac", device="cpu"):
    """Write every voice in `voices` (default: all of the language's) reading `text` (default: its demo text)."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    probe = KPipeline(lang_code=lang, repo_id=catalogue.KOKORO_REPO, model=False)  # resolves the language code
    lang = probe.lang_code
    text = text or DEMO_TEXTS.get(lang)
    if not text:
        sys.exit(f"no demo text for language {lang!r}: give one with --text")
    voices = voices or catalogue.voices_for(lang)
    if local is None:
        pipeline = KPipeline(lang_code=lang, repo_id=catalogue.KOKORO_REPO, device=device)
        speakers = {voice: (pipeline, voice) for voice in voices}
    else:
        local = Path(local)
        pipelines, speakers = {}, {}
        for voice in voices:
            entry = catalogue.lookup(lang, voice)
            if entry is None:
                sys.exit(f"--local: the catalogue lists no model for {voice!r} in language {lang!r}")
            if entry.model not in pipelines:
                model = KModel(repo_id=entry.repo_id, config=str(local / "config.json"), model=str(local / entry.model))
                pipelines[entry.model] = KPipeline(lang_code=lang, repo_id=entry.repo_id, model=model.to(device).eval())
            speakers[voice] = (pipelines[entry.model], str(local / entry.voice))
    with open(outdir / "index.tsv", "w", encoding="utf-8") as index:
        index.write("file\tvoice\ttext\n")
        for voice, (pipeline, pack) in speakers.items():
            audio = np.concatenate([r.audio.cpu().numpy() for r in pipeline(text, voice=pack)])
            name = f"{voice}.{audio_format}"
            soundfile.write(outdir / name, audio, SAMPLE_RATE)
            index.write(f"{name}\t{voice}\t{text}\n")
            print(f"{name}  {len(audio) / SAMPLE_RATE:.2f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("outdir")
    ap.add_argument("--lang", required=True, help="language code, e.g. fi, de, en-us")
    ap.add_argument("--text", help="the text to read (default: the language's demo text)")
    ap.add_argument("--voices", nargs="+", help="the voices (default: all of the language's)")
    ap.add_argument("--local", metavar="DIR", help="read the models and voicepacks from DIR, laid out as the model "
                                                   "repository, instead of downloading them")
    ap.add_argument("--format", dest="audio_format", choices=("flac", "wav"), default="flac")
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    main(args.outdir, lang=args.lang, text=args.text, voices=args.voices, local=args.local,
         audio_format=args.audio_format, device=args.device)
