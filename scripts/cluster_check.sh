#!/usr/bin/env bash
# Pre-flight check of the cluster: Tailscale route, SSH, Open MPI version, code version,
# then hello world across all VMs.  Usage: HOSTS="heat-a heat-b heat-c" scripts/cluster_check.sh
set -uo pipefail
cd "$(dirname "$0")/.."
: "${HOSTS:?set HOSTS to the VM hostnames}"
MCA="--mca oob_tcp_if_include tailscale0 --mca btl_tcp_if_include tailscale0 --mca btl tcp,self"
me=$(hostname); ok=1
printf "%-14s %-10s %-5s %-8s %-9s %s\n" host route ssh openmpi commit binary
for h in $HOSTS; do
  route="self"
  [ "$h" != "$me" ] && route=$(tailscale ping -c 1 --timeout 5s "$h" 2>&1 | grep -oE "via DERP|via [0-9.:]+" | head -1 | sed 's/via [0-9].*/direct/;s/via DERP/DERP/')
  if out=$(ssh -o ConnectTimeout=8 -o BatchMode=yes "$h" \
      'cd ~/heat-mpi 2>/dev/null && echo "$(mpirun --version | head -1 | grep -oE "[0-9]+\.[0-9]+\.[0-9]+") $(git rev-parse --short HEAD) $(test -x heat && echo yes || echo NO)"' 2>/dev/null); then
    read -r ver commit bin <<<"$out"
    printf "%-14s %-10s %-5s %-8s %-9s %s\n" "$h" "${route:-?}" ok "$ver" "$commit" "$bin"
  else
    printf "%-14s %-10s %-5s\n" "$h" "${route:-unreachable}" FAIL; ok=0
  fi
done
[ $ok = 1 ] || { echo "fix SSH first (ssh-copy-id mpi@<host>, then ssh <host> once by hand)"; exit 1; }
echo "-- hello across all VMs (hostfile: hosts) --"
n=$(awk '!/^#/ && /slots=/ {split($2,a,"="); s+=a[2]} END{print s}' hosts)
timeout 60 mpirun --hostfile hosts -np "$n" $MCA ./hello | sort -k6 | uniq -c -f5 || echo "mpirun failed or hung (check same Open MPI version, same path ~/heat-mpi, tailscale0 MCA flags)"
