#!/usr/bin/env bash
# Deliverable 3: compare strips/blocks output with serial, bit for bit (cmp).
# Usage: [HOSTFILE=hosts] [PS="1 2 3 4 6"] scripts/check_correctness.sh
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/mpi_env.sh
PS=${PS:-"1 2 3 4"}
NS=${NS:-"8 9 64 101 256"}
STEPS=${STEPS:-50}
TMP=$(mktemp -d)
pass=0; fail=0
for c in ${CASES:-1 2 V}; do
  for N in $NS; do
    ./heat --case $c --N $N --r 0.24 --steps $STEPS --decomp serial --out $TMP/ref.bin >/dev/null
    for d in strips blocks; do
      for P in $PS; do
        [ $P -gt $((N-1)) ] && continue
        timeout 600 $MPIRUN -np $P ./heat --case $c --N $N --r 0.24 --steps $STEPS --decomp $d --out $TMP/t.bin >/dev/null 2>$TMP/err
        if cmp -s $TMP/ref.bin $TMP/t.bin; then r=PASS; pass=$((pass+1)); else r=FAIL; fail=$((fail+1)); fi
        echo "$r case=$c N=$N decomp=$d P=$P"
      done
    done
  done
done
echo "summary: $pass passed, $fail failed"
rm -rf $TMP
[ $fail -eq 0 ]
