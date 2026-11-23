#!/usr/bin/env python3
"""Part 4 analysis: medians, speed-up/efficiency, weak scaling, comm share,
performance model (measured and ts = 1 us), strips-vs-blocks predictions.

Inputs : results/perf/raw.txt, results/pingpong_fit.json
Usage  : scripts/analyze_perf.py [--slots-per-vm 2]
Outputs: results/perf/summary.txt and results/perf/*.png
"""
import argparse, json, math, os
from collections import defaultdict
from statistics import median

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
ap = argparse.ArgumentParser()
ap.add_argument("--slots-per-vm", type=int, default=2)
ap.add_argument("--total-slots", type=int, default=0, help="slots in the hostfile (default: VMs x slots-per-vm)")
ap.add_argument("--dir", default="results/perf", help="folder with raw.txt (plots/summary written there)")
args = ap.parse_args()
SPV = args.slots_per_vm
OUT = args.dir
summary = []
def say(s=""):
    print(s); summary.append(s)

# ------------------------------------------------------------------ load
runs = []
for line in open(f"{OUT}/raw.txt"):
    if line.startswith("#") or "=" not in line:
        continue
    d = dict(kv.split("=", 1) for kv in line.split())
    for k in ("P", "N", "steps", "Px", "Py"):
        if k in d: d[k] = int(d[k])
    for k in ("t_total", "t_comp", "t_comm"):
        d[k] = float(d[k])
    if d.get("exp") in ("strong", "weak") and d["steps"] != 500:
        # multi-VM runs over Tailscale use fewer steps; rescale to 500-step equivalent
        for k in ("t_total", "t_comp", "t_comm"):
            d[k] *= 500 / d["steps"]
        d["steps"] = 500
    runs.append(d)

def med(rows, key):
    v = [r[key] for r in rows]
    return median(v), (min(v), max(v))

# ------------------------------------------------------------------ baseline
say("== Single-node baseline (serial, median of reps) ==")
say(f"{'host':<16}{'N':>6}{'t/step [ms]':>14}{'t/node [ns]':>13}{'spread %':>10}")
base = defaultdict(list)
for r in runs:
    if r["exp"] == "baseline":
        base[(r["host"], r["N"])].append(r)
tnode_host = defaultdict(dict)
for (h, N), rows in sorted(base.items()):
    m, (lo, hi) = med(rows, "t_comp")
    steps = rows[0]["steps"]
    tn = m / steps / (N - 1) ** 2
    tnode_host[h][N] = tn
    say(f"{h:<16}{N:>6}{1e3*m/steps:>14.3f}{1e9*tn:>13.3f}{100*(hi-lo)/m:>10.1f}")
# model uses the SLOWEST VM (everyone waits for it)
Ns_b = sorted({N for h in tnode_host for N in tnode_host[h]})
tnode = {N: max(tnode_host[h][N] for h in tnode_host if N in tnode_host[h]) for N in Ns_b}
def t_node(N):  # log-log interpolation / extrapolation
    xs = np.log(Ns_b); ys = np.log([tnode[n] for n in Ns_b])
    return float(np.exp(np.interp(np.log(N), xs, ys)))

# ------------------------------------------------------------------ network
fit = json.load(open("results/pingpong_fit.json"))
same = [v for v in fit.values() if v["same_vm"]]
cross = [v for v in fit.values() if not v["same_vm"]] or same
NET = {"same": (max(v["ts"] for v in same), max(v["tw_per_byte"] for v in same)),
       "cross": (max(v["ts"] for v in cross), max(v["tw_per_byte"] for v in cross))}
say()
say("== Network parameters used by the model (worst pair) ==")
for k, (ts, tw) in NET.items():
    say(f"{k:<6} ts = {ts*1e6:9.1f} us   bandwidth = {1e-6/tw:9.1f} MB/s")

# ------------------------------------------------------------------ model
def dims_create(P):  # same result as MPI_Dims_create(P, 2): dims[0] >= dims[1]
    b = int(math.isqrt(P))
    while P % b: b -= 1
    return P // b, b   # (Py, Px)

def t_comm(N, P, decomp, ts, tw):
    if P == 1: return 0.0
    if decomp == "strips":
        return 2 * (ts + 8 * (N + 1) * tw)                 # 2 Sendrecv of one row
    Py, Px = dims_create(P)
    t = 0.0
    if Py > 1: t += 2 * (ts + 8 * math.ceil((N - 1) / Px) * tw)  # row messages
    if Px > 1: t += 2 * (ts + 8 * math.ceil((N - 1) / Py) * tw)  # column messages
    return t

def t_step(N, P, decomp, map_="node", net=None):
    if net is None:
        net = NET["same"] if (map_ == "slot" and P <= SPV) else NET["cross"]
    nloc = math.ceil((N - 1) ** 2 / P)
    return nloc * t_node(N) + t_comm(N, P, decomp, *net)

# ------------------------------------------------------------------ strong scaling
strong = defaultdict(list)
for r in runs:
    if r["exp"] == "strong":
        strong[(r["N"], r["decomp"], r["map"], r["P"])].append(r)
