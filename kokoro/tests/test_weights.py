"""Model weights and voicepacks in safetensors and in PyTorch's pickles, on a small randomly initialized KModel, so
that nothing is downloaded."""

import pytest
import torch

from kokoro import KModel
from kokoro.weights import load_weights, read_voice, read_weights, save_voice, save_weights

# Kokoro-82M's config.json, with every size cut down.
CONFIG = {
    "vocab": {"a": 1, "b": 2, "c": 3},
    "n_token": 8, "hidden_dim": 16, "style_dim": 8, "n_layer": 1, "n_mels": 80, "max_dur": 10, "dropout": 0.2,
    "text_encoder_kernel_size": 5,
    "plbert": {"hidden_size": 16, "num_attention_heads": 2, "intermediate_size": 16, "max_position_embeddings": 32,
               "num_hidden_layers": 1, "dropout": 0.1},
    "istftnet": {"upsample_kernel_sizes": [20, 12], "upsample_rates": [10, 6], "gen_istft_hop_size": 5,
                 "gen_istft_n_fft": 20, "resblock_dilation_sizes": [[1, 3, 5]], "resblock_kernel_sizes": [3],
                 "upsample_initial_channel": 16},
}


def random_model(seed):
    """A KModel with random weights, differing from another seed's in every tensor, the AdaIN affines included (so
    that a test can see whether they were filled)."""
    torch.manual_seed(seed)
    with pytest.MonkeyPatch.context() as mp:  # KModel's constructor, without the loading at its end
        mp.setattr("kokoro.model.load_weights", lambda model, path: None)
        model = KModel(repo_id="test/none", config=CONFIG, model="unused")
    for p in model.parameters():
        torch.nn.init.normal_(p)
    return model


def state(model):
    return {k: v.clone() for k, v in model.state_dict().items()}


def as_kikiri_pth(model, path, *, drop_norm_affines=True):
    """Save `model` as kikiri-tts does: one state dict per component, each key under DataParallel's `module.`
    prefix and weight norm under PyTorch's parametrization names; and, as in both Kokoro's files and kikiri's,
    without the AdaIN instance norms' affine parameters."""
    def kikiri_name(name):
        return "module." + (name.replace("weight_g", "parametrizations.weight.original0")
                                .replace("weight_v", "parametrizations.weight.original1"))
    out = {}
    for component in ("bert", "bert_encoder", "predictor", "text_encoder", "decoder"):
        out[component] = {kikiri_name(k): v
                          for k, v in getattr(model, component).state_dict().items()
                          if not (drop_norm_affines and k.endswith((".norm.weight", ".norm.bias")))}
    torch.save(out, path)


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
