# Smart Traffic Flow Simulator: AI-Driven Signal Optimisation (IDP 22530IDP05)

A microscopic simulator of a signalised 4-way intersection plus an AI signal controller, benchmarked
against fixed-time, Webster and actuated control.

## Mapping to the objectives
| Objective | Where |
|---|---|
| O1 simulation environment (volumes, lanes, capacities, signal timings) | `traffic_sim/sim.py`, `config.py` |
| O2 scenario testing (peak hour, closures, modified plans) | `traffic_sim/scenarios.py`, `app.py` |
| O3 AI controller vs static baselines (delay, queue, throughput) | `controllers.py`, `train.py`, `benchmark.py` |
| Gap G2/G3 uncertainty (sensor faults, surges, closures) | `SensorConfig`, `surge`, `lane_closure`, `sensor_fault` |
| Gap G5 user-friendly interface | `app.py` (Streamlit) |

## Model
- Nagel-Schreckenberg cellular automaton: 1 cell = 7.5 m, 1 step = 1 s, vmax = 54 km/h, 300 m approaches,
  Poisson arrivals, left-hand traffic in the replay view. Measured saturation flow ~1,560 veh/h/lane.
- Yellow 3 s, all-red 1 s, min green 10 s, hard max green 100 s.
- Delay = time in system minus free-flow time, counting vehicles still inside at the end, so congestion cannot be hidden.
- Traffic uses independent random streams, so every controller sees identical traffic for a given seed.

## Controllers
1. Fixed-time 30/30  2. Webster optimum cycle (tuned on each scenario's *average* demand, a strong static baseline)
3. Actuated gap-out/max-out  4. **AI: tabular Q-learning** choosing each green duration
   (state = green-side vs red-side queue level; cost = queue-seconds incl. lost time; trained with randomised
   scenarios, demand and sensor noise; evaluation seeds never used in training).

## Run
```
pip install -r requirements.txt
python -m pytest -q tests                 # sanity tests
python -m traffic_sim.train               # ~3.5 min, writes models/qtable.npy (a trained model is included)
python -m traffic_sim.benchmark --seeds 6 # writes results/
streamlit run app.py                      # interactive UI
```

## Results (6 seeds, mean avg delay per vehicle, seconds)
| Scenario | Fixed 30/30 | Webster | Actuated | AI Q-learning |
|---|---|---|---|---|
| off_peak | 15.0 | 11.3 | **8.8** | 10.0 |
| normal | 16.5 | 12.3 | 14.0 | **11.1** |
| peak_hour | 19.9 | 17.4 | 24.2 | **15.2** |
| asymmetric | 129.3 | **13.7** | 15.2 | 31.8 |
| surge | 25.6 | 25.1 | 19.9 | **17.7** |
| lane_closure | 29.7 | 28.5 | 21.0 | **20.5** |
| sensor_fault | 19.9 | 17.4 | 21.0 | **16.8** |

Full table: `results/summary.md`, raw data: `results/benchmark.csv`, charts: `results/*.png`.

## Honest limitations
- The AI wins 5 of 7 scenarios but is clearly worse than Webster/actuated on **asymmetric** demand and worse than
  actuated in off-peak. Its state table saturates at high queues, which is a natural target for improvement
  (finer state, DQN, or a longer max-green action).
- Webster uses scenario-average demand (information the AI does not get), so it is a tough baseline.
- Single intersection only (gap G1, network coordination, is future work). Surrogate safety metrics not implemented.
- Own simulator, not SUMO. Controllers could be ported through TraCI.
- Only 6 seeds; differences of a few percent in the ± ranges are not significant. app.py was syntax-checked and its
  replay renderer tested, but the Streamlit UI itself was not launched in my sandbox.
