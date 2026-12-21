"""The voice catalogue, and KPipeline choosing a model and a voicepack per voice through it; against a fake Hugging
Face hub of local files, so that nothing is downloaded."""

import json

import pytest
import torch

from kokoro import KPipeline, catalogue

from tinymodel import CONFIG, as_kikiri_pth, random_model, state

OTHER_REPO = "hexgrad/Kokoro-82M-v1.1-zh"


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
    assert victoria.repo_id == catalogue.KOKKORO_REPO
    assert victoria.model == "de/kikiri-german-victoria-ep10.safetensors"
    assert catalogue.lookup("d", "kikiri-german-victoria") == victoria
    assert catalogue.lookup("d", "kikiri-german-martin") == catalogue.lookup("d", "dm_martin")
    assert catalogue.lookup("d", "af_heart") is None


def test_kokoros_own_languages_from_the_mirror():
    heart = catalogue.lookup("a", "af_heart")
    assert heart == catalogue.Entry(catalogue.KOKKORO_REPO, "kokoro/kokoro-v1_0.safetensors",
                                    "voices/af_heart.safetensors")
    # One model for all of Kokoro's languages, and the same voicepack whichever language a voice speaks.
    assert catalogue.lookup("j", "jf_alpha").model == heart.model
    assert catalogue.lookup("j", "af_heart") == heart
    assert catalogue.lookup("a", "af_nosuchvoice") is None


def test_another_repository_keeps_upstreams_path():
    zh = "hexgrad/Kokoro-82M-v1.1-zh"
    assert catalogue.lookup("z", "zf_xiaobei", repo_id=zh) is None
    assert catalogue.default_entry("z", repo_id=zh) is None
    assert catalogue.lookup("z", "zf_xiaobei") is not None, \
        "Kokoro-82M's own repository is not looked up either, so this fixture cannot show the other one's exclusion"
    # Finnish and German are Kokkoro's own, whatever the pipeline's repository.
    assert catalogue.lookup("F", "af_heart", repo_id=zh) == catalogue.lookup("F", "af_heart")
    assert catalogue.default_entry("de", repo_id=zh) == catalogue.lookup("d", "df_victoria")


@pytest.fixture
def hub(tmp_path, monkeypatch):
    """A fake Hugging Face hub: every file a catalogue entry names, made locally, a model per file, each with its own
    random weights. Records each download; a file it does not have is an error."""
    files = {}
    config = tmp_path / "config.json"
    config.write_text(json.dumps(CONFIG))
    files[(catalogue.KOKKORO_REPO, "config.json")] = config
    files[(catalogue.KOKORO_REPO, "config.json")] = config
    entries = {catalogue.lookup(code, v) for code in ("F", "a") for v in catalogue.KOKORO_VOICES}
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
    # A voice the catalogue does not list, from the pipeline's own repository, as upstream Kokoro loads one; and
    # another repository's model and voice, which the catalogue does not stand in for.
    path = tmp_path / "xf_test.pt"
    torch.save(torch.zeros(4, 1, 8), path)
    files[(catalogue.KOKORO_REPO, "voices/xf_test.pt")] = path
    other = random_model(97)
    path = tmp_path / "other.pth"
    as_kikiri_pth(other, path, drop_norm_affines=False)
    files[(OTHER_REPO, "config.json")] = config
    files[(OTHER_REPO, "kokoro-v1_1-zh.pth")] = path
    states[(OTHER_REPO, "kokoro-v1_1-zh.pth")] = state(other)
    path = tmp_path / "other_voice.pt"
    torch.save(torch.ones(4, 1, 8), path)
    files[(OTHER_REPO, "voices/zf_001.pt")] = path
    downloads = []

    def hf_hub_download(*, repo_id, filename):
        downloads.append((repo_id, filename))
        if (repo_id, filename) not in files:
            raise FileNotFoundError(f"not on the fake hub: {repo_id}/{filename}")
        return str(files[(repo_id, filename)])
    monkeypatch.setattr("kokoro.pipeline.hf_hub_download", hf_hub_download)
    monkeypatch.setattr("kokoro.model.hf_hub_download", hf_hub_download)
    return downloads, states


def same(model, expected):
    actual = state(model)
    return all(torch.equal(actual[k], v) for k, v in expected.items())


def test_a_pipeline_loads_its_default_voice_model_and_nothing_else(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, device="cpu")
    victoria = (catalogue.KOKKORO_REPO, "de/kikiri-german-victoria-ep10.safetensors")
    assert same(pipeline.model, states[victoria])
    assert set(downloads) == {(catalogue.KOKKORO_REPO, "config.json"), victoria}


