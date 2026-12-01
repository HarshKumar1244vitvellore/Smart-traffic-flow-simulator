"""Run one controller on one scenario and collect metrics / time series."""
from __future__ import annotations
import numpy as np
from .sim import Simulator


def run_episode(scenario, controller, seed=0, snapshot_every=0):
    sim = Simulator(scenario, seed)
    controller.reset(scenario)
    obs = sim.observe()
    snaps = []
    while sim.t < scenario.duration:
        req = controller.act(obs) if sim.t % controller.interval == 0 else None
        sim.step(req)
        obs = sim.observe()
        if snapshot_every and sim.t % snapshot_every == 0:
            snaps.append(sim.snapshot())
    res = sim.summary()
    res["queue_ts"] = np.array(sim.q_hist)          # (T, 4) per-approach queue
    res["signal_ts"] = np.array(sim.sig_hist)       # (T, 2) phase, signal-state
    res["snapshots"] = snaps
    return res
