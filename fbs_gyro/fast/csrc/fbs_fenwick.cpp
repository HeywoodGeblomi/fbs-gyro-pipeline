// Phase 2: FBS with a Fenwick-tree index over the eligible flags e[k] = (sigma[k] == mu).
// Pick = leftmost eligible k (O(log n) Fenwick descent); each flag change is an O(log n)
// point update. K* is unchanged (Observation 1: every eligible swap is worth 2, Theorem 1),
// but the pick order differs from the frozen FIFO head, so the output order can differ.
//
// Fenwick layout (1-based tree array of size n+1, add / prefix-sum loops on x & -x) follows
// the FenwickSum design in PrymGyroSort cpp/include/gyro_rank.hpp:78-97
// (https://github.com/HeywoodGeblomi/PrymGyroSort @ 31e5f49, vendored here as
// vendor/prymgyrosort/gyro_rank.hpp). This file is written independently and adds a
// prefix-search descent, which FenwickSum does not expose. fbs_fenwick_prym.cpp uses
// gyro::FenwickSum itself, unchanged, from the vendored header.
#include <algorithm>
#include <cstdint>
#include <vector>

#define API extern "C" __attribute__((visibility("default")))

static inline int sgn(double x) { return (x > 0) - (x < 0); }

namespace {
struct Fenwick {
    int64_t n, top;
    std::vector<int32_t> t;
    explicit Fenwick(int64_t n_) : n(n_), top(1), t(n_ + 1, 0) { while (top * 2 <= n) top *= 2; }
    void add(int64_t i, int32_t d) { for (int64_t x = i + 1; x <= n; x += x & -x) t[x] += d; }
    // smallest 0-based i with prefix_sum(i) >= 1, or -1 when empty
    int64_t first() const {
        int64_t pos = 0;
        for (int64_t step = top; step > 0; step >>= 1)
            if (pos + step <= n && t[pos + step] < 1) pos += step;   // prefix(pos+step) == 0
        return pos < n ? pos : -1;
    }
};
}  // namespace

API int64_t fbs_fenwick(int64_t n, double* A, int64_t* R, int mu, int64_t diff, int64_t d_star) {
    const int64_t m = n > 1 ? n - 1 : 0;
    std::vector<int8_t> sigma(m);
    Fenwick F(m);
    for (int64_t k = 0; k < m; ++k) {
        sigma[k] = (int8_t)sgn(A[k + 1] - A[k]);
        if (mu != 0 && sigma[k] == mu) F.add(k, 1);
    }
    int64_t swaps = 0;
    while ((diff < 0 ? -diff : diff) > d_star) {
        int64_t ks = F.first();
        if (ks < 0) return -1;
        std::swap(R[ks], R[ks + 1]);
        std::swap(A[ks], A[ks + 1]);
        for (int64_t l = ks - 1; l <= ks + 1; ++l) {
            if (l < 0 || l >= m) continue;
            int s_old = sigma[l];
            if (l == ks) sigma[l] = (int8_t)(-sigma[l]);
            else sigma[l] = (int8_t)sgn(A[l + 1] - A[l]);
            if (s_old == mu && sigma[l] != mu) F.add(l, -1);
            else if (s_old != mu && sigma[l] == mu) F.add(l, 1);
        }
        diff -= 2 * mu;
        ++swaps;
    }
    return swaps;
}
