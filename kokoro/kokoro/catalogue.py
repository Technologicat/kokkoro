"""Which model and voicepack each voice speaks with, per language.

A voice keeps its Kokoro name in every language: `af_heart` speaking Finnish is still Heart. What changes with the
language is the model: Finnish has models of its own, and each German voice is a model of its own. Kokoro's own
languages speak with Kokoro-82M's model, from Kokkoro's mirror of it. KPipeline looks a voice up here before loading
it; a voice the catalogue does not list loads as upstream Kokoro loads it, from the pipeline's `repo_id`.
"""

__all__ = ["Entry", "KOKORO_REPO", "KOKKORO_REPO", "KOKORO_VOICES", "ALIASES", "DEFAULT_VOICES",
           "canonical", "lookup", "default_entry",
           "voices_for", "files_for", "download"]

from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

from huggingface_hub import hf_hub_download
from loguru import logger

KOKORO_REPO = "hexgrad/Kokoro-82M"
KOKKORO_REPO = "Technologicat/Kokkoro-82M"

# Kokoro-82M's 54 voices. The first letter of a name is the voice's original language, the second its gender.
KOKORO_VOICES = (
    "af_alloy", "af_aoede", "af_bella", "af_heart", "af_jessica", "af_kore", "af_nicole", "af_nova", "af_river",
    "af_sarah", "af_sky", "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck",
    "am_santa", "bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis",
    "ef_dora", "em_alex", "em_santa", "ff_siwis", "hf_alpha", "hf_beta", "hm_omega", "hm_psi", "if_sara", "im_nicola",
    "jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo", "pf_dora", "pm_alex", "pm_santa",
    "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang",
)


@dataclass(frozen=True)
class Entry:
    """Where a voice's model and voicepack come from: files in Hugging Face repositories."""
    repo_id: str  # the repository holding the model and the voicepack
    model: str  # the model file, in `repo_id`
    voice: str  # the voicepack file, in `repo_id`
    config_repo_id: str = KOKKORO_REPO  # every model here has Kokoro-82M's architecture and vocabulary
    config: str = "config.json"


# Kokoro's voices speak Finnish with the Finnish model, except two, which spoke more cleanly with a later epoch of
# a sibling training run, by ear.
_FINNISH = "fi/kokkoro-fi-v1_0.safetensors"
_FINNISH_EP8 = "fi/kokkoro-fi-v1_0-ep8.safetensors"
_FINNISH_EP8_VOICES = {"am_echo", "am_michael"}

# Kokoro's own languages: Kokoro-82M v1.0's model and voicepacks, as mirrored in KOKKORO_REPO.
_KOKORO_MODEL = "kokoro/kokoro-v1_0.safetensors"

# kikiri-tts's German voices, each a single-speaker fine-tune with a model of its own, from Kokkoro's mirror of
# kikiri's repositories.
_GERMAN = {
    "df_victoria": Entry(KOKKORO_REPO, "de/kikiri-german-victoria-ep10.safetensors", "voices/df_victoria.safetensors"),
    "dm_martin": Entry(KOKKORO_REPO, "de/kikiri-german-martin-ep10.safetensors", "voices/dm_martin.safetensors"),
}

# Other names a voice is known by: kikiri's model names for its German voices.
ALIASES = {
    "kikiri-german-victoria": "df_victoria",
    "kikiri-german-martin": "dm_martin",
}

# The voice whose model a pipeline loads when it is created, for each language whose models the catalogue chooses per
# voice. Kokoro's own languages all speak with one model.
DEFAULT_VOICES = {
    "F": "af_heart",
    "d": "df_victoria",
}


def canonical(voice: str) -> str:
    """`voice` under the name the catalogue lists it by, resolving `ALIASES`."""
    return ALIASES.get(voice, voice)


