// Phase 5: direct FBS target permutation in O(n log n) and a Fenwick Kendall-distance check.
#include <algorithm>
#include <cstdint>
#include <numeric>
#include <vector>

#define API extern "C" __attribute__((visibility("default")))

namespace {
struct Fen {
    int64_t n; std::vector<int64_t> t;
    explicit Fen(int64_t n_) : n(n_), t(n_ + 1, 0) {}
    void add(int64_t i, int64_t d) { for (int64_t x = i + 1; x <= n; x += x & -x) t[x] += d; }
    int64_t sum(int64_t i) const { int64_t s = 0; for (int64_t x = i + 1; x > 0; x -= x & -x) s += t[x]; return s; } // [0..i]
};
}  // namespace

// A: attribute in rs order. Writes pos[t] = rs index at output position t. Returns J (or n if K* = 0).
API int64_t fbs_target_perm(int64_t n, const double* A, const void*, int mu, int64_t k_star, int64_t* pos) {
    std::iota(pos, pos + n, (int64_t)0);
    if (k_star <= 0 || mu == 0) return n;
    // rank-compress attribute values
    std::vector<double> vals(A, A + n);
    std::sort(vals.begin(), vals.end());
    vals.erase(std::unique(vals.begin(), vals.end()), vals.end());
    const int64_t V = (int64_t)vals.size();
    Fen F(V);
    int64_t cum = 0, J = -1, r = 0;
    for (int64_t j = 0; j < n; ++j) {
        int64_t v = std::lower_bound(vals.begin(), vals.end(), A[j]) - vals.begin();
        // mu = +1: earlier strictly smaller values; mu = -1: earlier strictly larger values
        int64_t c = mu > 0 ? (v > 0 ? F.sum(v - 1) : 0) : (j - F.sum(v));
        if (cum + c >= k_star) { J = j; r = k_star - cum; break; }
        cum += c;
        F.add(v, 1);
    }
    if (J < 0) return -1;                       // K* larger than all mu pairs: impossible
    std::vector<int64_t> pre(J);
    std::iota(pre.begin(), pre.end(), (int64_t)0);
    if (mu > 0) std::stable_sort(pre.begin(), pre.end(), [&](int64_t a, int64_t b) { return A[a] > A[b]; });
    else        std::stable_sort(pre.begin(), pre.end(), [&](int64_t a, int64_t b) { return A[a] < A[b]; });
    int64_t t = 0;
    for (int64_t i = 0; i < J - r; ++i) pos[t++] = pre[i];
    pos[t++] = J;
    for (int64_t i = J - r; i < J; ++i) pos[t++] = pre[i];
    return J;                                    // positions J+1.. already identity
}

// Inversions of a permutation p of 0..n-1 (= Kendall distance from the identity / rs order).
API int64_t fbs_kendall_vs_identity(int64_t n, const int64_t* p) {
    Fen F(n);
    int64_t inv = 0;
    for (int64_t i = 0; i < n; ++i) { inv += i - F.sum(p[i]); F.add(p[i], 1); }
    return inv;
}
