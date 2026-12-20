"""The voice catalogue, and KPipeline choosing a model and a voicepack per voice through it; against a fake Hugging
Face hub of local files, so that nothing is downloaded."""

import json

import pytest
import torch

from kokoro import KPipeline, catalogue

from tinymodel import CONFIG, as_kikiri_pth, random_model, state


def test_finnish_voices():
    heart = catalogue.lookup("F", "af_heart")
    assert heart.repo_id == catalogue.KOKKORO_REPO
    assert heart.model == "fi/kokkoro-fi-v1_0.safetensors"
    assert heart.voice == "voices/af_heart.safetensors"
    for voice in ("am_echo", "am_michael"):
        assert catalogue.lookup("F", voice).model == "fi/kokkoro-fi-v1_0-ep8.safetensors"
    # Every Kokoro voice speaks Finnish.
    assert all(catalogue.lookup("F", voice) is not None for voice in catalogue.KOKORO_VOICES)
    assert catalogue.lookup("F", "af_nosuchvoice") is None


def test_german_voices_and_aliases():
    victoria = catalogue.lookup("d", "df_victoria")
    assert victoria.repo_id == "kikiri-tts/kikiri-german-victoria"
    assert catalogue.lookup("d", "kikiri-german-victoria") == victoria
    assert catalogue.lookup("d", "kikiri-german-martin") == catalogue.lookup("d", "dm_martin")
    assert catalogue.lookup("d", "af_heart") is None


def test_languages_the_catalogue_does_not_choose_for():
    assert catalogue.lookup("a", "af_heart") is None
    assert catalogue.lookup("j", "jf_alpha") is None


@pytest.fixture
def hub(tmp_path, monkeypatch):
    """A fake Hugging Face hub: every file a catalogue entry names, made locally, a model per file, each with its own
    random weights. Records each download; a file it does not have is an error."""
    files = {}
    config = tmp_path / "config.json"
    config.write_text(json.dumps(CONFIG))
    files[(catalogue.KOKORO_REPO, "config.json")] = config
    entries = {catalogue.lookup("F", v) for v in catalogue.KOKORO_VOICES}
    entries |= {catalogue.lookup("d", v) for v in ("df_victoria", "dm_martin")}
    states = {}
    for seed, key in enumerate(sorted({(e.repo_id, e.model) for e in entries})):
        model = random_model(seed)
        path = tmp_path / f"model{seed}.pth"
        as_kikiri_pth(model, path, drop_norm_affines=False)
        files[key] = path
        states[key] = state(model)
    for seed, entry in enumerate(sorted(entries, key=lambda e: e.voice)):
        path = tmp_path / f"voice{seed}.pt"
        torch.save(torch.full((4, 1, 8), float(seed)), path)
        files[(entry.repo_id, entry.voice)] = path
    # A voice the catalogue does not list, from the pipeline's own repository, as upstream Kokoro loads one.
    path = tmp_path / "xf_test.pt"
    torch.save(torch.zeros(4, 1, 8), path)
    files[(catalogue.KOKORO_REPO, "voices/xf_test.pt")] = path
    downloads = []

    def hf_hub_download(*, repo_id, filename):
        downloads.append((repo_id, filename))
        if (repo_id, filename) not in files:
            raise FileNotFoundError(f"not on the fake hub: {repo_id}/{filename}")
        return str(files[(repo_id, filename)])
    monkeypatch.setattr("kokoro.pipeline.hf_hub_download", hf_hub_download)
    return downloads, states


def same(model, expected):
    actual = state(model)
    return all(torch.equal(actual[k], v) for k, v in expected.items())


def test_a_pipeline_loads_its_default_voice_model_and_nothing_else(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, device="cpu")
    victoria = ("kikiri-tts/kikiri-german-victoria", "kikiri_german_victoria_ep10.pth")
    assert same(pipeline.model, states[victoria])
    assert set(downloads) == {(catalogue.KOKORO_REPO, "config.json"), victoria}


def test_each_voice_speaks_with_its_own_model(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, device="cpu")
    martin = pipeline.model_for("dm_martin")
    assert martin is not pipeline.model
    assert same(martin, states[("kikiri-tts/kikiri-german-martin", "kikiri_german_martin_ep10.pth")])
    # Loaded once, then kept; under its alias it is the same model.
    assert pipeline.model_for("kikiri-german-martin") is martin
    assert downloads.count(("kikiri-tts/kikiri-german-martin", "kikiri_german_martin_ep10.pth")) == 1
    # A blend of two voices with different models falls back to the pipeline's.
    assert pipeline.model_for("df_victoria,dm_martin") is pipeline.model


