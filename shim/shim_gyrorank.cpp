// Thin C ABI shim over the PATCHED gyrorank header (patched/gyrorank: vendored
// GyroRank @d6bbe77 + equal-xy-batch.patch, the equal-x tie fix). Lane "gyrorank".
// Compiled into its own shared library (libgyrorank.so), so the two headers -- which both declare namespace gyro --
// never share a translation unit or a symbol table entry.
#include <cstdint>
#include "../patched/gyrorank/gyro_rank.hpp"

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
