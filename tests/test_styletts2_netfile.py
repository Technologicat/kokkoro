"""A StyleTTS 2 training checkpoint's network, through safetensors and back (`StyleTTS2/netfile.py`)."""

import pathlib
import sys

import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "StyleTTS2"))  # a folder of scripts
from netfile import read_net, save_net  # noqa: E402 -- after the path it is found on


def test_round_trip(tmp_path):
    torch.manual_seed(0)
    net = {"bert": {"module.embeddings.weight": torch.randn(4, 3)},
           "decoder": {"module.conv.weight_g": torch.randn(2, 1, 1), "module.conv.weight_v": torch.randn(2, 3, 5)},
           "mpd": {"convs.0.bias": torch.randn(7)}}
    # One tensor under two names, as StyleTTS 2's diffusion module saves some, which safetensors refuses as it is.
    shared = torch.randn(3, 3)
    net["diffusion"] = {"module.unet.to_q.weight": shared, "module.diffusion.net.to_q.weight": shared}
    # As a training checkpoint holds it: with an optimizer's state beside the network.
    torch.save({"net": net, "optimizer": [("bert", {"state": {}, "param_groups": [{"lr": 1e-4, "betas": (0.85, 0.99)}]})],
                "epoch": 5, "iters": 7266, "val_loss": torch.tensor(0.5)}, tmp_path / "epoch_2nd_00005.pth")
    save_net(tmp_path / "epoch_2nd_00005.pth", tmp_path / "net.safetensors")
    loaded, metadata = read_net(str(tmp_path / "net.safetensors"))
    assert metadata == {"epoch": 5, "iters": 7266}
    assert set(loaded) == set(net)
    for module, tensors in net.items():
        assert set(loaded[module]) == set(tensors)
        assert all(torch.equal(loaded[module][name], tensor) for name, tensor in tensors.items())
