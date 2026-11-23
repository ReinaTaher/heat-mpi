#!/usr/bin/env bash
# Live demo: Cases 1 and 2 across the cluster + heat maps (+ GIF animation).
# Usage: HOSTFILE=hosts [N=64] [P=3] [DECOMP=blocks] [STEPS=400] [MAP=node] [ANIM=0] scripts/demo.sh
# Over Tailscale one step costs 0.1-1 s, so keep STEPS small (400 steps ~ 1-4 min per case).
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/mpi_env.sh
N=${N:-64}; P=${P:-3}; DECOMP=${DECOMP:-blocks}; R=${R:-0.24}; STEPS=${STEPS:-400}; MAP=${MAP:-node}
mkdir -p demo
for c in 1 2; do
  $MPIRUN -np $P --map-by $MAP ./heat --case $c --N $N --r $R --steps $STEPS --decomp $DECOMP --out demo/case$c.bin
  python3 scripts/plot_field.py demo/case$c.bin $N demo/case$c.png "Case $c, N=$N, P=$P, $DECOMP, $STEPS steps"
done
if [ "${ANIM:-0}" = 1 ]; then  # frames at increasing step counts -> GIF
  for c in 1 2; do
    files=()
    for s in $(python3 -c "print(' '.join(str(int($STEPS*(k/12)**2)) for k in range(1,13)))"); do
      $MPIRUN -np $P --map-by $MAP ./heat --case $c --N $N --r $R --steps $s --decomp $DECOMP --out demo/f_$s.bin >/dev/null
      files+=(demo/f_$s.bin:$s)
    done
    python3 scripts/animate.py $N demo/case$c.gif "Case $c" "${files[@]}"
    rm -f demo/f_*.bin
  done
fi
echo "done: demo/case{1,2}.png demo/case{1,2}.gif"
