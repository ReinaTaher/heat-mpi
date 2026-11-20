#!/usr/bin/env python3
"""Heat map of a field file: plot_field.py u.bin N [out.png] [title]"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

path, N = sys.argv[1], int(sys.argv[2])
png = sys.argv[3] if len(sys.argv) > 3 else path.rsplit(".", 1)[0] + ".png"
title = sys.argv[4] if len(sys.argv) > 4 else path

u = np.fromfile(path, dtype="<f8").reshape(N + 1, N + 1)  # row j = y_j
plt.figure(figsize=(5, 4.2))
plt.imshow(u, origin="lower", extent=[0, 1, 0, 1], cmap="inferno")
plt.colorbar(label="u")
plt.xlabel("x"); plt.ylabel("y"); plt.title(title)
plt.tight_layout()
plt.savefig(png, dpi=150)
print(f"wrote {png}  (min={u.min():.4g}, max={u.max():.4g})")
