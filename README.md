# heat-mpi — Parallel 2D heat diffusion with MPI over Tailscale

## Build
```bash
make            # with mpicxx: heat, hello, pingpong (MPI build); without: serial-only heat
# or
cmake -B build && cmake --build build        # -DHEAT_USE_MPI=OFF for serial-only
```
Flags: `-std=c++17 -O3 -ffp-contract=off` (no FMA → identical results on x86/ARM).
Build at the **same path on every VM** (e.g. `~/heat-mpi`), each VM compiles its own binary.

## Program options (`heat`)
| Option | Meaning |
|---|---|
| `--case 1\|2\|V` | 1: four hot edges · 2: hot top/bottom, cold left/right · V: sin·sin verification |
| `--N n` | intervals per direction (grid has (N+1)² nodes) |
| `--r r` | α·Δt/h²; must be ≤ 1/4, else the program refuses and explains why |
| `--T t` / `--steps k` | final time (Δt chosen so T/Δt is an integer and r is not exceeded) / fixed step count |
| `--out file` | final field: (N+1)² raw little-endian doubles, row-major, row j = y_j, no header |
| `--decomp serial\|strips\|blocks` | serial reference, 1D strips, 2D blocks |
| `--allow-unstable` | skip the stability check (Task 6.7 only) |

`--key=value` is also accepted. Output: one `key=value` line, e.g.
`case=2 decomp=blocks P=4 N=512 r=0.24 dt=... steps=200 T=... t_total=0.0090 t_comp=0.0060 t_comm=0.0032 Px=2 Py=2`
(times = time-stepping loop only, max over ranks; `err_inf`, `err_l2` for case V).

## Run on one VM
```bash
./heat --case V --N 128 --r 0.2 --T 0.05
mpirun -np 2 ./heat --case 2 --N 1024 --r 0.24 --steps 500 --decomp strips --out u.bin
python3 scripts/plot_field.py u.bin 1024        # heat map -> u.png
```

## Run on the cluster
```bash
cp hosts.example hosts       # edit: your Tailscale hostnames, slots = vCPUs
MCA="--mca oob_tcp_if_include tailscale0 --mca btl_tcp_if_include tailscale0 --mca btl tcp,self"
mpirun --hostfile hosts -np 6 $MCA hostname
mpirun --hostfile hosts -np 6 $MCA ./hello
mpirun --hostfile hosts -np 6 $MCA --map-by node ./heat --case 2 --N 2048 --r 0.24 --steps 500 --decomp blocks
```
All scripts accept `HOSTFILE=hosts` (cluster) or run locally without it.

## Scripts (`scripts/`)
| Script | Purpose |
|---|---|
| `convergence.py` | Task 7.2 convergence study → `results/convergence.{txt,csv,png}` |
| `unstable.sh` | Task 6.7, r 5% above the limit → `results/unstable_*.png` |
| `check_correctness.sh` | serial vs strips vs blocks, several P and N, `cmp` bit-for-bit |
| `pingpong_all.sh` + `fit_pingpong.py` | Part 0 latency/bandwidth for same-VM and every pair → `results/pingpong_table.txt` |
| `perf_runs.sh` | Part 4 runs: baseline, strong (map-by node/slot), weak → `results/perf/raw.txt` |
| `analyze_perf.py` | medians, S(P), E(P), comm share, model, predictions → `results/perf/summary.txt`, plots |
| `demo.sh` | live demo: Cases 1 & 2 on the cluster, heat maps + GIF |
| `plot_field.py`, `animate.py` | visualisation |

## Workflow on the cluster (what we ran: heat-reina 4 slots, heat-carla 2, heat-nour 2)
```bash
HOSTS="heat-reina heat-carla heat-nour" scripts/cluster_check.sh      # route, SSH, versions, hello
HOSTS="heat-reina heat-carla heat-nour" scripts/pingpong_all.sh
HOSTFILE=hosts PS="1 2 3 4 5 6 7 8" scripts/check_correctness.sh | tee results/correctness_cluster.txt
# baseline + strong + weak; cross-VM steps cost 0.2-20 s, so few steps, wait for VMs and retry
HOSTFILE=hosts HOSTS="heat-reina heat-carla heat-nour" SLOTS=8 STEPS=10 REPS=1 \
    WAIT=1 RETRIES=3 RUN_TIMEOUT=300 scripts/perf_runs.sh
python3 scripts/analyze_perf.py --slots-per-vm 4
HOSTFILE=hosts N=64 P=3 STEPS=400 scripts/demo.sh        # ~1-4 min per case over Tailscale
```
`perf_runs.sh` options (environment variables): `EXPS` (baseline strong weak), `REPS`, `STEPS`, `R`,
`NS_BASE`, `NS_STRONG`, `WEAK_N0`, `MAPS` (node slot), `PLIST` (process counts), `RUN_TIMEOUT`,
`WAIT=1` (wait until every VM answers before each run), `RETRIES`, `PERF_DIR` (output folder).
Times are analysed per step, so runs with different step counts can be combined.

## Code layout
- `src/heat.hpp` — parameters, indexing `idx()`, initial/boundary values, `stencil()`, `update_region()`, `split()`
- `src/serial.cpp`, `src/strips.cpp`, `src/blocks.cpp` — the three solvers
- `src/main.cpp`, `src/params.cpp` — CLI, output, error norms
- `src/hello.cpp`, `src/pingpong.cpp` — Part 0 tools
