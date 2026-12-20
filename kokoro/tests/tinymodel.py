"""A small randomly initialized KModel and the files it saves to, for tests that must not download anything."""

import pytest
import torch

from kokoro import KModel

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
