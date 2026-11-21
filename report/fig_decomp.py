#!/usr/bin/env python3
"""Figure: strip and block decompositions with ghost layers (report/decomp.png)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
cols = ["#4C78A8", "#F58518", "#54A24B", "#B279A2", "#E45756", "#72B7B2"]
# strips: N-1 = 10 interior rows, P = 3 -> 4,3,3
a = ax[0]; rows = [4, 3, 3]; y = 1
a.add_patch(Rectangle((0, 0), 12, 12, fill=False, lw=2))
for k, n in enumerate(rows):
    a.add_patch(Rectangle((1, y), 10, n, color=cols[k], alpha=0.55))
    a.text(6, y + n / 2, f"rank {k}: {n} rows", ha="center", va="center", fontsize=10)
    for g in (y - 1, y + n):  # ghost rows
        a.add_patch(Rectangle((0.15 + 0.1 * k, g + 0.15), 11.7, 0.7, fill=False, ec=cols[k], ls="--", lw=1.4))
    y += n
a.text(6, 0.5, "boundary row j=0 (= ghost of rank 0)", ha="center", va="center", fontsize=8)
a.text(6, 11.5, "boundary row j=N (= ghost of rank P-1)", ha="center", va="center", fontsize=8)
a.set_title("1D strips (N=11, P=3): dashed = ghost rows,\nMPI_Sendrecv up/down, MPI_PROC_NULL at plate edges")
# blocks: 2x3 grid
a = ax[1]; a.add_patch(Rectangle((0, 0), 12, 12, fill=False, lw=2))
xs, ys = [(1, 5), (6, 5)], [(1, 4), (5, 3), (8, 3)]
k = 0
for cy, (y0, h) in enumerate(ys):
    for cx, (x0, w) in enumerate(xs):
        a.add_patch(Rectangle((x0, y0), w, h, color=cols[k], alpha=0.55))
        a.text(x0 + w / 2, y0 + h / 2, f"({cy},{cx})", ha="center", va="center", fontsize=10)
        k += 1
x0, y0, w, h = 6, 5, 5, 3  # ghost layer of block (1,1)
for (gx, gy, gw, gh) in [(x0, y0 - 1, w, 1), (x0, y0 + h, w, 1), (x0 - 1, y0, 1, h), (x0 + w, y0, 1, h)]:
    a.add_patch(Rectangle((gx + .1, gy + .1), gw - .2, gh - .2, fill=False, ec="k", ls="--", lw=1.4))
a.annotate("rows: contiguous\n(nxl doubles)", (8.5, 8.5), (8.6, 10.4), fontsize=8, ha="center", arrowprops=dict(arrowstyle="->"))
a.annotate("columns: MPI_Type_vector\n(nyl, 1, lnx)", (5.5, 6.5), (2.5, 10.4), fontsize=8, ha="center", arrowprops=dict(arrowstyle="->"))
a.set_title("2D blocks (P=6, Py×Px = 3×2, MPI_Cart_create):\ndashed = ghost layer of block (1,1); corners not exchanged")
for a in ax:
    a.set_xlim(-0.3, 12.3); a.set_ylim(-0.3, 12.3); a.set_aspect("equal"); a.axis("off")
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "decomp.png"), dpi=150)
