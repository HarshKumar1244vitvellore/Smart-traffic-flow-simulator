"""Signal controllers. Each exposes `interval` (s between decisions) and `act(obs) -> desired phase | None`."""
from __future__ import annotations
import os
import numpy as np
from . import config as C
from .sim import GREEN, Obs


def _other(p): return 1 - p


class FixedTime:
    """Pre-timed plan (what most real intersections run). Greens in seconds."""
    interval = 1

    def __init__(self, g_ns=30, g_ew=30, name="Fixed-time (30/30)"):
        self.g = {0: g_ns, 1: g_ew}
        self.name = name

    def reset(self, scenario=None): pass

    def act(self, obs: Obs):
        if obs.signal != GREEN:
            return None
        return _other(obs.phase) if obs.elapsed >= self.g[obs.phase] else obs.phase


def webster_plan(rates_vph, lanes, sat_lane=C.SAT_FLOW_LANE_VPH):
    """Webster's optimum-cycle method on the scenario's *average* demand (a strong static baseline)."""
    lost = 2 * (C.YELLOW + C.ALL_RED)
    y = (np.asarray(rates_vph) / 3600.0) / (np.asarray(lanes) * sat_lane / 3600.0)
    y_ns, y_ew = max(y[0], y[2]), max(y[1], y[3])
    Y = min(y_ns + y_ew, 0.9)
    cycle = float(np.clip((1.5 * lost + 5) / (1 - Y), 40, 120))
    g_tot = cycle - lost
    share = y_ns / max(y_ns + y_ew, 1e-6)
    g_ns = int(np.clip(round(g_tot * share), C.MIN_GREEN, C.MAX_GREEN - 5))
    g_ew = int(np.clip(round(g_tot * (1 - share)), C.MIN_GREEN, C.MAX_GREEN - 5))
    return g_ns, g_ew


class Webster(FixedTime):
    def __init__(self):
        super().__init__(name="Webster fixed-time")

    def reset(self, scenario=None):
        if scenario is not None:
            self.g[0], self.g[1] = webster_plan(scenario.mean_vph(), scenario.lanes)


class Actuated:
    """Classic gap-out / max-out actuated control using stop-bar detectors (rule-based adaptive baseline)."""
    interval = 1
    name = "Actuated (rule-based)"

    def __init__(self, max_out=60):
        self.max_out = max_out

    def reset(self, scenario=None): pass

    def act(self, obs: Obs):
        if obs.signal != GREEN:
            return None
        cur = list(C.PHASE_APPROACHES[obs.phase]); oth = list(C.PHASE_APPROACHES[_other(obs.phase)])
        demand_other = obs.count[oth].sum() > 0
        if obs.elapsed >= C.MIN_GREEN and demand_other:
            if obs.near[cur].sum() == 0 or obs.elapsed >= self.max_out:
                return _other(obs.phase)
        return obs.phase


# ------------------------------------------------------------------------------------------ RL
Q_EDGES = np.array([1, 4, 8, 15, 25, 40, 60, 90])   # queue buckets -> 9 levels
GREEN_ACTIONS = np.array([10, 15, 20, 30, 40, 55])  # selectable green durations (s)
N_STATES = 9 * 9
COST_SCALE = 200.0


class QLearningController:
    """Tabular Q-learning agent that picks the length of each green phase (semi-MDP).

    Decision point : the first second of every green phase
    State          : (queue level on the approaches that just got green, queue level on the red side)
    Action         : green duration from GREEN_ACTIONS
    Cost           : total queue-seconds accumulated until the next decision (green + clearance time),
                     i.e. exactly the delay the phase choice caused, lost time included.
    """
    interval = 1
    name = "AI: Q-learning (green-time)"

    def __init__(self, q=None, alpha=0.1, gamma=0.9, seed=0):
        self.q = np.zeros((N_STATES, len(GREEN_ACTIONS))) if q is None else q
        self.alpha, self.gamma = alpha, gamma
        self.rng = np.random.default_rng(seed)
        self.learn, self.epsilon = False, 0.0
        self.reset()

    def reset(self, scenario=None):
        self._armed, self._prev, self._cost, self.target = True, None, 0.0, C.MIN_GREEN

    @staticmethod
    def state(obs: Obs) -> int:
        """Phase-relative state so one table serves both phases."""
        cur = list(C.PHASE_APPROACHES[obs.phase]); red = list(C.PHASE_APPROACHES[_other(obs.phase)])
        return int(np.digitize(obs.queue[cur].sum(), Q_EDGES)) * 9 + int(np.digitize(obs.queue[red].sum(), Q_EDGES))

    def accumulate(self, true_total_queue: float):
        """Training only: feed the ground-truth total queue each second."""
        self._cost += true_total_queue

    def _begin_phase(self, obs: Obs):
        s = self.state(obs)
        if self.learn and self._prev is not None:
            sp, ap = self._prev
            target = -self._cost / COST_SCALE + self.gamma * self.q[s].max()
            self.q[sp, ap] += self.alpha * (target - self.q[sp, ap])
        self._cost = 0.0
        if self.learn and self.rng.random() < self.epsilon:
            a = int(self.rng.integers(len(GREEN_ACTIONS)))
        else:
            qs = self.q[s]
            best = np.flatnonzero(qs == qs.max())
            a = int(self.rng.choice(best))
        self._prev = (s, a)
        self.target = int(GREEN_ACTIONS[a])

    def act(self, obs: Obs):
        if obs.signal != GREEN:
            self._armed = True
            return None
        if obs.elapsed == 0 and self._armed:
            self._begin_phase(obs)
            self._armed = False
        return _other(obs.phase) if obs.elapsed >= self.target else obs.phase

    def save(self, path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        np.save(path, self.q)

    @classmethod
    def load(cls, path):
        return cls(q=np.load(path))
