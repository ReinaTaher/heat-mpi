#include <chrono>
#include <utility>

#include "heat.hpp"

Result solve_serial(const Params& p) {
    const int N = p.N, nx = N + 1;
    std::vector<double> u_old((long)nx * nx), u_new((long)nx * nx);

    // initial condition + Dirichlet boundary in BOTH arrays (boundary never updated)
    for (int j = 0; j <= N; ++j)
        for (int i = 0; i <= N; ++i)
            u_old[idx(i, j, nx)] = u_new[idx(i, j, nx)] = initial_value(p.cas, i, j, N);

    const double r = p.r;
    auto t0 = std::chrono::steady_clock::now();
    for (long n = 0; n < p.nsteps; ++n) {
        const double* uo = u_old.data();
        double* un = u_new.data();
        for (int j = 1; j < N; ++j) {
            const double* c = uo + idx(0, j, nx);  // row j
            const double* s = c - nx;              // row j-1 (south)
            const double* no = c + nx;             // row j+1 (north)
            double* o = un + idx(0, j, nx);
            for (int i = 1; i < N; ++i)
                o[i] = stencil(c[i], c[i - 1], c[i + 1], s[i], no[i], r);
        }
        std::swap(u_old, u_new);  // swap, never copy
    }
    auto t1 = std::chrono::steady_clock::now();

    Result res;
    res.t_total = res.t_comp = std::chrono::duration<double>(t1 - t0).count();
    res.t_comm = 0.0;
    res.field = std::move(u_old);  // after the last swap, u_old holds level nsteps
    return res;
}
