# heat-mpi — Parallel 2D heat diffusion with MPI over Tailscale

## Build
```bash
make            # uses mpicxx if installed (MPI build), else a serial-only build
# or
cmake -B build && cmake --build build        # -DHEAT_USE_MPI=OFF for serial-only
```
Flags: `-std=c++17 -O3 -ffp-contract=off` (no FMA → identical results on x86/ARM).

## Run
```bash
./heat --case V --N 128 --r 0.2 --T 0.05                 # verification test
./heat --case 2 --N 1024 --r 0.24 --steps 500 --out u.bin
python3 scripts/plot_field.py u.bin 1024                  # heat map -> u.png
```

| Option | Meaning |
|---|---|
| `--case 1\|2\|V` | 1: four hot edges · 2: hot top/bottom, cold left/right · V: sin·sin verification |
| `--N n` | intervals per direction (grid has (N+1)² nodes) |
| `--r r` | α·Δt/h² (must be ≤ 1/4, else the program refuses) |
| `--T t` / `--steps k` | final time (Δt chosen so T/Δt is an integer and r is not exceeded) / fixed step count |
| `--out file` | write final field: (N+1)² raw little-endian doubles, row-major, row j = y_j, no header |
| `--decomp serial\|strips\|blocks` | decomposition (strips/blocks: Parts 2–3, TODO) |
| `--allow-unstable` | skip the stability check (only for Task 6.7) |
| `--key=value` | also accepted |

Output: one line, e.g.
`case=V decomp=serial P=1 N=64 r=0.2 dt=4.88e-05 steps=1024 T=0.05 t_total=... t_comp=... t_comm=... err_inf=... err_l2=...`
(timings = time-stepping loop only; errors only for case V).

## Cluster (Part 0)
TODO: hostfile, mpirun command line (`--mca oob_tcp_if_include tailscale0 --mca btl_tcp_if_include tailscale0 --mca btl tcp,self`).

## Scripts
- `scripts/convergence.py` — Task 7.2 convergence study → `results/convergence.{txt,csv,png}`
- `scripts/unstable.sh` — Task 6.7 (r 5% above the limit) → `results/unstable_*.png`
- `scripts/plot_field.py` — heat map of a field file
