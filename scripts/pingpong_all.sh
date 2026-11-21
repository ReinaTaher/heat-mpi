#!/usr/bin/env bash
# Part 0, step 6: ping-pong on each VM (2 ranks same VM) and for every pair of VMs.
# Usage: HOSTS="heat-a heat-b heat-c" scripts/pingpong_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${HOSTS:?set HOSTS to the list of VM hostnames}"
MCA="--mca oob_tcp_if_include tailscale0 --mca btl_tcp_if_include tailscale0 --mca btl tcp,self"
mkdir -p results/pingpong
H=($HOSTS)
for a in "${H[@]}"; do
  echo ">> same VM: $a"
  mpirun $MCA --host $a:2 -np 2 ./pingpong > results/pingpong/${a}_${a}.csv
done
for ((x=0; x<${#H[@]}; x++)); do for ((y=x+1; y<${#H[@]}; y++)); do
  a=${H[$x]}; b=${H[$y]}
  echo ">> $a <-> $b ($(tailscale ping -c 1 $b 2>&1 | tail -1))"
  tailscale ping -c 3 $b > results/pingpong/${a}_${b}.tailscale.txt 2>&1 || true
  mpirun $MCA --host $a,$b -np 2 ./pingpong > results/pingpong/${a}_${b}.csv
done; done
python3 scripts/fit_pingpong.py
