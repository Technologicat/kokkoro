"""Model weights and voicepacks in safetensors and in PyTorch's pickles, on a small randomly initialized KModel, so
that nothing is downloaded."""

import pytest
import torch

from kokoro import KModel
from kokoro.weights import load_weights, read_voice, read_weights, save_voice, save_weights

from tinymodel import CONFIG, as_kikiri_pth, random_model, state

def assert_same_except_norm_affines(a, b):
    differing = [k for k in a if not torch.equal(a[k], b[k])]
    assert differing and all(k.endswith((".norm.weight", ".norm.bias")) for k in differing), differing


def test_pth_in_kikiri_dialect_loads_strictly(tmp_path):
    source, target = random_model(0), random_model(1)
    path = tmp_path / "model.pth"
    as_kikiri_pth(source, path)
    assert any(not torch.equal(v, state(target)[k]) for k, v in state(source).items() if "norm" not in k), \
        "the two random models agree, so this fixture cannot show that anything was loaded"
    load_weights(target, path)
    loaded = state(target)
    # Everything the file carries arrived; the AdaIN affines, which it does not, are the identity.
    assert_same_except_norm_affines(state(source), loaded)
    for k, v in loaded.items():
        if k.endswith(".norm.weight"):
            assert torch.equal(v, torch.ones_like(v)), k
        elif k.endswith(".norm.bias"):
            assert torch.equal(v, torch.zeros_like(v)), k


def test_safetensors_round_trip(tmp_path):
    source = random_model(0)
    as_kikiri_pth(source, tmp_path / "model.pth", drop_norm_affines=False)
    save_weights(tmp_path / "model.pth", tmp_path / "model.safetensors")
    # The names are canonical in the safetensors file.
    names = [name for tensors in read_weights(tmp_path / "model.safetensors").values() for name in tensors]
    assert not any(name.startswith("module.") or "parametrizations" in name for name in names)
    target = random_model(1)
    load_weights(target, str(tmp_path / "model.safetensors"))  # a `str` path as well as a `Path`
    a, b = state(source), state(target)
    assert all(torch.equal(a[k], b[k]) for k in a)


def test_kmodel_loads_safetensors(tmp_path):
    source = random_model(0)
    as_kikiri_pth(source, tmp_path / "model.pth", drop_norm_affines=False)
    save_weights(tmp_path / "model.pth", tmp_path / "model.safetensors")
    model = KModel(repo_id="test/none", config=CONFIG, model=str(tmp_path / "model.safetensors"))
    a, b = state(source), state(model)
    assert all(torch.equal(a[k], b[k]) for k in a)


def test_a_missing_tensor_is_an_error(tmp_path):
    source = random_model(0)
    weights = read_weights_of(source)
    del weights["decoder"][next(k for k in weights["decoder"] if not k.endswith((".norm.weight", ".norm.bias")))]
    torch.save(weights, tmp_path / "model.pth")
    with pytest.raises(RuntimeError, match="Missing key"):
        load_weights(random_model(1), tmp_path / "model.pth")


def test_an_unknown_tensor_is_an_error(tmp_path):
    weights = read_weights_of(random_model(0))
    weights["decoder"]["no.such.weight"] = torch.zeros(1)
    torch.save(weights, tmp_path / "model.pth")
    with pytest.raises(RuntimeError, match="Unexpected key"):
        load_weights(random_model(1), tmp_path / "model.pth")


def test_wrong_components_are_an_error(tmp_path):
    weights = read_weights_of(random_model(0))
    del weights["bert"]
    torch.save(weights, tmp_path / "model.pth")
    with pytest.raises(ValueError, match="components"):
        load_weights(random_model(1), tmp_path / "model.pth")


def read_weights_of(model):
    return {component: dict(getattr(model, component).state_dict())
            for component in ("bert", "bert_encoder", "predictor", "text_encoder", "decoder")}


def test_voice_round_trip(tmp_path):
    torch.manual_seed(0)
    voice = torch.randn(510, 1, 256)
    torch.save(voice, tmp_path / "af_test.pt")
    save_voice(tmp_path / "af_test.pt", tmp_path / "af_test.safetensors")
    assert torch.equal(read_voice(tmp_path / "af_test.pt"), voice)
    assert torch.equal(read_voice(str(tmp_path / "af_test.safetensors")), voice)