def test_kokoros_languages_load_from_the_mirror(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu")
    kokoro = (catalogue.KOKKORO_REPO, "kokoro/kokoro-v1_0.safetensors")
    assert same(pipeline.model, states[kokoro])
    assert pipeline.model_for("ef_dora") is pipeline.model
    pipeline.load_voice("ef_dora")
    assert set(downloads) == {(catalogue.KOKKORO_REPO, "config.json"), kokoro,
                              (catalogue.KOKKORO_REPO, "voices/ef_dora.safetensors")}


def test_another_repository_loads_as_upstream(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="en-us", repo_id=OTHER_REPO, device="cpu")  # en-us: zh needs an extra
    assert same(pipeline.model, states[(OTHER_REPO, "kokoro-v1_1-zh.pth")])
    assert pipeline.model_for("zf_001") is pipeline.model
    pipeline.load_voice("zf_001")
    assert {repo for repo, _ in downloads} == {OTHER_REPO}, downloads


def test_each_voice_speaks_with_its_own_model(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="de", repo_id=catalogue.KOKORO_REPO, device="cpu")
    martin = pipeline.model_for("dm_martin")
    assert martin is not pipeline.model
    assert same(martin, states[(catalogue.KOKKORO_REPO, "de/kikiri-german-martin-ep10.safetensors")])
    # Loaded once, then kept; under its alias it is the same model.
    assert pipeline.model_for("kikiri-german-martin") is martin
    assert downloads.count((catalogue.KOKKORO_REPO, "de/kikiri-german-martin-ep10.safetensors")) == 1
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
    assert (catalogue.KOKKORO_REPO, "voices/dm_martin.safetensors") in downloads
    # An explicit model overrides the catalogue's.
    other = random_model(98)
    used.clear()
    list(pipeline("Guten Tag.", voice="dm_martin", model=other))
    assert used and all(model is other for model, _ in used)


def test_language_mismatch_warning_in_kokoros_languages(hub, monkeypatch):
    warnings = []
    monkeypatch.setattr("kokoro.pipeline.logger.warning", lambda message, *args, **kwargs: warnings.append(message))
    pipeline = KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu")
    pipeline.load_voice("ef_dora")
    assert not [w for w in warnings if "mismatch" in str(w)], warnings
    pipeline.load_voice("af_heart")
    assert [w for w in warnings if "mismatch" in str(w)], "an American voice in a Spanish pipeline did not warn"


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
    assert {repo for repo, _ in german} == {catalogue.KOKKORO_REPO}
    assert (catalogue.KOKKORO_REPO, "de/kikiri-german-martin-ep10.safetensors") in german
    # Kokoro's own languages: Kokoro-82M's model, and the voices named for the language, from the mirror.
    japanese = catalogue.files_for("ja")
    assert {repo for repo, _ in japanese} == {catalogue.KOKKORO_REPO}
    assert (catalogue.KOKKORO_REPO, "kokoro/kokoro-v1_0.safetensors") in japanese
    assert {f for _, f in japanese if f.startswith("voices/")} == {
        f"voices/{v}.safetensors" for v in ("jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo")}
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
    assert "/cache/voices/dm_martin.safetensors" in capsys.readouterr().out.split("\n")


def test_voices_for_a_language():
    assert catalogue.voices_for("fi") == list(catalogue.KOKORO_VOICES)
    assert catalogue.voices_for("de") == ["df_victoria", "dm_martin"]  # under their own names, not kikiri's
    assert catalogue.voices_for("ja") == ["jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"]


def test_download_fetches_unidics_dictionary_once_for_japanese(monkeypatch):
    fetched = []
    monkeypatch.setattr("kokoro.catalogue.hf_hub_download", lambda *, repo_id, filename: f"/cache/{filename}")
    monkeypatch.setattr("kokoro.catalogue._unidic", lambda: fetched.append("unidic") or "/unidic/dicdir")
    paths = catalogue.download(["ja", "j", "fi"])  # Japanese twice, under two names
    assert fetched == ["unidic"] and paths[-1] == "/unidic/dicdir"
    fetched.clear()
    catalogue.download(["fi", "de"])
    assert fetched == []


def test_download_without_the_ja_extra_goes_on(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "unidic", None)  # importing it raises ImportError, as when it is not installed
    assert catalogue._unidic() is None


def test_an_accent_speaks_with_that_languages_models(hub):
    downloads, states = hub
    pipeline = KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu", accent="fi")
    assert pipeline.lang_code == "e" and pipeline.accent == "F"
    finnish = (catalogue.KOKKORO_REPO, "fi/kokkoro-fi-v1_0.safetensors")
    assert same(pipeline.model, states[finnish])
    assert pipeline.model_for("af_heart") is pipeline.model
    assert same(pipeline.model_for("am_michael"), states[(catalogue.KOKKORO_REPO, "fi/kokkoro-fi-v1_0-ep8.safetensors")])
    assert (catalogue.KOKKORO_REPO, "kokoro/kokoro-v1_0.safetensors") not in downloads
    # German's voices, which only German's catalogue lists, load in another language's pipeline with a German accent.
    german = KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu", accent="de")
    assert same(german.model_for("dm_martin"), states[(catalogue.KOKKORO_REPO, "de/kikiri-german-martin-ep10.safetensors")])
    german.load_voice("dm_martin")
    assert (catalogue.KOKKORO_REPO, "voices/dm_martin.safetensors") in downloads


def test_no_language_mismatch_warning_for_the_accents_voices(hub, monkeypatch):
    warnings = []
    monkeypatch.setattr("kokoro.pipeline.logger.warning", lambda message, *args, **kwargs: warnings.append(message))
    plain = KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu")
    plain.load_voice("af_heart")
    assert [w for w in warnings if "mismatch" in str(w)], \
        "an American voice in a Spanish pipeline did not warn, so this fixture cannot show the accent's silence"
    warnings.clear()
    for accent in ("fi", "en-us"):
        KPipeline(lang_code="es", repo_id=catalogue.KOKORO_REPO, device="cpu", accent=accent).load_voice("af_heart")
    assert not [w for w in warnings if "mismatch" in str(w)], warnings


def test_cli_accent(monkeypatch, tmp_path):
    import sys
    from kokoro import __main__ as cli
    made = []

    class Pipeline:
        def __init__(self, *, lang_code, accent):
            made.append((lang_code, accent))

        def __call__(self, *args, **kwargs):
            return iter(())
    monkeypatch.setattr("kokoro.KPipeline", Pipeline)
    monkeypatch.setattr(sys, "argv", ["kokoro", "-l", "a", "--accent", "F", "-t", "Hello.", "-o", str(tmp_path / "x.wav")])
    cli.main()
    assert made == [("a", "F")]
