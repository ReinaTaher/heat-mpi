// Part 2: 1D strip decomposition with halo exchange (MPI_Sendrecv).
#include <stdexcept>
#include <utility>

#include "heat.hpp"

Result solve_strips(const Params& p) {
    int rank, P;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &P);
    const int N = p.N, nx = N + 1;
    if (P > N - 1) throw std::runtime_error("strips: need P <= N-1 (every rank owns >= 1 row)");

    // interior rows 1..N-1 split among ranks; rank 0 = bottom strip
    int start, nloc;
    split(N - 1, P, rank, start, nloc);
    const int j0 = 1 + start;  // global row of local row 1

    // local rows: 0 = ghost below, 1..nloc = owned, nloc+1 = ghost above
    // local row lj <-> global row j0 - 1 + lj
    const int nrows = nloc + 2;
    std::vector<double> u_old((long)nrows * nx), u_new((long)nrows * nx);
    for (int lj = 0; lj < nrows; ++lj)
        for (int i = 0; i <= N; ++i)
            u_old[idx(i, lj, nx)] = u_new[idx(i, lj, nx)] =
                initial_value(p.cas, i, j0 - 1 + lj, N);
    // For rank 0 / P-1 the outer ghost row IS the plate boundary row; it is never
    // received into (neighbour = MPI_PROC_NULL) nor updated, so it keeps its value.

    const int up = (rank + 1 < P) ? rank + 1 : MPI_PROC_NULL;
    const int down = (rank > 0) ? rank - 1 : MPI_PROC_NULL;

    double t_comm = 0, t_comp = 0;
    MPI_Barrier(MPI_COMM_WORLD);
    const double t0 = MPI_Wtime();
    for (long n = 0; n < p.nsteps; ++n) {
        double* u = u_old.data();
        const double ta = MPI_Wtime();
        // 1) top owned row -> up; bottom ghost <- down
        MPI_Sendrecv(u + idx(0, nloc, nx), nx, MPI_DOUBLE, up, 0,
                     u + idx(0, 0, nx), nx, MPI_DOUBLE, down, 0,
                     MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        // 2) bottom owned row -> down; top ghost <- up
        MPI_Sendrecv(u + idx(0, 1, nx), nx, MPI_DOUBLE, down, 1,
                     u + idx(0, nloc + 1, nx), nx, MPI_DOUBLE, up, 1,
                     MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        const double tb = MPI_Wtime();
        update_region(u, u_new.data(), nx, 1, N - 1, 1, nloc, p.r);
        const double tc = MPI_Wtime();
        t_comm += tb - ta;
        t_comp += tc - tb;
        std::swap(u_old, u_new);
    }
    const double t_total = MPI_Wtime() - t0;

    Result res;
    MPI_Reduce(&t_total, &res.t_total, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);
    MPI_Reduce(&t_comp, &res.t_comp, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);
    MPI_Reduce(&t_comm, &res.t_comm, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);
    res.py = P;
    if (!p.needs_field()) return res;

    // gather owned rows into the full field on rank 0 (boundary rows set there)
    std::vector<int> counts, displs;
    if (rank == 0) {
        res.field.resize((long)nx * nx);
        for (int j = 0; j <= N; ++j)
            for (int i = 0; i <= N; ++i) res.field[idx(i, j, nx)] = initial_value(p.cas, i, j, N);
        counts.resize(P);
        displs.resize(P);
        for (int k = 0; k < P; ++k) {
            int s, c;
            split(N - 1, P, k, s, c);
            counts[k] = c * nx;
            displs[k] = (1 + s) * nx;
        }
    }
    MPI_Gatherv(u_old.data() + idx(0, 1, nx), nloc * nx, MPI_DOUBLE,
                rank == 0 ? res.field.data() : nullptr, counts.data(), displs.data(),
                MPI_DOUBLE, 0, MPI_COMM_WORLD);
    return res;
}
