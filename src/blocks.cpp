// Part 3: 2D block decomposition on a Cartesian process grid.
#include <stdexcept>
#include <utility>

#include "heat.hpp"

Result solve_blocks(const Params& p) {
    int P;
    MPI_Comm_size(MPI_COMM_WORLD, &P);
    const int N = p.N;

    // process grid: dimension 0 = y (rows, Py), dimension 1 = x (columns, Px)
    int dims[2] = {0, 0}, periods[2] = {0, 0};
    MPI_Dims_create(P, 2, dims);
    const int Py = dims[0], Px = dims[1];
    if (Px > N - 1 || Py > N - 1) throw std::runtime_error("blocks: process grid larger than grid");

    MPI_Comm cart;
    MPI_Cart_create(MPI_COMM_WORLD, 2, dims, periods, /*reorder=*/0, &cart);
    int rank, coords[2];
    MPI_Comm_rank(cart, &rank);
    MPI_Cart_coords(cart, rank, 2, coords);
    const int cy = coords[0], cx = coords[1];

    // my block of interior nodes: global i in [i0, i0+nxl), j in [j0, j0+nyl)
    int sx, nxl, sy, nyl;
    split(N - 1, Px, cx, sx, nxl);
    split(N - 1, Py, cy, sy, nyl);
    const int i0 = 1 + sx, j0 = 1 + sy;

    // local array with one ghost layer on each side; local (li,lj) <-> global (i0-1+li, j0-1+lj)
    const int lnx = nxl + 2, lny = nyl + 2;
    std::vector<double> u_old((long)lnx * lny), u_new((long)lnx * lny);
    for (int lj = 0; lj < lny; ++lj)
        for (int li = 0; li < lnx; ++li)
            u_old[idx(li, lj, lnx)] = u_new[idx(li, lj, lnx)] =
                initial_value(p.cas, i0 - 1 + li, j0 - 1 + lj, N);
    // ghost layers on the plate edge hold the Dirichlet values and are never touched

    int down, up, left, right;
    MPI_Cart_shift(cart, 0, 1, &down, &up);     // y direction
    MPI_Cart_shift(cart, 1, 1, &left, &right);  // x direction (MPI_PROC_NULL at edges)

    // a column of the block: nyl values, one per row, stride lnx
    MPI_Datatype column;
    MPI_Type_vector(nyl, 1, lnx, MPI_DOUBLE, &column);
    MPI_Type_commit(&column);

    double t_comm = 0, t_comp = 0;
    MPI_Barrier(cart);
    const double t0 = MPI_Wtime();
    for (long n = 0; n < p.nsteps; ++n) {
        double* u = u_old.data();
        const double ta = MPI_Wtime();
        // rows are contiguous: send nxl values starting at li=1
        MPI_Sendrecv(u + idx(1, nyl, lnx), nxl, MPI_DOUBLE, up, 0,
                     u + idx(1, 0, lnx), nxl, MPI_DOUBLE, down, 0, cart, MPI_STATUS_IGNORE);
        MPI_Sendrecv(u + idx(1, 1, lnx), nxl, MPI_DOUBLE, down, 1,
                     u + idx(1, nyl + 1, lnx), nxl, MPI_DOUBLE, up, 1, cart, MPI_STATUS_IGNORE);
        // columns are strided: derived datatype, starting at lj=1
        MPI_Sendrecv(u + idx(nxl, 1, lnx), 1, column, right, 2,
                     u + idx(0, 1, lnx), 1, column, left, 2, cart, MPI_STATUS_IGNORE);
        MPI_Sendrecv(u + idx(1, 1, lnx), 1, column, left, 3,
                     u + idx(nxl + 1, 1, lnx), 1, column, right, 3, cart, MPI_STATUS_IGNORE);
        const double tb = MPI_Wtime();
        update_region(u, u_new.data(), lnx, 1, nxl, 1, nyl, p.r);
        const double tc = MPI_Wtime();
        t_comm += tb - ta;
        t_comp += tc - tb;
        std::swap(u_old, u_new);
    }
    const double t_total = MPI_Wtime() - t0;
    MPI_Type_free(&column);

    Result res;
    res.px = Px;
    res.py = Py;
    MPI_Reduce(&t_total, &res.t_total, 1, MPI_DOUBLE, MPI_MAX, 0, cart);
    MPI_Reduce(&t_comp, &res.t_comp, 1, MPI_DOUBLE, MPI_MAX, 0, cart);
    MPI_Reduce(&t_comm, &res.t_comm, 1, MPI_DOUBLE, MPI_MAX, 0, cart);
    if (!p.needs_field()) { MPI_Comm_free(&cart); return res; }

    // gather: pack owned block contiguously, Gatherv to rank 0, unpack there
    std::vector<double> mine((long)nxl * nyl);
    for (int lj = 1; lj <= nyl; ++lj)
        for (int li = 1; li <= nxl; ++li)
            mine[idx(li - 1, lj - 1, nxl)] = u_old[idx(li, lj, lnx)];

    std::vector<int> counts, displs;
    std::vector<double> all;
    if (rank == 0) {
        counts.resize(P);
        displs.resize(P);
        int off = 0;
        for (int k = 0; k < P; ++k) {
            int c[2], s, a, t, b;
            MPI_Cart_coords(cart, k, 2, c);
            split(N - 1, Py, c[0], s, a);
            split(N - 1, Px, c[1], t, b);
            counts[k] = a * b;
            displs[k] = off;
            off += a * b;
        }
        all.resize(off);
    }
    MPI_Gatherv(mine.data(), nxl * nyl, MPI_DOUBLE, all.data(), counts.data(), displs.data(),
                MPI_DOUBLE, 0, cart);

    if (rank == 0) {
        const int nx = N + 1;
        res.field.resize((long)nx * nx);
        for (int j = 0; j <= N; ++j)
            for (int i = 0; i <= N; ++i) res.field[idx(i, j, nx)] = initial_value(p.cas, i, j, N);
        for (int k = 0; k < P; ++k) {
            int c[2], s, a, t, b;
            MPI_Cart_coords(cart, k, 2, c);
            split(N - 1, Py, c[0], s, a);
            split(N - 1, Px, c[1], t, b);
            const double* blk = all.data() + displs[k];
            for (int lj = 0; lj < a; ++lj)
                for (int li = 0; li < b; ++li)
                    res.field[idx(1 + t + li, 1 + s + lj, nx)] = blk[idx(li, lj, b)];
        }
    }
    MPI_Comm_free(&cart);
    return res;
}
