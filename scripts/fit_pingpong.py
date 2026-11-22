#!/usr/bin/env python3
"""Fit t_msg(m) = ts + m*tw to the one-way ping-pong times.
ts from small messages (m <= 64 B, median), tw from a least-squares fit on m >= 1 MiB (or on the 3 largest sizes measured,
if the run over Tailscale did not reach 1 MiB before the timeout).
Writes results/pingpong_table.txt, results/pingpong_fit.json, results/pingpong.png."""
import glob, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
fits, rows = {}, []
plt.figure(figsize=(6, 4.5))
for f in sorted(glob.glob("results/pingpong/*.csv")):
    d = np.genfromtxt(f, delimiter=",", names=True, dtype=None, encoding=None)
    m, t = d["bytes"].astype(float), d["oneway_s"].astype(float)
    a, b = str(d["host0"][0]), str(d["host1"][0])
    pair = os.path.basename(f)[:-4]
    ts = float(np.median(t[m <= 64]))
    sizes = np.unique(m)
    big = m >= min(1 << 20, sizes[-3] if len(sizes) >= 3 else sizes[-1])
    tw = float(np.polyfit(m[big], t[big], 1)[0]) if big.sum() >= 2 else float("nan")
    route = "same VM"
    tsf = f[:-4] + ".tailscale.txt"
    if os.path.exists(tsf):
        txt = open(tsf).read()
        route = "DERP (relay)" if "DERP" in txt else ("direct" if " via " in txt else "?")
    fits[pair] = {"host0": a, "host1": b, "same_vm": a == b, "route": route,
                  "ts": ts, "tw_per_byte": tw, "bandwidth_MBps": 1e-6 / tw}
    rows.append(f"{pair:<30} {route:<13} {ts*1e6:>10.1f} {1e-6/tw:>12.1f}")
    plt.loglog(m, t, "o-", ms=3, label=pair)
plt.xlabel("message size m [bytes]"); plt.ylabel("one-way time [s]")
plt.grid(True, which="both", alpha=0.3); plt.legend(fontsize=7); plt.tight_layout()
plt.savefig("results/pingpong.png", dpi=150)
table = f"{'pair':<30} {'route':<13} {'ts [us]':>10} {'BW [MB/s]':>12}\n" + "\n".join(rows)
print(table)
open("results/pingpong_table.txt", "w").write(table + "\n")
json.dump(fits, open("results/pingpong_fit.json", "w"), indent=2)
