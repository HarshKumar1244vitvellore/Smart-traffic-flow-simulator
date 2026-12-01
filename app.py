"""Streamlit front-end: pick a scenario, tweak demand/lanes/sensors, compare controllers, replay traffic.
Run:  streamlit run app.py"""
import os
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from traffic_sim.controllers import FixedTime, Webster, Actuated, QLearningController
from traffic_sim.runner import run_episode
from traffic_sim.scenarios import make_scenario, SCENARIO_NAMES, SensorConfig
from traffic_sim.viz import render_frame
import matplotlib
matplotlib.use("Agg")

st.set_page_config(page_title="Smart Traffic Flow Simulator", layout="wide")
st.title("Smart Traffic Flow Simulator")
st.caption("AI-driven modelling and signal optimisation for an urban intersection (IDP 22530IDP05)")

with st.sidebar:
    sn = st.selectbox("Scenario", SCENARIO_NAMES, index=2)
    scale = st.slider("Demand scale", 0.4, 1.6, 1.0, 0.05)
    lanes = st.slider("Lanes per approach", 1, 3, 2)
    minutes = st.slider("Duration (min)", 10, 60, 30, 5)
    seed = st.number_input("Random seed", 0, 9999, 1)
    st.subheader("Sensor quality")
    noise = st.slider("Detector noise (sd, vehicles)", 0.0, 3.0, 0.0, 0.5)
    drop = st.slider("Detector dropout probability", 0.0, 0.3, 0.0, 0.05)
    names = ["Fixed-time (30/30)", "Webster fixed-time", "Actuated (rule-based)", "AI: Q-learning (green-time)"]
    chosen = st.multiselect("Controllers", names, default=names)
    run = st.button("Run simulation", type="primary")

if run:
    base = make_scenario(sn)
    sensor = SensorConfig(noise, drop, base.sensor.outages) if (noise or drop) else None
    sc = make_scenario(sn, scale=scale, duration=minutes * 60, lanes=(lanes,) * 4, sensor=sensor)
    st.write(f"**{sc.name}**: {sc.description}  Mean demand (veh/h) N/E/S/W: {sc.mean_vph().round().astype(int).tolist()}")
    ctrl_map = {"Fixed-time (30/30)": FixedTime, "Webster fixed-time": Webster, "Actuated (rule-based)": Actuated}
    results = {}
    for n in chosen:
        if n in ctrl_map:
            c = ctrl_map[n]()
        elif os.path.exists("models/qtable.npy"):
            c = QLearningController.load("models/qtable.npy")
        else:
            st.warning("No trained model found: run `python -m traffic_sim.train` first."); continue
        with st.spinner(f"Running {n} ..."):
            results[n] = run_episode(sc, c, seed=int(seed), snapshot_every=5)
    if results:
        st.session_state["results"] = results
        st.session_state["sc_name"] = sc.name

results = st.session_state.get("results")
if results:
    df = pd.DataFrame({n: {"Avg delay (s)": r["avg_delay_s"], "Mean queue (veh)": r["mean_queue"],
                           "Max queue (veh)": r["max_queue"], "Throughput (veh/h)": r["throughput_vph"]}
                       for n, r in results.items()}).T.round(1)
    st.subheader("Metrics"); st.dataframe(df, use_container_width=True)
    base = "Fixed-time (30/30)"
    if base in results:
        st.write({n: f"{(r['avg_delay_s']/results[base]['avg_delay_s']-1)*100:+.0f}% delay vs fixed-time"
                  for n, r in results.items() if n != base})
    fig, ax = plt.subplots(figsize=(10, 3.5))
    for n, r in results.items():
        q = r["queue_ts"].sum(1); k = 30
        ax.plot(np.convolve(q, np.ones(k) / k, mode="valid"), label=n)
    ax.set_xlabel("time (s)"); ax.set_ylabel("total queue (veh)"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    st.pyplot(fig)
    st.subheader("Replay")
    who = st.selectbox("Controller to replay", list(results))
    snaps = results[who]["snapshots"]
    i = st.slider("Frame", 0, len(snaps) - 1, 0)
    st.pyplot(render_frame(snaps[i], who))
else:
    st.info("Choose a scenario in the sidebar and press **Run simulation**.")
