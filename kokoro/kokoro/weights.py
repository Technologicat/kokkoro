"""Model weights and voicepacks in either format: safetensors, or the PyTorch pickles (`.pth`, `.pt`) that Kokoro and
kikiri-tts publish.

A model file holds the weights of KModel's five components (`bert`, `bert_encoder`, `predictor`, `text_encoder`,
`decoder`). A `.pth` stores them as one state dict per component; a safetensors file stores them flat, as
`component.parameter`, under the names KModel's modules use. A voicepack holds one tensor, the style vectors indexed by
phoneme count, stored in safetensors under the key `voice`.

Loading is strict: a tensor that the model expects and the file lacks, or that the file has and the model does not
know, is an error, so a mismatched checkpoint cannot load half-way and synthesize with layers left untrained.
"""

__all__ = ["COMPONENTS",
           "read_weights", "load_weights", "save_weights",
           "read_voice", "save_voice"]

import pathlib
from typing import Dict, Union

import torch
from safetensors.torch import load_file, save_file

COMPONENTS = ("bert", "bert_encoder", "predictor", "text_encoder", "decoder")

PathLike = Union[str, pathlib.Path]


def _is_safetensors(path: PathLike) -> bool:
    return pathlib.Path(path).suffix == ".safetensors"


def _canonical(name: str) -> str:
    # The `module.` prefix that DataParallel puts on every key it saves, however many wrappers there were; and weight
    # norm under PyTorch's newer parametrization names, which kikiri-tts's checkpoints use, where Kokoro's modules have
    # the older `weight_g` and `weight_v`.
    while name.startswith("module."):
        name = name.removeprefix("module.")
    return (name.replace("parametrizations.weight.original0", "weight_g")
                .replace("parametrizations.weight.original1", "weight_v"))


def read_weights(path: PathLike) -> Dict[str, Dict[str, torch.Tensor]]:
    """The weights in the model file `path`, as `{component: state_dict}`, under canonical names.

    `path` is a `.safetensors` file, or a PyTorch pickle as Kokoro and kikiri-tts publish them (read with
    `weights_only=True`, so a pickle cannot run code). Kokoro's and kikiri's names (the `module.` prefix, weight norm
    under either API's names) are normalized to the ones KModel's modules use.
    """
    if _is_safetensors(path):
        weights: Dict[str, Dict[str, torch.Tensor]] = {}
        for key, tensor in load_file(str(path)).items():
            component, _, name = key.partition(".")
            weights.setdefault(component, {})[name] = tensor
        return weights
    raw = torch.load(str(path), map_location="cpu", weights_only=True)
    return {component: {_canonical(name): tensor for name, tensor in tensors.items()}
            for component, tensors in raw.items()}


def load_weights(model: torch.nn.Module, path: PathLike) -> None:
    """Load the model file `path` into `model`, a KModel, strictly. See `read_weights` for the formats.

    The AdaIN instance norms' affine parameters, which neither Kokoro's files nor kikiri's carry, are filled with
    the identity (scale 1, shift 0), the value they are initialized to: what Kokoro has always run them at.

    Raises `ValueError` if the file's components are not KModel's, and `RuntimeError` (from PyTorch) if a
    component's tensors do not match its module's.
    """
    weights = read_weights(path)
    if set(weights) != set(COMPONENTS):
        raise ValueError(f"{path}: components {sorted(weights)}, expected {sorted(COMPONENTS)}")
    for component, tensors in weights.items():
        module = getattr(model, component)
        tensors = dict(tensors)
        for name, expected in module.state_dict().items():
            if name not in tensors and name.endswith((".norm.weight", ".norm.bias")):
                tensors[name] = torch.ones_like(expected) if name.endswith("weight") else torch.zeros_like(expected)
        module.load_state_dict(tensors, strict=True)


def save_weights(src: PathLike, dst: PathLike) -> None:
    """Write the model file `src`, in either format, to `dst` as safetensors, under canonical names."""
    flat = {f"{component}.{name}": tensor.contiguous()
            for component, tensors in read_weights(src).items()
            for name, tensor in tensors.items()}
    save_file(flat, str(dst))


def read_voice(path: PathLike) -> torch.Tensor:
    """The voicepack in `path`: a `.safetensors` file, or a PyTorch pickle as Kokoro publishes them."""
    if _is_safetensors(path):
        return load_file(str(path))["voice"]
    return torch.load(str(path), map_location="cpu", weights_only=True)


def save_voice(src: PathLike, dst: PathLike) -> None:
    """Write the voicepack `src`, in either format, to `dst` as safetensors."""
    save_file({"voice": read_voice(src).contiguous()}, str(dst))
