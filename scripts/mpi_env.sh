# Sourced by the run scripts. Set HOSTFILE=hosts to run on the cluster;
# without it, everything runs locally on one machine (for testing).
if [ -n "${HOSTFILE:-}" ]; then
  MPIRUN="mpirun --hostfile $HOSTFILE --mca oob_tcp_if_include tailscale0 --mca btl_tcp_if_include tailscale0 --mca btl tcp,self"
else
  MPIRUN="mpirun --oversubscribe"
fi
