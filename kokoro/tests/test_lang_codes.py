"""How `KPipeline` resolves a language code: aliases in any case, a known code as given, an unknown one lowercased."""

import pytest

from kokoro import KPipeline


def resolved(lang_code):
    return KPipeline(lang_code=lang_code, model=False, repo_id="hexgrad/Kokoro-82M").lang_code


@pytest.mark.parametrize("given, expected", [
    ("fi", "F"), ("FI", "F"), ("F", "F"),        # Finnish's letter is uppercase, and stays so
    ("f", "f"), ("fr-fr", "f"), ("FR-FR", "f"),  # French's is lowercase
    ("a", "a"), ("A", "a"), ("en-us", "a"),      # an unknown uppercase letter still finds its lowercase code
])
def test_resolves(given, expected):
    assert resolved(given) == expected


def test_unknown_code_is_refused():
    with pytest.raises(AssertionError):
        resolved("xx")
