// Shared definitions for the 2D heat solver (serial, strips, blocks).
#pragma once
#include <cmath>
#include <string>
#include <vector>

#ifdef HEAT_USE_MPI
#include <mpi.h>
#endif

// ---------------------------------------------------------------- parameters
struct Params {
    std::string cas = "1";        // "1", "2" or "V"
    int N = 128;                  // intervals per direction (nodes 0..N)
    double r_req = 0.2;           // requested r = alpha*dt/h^2
    double T = -1.0;              // final time (if given)
    long steps_req = -1;          // fixed number of steps (if given)
    std::string out;              // output field file ("" = none)
    std::string decomp = "serial";
    bool allow_unstable = false;  // only for Task 6.7

    // derived (filled by finalize())
    double h = 0.0, dt = 0.0, r = 0.0;  // r = effective alpha*dt/h^2 actually used
    long nsteps = 0;

    // the full field is only gathered to rank 0 when it is used (file output or error vs exact);
    // timing runs skip the gather, which costs minutes over a slow network
    bool needs_field() const { return !out.empty() || cas == "V"; }
};

constexpr double ALPHA = 1.0;
constexpr double R_MAX = 0.25;  // 2D stability limit (Task 6.3): r <= 1/4

// Throws std::runtime_error with a readable message on bad input.
Params parse_args(int argc, char** argv);

// ---------------------------------------------------------------- grid
// Row-major (ny rows of nx values), row j = line y_j, i varies fastest.
// The single indexing function used everywhere.
inline long idx(int i, int j, int nx) { return (long)j * nx + i; }

// ---------------------------------------------------------------- problem
// Initial value at GLOBAL node (i, j); boundary nodes get their Dirichlet value.
// Uses global indices so every decomposition produces identical numbers.
inline double initial_value(const std::string& cas, int i, int j, int N) {
    const bool bottom_top = (j == 0 || j == N);
    const bool left_right = (i == 0 || i == N);
    if (cas == "1") return (bottom_top || left_right) ? 1.0 : 0.0;
    if (cas == "2") {
        if (bottom_top) return 1.0;    // hot top/bottom, corners included
        if (left_right) return 0.0;    // cold left/right
        return 0.0;
    }
    // case V: sin(pi x) sin(pi y), exactly 0 on the boundary
    if (bottom_top || left_right) return 0.0;
    const double x = (double)i / N, y = (double)j / N;
    return std::sin(M_PI * x) * std::sin(M_PI * y);
}

inline double exact_V(int i, int j, int N, double t) {
    const double x = (double)i / N, y = (double)j / N;
    return std::sin(M_PI * x) * std::sin(M_PI * y) * std::exp(-2.0 * M_PI * M_PI * ALPHA * t);
}

// The explicit 5-point update (Task 5.2):
//   u_new = u + r (u_W + u_E + u_S + u_N - 4u)
// The order of operations is fixed here so that every version (serial, strips,
// blocks, GPU) rounds identically -> bit-for-bit equal output.
inline double stencil(double c, double w, double e, double s, double n, double r) {
    return c + r * ((((w + e) + s) + n) - 4.0 * c);
}

// Update nodes i in [i_lo, i_hi], j in [j_lo, j_hi] of a local array with row
// length nx. Used by every decomposition so they all execute the same arithmetic.
inline void update_region(const double* uo, double* un, int nx,
                          int i_lo, int i_hi, int j_lo, int j_hi, double r) {
    for (int j = j_lo; j <= j_hi; ++j) {
        const double* c = uo + idx(0, j, nx);  // row j
        const double* s = c - nx;              // row j-1 (south)
        const double* n = c + nx;              // row j+1 (north)
        double* o = un + idx(0, j, nx);
        for (int i = i_lo; i <= i_hi; ++i)
            o[i] = stencil(c[i], c[i - 1], c[i + 1], s[i], n[i], r);
    }
}

// Split n items among P parts as evenly as possible: the first n % P parts get
// one extra. Part k gets [start, start+count) (0-based).
inline void split(int n, int P, int k, int& start, int& count) {
    const int base = n / P, extra = n % P;
    count = base + (k < extra ? 1 : 0);
    start = k * base + (k < extra ? k : extra);
}

// ---------------------------------------------------------------- results
struct Result {
    std::vector<double> field;  // full (N+1)^2 grid, valid on rank 0 only
    double t_total = 0, t_comp = 0, t_comm = 0;  // seconds (max over ranks)
    int px = 1, py = 1;         // process grid (blocks)
};

Result solve_serial(const Params& p);
#ifdef HEAT_USE_MPI
Result solve_strips(const Params& p);
Result solve_blocks(const Params& p);
#endif

void write_field(const std::string& path, const std::vector<double>& u);
