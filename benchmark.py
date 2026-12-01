"""Benchmark every controller on every scenario over several seeds (objective O3).
Writes results/benchmark.csv, results/summary.md and results/*.png."""
from __future__ import annotations
import argparse, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .controllers import FixedTime, Webster, Actuated, QLearningController
from .runner import run_episode
from .scenarios import make_scenario, SCENARIO_NAMES


def get_controllers(model_path="models/qtable.npy"):
    ctrls = [FixedTime(), Webster(), Actuated()]
    if os.path.exists(model_path):
        ai = QLearningController.load(model_path)
        ctrls.append(ai)
    return ctrls


def run_benchmark(seeds=10, scenarios=SCENARIO_NAMES, model_path="models/qtable.npy", out="results"):
    os.makedirs(out, exist_ok=True)
    rows, ts_keep = [], {}
    ctrls = get_controllers(model_path)
    for sn in scenarios:
        sc = make_scenario(sn)
        for c in ctrls:
            for k in range(seeds):
                r = run_episode(sc, c, seed=1000 + k)          # eval seeds are disjoint from training seeds
                rows.append(dict(scenario=sn, controller=c.name, seed=k,
                                 **{m: r[m] for m in ("avg_delay_s", "mean_queue", "max_queue", "throughput_vph")}))
                if k == 0:
                    ts_keep[(sn, c.name)] = r["queue_ts"].sum(1)
        print("done", sn, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(f"{out}/benchmark.csv", index=False)
    write_summary(df, out)
    plot_results(df, ts_keep, out)
    return df


def write_summary(df, out):
    g = df.groupby(["scenario", "controller"])[["avg_delay_s", "mean_queue", "max_queue", "throughput_vph"]]
    mean, sd = g.mean(), g.std()
    base = "Fixed-time (30/30)"
    lines = ["| Scenario | Controller | Avg delay (s) | Mean queue (veh) | Max queue (veh) | Throughput (veh/h) | Delay vs fixed 30/30 |",
             "|---|---|---|---|---|---|---|"]
    for sn in [s for s in SCENARIO_NAMES if s in df.scenario.unique()]:
        b = mean.loc[(sn, base), "avg_delay_s"]
        for c in df[df.scenario == sn].controller.unique():
            m, s = mean.loc[(sn, c)], sd.loc[(sn, c)]
            imp = "-" if c == base else f"{(m.avg_delay_s - b) / b * 100:+.0f}%"
            lines.append(f"| {sn} | {c} | {m.avg_delay_s:.1f} ± {s.avg_delay_s:.1f} | {m.mean_queue:.1f} ± {s.mean_queue:.1f} | "
                         f"{m.max_queue:.0f} | {m.throughput_vph:.0f} | {imp} |")
    open(f"{out}/summary.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def plot_results(df, ts_keep, out):
    scs = [s for s in SCENARIO_NAMES if s in df.scenario.unique()]
    ctrls = list(df.controller.unique())
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.8))
    x = np.arange(len(scs)); w = 0.8 / len(ctrls)
    for ax, metric, title in zip(axes, ["avg_delay_s", "mean_queue"], ["Average delay per vehicle (s)", "Mean total queue (veh)"]):
        for i, c in enumerate(ctrls):
            d = df[df.controller == c].groupby("scenario")[metric].agg(["mean", "std"]).loc[scs]
            ax.bar(x + i * w, d["mean"], w, yerr=d["std"], label=c, capsize=2)
        ax.set_xticks(x + w * (len(ctrls) - 1) / 2); ax.set_xticklabels(scs, rotation=25); ax.set_title(title)
        ax.grid(axis="y", alpha=.3)
    axes[0].legend(fontsize=8)
    plt.tight_layout(); plt.savefig(f"{out}/benchmark_bars.png", dpi=150); plt.close()

    for sn in ("peak_hour", "surge"):
        if sn not in scs:
            continue
        plt.figure(figsize=(10, 4))
        for c in ctrls:
            q = ts_keep[(sn, c)]
            k = 60
            plt.plot(np.convolve(q, np.ones(k) / k, mode="valid"), label=c)
        plt.xlabel("time (s)"); plt.ylabel("total queue (veh, 60 s moving avg)"); plt.title(f"Queue over time - {sn}")
        plt.legend(fontsize=8); plt.grid(alpha=.3); plt.tight_layout()
        plt.savefig(f"{out}/queue_{sn}.png", dpi=150); plt.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--model", default="models/qtable.npy")
    a = ap.parse_args()
    run_benchmark(a.seeds, model_path=a.model)
