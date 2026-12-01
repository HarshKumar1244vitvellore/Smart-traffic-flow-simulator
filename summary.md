| Scenario | Controller | Avg delay (s) | Mean queue (veh) | Max queue (veh) | Throughput (veh/h) | Delay vs fixed 30/30 |
|---|---|---|---|---|---|---|
| off_peak | Fixed-time (30/30) | 15.0 ± 0.2 | 6.2 ± 0.2 | 13 | 1880 | - |
| off_peak | Webster fixed-time | 11.3 ± 0.2 | 4.2 ± 0.1 | 10 | 1883 | -25% |
| off_peak | Actuated (rule-based) | 8.8 ± 0.3 | 2.9 ± 0.2 | 10 | 1888 | -41% |
| off_peak | AI: Q-learning (green-time) | 10.0 ± 0.2 | 3.5 ± 0.1 | 8 | 1889 | -34% |
| normal | Fixed-time (30/30) | 16.5 ± 0.1 | 11.5 ± 0.2 | 19 | 3141 | - |
| normal | Webster fixed-time | 12.3 ± 0.2 | 7.8 ± 0.2 | 16 | 3146 | -26% |
| normal | Actuated (rule-based) | 14.0 ± 0.4 | 9.4 ± 0.4 | 25 | 3153 | -15% |
| normal | AI: Q-learning (green-time) | 11.1 ± 0.1 | 6.7 ± 0.1 | 14 | 3152 | -33% |
| peak_hour | Fixed-time (30/30) | 19.9 ± 0.5 | 19.6 ± 0.8 | 34 | 4338 | - |
| peak_hour | Webster fixed-time | 17.4 ± 0.6 | 16.6 ± 1.0 | 27 | 4345 | -13% |
| peak_hour | Actuated (rule-based) | 24.2 ± 1.3 | 24.7 ± 1.8 | 45 | 4346 | +22% |
| peak_hour | AI: Q-learning (green-time) | 15.2 ± 1.1 | 13.8 ± 1.3 | 26 | 4347 | -24% |
| asymmetric | Fixed-time (30/30) | 129.3 ± 24.1 | 155.0 ± 29.9 | 164 | 4238 | - |
| asymmetric | Webster fixed-time | 13.7 ± 0.2 | 12.7 ± 0.2 | 23 | 4502 | -89% |
| asymmetric | Actuated (rule-based) | 15.2 ± 0.5 | 14.4 ± 0.7 | 33 | 4496 | -88% |
| asymmetric | AI: Q-learning (green-time) | 31.8 ± 6.0 | 33.4 ± 7.1 | 60 | 4478 | -75% |
| surge | Fixed-time (30/30) | 25.6 ± 1.3 | 20.6 ± 1.3 | 86 | 3388 | - |
| surge | Webster fixed-time | 25.1 ± 2.9 | 20.0 ± 2.9 | 96 | 3398 | -2% |
| surge | Actuated (rule-based) | 19.9 ± 2.5 | 15.5 ± 2.5 | 76 | 3394 | -22% |
| surge | AI: Q-learning (green-time) | 17.7 ± 1.6 | 13.1 ± 1.5 | 63 | 3396 | -31% |
| lane_closure | Fixed-time (30/30) | 29.7 ± 8.6 | 24.3 ± 8.1 | 52 | 3351 | - |
| lane_closure | Webster fixed-time | 28.5 ± 9.7 | 22.9 ± 9.2 | 57 | 3361 | -4% |
| lane_closure | Actuated (rule-based) | 21.0 ± 3.9 | 16.3 ± 3.7 | 32 | 3358 | -29% |
| lane_closure | AI: Q-learning (green-time) | 20.5 ± 5.2 | 15.5 ± 4.8 | 35 | 3362 | -31% |
| sensor_fault | Fixed-time (30/30) | 19.9 ± 0.5 | 19.6 ± 0.8 | 34 | 4338 | - |
| sensor_fault | Webster fixed-time | 17.4 ± 0.6 | 16.6 ± 1.0 | 27 | 4345 | -13% |
| sensor_fault | Actuated (rule-based) | 21.0 ± 1.2 | 20.8 ± 1.7 | 43 | 4348 | +5% |
| sensor_fault | AI: Q-learning (green-time) | 16.8 ± 0.9 | 15.7 ± 1.1 | 37 | 4348 | -16% |
