// Thin C ABI shim over the vendored, UNPATCHED gyrorank header (GyroRank main @d6bbe77,
// equal-x batching bug intact). Kept as the legacy broken control: lane "gyrorank_legacy".
// Compiled into its own shared library (libgyrorank_legacy.so), so the two headers -- which both declare namespace gyro --
// never share a translation unit or a symbol table entry.
#include <cstdint>
#include "../vendor/gyrorank/gyro_rank.hpp"

extern "C" {
#define SHIM_API __attribute__((visibility("default")))

// Calls gyro::exact_rank_2d_fenwick exactly as declared in the vendored header.
SHIM_API void shim_exact_rank_2d_fenwick(const double* matrix, uint32_t n, uint32_t m,
                                int32_t* ranks_out, int32_t* dom_out) {
    gyro::exact_rank_2d_fenwick(matrix, n, m, ranks_out, dom_out);
}

// Calls gyro::execute_gyro_rank (the header's public entry point).
SHIM_API void shim_execute_gyro_rank(const double* matrix, uint32_t n, uint32_t m,
                            int32_t* ranks_out, int32_t* dom_out) {
    gyro::execute_gyro_rank(matrix, n, m, ranks_out, dom_out);
}

}
