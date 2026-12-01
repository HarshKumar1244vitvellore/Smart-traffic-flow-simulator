"""Scenario definitions: demand profiles, lane closures and sensor faults (objective O2, gap G3)."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, List, Tuple
import numpy as np

# Base demand in veh/h for approaches N, E, S, W
BASE_VPH = np.array([900.0, 700.0, 900.0, 700.0])


@dataclass
class SensorConfig:
    """Detector imperfections seen by sensor-driven controllers (not by the physics)."""
    noise_sd: float = 0.0                 # Gaussian count noise (vehicles)
    dropout: float = 0.0                  # prob. per step that a detector repeats its stale reading
    outages: Tuple[Tuple[int, int, int], ...] = ()   # (approach_idx, t_start, t_end) -> reads 0


@dataclass
class Scenario:
    name: str
    description: str
    duration: int = 3600
    base_vph: np.ndarray = field(default_factory=lambda: BASE_VPH.copy())
    profile: Callable[[float, int], np.ndarray] = lambda t, T: np.ones(4)
    lanes: Tuple[int, int, int, int] = (2, 2, 2, 2)
    # (approach_idx, open_lanes, t_start, t_end)
    closures: List[Tuple[int, int, int, int]] = field(default_factory=list)
    sensor: SensorConfig = field(default_factory=SensorConfig)

    def rates(self, t: float) -> np.ndarray:
        """Arrival rate per approach in veh/s at time t."""
        return self.base_vph * self.profile(t, self.duration) / 3600.0

    def open_lanes(self, a: int, t: float) -> int:
        n = self.lanes[a]
        for (ap, k, t0, t1) in self.closures:
            if ap == a and t0 <= t < t1:
                n = min(n, k)
        return n

    def mean_vph(self) -> np.ndarray:
        ts = np.arange(0, self.duration, 30)
        return np.mean([self.rates(t) for t in ts], axis=0) * 3600.0


def _const(m):
    m = np.asarray(m, float)
    return lambda t, T: m


def make_scenario(name: str, scale: float = 1.0, duration: int = 3600, base_vph=None,
                  lanes=(2, 2, 2, 2), sensor: SensorConfig | None = None) -> Scenario:
    base = (np.asarray(base_vph, float) if base_vph is not None else BASE_VPH.copy()) * scale
    kw = dict(duration=duration, base_vph=base, lanes=tuple(lanes))
    T = duration

    if name == "off_peak":
        sc = Scenario("off_peak", "Light off-peak demand (60% of base).", profile=_const([.6] * 4), **kw)
    elif name == "normal":
        sc = Scenario("normal", "Steady base demand.", **kw)
    elif name == "peak_hour":
        sc = Scenario("peak_hour", "Demand ramps from 0.8x to 1.7x of base and back (rush hour).",
                      profile=lambda t, T: np.ones(4) * (0.8 + 0.9 * np.sin(np.pi * t / T)), **kw)
    elif name == "asymmetric":
        sc = Scenario("asymmetric", "Heavy N-S flow (2x), light E-W (0.7x): tests adaptivity.",
                      profile=_const([2.0, .7, 2.0, .7]), **kw)
    elif name == "surge":
        def prof(t, T, a=(0.25, 0.42)):
            m = np.ones(4)
            if a[0] * T <= t < a[1] * T:
                m[1] = 3.0       # sudden 3x demand surge on East approach
            return m
        sc = Scenario("surge", "Sudden 3x demand surge on the East approach (~10 min).", profile=prof, **kw)
    elif name == "lane_closure":
        t0, t1 = int(.25 * T), int(.75 * T)
        sc = Scenario("lane_closure", "East approach drops to one open lane for half the run (road works).",
                      profile=_const([1, 1.3, 1, 1]), closures=[(1, 1, t0, t1)], **kw)
    elif name == "sensor_fault":
        sc = Scenario("sensor_fault", "Peak-hour demand with noisy detectors, dropouts and a N-detector outage.",
                      profile=lambda t, T: np.ones(4) * (0.8 + 0.9 * np.sin(np.pi * t / T)),
                      sensor=SensorConfig(noise_sd=1.5, dropout=0.10,
                                          outages=((0, int(.35 * T), int(.5 * T)),)), **kw)
    else:
        raise ValueError(f"unknown scenario {name!r}")
    if sensor is not None:
        sc.sensor = sensor
    return sc


SCENARIO_NAMES = ["off_peak", "normal", "peak_hour", "asymmetric", "surge", "lane_closure", "sensor_fault"]
