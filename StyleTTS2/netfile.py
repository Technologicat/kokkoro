"""A StyleTTS 2 training checkpoint's network, in safetensors.

A training checkpoint (`epoch_2nd_*.pth`) holds the network (`net`, one state dict per module: `bert`, `decoder`,
`mpd`, and so on), the optimizer's state, and the epoch and iteration it was saved at. The safetensors form holds the
network alone, flat, each tensor under `<module>.<name as saved>`, and the epoch and iteration in its metadata. That is
what fine-tuning on new data needs, which starts its optimizer afresh (`load_only_params`); resuming a run exactly
needs the original.
"""

__all__ = ["save_net", "read_net"]

import pathlib
from typing import Dict, Tuple, Union

import torch
from safetensors import safe_open
from safetensors.torch import save_file

PathLike = Union[str, pathlib.Path]


def save_net(src: PathLike, dst: PathLike) -> None:
    """Write the network of the training checkpoint `src` to `dst`, as safetensors."""
    state = torch.load(str(src), map_location="cpu", weights_only=True)
    # The diffusion module holds some tensors under two names (`unet.*` and `diffusion.net.*`, one module reached two
    # ways), and safetensors stores no shared memory; so each name after the first gets a copy. Loaded back, both
    # names write the same values into the one parameter.
    flat, seen = {}, set()
    for module, tensors in state["net"].items():
        for name, tensor in tensors.items():
            storage = tensor.untyped_storage().data_ptr()
            flat[f"{module}.{name}"] = tensor.clone() if storage in seen else tensor.contiguous()
            seen.add(storage)
    metadata = {"epoch": str(state["epoch"]), "iters": str(state["iters"])}
    save_file(flat, str(dst), metadata=metadata)


def read_net(path: PathLike) -> Tuple[Dict[str, Dict[str, torch.Tensor]], Dict[str, int]]:
    """The network in the safetensors file `path`, as `{module: state_dict}`, and `{"epoch": ..., "iters": ...}`."""
    net: Dict[str, Dict[str, torch.Tensor]] = {}
    with safe_open(str(path), framework="pt") as f:
        metadata = {key: int(value) for key, value in (f.metadata() or {}).items()}
        for key in f.keys():
            module, _, name = key.partition(".")
            net.setdefault(module, {})[name] = f.get_tensor(key)
    return net, metadata
