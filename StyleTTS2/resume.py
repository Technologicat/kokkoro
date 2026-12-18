"""Mid-epoch resume checkpoints for train_first.py and train_second.py.

A resume checkpoint holds what the epoch-end checkpoint holds (`net`, `optimizer`, `iters`, `epoch`), plus the
schedulers' states, the number of steps already done in the interrupted epoch (`step`), and the RNG states.
Resuming does not replay the interrupted epoch's batches (the sampler is random); it runs the remaining number
of steps.

Config keys:
    resume_save_steps: save a resume checkpoint every this many iterations (0 disables; default 200)
    resume_from: path of a resume checkpoint to continue from (default: start normally)
"""

import os
import random
import signal

import numpy as np
import torch


class StopRequest:
    """Catches SIGTERM and SIGINT, so the training loop can save and exit at the next step boundary.

    A second signal raises `KeyboardInterrupt` at once, for when waiting for the step to finish is not wanted.
    """

    def __init__(self):
        self.requested = False
        signal.signal(signal.SIGTERM, self._handle)
        signal.signal(signal.SIGINT, self._handle)

    def _handle(self, signum, frame):
        if self.requested:
            raise KeyboardInterrupt
        self.requested = True


def describe(optimizer, iters, *, key):
    """One line of training-state facts for the log: iters, and module `key`'s lr, Adam step and scheduler step."""
    # `key` must name a module the stage steps from the start: Stage 2 steps the decoder only from `joint_epoch` on.
    opt_state = optimizer.optimizers[key].state_dict()["state"]
    adam_step = int(next(iter(opt_state.values()))["step"]) if opt_state else 0
    scheduler = optimizer.schedulers[key]
    scheduler = getattr(scheduler, "scheduler", scheduler)  # accelerate wraps it in Stage 1
    lr = optimizer.optimizers[key].param_groups[0]["lr"]
    return f"iters={iters}, {key}: lr={lr:.6g}, adam step={adam_step}, scheduler step={scheduler.last_epoch}"


def _numpy_state():
    """numpy's random state in types `torch.load` accepts with `weights_only=True`: its key array as a tensor."""
    name, keys, pos, has_gauss, cached_gaussian = np.random.get_state()
    return {"name": name, "keys": torch.from_numpy(keys.astype(np.int64)), "pos": int(pos),
            "has_gauss": int(has_gauss), "cached_gaussian": float(cached_gaussian)}


def _set_numpy_state(state):
    np.random.set_state((state["name"], state["keys"].numpy().astype(np.uint32), state["pos"], state["has_gauss"],
                         state["cached_gaussian"]))


def save(path, model, optimizer, *, epoch, step, iters, extra=None):
    """Write a resume checkpoint atomically: to a temporary file, then renamed over `path`."""
    state = {
        "net": {key: model[key].state_dict() for key in model},
        "optimizer": optimizer.state_dict(),
        "schedulers": {key: s.state_dict() for key, s in optimizer.schedulers.items()},
        "iters": iters,
        "val_loss": None,
        "epoch": epoch,
        "step": step,
        "rng": {"python": random.getstate(), "numpy": _numpy_state(),
                "torch": torch.get_rng_state(), "cuda": torch.cuda.get_rng_state_all()},
        "extra": extra or {},
    }
    tmp = f"{path}.tmp"
    torch.save(state, tmp)
    os.replace(tmp, path)


def load(path, model, optimizer):
    """Restore a resume checkpoint into `model` and `optimizer` (strictly), and the RNGs. Returns the state dict."""
    state = torch.load(path, map_location="cpu", weights_only=True)
    for key in model:
        model[key].load_state_dict(state["net"][key])
    for key, opt_state in state["optimizer"]:
        optimizer.optimizers[key].load_state_dict(opt_state)
    for key, sched_state in state["schedulers"].items():
        optimizer.schedulers[key].load_state_dict(sched_state)
    rng = state["rng"]
    random.setstate(rng["python"])
    _set_numpy_state(rng["numpy"])
    torch.set_rng_state(rng["torch"])
    torch.cuda.set_rng_state_all(rng["cuda"])
    return state
