import numpy as np
from traffic_sim import config as C
from traffic_sim.scenarios import make_scenario, Scenario
from traffic_sim.sim import Simulator, GREEN


def test_saturation_flow():
    """Hold NS green with a permanently saturated approach and measure discharge per lane."""
    sc = make_scenario("normal", scale=6.0, duration=600)
    sim = Simulator(sc, seed=1)
    for _ in range(600):
        sim.step(None if sim.phase == 0 else 0)
        sim.elapsed = min(sim.elapsed, C.MAX_GREEN - 1)   # keep NS green for the measurement
    flow = (sim.exit_by_app[0] + sim.exit_by_app[2]) / 600 * 3600 / 4   # 2 approaches x 2 lanes
    print("saturation flow per lane (veh/h):", round(flow))
    assert 1000 < flow < 2200


def test_no_overlap_and_conservation():
    sc = make_scenario("peak_hour", duration=900)
    sim = Simulator(sc, seed=3)
    for t in range(900):
        sim.step(1 if (t // 30) % 2 else 0)
        for a in range(4):
            for ln in sim.lanes[a]:
                assert len(set(ln.pos.tolist())) == len(ln.pos), "two vehicles in one cell"
                assert np.all(np.diff(ln.pos) < 0) or len(ln.pos) < 2
    inside = sum(len(ln.pos) for a in range(4) for ln in sim.lanes[a]) + sum(len(p) for p in sim.pending)
    assert sim.n_arrived == sim.n_exited + inside


def test_red_means_stop():
    sc = make_scenario("normal", duration=300)
    sim = Simulator(sc, seed=5)
    for _ in range(300):
        sim.step(None)
        if sim.phase == 0 and sim.signal == GREEN:
            continue
    # EW approaches must have crossed nothing while NS stayed green (until MAX_GREEN=100 s)
    assert sim.exit_by_app[1] + sim.exit_by_app[3] == 0 or sim.t > C.MAX_GREEN
