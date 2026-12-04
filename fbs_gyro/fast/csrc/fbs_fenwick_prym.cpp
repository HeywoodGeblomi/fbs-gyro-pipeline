// Phase 2 (variant): the same leftmost-eligible policy as fbs_fenwick.cpp, but the index is
// gyro::FenwickSum from the vendored PrymGyroSort header (cpp/include/gyro_rank.hpp:78-97,
// https://github.com/HeywoodGeblomi/PrymGyroSort @ 31e5f49), used unchanged. FenwickSum only
// exposes add() and prefix_sum(), so the leftmost eligible position is found by binary search
// over prefix_sum: O(log^2 n) per pick instead of O(log n).
// License: the vendored header keeps its upstream AGPLv3/commercial terms (see VENDORED.md);
// this compiled library includes it, exactly like shim/shim_prymgyrosort.cpp does.
#include <cstdint>
#include <vector>
#include "../../../vendor/prymgyrosort/gyro_rank.hpp"

#define API extern "C" __attribute__((visibility("default")))

static inline int sgn(double x) { return (x > 0) - (x < 0); }

API int64_t fbs_fenwick_prym(int64_t n, double* A, int64_t* R, int mu, int64_t diff, int64_t d_star) {
    const int64_t m = n > 1 ? n - 1 : 0;
    std::vector<int8_t> sigma(m);
    gyro::FenwickSum F((uint32_t)m);
    int64_t count = 0;
    for (int64_t k = 0; k < m; ++k) {
        sigma[k] = (int8_t)sgn(A[k + 1] - A[k]);
        if (mu != 0 && sigma[k] == mu) { F.add((uint32_t)k, 1); ++count; }
    }
    int64_t swaps = 0;
    while ((diff < 0 ? -diff : diff) > d_star) {
        if (count == 0) return -1;
        int64_t lo = 0, hi = m - 1;                 // smallest i with prefix_sum(i) >= 1
        while (lo < hi) {
            int64_t mid = (lo + hi) / 2;
            if (F.prefix_sum((int32_t)mid) >= 1) hi = mid; else lo = mid + 1;
        }
        int64_t ks = lo;
        std::swap(R[ks], R[ks + 1]);
        std::swap(A[ks], A[ks + 1]);
        for (int64_t l = ks - 1; l <= ks + 1; ++l) {
            if (l < 0 || l >= m) continue;
            int s_old = sigma[l];
            if (l == ks) sigma[l] = (int8_t)(-sigma[l]);
            else sigma[l] = (int8_t)sgn(A[l + 1] - A[l]);
            if (s_old == mu && sigma[l] != mu) { F.add((uint32_t)l, -1); --count; }
            else if (s_old != mu && sigma[l] == mu) { F.add((uint32_t)l, 1); ++count; }
        }
        diff -= 2 * mu;
        ++swaps;
    }
    return swaps;
}