Ns_s = sorted({k[0] for k in strong})
say()
say("== Strong scaling (median t_total per step [ms], S, E, comm share) ==")
for N in Ns_s:
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    for decomp, mk in (("strips", "o"), ("blocks", "s")):
        for map_, ls in (("node", "-"), ("slot", "--")):
            Ps = sorted(P for (n, d, m, P) in strong if (n, d, m) == (N, decomp, map_))
            if not Ps or 1 not in Ps: continue
            T = {P: med(strong[(N, decomp, map_, P)], "t_total")[0] for P in Ps}
            C = {P: median(r["t_comm"] / r["t_total"] for r in strong[(N, decomp, map_, P)]) for P in Ps}
            steps = strong[(N, decomp, map_, 1)][0]["steps"]
            S = [T[1] / T[P] for P in Ps]
            E = [s / P for s, P in zip(S, Ps)]
            lab = f"{decomp}, map-by {map_}"
            ax[0].plot(Ps, S, mk + ls, label=lab)
            ax[1].plot(Ps, E, mk + ls, label=lab)
            ax[2].plot(Ps, [100 * C[P] for P in Ps], mk + ls, label=lab)
            Sm = [t_step(N, 1, decomp) / t_step(N, P, decomp, map_) for P in Ps]
            ax[0].plot(Ps, Sm, ls, color="gray", lw=1, alpha=0.7)
            say(f"N={N} {lab}")
            for P, s, e in zip(Ps, S, E):
                spread = med(strong[(N, decomp, map_, P)], "t_total")[1]
                say(f"   P={P:<3} t/step={1e3*T[P]/steps:9.3f} ms  S={s:6.2f}  E={e:5.2f}  "
                    f"comm={100*C[P]:5.1f}%  model t/step={1e3*t_step(N,P,decomp,map_):9.3f} ms  "
                    f"spread=[{1e3*spread[0]/steps:.3f},{1e3*spread[1]/steps:.3f}]")
    Pmax = max(k[3] for k in strong)
    ax[0].plot([1, Pmax], [1, Pmax], "k:", lw=1, label="ideal")
    for a, t in zip(ax, ("speed-up S(P) (gray = model)", "efficiency E(P)", "communication share [%]")):
        a.set_xlabel("P"); a.set_title(f"N = {N}: {t}"); a.grid(alpha=0.3)
    ax[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(f"{OUT}/strong_N{N}.png", dpi=130); plt.close(fig)

# ------------------------------------------------------------------ weak scaling
weak = defaultdict(list)
for r in runs:
    if r["exp"] == "weak":
        weak[(r["decomp"], r["P"])].append(r)
if weak:
    say()
    say("== Weak scaling (map-by node) ==")
    plt.figure(figsize=(5.5, 4))
    for decomp, mk in (("strips", "o-"), ("blocks", "s-")):
        Ps = sorted(P for (d, P) in weak if d == decomp)
        T = [med(weak[(decomp, P)], "t_total")[0] for P in Ps]
        Nw = [weak[(decomp, P)][0]["N"] for P in Ps]
        steps = weak[(decomp, Ps[0])][0]["steps"]
        plt.plot(Ps, T, mk, label=decomp)
        plt.plot(Ps, [steps * t_step(n, P, decomp) for n, P in zip(Nw, Ps)], "--", color="gray", lw=1)
        for P, t, n in zip(Ps, T, Nw):
            say(f"   {decomp:<7} P={P:<3} N={n:<6} t_total={t:8.3f} s")
    plt.xlabel("P"); plt.ylabel("run time [s]"); plt.title("Weak scaling (gray = model)")
    plt.grid(alpha=0.3); plt.legend(); plt.tight_layout(); plt.savefig(f"{OUT}/weak.png", dpi=130)

# ------------------------------------------------------------------ model questions
say()
say("== Model: strips vs blocks, time per step [ms] (map-by node, measured ts/tw) ==")
say(f"{'P':>3}{'N':>7}{'strips':>12}{'blocks':>12}  faster")
for P in (4, 8):
    for N in (512, 2048, 8192):
        s, b = t_step(N, P, "strips"), t_step(N, P, "blocks")
        say(f"{P:>3}{N:>7}{1e3*s:>12.3f}{1e3*b:>12.3f}  {'strips' if s < b else 'blocks'}")

def crossover(P, net, decomp="strips"):
    for N in range(16, 65537, 16):
        if t_step(N, P, decomp, net=net) < t_step(N, 1, decomp, net=net):
            return N
    return None

nvm = len({v["host0"] for v in fit.values()})
say()
say("== Crossover: smallest N for which P processes beat 1 (model) ==")
REAL = (1e-6, 1 / 10e9)  # real cluster: ts = 1 us, 10 GB/s
for P in sorted({2, nvm, args.total_slots or nvm * SPV}):
    say(f"   P={P:<3} tailscale: N >= {crossover(P, NET['cross'])}   "
        f"real cluster (ts=1us, 10 GB/s): N >= {crossover(P, REAL)}")

say()
say("== Model on a real cluster (ts = 1 us, 10 GB/s): predicted speed-up ==")
for N in (512, 2048, 8192):
    say(f"   N={N:<5} " + "  ".join(
        f"P={P}: S={t_step(N,1,'blocks',net=REAL)/t_step(N,P,'blocks',net=REAL):5.2f}"
        for P in (2, 4, 8, 16)))

open(f"{OUT}/summary.txt", "w").write("\n".join(summary) + "\n")
print(f"\nwrote {OUT}/summary.txt and plots in {OUT}/")
