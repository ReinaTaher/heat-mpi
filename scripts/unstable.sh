#!/usr/bin/env bash
# Task 6.7: run 5% above the stability limit (r = 1.05 * 1/4) and plot the result.
set -euo pipefail
cd "$(dirname "$0")/.."
N=64
for steps in 50 150 300; do
  ./heat --case 1 --N $N --r 0.2625 --steps $steps --allow-unstable --out results/unstable_$steps.bin
  python3 scripts/plot_field.py results/unstable_$steps.bin $N results/unstable_$steps.png \
    "Case 1, r=0.2625 (5% > 1/4), $steps steps"
done
# stable reference
./heat --case 1 --N $N --r 0.25 --steps 300 --out results/stable_300.bin
python3 scripts/plot_field.py results/stable_300.bin $N results/stable_300.png "Case 1, r=0.25, 300 steps"
rm -f results/*.bin
