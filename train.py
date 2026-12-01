"""Train the Q-learning signal controller with domain randomisation (random scenario, demand level
and sensor quality each episode) so it learns a policy that is robust to uncertainty (gap G2/G3)."""
from __future__ import annotations
import argparse, time
import numpy as np
from . import config as C
from .controllers import QLearningController
from .scenarios import make_scenario, SensorConfig
from .sim import Simulator

TRAIN_SCENARIOS = ["off_peak", "normal", "peak_hour", "asymmetric", "surge", "lane_closure"]


def sample_scenario(rng, duration):
    name = TRAIN_SCENARIOS[rng.integers(len(TRAIN_SCENARIOS))]
    scale = rng.uniform(0.7, 1.3)
    sensor = None
    if rng.random() < 0.5:
        sensor = SensorConfig(noise_sd=rng.uniform(0, 2.0), dropout=rng.uniform(0, 0.15))
    return make_scenario(name, scale=scale, duration=duration, sensor=sensor)


def train(episodes=450, duration=1800, seed=0, out="models/qtable.npy", verbose=True):
    rng = np.random.default_rng(seed)
    agent = QLearningController(seed=seed)
    agent.learn = True
    t0 = time.time()
    for ep in range(episodes):
        agent.epsilon = max(0.05, 0.9 * 0.989 ** ep)
        sc = sample_scenario(rng, duration)
        sim = Simulator(sc, seed=50_000 + ep)          # training seeds never used for evaluation
        agent.reset()
        obs = sim.observe()
        while sim.t < duration:
            sim.step(agent.act(obs))
            agent.accumulate(float(sim.q_hist[-1].sum()))
            obs = sim.observe()
        if verbose and (ep + 1) % 20 == 0:
            r = sim.summary()
            print(f"ep {ep+1:4d}  eps={agent.epsilon:.2f}  scenario={sc.name:12s}  avg-delay={r['avg_delay_s']:6.1f}s"
                  f"  [{time.time()-t0:.0f}s]", flush=True)
    agent.save(out)
    if verbose:
        print("saved", out)
    return agent


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=450)
    ap.add_argument("--duration", type=int, default=1800)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="models/qtable.npy")
    a = ap.parse_args()
    train(a.episodes, a.duration, a.seed, a.out)
