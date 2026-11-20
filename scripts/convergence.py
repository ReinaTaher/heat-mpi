#!/usr/bin/env python3
"""Task 7.2 convergence study: test V to T=0.05, N=16..256, r fixed.

r = 0.2 makes T/dt an integer for every N (steps = 0.05 N^2 / 0.2).
Writes results/convergence.{txt,csv,png}.
"""
import math
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAT = os.path.join(ROOT, "heat")
OUT = os.path.join(ROOT, "results")
R, T = 0.2, 0.05
NS = [16, 32, 64, 128, 256]


def run(N):
    line = subprocess.run([HEAT, "--case", "V", "--N", str(N), "--r", str(R), "--T", str(T)],
                          check=True, capture_output=True, text=True).stdout.strip()
    raw_out.write(line + "\n")
    return dict(kv.split("=", 1) for kv in line.split())


os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "convergence_raw.txt"), "w") as raw_out:
    rows = [run(N) for N in NS]

lines = [f"{'N':>5} {'h':>10} {'steps':>7} {'err_inf':>12} {'err_l2':>12} {'p_inf':>6} {'p_l2':>6}"]
csv = ["N,h,steps,err_inf,err_l2,p_inf,p_l2"]
prev = None
for d in rows:
    N, h = int(d["N"]), 1.0 / int(d["N"])
    ei, e2 = float(d["err_inf"]), float(d["err_l2"])
    pi = math.log2(prev[0] / ei) if prev else float("nan")
    p2 = math.log2(prev[1] / e2) if prev else float("nan")
    lines.append(f"{N:>5} {h:>10.6f} {d['steps']:>7} {ei:>12.4e} {e2:>12.4e} {pi:>6.3f} {p2:>6.3f}")
    csv.append(f"{N},{h},{d['steps']},{ei},{e2},{pi},{p2}")
    prev = (ei, e2)

table = "\n".join(lines)
print(table)
open(os.path.join(OUT, "convergence.txt"), "w").write(table + "\n")
open(os.path.join(OUT, "convergence.csv"), "w").write("\n".join(csv) + "\n")

hs = [1.0 / int(d["N"]) for d in rows]
e2s = [float(d["err_l2"]) for d in rows]
eis = [float(d["err_inf"]) for d in rows]
plt.figure(figsize=(5, 4))
plt.loglog(hs, e2s, "o-", label=r"$\|e\|_{2,h}$")
plt.loglog(hs, eis, "s-", label=r"$\|e\|_\infty$")
plt.loglog(hs, [e2s[0] * (h / hs[0]) ** 2 for h in hs], "k--", label=r"slope 2 ($h^2$)")
plt.xlabel("h"); plt.ylabel("error at T = 0.05")
plt.title(f"Convergence, test V, r = {R}")
plt.grid(True, which="both", alpha=0.3); plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUT, "convergence.png"), dpi=150)
print("wrote results/convergence.{txt,csv,png}", file=sys.stderr)