def test_finnish_voices_share_a_model_except_two(hub):
    _, states = hub
    pipeline = KPipeline(lang_code="fi", repo_id=catalogue.KOKORO_REPO, device="cpu")
    assert pipeline.model_for("af_heart") is pipeline.model
    assert pipeline.model_for("af_nova") is pipeline.model
    echo = pipeline.model_for("am_echo")
    assert echo is not pipeline.model
    assert pipeline.model_for("am_michael") is echo
    assert same(echo, states[(catalogue.KOKKORO_REPO, "fi/kokkoro-fi-v1_0-ep8.safetensors")])


def test_a_given_model_speaks_every_voice(hub):
    downloads, _ = hub
    model = random_model(99)
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, model=model)
    assert pipeline.model_for("dm_martin") is model
    assert downloads == []


def test_synthesis_uses_the_voices_model_and_voicepack(hub, monkeypatch):
    downloads, _ = hub
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, device="cpu")
    used = []
    monkeypatch.setattr(KPipeline, "infer", staticmethod(lambda model, ps, pack, speed: used.append((model, pack))))
    list(pipeline("Guten Tag.", voice="kikiri-german-martin"))
    assert used and all(model is pipeline.model_for("dm_martin") for model, _ in used)
    assert ("kikiri-tts/kikiri-german-martin", "voices/martin.pt") in downloads
    # An explicit model overrides the catalogue's.
    other = random_model(98)
    used.clear()
    list(pipeline("Guten Tag.", voice="dm_martin", model=other))
    assert used and all(model is other for model, _ in used)


def test_no_language_mismatch_warning_for_a_catalogue_voice(hub, monkeypatch):
    warnings = []
    monkeypatch.setattr("kokoro.pipeline.logger.warning", lambda message, *args, **kwargs: warnings.append(message))
    pipeline = KPipeline(lang_code="fi", repo_id=catalogue.KOKORO_REPO, device="cpu")
    pipeline.load_voice("xf_test")
    assert [w for w in warnings if "mismatch" in str(w)], \
        "a voice outside the catalogue did not warn either, so this fixture cannot show the catalogue's silence"
    warnings.clear()
    pipeline.load_voice("af_heart")
    assert not [w for w in warnings if "mismatch" in str(w)], warnings


def test_files_for_a_language():
    finnish = catalogue.files_for("fi")
    assert finnish == catalogue.files_for("F")
    assert (catalogue.KOKKORO_REPO, "fi/kokkoro-fi-v1_0.safetensors") in finnish
    assert (catalogue.KOKKORO_REPO, "fi/kokkoro-fi-v1_0-ep8.safetensors") in finnish
    assert len([f for f in finnish if f[1].startswith("voices/")]) == len(catalogue.KOKORO_VOICES)
    german = catalogue.files_for("de")
    assert {repo for repo, _ in german} == {
        catalogue.KOKORO_REPO, "kikiri-tts/kikiri-german-victoria", "kikiri-tts/kikiri-german-martin"}
    # A language the catalogue does not cover: Kokoro-82M's model, and the voices named for the language.
    japanese = catalogue.files_for("ja")
    assert (catalogue.KOKORO_REPO, "kokoro-v1_0.pth") in japanese
    assert {f for _, f in japanese if f.startswith("voices/")} == {
        f"voices/{v}.pt" for v in ("jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo")}
    with pytest.raises(ValueError):
        catalogue.files_for("xx")


def test_download_fetches_each_file_once(monkeypatch):
    fetched = []
    monkeypatch.setattr("kokoro.catalogue.hf_hub_download",
                        lambda *, repo_id, filename: fetched.append((repo_id, filename)) or f"/cache/{filename}")
    paths = catalogue.download(["de", "d"])  # the same language twice, under two names
    assert sorted(fetched) == catalogue.files_for("de")
    assert len(paths) == len(fetched)


def test_cli_download(monkeypatch, capsys):
    import sys
    from kokoro.__main__ import main
    monkeypatch.setattr("kokoro.catalogue.hf_hub_download", lambda *, repo_id, filename: f"/cache/{filename}")
    monkeypatch.setattr(sys, "argv", ["kokoro", "--download", "de"])
    main()
    assert "/cache/voices/martin.pt" in capsys.readouterr().out.split("\n")


def test_voices_for_a_language():
    assert catalogue.voices_for("fi") == list(catalogue.KOKORO_VOICES)
    assert catalogue.voices_for("de") == ["df_victoria", "dm_martin"]  # under their own names, not kikiri's
    assert catalogue.voices_for("ja") == ["jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"]
