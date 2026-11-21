#include <algorithm>
#include <cstdio>
#include <cstring>
#include <stdexcept>

#include "heat.hpp"

void write_field(const std::string& path, const std::vector<double>& u) {
    // raw doubles, no header; x86-64 and ARM64 are both little-endian
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) throw std::runtime_error("cannot open " + path);
    if (std::fwrite(u.data(), sizeof(double), u.size(), f) != u.size())
        throw std::runtime_error("short write to " + path);
    std::fclose(f);
}

int main(int argc, char** argv) {
    int rank = 0, size = 1;
#ifdef HEAT_USE_MPI
    MPI_Init(&argc, &argv);
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);
#endif
    int status = 0;
    try {
        Params p = parse_args(argc, argv);

        Result res;
        if (p.decomp == "serial") {
            if (size != 1) throw std::runtime_error("--decomp serial must run with P=1");
            res = solve_serial(p);
        } else {
#ifdef HEAT_USE_MPI
            res = (p.decomp == "strips") ? solve_strips(p) : solve_blocks(p);
#else
            throw std::runtime_error("this build has no MPI: only --decomp serial");
#endif
        }

        if (rank == 0) {
            if (!p.out.empty()) write_field(p.out, res.field);

            std::printf("case=%s decomp=%s P=%d N=%d r=%.6g dt=%.6g steps=%ld T=%.6g "
                        "t_total=%.6f t_comp=%.6f t_comm=%.6f",
                        p.cas.c_str(), p.decomp.c_str(), size, p.N, p.r, p.dt, p.nsteps,
                        p.nsteps * p.dt, res.t_total, res.t_comp, res.t_comm);
            if (p.decomp == "blocks") std::printf(" Px=%d Py=%d", res.px, res.py);
            if (p.cas == "V") {
                const int N = p.N, nx = N + 1;
                const double t = p.nsteps * p.dt;
                double einf = 0, e2 = 0;
                for (int j = 0; j <= N; ++j)
                    for (int i = 0; i <= N; ++i) {
                        double e = res.field[idx(i, j, nx)] - exact_V(i, j, N, t);
                        einf = std::max(einf, std::fabs(e));
                        e2 += e * e;
                    }
                e2 = std::sqrt(p.h * p.h * e2);  // ||e||_{2,h} = (dx dy sum e^2)^(1/2)
                std::printf(" err_inf=%.6e err_l2=%.6e", einf, e2);
            }
            std::printf("\n");
        }
    } catch (const std::exception& e) {
        if (rank == 0) std::fprintf(stderr, "heat: %s\n", e.what());
        status = 1;
    }
#ifdef HEAT_USE_MPI
    MPI_Finalize();
#endif
    return status;
}