def lookup(lang_code: str, voice: str, *, repo_id: str = KOKORO_REPO) -> Optional[Entry]:
    """Where `voice` speaking the language `lang_code` (a KPipeline language code, e.g. `'F'`) comes from, or `None`
    if the catalogue does not list that voice for that language.

    `repo_id` is the pipeline's. For Kokoro's own languages the catalogue stands in for Kokoro-82M only: with another
    repository (`hexgrad/Kokoro-82M-v1.1-zh`, say), the answer is `None`, and the voice loads from that repository.
    """
    voice = canonical(voice)
    if lang_code == "F" and voice in KOKORO_VOICES:
        model = _FINNISH_EP8 if voice in _FINNISH_EP8_VOICES else _FINNISH
        return Entry(KOKKORO_REPO, model, f"voices/{voice}.safetensors")
    if lang_code == "d":
        return _GERMAN.get(voice)
    if repo_id == KOKORO_REPO and voice in KOKORO_VOICES:
        return Entry(KOKKORO_REPO, _KOKORO_MODEL, f"voices/{voice}.safetensors")
    return None


def default_entry(lang_code: str, *, repo_id: str = KOKORO_REPO) -> Optional[Entry]:
    """The catalogue entry whose model a pipeline for the language `lang_code` (a KPipeline language code or an alias
    of one) loads when it is created, or `None` if the pipeline loads its model from `repo_id` (see `lookup`)."""
    code = _code(lang_code)
    return lookup(code, DEFAULT_VOICES.get(code, KOKORO_VOICES[0]), repo_id=repo_id)


def _code(lang_code: str) -> str:
    """`lang_code`, or the KPipeline language code it is an alias of, as KPipeline resolves one."""
    from .pipeline import ALIASES as LANG_ALIASES, LANG_CODES  # here, as the pipeline imports this module
    code = LANG_ALIASES.get(lang_code.lower(), lang_code)
    if code not in LANG_CODES:
        code = code.lower()
    if code not in LANG_CODES:
        raise ValueError(f"unknown language code {lang_code!r}")
    return code


def voices_for(lang_code: str) -> List[str]:
    """The voices of the language `lang_code` (a KPipeline language code or an alias of one): for a language whose
    models the catalogue chooses per voice, the ones it lists; for Kokoro's own languages, the voices whose names begin
    with the language's code."""
    code = _code(lang_code)
    if code in DEFAULT_VOICES:
        return [voice for voice in (*KOKORO_VOICES, *dict.fromkeys(ALIASES.values())) if lookup(code, voice) is not None]
    return [voice for voice in KOKORO_VOICES if voice.startswith(code)]


def files_for(lang_code: str) -> List[Tuple[str, str]]:
    """Every file that speaking the language `lang_code` can need, as `(repository, filename)`: the config, and the
    models and voicepacks of all its voices (see `voices_for`).

    `lang_code` is a KPipeline language code or an alias of one (`'F'`, `'fi'`, `'en-us'`).
    """
    code = _code(lang_code)
    default = default_entry(code)
    entries = [lookup(code, voice) for voice in voices_for(code)]
    files = {(default.config_repo_id, default.config), (default.repo_id, default.model)}
    files |= {(e.config_repo_id, e.config) for e in entries}
    files |= {(e.repo_id, e.model) for e in entries} | {(e.repo_id, e.voice) for e in entries}
    return sorted(files)


def download(lang_codes: Iterable[str]) -> List[str]:
    """Download every file the languages `lang_codes` can need (see `files_for`) into Hugging Face's cache, so that no
    voice has to wait for a download when it is first used, and, for Japanese, unidic's dictionary. Files already
    there are not downloaded again.

    Return the local paths: the files', and the dictionary's directory.
    """
    lang_codes = list(lang_codes)
    files = sorted({file for lang_code in lang_codes for file in files_for(lang_code)})
    paths = [hf_hub_download(repo_id=repo_id, filename=filename) for repo_id, filename in files]
    if "j" in {_code(lang_code) for lang_code in lang_codes}:
        maybe_dicdir = _unidic()
        if maybe_dicdir is not None:
            paths.append(maybe_dicdir)
    return paths


def _unidic() -> Optional[str]:
    """Download unidic's dictionary, about 770 MB, which Japanese's tagger needs, if it is not there yet; its directory,
    or None if the `ja` extra is not installed."""
    try:
        import unidic
        from misaki.cutlet import ensure_unidic
    except ImportError:
        logger.warning("Japanese needs the ja extra (pip install \"kokkoro[ja]\"); its dictionary was not downloaded.")
        return None
    ensure_unidic()
    return unidic.DICDIR
