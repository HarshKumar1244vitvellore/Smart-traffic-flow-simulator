"""Microscopic (Nagel-Schreckenberg cellular-automaton) simulator of one signalised 4-way intersection.

Every vehicle is an agent with its own position, speed and arrival time. Arrivals are Poisson with
time-varying rates; vehicles that cannot enter a full approach wait in a spill-back buffer and keep
accruing delay, so a controller cannot "win" by hiding congestion.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
import numpy as np
from . import config as C
from .scenarios import Scenario

GREEN, YELLOW, ALLRED = 0, 1, 2
BIG = 10 ** 6


@dataclass
class Obs:
    """What a controller is allowed to see (detector readings, possibly corrupted)."""
    t: int
    phase: int
    signal: int          # GREEN / YELLOW / ALLRED
    elapsed: int         # seconds of green served in the current phase (0 in transitions)
    queue: np.ndarray    # stopped vehicles per approach (+ spill-back buffer)
    count: np.ndarray    # all vehicles on the approach (+ buffer)
    near: np.ndarray     # vehicles within NEAR_CELLS of the stop line (stop-bar detector)


class _Lane:
    __slots__ = ("pos", "vel", "arr")

    def __init__(self):
        self.pos = np.empty(0, np.int32)   # sorted descending: index 0 is closest to the stop line
        self.vel = np.empty(0, np.int32)
        self.arr = np.empty(0, np.int32)


class Simulator:
    def __init__(self, scenario: Scenario, seed: int = 0):
        self.sc = scenario
        # independent RNG streams -> identical traffic for every controller (common random numbers)
        self.rng_arr = np.random.default_rng([seed, 1])
        self.rng_drv = np.random.default_rng([seed, 2])
        self.rng_sen = np.random.default_rng([seed, 3])
        self.t = 0
        self.lanes = [[_Lane() for _ in range(scenario.lanes[a])] for a in range(4)]
        self.pending = [deque() for _ in range(4)]
        self.phase, self.signal, self.elapsed = 0, GREEN, 0
        self._timer, self._next = 0, 0
        # metrics
        self.delay_sum = 0.0
        self.n_exited = 0
        self.n_arrived = 0
        self.exit_by_app = np.zeros(4, int)
        self.delay_by_app = np.zeros(4)
        self.q_hist: list = []          # true queue per approach per second
        self.sig_hist: list = []        # (phase, signal) per second
        self._last_q = np.zeros(4)
        self._last_c = np.zeros(4)
        self._last_n = np.zeros(4)

    # ---------------------------------------------------------------- signal logic
    def _signal_update(self, request):
        if self.signal == GREEN:
            want = request is not None and request != self.phase and self.elapsed >= C.MIN_GREEN
            if want or self.elapsed >= C.MAX_GREEN:
                self._next = 1 - self.phase
                self.signal, self._timer = YELLOW, C.YELLOW

    def _signal_advance(self):
        if self.signal == GREEN:
            self.elapsed += 1
        elif self.signal == YELLOW:
            self._timer -= 1
            if self._timer <= 0:
                self.signal, self._timer = ALLRED, C.ALL_RED
        else:
            self._timer -= 1
            if self._timer <= 0:
                self.signal, self.phase, self.elapsed = GREEN, self._next, 0

    def _is_green(self, a: int) -> bool:
        return self.signal == GREEN and a in C.PHASE_APPROACHES[self.phase]

    # ---------------------------------------------------------------- dynamics
    def _move(self, lane: _Lane, green: bool, rng):
        n = len(lane.pos)
        if n == 0:
            return 0, []
        lead = np.empty(n, np.int64)
        lead[0] = BIG if green else C.L_CELLS
        lead[1:] = lane.pos[:-1]
        gap = lead - lane.pos - 1
        v = np.minimum(lane.vel + 1, C.VMAX)                 # accelerate
        v = np.minimum(v, gap)                               # brake to the gap
        slow = (rng.random(n) < C.P_SLOW) & (v > 0)          # random slow-down
        v = np.where(slow, v - 1, v)
        pos = lane.pos + v
        k = int(np.count_nonzero(pos >= C.L_CELLS))          # only leaders can cross, on green
        exited = lane.arr[:k].copy()
        lane.pos, lane.vel, lane.arr = pos[k:], v[k:].astype(np.int32), lane.arr[k:]
        return k, exited

    def _insert(self, a: int):
        open_n = self.sc.open_lanes(a, self.t)
        pend = self.pending[a]
        while pend:
            best, best_n = None, BIG
            for li in range(open_n):
                ln = self.lanes[a][li]
                if (len(ln.pos) == 0 or ln.pos[-1] >= 1) and len(ln.pos) < best_n:
                    best, best_n = ln, len(ln.pos)
            if best is None:
                break
            t_arr = pend.popleft()
            gap = (best.pos[-1] - 1) if len(best.pos) else BIG
            v = min(C.VMAX, gap)
            best.pos = np.append(best.pos, 0).astype(np.int32)
            best.vel = np.append(best.vel, v).astype(np.int32)
            best.arr = np.append(best.arr, t_arr).astype(np.int32)

    def step(self, request=None):
        """Advance one second. `request` = desired phase (0/1) or None; honoured only on green
        after MIN_GREEN. A hard MAX_GREEN cut-off is always enforced."""
        self._signal_update(request)
        rates = self.sc.rates(self.t)
        for a in range(4):
            n = self.rng_arr.poisson(rates[a])
            self.n_arrived += n
            self.pending[a].extend([self.t] * n)
        q = np.zeros(4)
        for a in range(4):
            green = self._is_green(a)
            for ln in self.lanes[a]:
                k, ex = self._move(ln, green, self.rng_drv)
                if k:
                    d = np.maximum(0.0, (self.t + 1 - ex) - C.L_CELLS / C.VMAX)
                    self.delay_sum += float(d.sum())
                    self.delay_by_app[a] += float(d.sum())
                    self.n_exited += k
                    self.exit_by_app[a] += k
            self._insert(a)
            q[a] = sum(int(np.count_nonzero(ln.vel == 0)) for ln in self.lanes[a]) + len(self.pending[a])
        self.q_hist.append(q)
        self.sig_hist.append((self.phase, self.signal))
        self._signal_advance()
        self.t += 1

    # ---------------------------------------------------------------- sensing
    def _true_readings(self):
        q, c, n = np.zeros(4), np.zeros(4), np.zeros(4)
        for a in range(4):
            for ln in self.lanes[a]:
                q[a] += np.count_nonzero(ln.vel == 0)
                c[a] += len(ln.pos)
                n[a] += np.count_nonzero(ln.pos >= C.L_CELLS - C.NEAR_CELLS)
            q[a] += len(self.pending[a])
            c[a] += len(self.pending[a])
        return q, c, n

    def observe(self) -> Obs:
        q, c, n = self._true_readings()
        s = self.sc.sensor
        if s.noise_sd > 0:
            q = np.maximum(0, np.round(q + self.rng_sen.normal(0, s.noise_sd, 4)))
            c = np.maximum(0, np.round(c + self.rng_sen.normal(0, s.noise_sd, 4)))
            n = np.maximum(0, np.round(n + self.rng_sen.normal(0, s.noise_sd / 2, 4)))
        if s.dropout > 0:
            m = self.rng_sen.random(4) < s.dropout
            q, c, n = np.where(m, self._last_q, q), np.where(m, self._last_c, c), np.where(m, self._last_n, n)
        for (a, t0, t1) in s.outages:
            if t0 <= self.t < t1:
                q[a] = c[a] = n[a] = 0
        self._last_q, self._last_c, self._last_n = q.copy(), c.copy(), n.copy()
        return Obs(self.t, self.phase, self.signal, self.elapsed if self.signal == GREEN else 0, q, c, n)

    # ---------------------------------------------------------------- results
    def summary(self) -> dict:
        partial, inside = 0.0, 0
        for a in range(4):
            for ln in self.lanes[a]:
                if len(ln.pos):
                    partial += float(np.maximum(0.0, (self.t - ln.arr) - ln.pos / C.VMAX).sum())
                    inside += len(ln.pos)
            for t_arr in self.pending[a]:
                partial += self.t - t_arr
                inside += 1
        n_all = max(1, self.n_exited + inside)
        q = np.array(self.q_hist) if self.q_hist else np.zeros((1, 4))
        return dict(
            avg_delay_s=(self.delay_sum + partial) / n_all,
            mean_queue=float(q.sum(1).mean()),
            max_queue=float(q.max()),
            throughput_vph=self.n_exited / max(1, self.t) * 3600.0,
            arrived=self.n_arrived, exited=self.n_exited,
        )

    def snapshot(self) -> dict:
        veh = []
        for a in range(4):
            for li, ln in enumerate(self.lanes[a]):
                veh += [(a, li, int(p), int(v)) for p, v in zip(ln.pos, ln.vel)]
        return dict(t=self.t, phase=self.phase, signal=self.signal, vehicles=veh,
                    pending=[len(p) for p in self.pending])
