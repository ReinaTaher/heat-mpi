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

    auto t0 = std::chrono::steady_clock::now();
    for (long n = 0; n < p.nsteps; ++n) {
        update_region(u_old.data(), u_new.data(), nx, 1, N - 1, 1, N - 1, p.r);
        std::swap(u_old, u_new);  // swap, never copy
    }
    auto t1 = std::chrono::steady_clock::now();

    Result res;
    res.t_total = res.t_comp = std::chrono::duration<double>(t1 - t0).count();
    res.t_comm = 0.0;
    res.field = std::move(u_old);  // after the last swap, u_old holds level nsteps
    return res;
}
