#!/usr/bin/env python3
"""animate.py N out.gif title file1.bin:steps file2.bin:steps ..."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
import numpy as np

N, out, title = int(sys.argv[1]), sys.argv[2], sys.argv[3]
frames = []
for a in sys.argv[4:]:
    f, s = a.rsplit(":", 1)
    frames.append((np.fromfile(f, dtype="<f8").reshape(N + 1, N + 1), int(s)))
fig, ax = plt.subplots(figsize=(5, 4.2))
im = ax.imshow(frames[0][0], origin="lower", extent=[0, 1, 0, 1], cmap="inferno", vmin=0, vmax=1)
fig.colorbar(im, label="u"); ax.set_xlabel("x"); ax.set_ylabel("y")
def upd(k):
    im.set_data(frames[k][0]); ax.set_title(f"{title}, step {frames[k][1]}")
    return (im,)
FuncAnimation(fig, upd, frames=len(frames)).save(out, writer=PillowWriter(fps=3))
print("wrote", out)
