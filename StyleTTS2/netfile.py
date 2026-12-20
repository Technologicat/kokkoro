"""A StyleTTS 2 training checkpoint's network, in safetensors.

A training checkpoint (`epoch_2nd_*.pth`) holds the network (`net`, one state dict per module: `bert`, `decoder`,
`mpd`, and so on), the optimizer's state, and the epoch and iteration it was saved at. The safetensors form holds the
network alone, flat, each tensor under `<module>.<name as saved>`, and the epoch and iteration in its metadata. That is
what fine-tuning on new data needs, which starts its optimizer afresh (`load_only_params`); resuming a run exactly
needs the original.

A tensor the checkpoint holds under several names (the diffusion module saves some twice, `unet.*` and
`diffusion.net.*`, one module reached two ways) is stored once, under its first name, and the metadata's `aliases`
maps each other name to it. `read_net` gives the other names that same tensor, as the checkpoint has them.
"""

__all__ = ["save_net", "read_net"]

import json
import pathlib
from typing import Dict, Tuple, Union

import torch
from safetensors import safe_open
from safetensors.torch import save_file

PathLike = Union[str, pathlib.Path]


def save_net(src: PathLike, dst: PathLike) -> None:
    """Write the network of the training checkpoint `src` to `dst`, as safetensors."""
    state = torch.load(str(src), map_location="cpu", weights_only=True)
    flat, aliases, first_name = {}, {}, {}
    for module, tensors in state["net"].items():
        for name, tensor in tensors.items():
            key = f"{module}.{name}"
            # The same tensor: the same memory, viewed the same way.
            identity = (tensor.data_ptr(), tensor.dtype, tuple(tensor.shape), tuple(tensor.stride()))
            if identity in first_name:
                aliases[key] = first_name[identity]
                continue
            first_name[identity] = key
            # A different tensor in memory another one uses, which safetensors refuses: an LSTM's weights are slices
            # of one flat buffer. Each slice copied out is still stored once.
            shares = any(other.untyped_storage().data_ptr() == tensor.untyped_storage().data_ptr()
                         for other in flat.values())
            flat[key] = tensor.clone() if shares else tensor.contiguous()
    metadata = {"epoch": str(state["epoch"]), "iters": str(state["iters"]), "aliases": json.dumps(aliases)}
    save_file(flat, str(dst), metadata=metadata)


def read_net(path: PathLike) -> Tuple[Dict[str, Dict[str, torch.Tensor]], Dict[str, int]]:
    """The network in the safetensors file `path`, as `{module: state_dict}`, and `{"epoch": ..., "iters": ...}`."""
    net: Dict[str, Dict[str, torch.Tensor]] = {}
    with safe_open(str(path), framework="pt") as f:
        metadata = dict(f.metadata() or {})
        tensors = {key: f.get_tensor(key) for key in f.keys()}
    for alias, key in json.loads(metadata.pop("aliases", "{}")).items():
        tensors[alias] = tensors[key]
    for key, tensor in tensors.items():
        module, _, name = key.partition(".")
        net.setdefault(module, {})[name] = tensor
    return net, {key: int(value) for key, value in metadata.items()}
