"""Global model constants. One cell = 7.5 m, one time step = 1 s (Nagel-Schreckenberg convention)."""

APPROACHES = ("N", "E", "S", "W")
# Phase 0 = North-South green, phase 1 = East-West green
PHASE_APPROACHES = {0: (0, 2), 1: (1, 3)}
PHASE_NAMES = {0: "NS", 1: "EW"}

CELL_M = 7.5
L_CELLS = 40            # approach length = 300 m
VMAX = 2                # cells/s  = 15 m/s = 54 km/h
P_SLOW = 0.15           # random slow-down probability (driver heterogeneity)
NEAR_CELLS = 8          # stop-bar detector zone (60 m) used by the actuated baseline

YELLOW = 3              # s
ALL_RED = 1             # s
MIN_GREEN = 10          # s
MAX_GREEN = 100         # s (hard safety limit enforced by the simulator)

# Measured saturation flow per lane (see tests/test_sim.py::test_saturation_flow)
SAT_FLOW_LANE_VPH = 1550.0
