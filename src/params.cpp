#include <cstdlib>
#include <sstream>
#include <stdexcept>

#include "heat.hpp"

static const char* USAGE =
    "usage: heat --case {1|2|V} --N <int> --r <float> (--T <float> | --steps <int>)\n"
    "            [--out <file>] [--decomp {serial|strips|blocks}] [--allow-unstable]\n";

Params parse_args(int argc, char** argv) {
    Params p;
    for (int k = 1; k < argc; ++k) {
        std::string a = argv[k], v;
        // accept both "--key value" and "--key=value"
        auto eq = a.find('=');
        if (eq != std::string::npos) { v = a.substr(eq + 1); a = a.substr(0, eq); }
        auto val = [&]() -> std::string {
            if (!v.empty()) return v;
            if (k + 1 >= argc) throw std::runtime_error("missing value for " + a);
            return argv[++k];
        };
        if (a == "--case") p.cas = val();
        else if (a == "--N") p.N = std::atoi(val().c_str());
        else if (a == "--r") p.r_req = std::atof(val().c_str());
        else if (a == "--T") p.T = std::atof(val().c_str());
        else if (a == "--steps") p.steps_req = std::atol(val().c_str());
        else if (a == "--out") p.out = val();
        else if (a == "--decomp") p.decomp = val();
        else if (a == "--allow-unstable") p.allow_unstable = true;
        else if (a == "--help" || a == "-h") throw std::runtime_error(USAGE);
        else throw std::runtime_error("unknown option " + a + "\n" + USAGE);
    }

    if (p.cas != "1" && p.cas != "2" && p.cas != "V")
        throw std::runtime_error("--case must be 1, 2 or V");
    if (p.N < 2) throw std::runtime_error("--N must be >= 2");
    if (p.decomp != "serial" && p.decomp != "strips" && p.decomp != "blocks")
        throw std::runtime_error("--decomp must be serial, strips or blocks");
    if (p.r_req <= 0) throw std::runtime_error("--r must be > 0");
    if ((p.T > 0) == (p.steps_req > 0))
        throw std::runtime_error("give exactly one of --T or --steps\n" + std::string(USAGE));

    p.h = 1.0 / p.N;
    const double dt_max = p.r_req * p.h * p.h / ALPHA;
    if (p.steps_req > 0) {
        p.nsteps = p.steps_req;
        p.dt = dt_max;
    } else {
        // smallest integer number of steps with dt <= dt_max, so T/dt is an integer
        // and the requested r is not exceeded. The tiny tolerance avoids an extra step
        // when T/dt_max is an integer up to round-off.
        const double raw = p.T / dt_max;
        p.nsteps = (long)std::ceil(raw * (1.0 - 1e-12));
        p.dt = p.T / p.nsteps;
    }
    p.r = ALPHA * p.dt / (p.h * p.h);

    if (p.r > R_MAX && !p.allow_unstable) {
        std::ostringstream m;
        m << "refusing to run: r = " << p.r << " exceeds the stability limit r <= 1/4.\n"
          << "Von Neumann analysis (Task 6.3): the amplification factor of the worst\n"
          << "(checkerboard) mode is g = 1 - 8r, and |g| > 1 when r > 1/4, so errors grow\n"
          << "exponentially. Use a smaller --r (or --allow-unstable for Task 6.7).";
        throw std::runtime_error(m.str());
    }
    return p;
}
