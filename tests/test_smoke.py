"""The installed packages work end to end, short of a model: they import, report Kokkoro's version, and turn text
into phonemes, German and Finnish through espeak, and English through misaki's G2P (whose spaCy model downloads on
first use)."""

from importlib.metadata import version

import pytest

import kokoro
import misaki
from kokoro import KPipeline


def test_version_is_kokkoros():
    assert kokoro.__version__ == misaki.__version__ == version("kokkoro")


@pytest.mark.parametrize("lang_code, text", [("d", "Guten Tag, wie geht es Ihnen?"),
                                             ("a", "Hello there, how are you?"),
                                             ("fi", "Hyvää päivää, mitä kuuluu?")])
def test_g2p(lang_code, text):
    pipeline = KPipeline(lang_code=lang_code, model=False, repo_id="hexgrad/Kokoro-82M")
    phonemes = [result.phonemes for result in pipeline(text)]
    assert phonemes and all(phonemes), f"no phonemes for lang_code={lang_code!r}"
