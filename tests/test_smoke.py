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


@pytest.mark.parametrize("lang_code, text, words", [("fi", "Hinta on 12 € tänään.", ["Hinta", "on", "12 €", "tänään", "."]),
                                                    ("d", "Das kostet 12 € heute.", ["Das", "kostet", "12 €", "heute", "."])])
def test_word_tokens(lang_code, text, words):
    pipeline = KPipeline(lang_code=lang_code, model=False, repo_id="hexgrad/Kokoro-82M")
    (result,) = pipeline(text)
    assert [t.text for t in result.tokens] == words


def test_a_language_without_tokens_still_yields_none():
    # Spanish goes straight through espeak, whose G2P returns no tokens: the pipeline chunks it by sentence.
    pipeline = KPipeline(lang_code="es", model=False, repo_id="hexgrad/Kokoro-82M")
    (result,) = pipeline("Buenos días, ¿cómo está?")
    assert result.phonemes and result.tokens is None


def test_long_finnish_text_is_chunked_at_sentence_ends_within_the_model_limit():
    sentence = "Tämä on pitkä lause, jossa on monta sanaa ja numero 1234 sekä yksikkö 5 km."
    pipeline = KPipeline(lang_code="fi", model=False, repo_id="hexgrad/Kokoro-82M")
    results = list(pipeline(" ".join([sentence] * 12)))
    assert len(results) > 1, "the text fits one chunk, so this cannot tell how it is chunked"
    for result in results:
        assert len(result.phonemes) <= 510
        assert result.graphemes.endswith("km."), result.graphemes[-30:]
