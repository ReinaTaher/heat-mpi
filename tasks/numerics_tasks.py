#!/usr/bin/env python3
"""Programs for background-notes Tasks 3.2(c), 3.5 and 4.1. Output -> tasks/out/"""
import math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, "tasks_output.txt"), "w")
def p(s=""): print(s); log.write(s + "\n")

D2 = lambda f, x, h: (f(x - h) - 2 * f(x) + f(x + h)) / h**2
exact = -math.sin(1.0)

# Task 3.2(c)
p("Task 3.2(c): D2 sin(x) at x=1, exact f''(1) = -sin 1")
p(f"{'h':>8} {'|D2f - f''|':>14} {'ratio':>7} {'p_obs':>6} {'h^2/12|f4|':>12}")
prev = None
for h in [0.1, 0.05, 0.025, 0.0125]:
    e = abs(D2(math.sin, 1.0, h) - exact)
    r = prev / e if prev else float("nan")
    p(f"{h:>8} {e:>14.4e} {r:>7.3f} {math.log2(r) if prev else float('nan'):>6.3f} {h*h/12*math.sin(1):>12.4e}")
    prev = e

# Task 3.5
p("\nTask 3.5: round-off, h = 1e-1 .. 1e-10")
hs = [10.0**-k for k in range(1, 11)]
es = [abs(D2(math.sin, 1.0, h) - exact) for h in hs]
for h, e in zip(hs, es):
    p(f"  h={h:7.0e}  error={e:.3e}")
eps = np.finfo(float).eps
hopt = (48 * eps) ** 0.25
p(f"  theory: error ~ h^2/12 |f''''| + 4 eps |f| / h^2  -> min at h ~ (48 eps)^(1/4) = {hopt:.1e}")
plt.figure(figsize=(5, 4))
plt.loglog(hs, es, "o-", label="measured")
plt.loglog(hs, [h * h / 12 * math.sin(1) for h in hs], "--", label=r"truncation $h^2/12\,|f''''|$")
plt.loglog(hs, [4 * eps * math.sin(1) / h**2 for h in hs], ":", label=r"round-off $4\varepsilon|f|/h^2$")
plt.xlabel("h"); plt.ylabel("error"); plt.title("Task 3.5: D2 sin at x=1")
plt.legend(fontsize=8); plt.grid(True, which="both", alpha=0.3); plt.tight_layout()
plt.savefig(os.path.join(OUT, "task3_5.png"), dpi=150)

# Task 4.1
lam = 50.0
def euler(dt, implicit=False):
    n = round(1.0 / dt); u = 1.0
    for _ in range(n):
        u = u / (1 + lam * dt) if implicit else u * (1 - lam * dt)
    return u, n
p("\nTask 4.1: u' = -50 u, u(0)=1, t in [0,1]; theory: forward Euler stable iff dt <= 2/50 = 0.04")
p("(b) forward Euler |u(1)| for dt around 0.04:")
for n in [20, 24, 25, 26, 30]:
    dt = 1.0 / n
    p(f"   dt=1/{n}={dt:.5f}  lam*dt={lam*dt:.3f}  u(1)={euler(dt)[0]: .4e}")
p("(c) error at t=1 (exact e^-50 = %.3e)" % math.exp(-50))
p(f"   {'dt':>9} {'error':>11} {'ratio':>7}")
prev = None; dts = [1/100, 1/200, 1/400, 1/800, 1/1600, 1/3200]; errs = []
for dt in dts:
    e = abs(euler(dt)[0] - math.exp(-50)); errs.append(e)
    p(f"   {dt:>9.6f} {e:>11.3e} {prev/e if prev else float('nan'):>7.3f}"); prev = e
p("   (relative error |u_n - u|/u at t=0.1 for clarity:)")
prev = None
for dt in dts:
    n = round(0.1 / dt); u = (1 - lam * dt) ** n; ex = math.exp(-5)
    e = abs(u - ex) / ex
    p(f"   dt={dt:.6f} rel.err(t=0.1)={e:.3e} ratio={prev/e if prev else float('nan'):.3f}"); prev = e
p("(d) backward Euler u(1) for large dt (never blows up):")
for dt in [0.04, 0.05, 0.1, 0.25, 0.5]:
    p(f"   dt={dt}  u(1)={euler(dt, True)[0]:.4e}")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for dt in [0.01, 0.035, 0.042]:
    n = round(1/dt); t = np.arange(n + 1) * dt
    ax[0].plot(t, (1 - lam*dt) ** np.arange(n + 1), label=f"FE dt={dt}")
ax[0].set_ylim(-3, 3); ax[0].set_title("forward Euler, λ=50"); ax[0].legend(); ax[0].grid(alpha=.3)
for dt in [0.01, 0.1, 0.25]:
    n = round(1/dt); t = np.arange(n + 1) * dt
    ax[1].plot(t, (1/(1 + lam*dt)) ** np.arange(n + 1), "o-", ms=3, label=f"BE dt={dt}")
ax[1].set_title("backward Euler, λ=50"); ax[1].legend(); ax[1].grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "task4_1.png"), dpi=150)
