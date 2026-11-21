// Part 0: ping-pong between rank 0 and rank 1, m = 8 B .. 16 MiB (powers of two).
// Output (rank 0): CSV  host0,host1,bytes,reps,rtt_s,oneway_s
#include <mpi.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);
    if (size != 2) {
        if (rank == 0) std::fprintf(stderr, "pingpong: run with exactly 2 processes\n");
        MPI_Abort(MPI_COMM_WORLD, 1);
    }
    const long max_bytes = (argc > 1) ? std::atol(argv[1]) : (16L << 20);

    char hosts[2][MPI_MAX_PROCESSOR_NAME] = {};
    int len;
    MPI_Get_processor_name(hosts[rank], &len);
    MPI_Bcast(hosts[1], MPI_MAX_PROCESSOR_NAME, MPI_CHAR, 1, MPI_COMM_WORLD);

    std::vector<char> buf(max_bytes);
    if (rank == 0) std::printf("host0,host1,bytes,reps,rtt_s,oneway_s\n");
    for (long m = 8; m <= max_bytes; m *= 2) {
        // many repetitions for small messages, fewer for large ones (slow network)
        const int reps = (int)std::clamp(64L * 1024 * 1024 / m, 5L, 200L);
        const int other = 1 - rank;
        for (int w = 0; w < (m <= 65536 ? 10 : 2); ++w) {  // warm-up (connection setup, page faults)
            if (rank == 0) {
                MPI_Send(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD);
                MPI_Recv(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
            } else {
                MPI_Recv(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
                MPI_Send(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD);
            }
        }
        MPI_Barrier(MPI_COMM_WORLD);
        const double t0 = MPI_Wtime();
        for (int k = 0; k < reps; ++k) {
            if (rank == 0) {
                MPI_Send(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD);
                MPI_Recv(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
            } else {
                MPI_Recv(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
                MPI_Send(buf.data(), m, MPI_CHAR, other, 0, MPI_COMM_WORLD);
            }
        }
        const double rtt = (MPI_Wtime() - t0) / reps;
        if (rank == 0) {
            std::printf("%s,%s,%ld,%d,%.9e,%.9e\n", hosts[0], hosts[1], m, reps, rtt, rtt / 2);
            std::fflush(stdout);
        }
    }
    MPI_Finalize();
    return 0;
}
