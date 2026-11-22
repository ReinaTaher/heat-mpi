#!/usr/bin/env bash
# Part 4: all performance runs. Appends tagged summary lines to results/perf/raw.txt.
# Usage (on one VM, all VMs up, nothing else running):
#   HOSTFILE=hosts HOSTS="heat-a heat-b heat-c" SLOTS=6 scripts/perf_runs.sh
# Optional: EXPS="baseline strong weak"  REPS=3  STEPS=500  R=0.24  RUN_TIMEOUT=900  WAIT=1  RETRIES=3
#           Over Tailscale each step costs ~2 RTT (25-100 ms), so use e.g. STEPS=50 for multi-VM runs.
#           NS_BASE="512 1024 2048 4096 8192"  NS_STRONG="512 2048 8192"  WEAK_N0=1024  MAPS="node slot"  PLIST="5 6 7 8"
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/mpi_env.sh
: "${HOSTS:?set HOSTS (VM hostnames)}"; : "${SLOTS:?set SLOTS (total slots in hostfile)}"
EXPS=${EXPS:-"baseline strong weak"}
REPS=${REPS:-3}; STEPS=${STEPS:-500}; R=${R:-0.24}
NS_BASE=${NS_BASE:-"512 1024 2048 4096 8192"}
NS_STRONG=${NS_STRONG:-"512 2048 8192"}
WEAK_N0=${WEAK_N0:-1024}
OUT=${PERF_DIR:-results/perf}/raw.txt
mkdir -p ${PERF_DIR:-results/perf}
echo "# $(date "+%F %T") HOSTS=$HOSTS SLOTS=$SLOTS STEPS=$STEPS R=$R" >> $OUT

wait_hosts() {  # block until every VM answers over SSH (a laptop on Wi-Fi can drop out for a while)
  for h in $HOSTS; do
    until timeout 40 ssh -o BatchMode=yes -o ConnectTimeout=30 $h true 2>/dev/null; do
      echo "waiting for $h $(date "+%T")" >&2; sleep 30
    done
  done
}

run() {  # run "<tags>" "<mpirun args>" "<heat args>"; with WAIT=1 waits for the VMs and retries
  local tags="$1" margs="$2" hargs="$3" line k
  for k in $(seq ${RETRIES:-1}); do
    [ "${WAIT:-0}" = 1 ] && wait_hosts
    if line=$(timeout ${RUN_TIMEOUT:-900} $MPIRUN $margs ./heat --case 2 --r $R --steps $STEPS $hargs); then
      echo "$tags $line" | tee -a $OUT; return 0
    fi
    echo "FAILED (try $k): $tags $margs $hargs" >&2
    for h in $HOSTS; do timeout 10 ssh -o BatchMode=yes $h "pkill -9 -x heat" 2>/dev/null || true; done
  done
  return 0
}

for e in $EXPS; do case $e in
baseline)  # serial time per step and per node on each VM
  for h in $HOSTS; do for N in $NS_BASE; do for k in $(seq $REPS); do
    run "exp=baseline host=$h rep=$k" "--host $h -np 1" "--N $N --decomp serial"
  done; done; done ;;
strong)    # fixed N, P = 1..SLOTS, two placements
  for N in $NS_STRONG; do for map in ${MAPS:-node slot}; do for P in ${PLIST:-$(seq 1 $SLOTS)}; do
    for d in strips blocks; do for k in $(seq $REPS); do
      run "exp=strong map=$map rep=$k" "-np $P --map-by $map" "--N $N --decomp $d"
    done; done
  done; done; done ;;
weak)      # ~WEAK_N0^2 nodes per process
  for P in ${PLIST:-$(seq 1 $SLOTS)}; do
    N=$(python3 -c "import math; print(round($WEAK_N0*math.sqrt($P)))")
    for d in strips blocks; do for k in $(seq $REPS); do
      run "exp=weak map=node rep=$k" "-np $P --map-by node" "--N $N --decomp $d"
    done; done
  done ;;
esac; done
