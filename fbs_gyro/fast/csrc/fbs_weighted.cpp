// Phase 4: Algorithm 2 of arXiv:2611.22352 (FBS, weighted Kemeny distance, priority queue),
// as printed in Appendix C. Min-heap keyed by (c[k], k), c[k] = |S[k] - S[k+1]|, over
// {k : sigma[k] = mu}. Heap removals / key updates (L20, L24) are done by lazy deletion with a
// per-position version stamp, which pops exactly the same (c, k) minimum as an indexed heap.
// Bound (Proposition 4): O((n + K*) log n), versus O(n log n + K*) for Algorithm 1.
// The swap count is still K* (each swap moves N_up - N_down by 2), but the pick order and so
// the output differ from Algorithm 1, and it optimises a different (score-gap weighted) distance.
#include <cmath>
#include <cstdint>
#include <queue>
#include <tuple>
#include <vector>

#define API extern "C" __attribute__((visibility("default")))

static inline int sgn(double x) { return (x > 0) - (x < 0); }

API int64_t fbs_weighted(int64_t n, double* A, double* S, int64_t* R, int mu, int64_t diff,
                         int64_t d_star, int64_t max_swaps) {
    const int64_t m = n > 1 ? n - 1 : 0;
    std::vector<int8_t> sigma(m);
    std::vector<uint32_t> ver(m, 0);
    std::vector<char> inH(m, 0);
    typedef std::tuple<double, int64_t, uint32_t> E;
    std::priority_queue<E, std::vector<E>, std::greater<E>> H;
    for (int64_t k = 0; k < m; ++k) {
        sigma[k] = (int8_t)sgn(A[k + 1] - A[k]);
        if (mu != 0 && sigma[k] == mu) { inH[k] = 1; H.emplace(std::fabs(S[k] - S[k + 1]), k, 0u); }
    }
    int64_t swaps = 0;
    while ((diff < 0 ? -diff : diff) > d_star) {
        if (max_swaps >= 0 && swaps >= max_swaps) break;
        int64_t ks = -1;
        while (!H.empty()) {
            E e = H.top(); H.pop();
            int64_t k = std::get<1>(e);
            if (inH[k] && ver[k] == std::get<2>(e)) { ks = k; break; }
        }
        if (ks < 0) return -1;
        inH[ks] = 0; ++ver[ks];                     // EXTRACT-MIN
        std::swap(R[ks], R[ks + 1]); std::swap(S[ks], S[ks + 1]); std::swap(A[ks], A[ks + 1]);
        for (int64_t l = ks - 1; l <= ks + 1; ++l) {
            if (l < 0 || l >= m) continue;
            int s_old = sigma[l];
            if (l == ks) sigma[l] = (int8_t)(-sigma[l]);
            else sigma[l] = (int8_t)sgn(A[l + 1] - A[l]);
            double c = std::fabs(S[l] - S[l + 1]);
            if (s_old == mu && sigma[l] != mu) { if (inH[l]) { inH[l] = 0; ++ver[l]; } }
            else if (sigma[l] == mu) {             // insert (L22) or key update (L24)
                ++ver[l]; inH[l] = 1; H.emplace(c, l, ver[l]);
            }
        }
        diff -= 2 * mu;
        ++swaps;
    }
    return swaps;
}

// Budgeted FIFO (Algorithm 1 policy) for the early-abort rule: stops after max_swaps.
API int64_t fbs_fifo_budget(int64_t n, double* A, int64_t* R, int mu, int64_t diff, int64_t d_star,
                            int64_t max_swaps) {
    const int64_t m = n > 1 ? n - 1 : 0;
    std::vector<int8_t> sigma(m);
    std::vector<int64_t> nxt(m, -1), prv(m, -1);
    int64_t head = -1, tail = -1, swaps = 0;
    for (int64_t k = 0; k < m; ++k) sigma[k] = (int8_t)sgn(A[k + 1] - A[k]);
    auto insert = [&](int64_t k) { prv[k] = tail; nxt[k] = -1; if (tail == -1) head = k; else nxt[tail] = k; tail = k; };
    auto remove = [&](int64_t k) {
        int64_t p = prv[k], q = nxt[k];
        if (p == -1) head = q; else nxt[p] = q;
        if (q == -1) tail = p; else prv[q] = p;
        prv[k] = nxt[k] = -1;
    };
    if (mu != 0) for (int64_t k = 0; k < m; ++k) if (sigma[k] == mu) insert(k);
    while ((diff < 0 ? -diff : diff) > d_star) {
        if (max_swaps >= 0 && swaps >= max_swaps) break;
        int64_t ks = head;
        if (ks == -1) return -1;
        std::swap(R[ks], R[ks + 1]); std::swap(A[ks], A[ks + 1]);
        for (int64_t l = ks - 1; l <= ks + 1; ++l) {
            if (l < 0 || l >= m) continue;
            int s_old = sigma[l];
            if (l == ks) sigma[l] = (int8_t)(-sigma[l]); else sigma[l] = (int8_t)sgn(A[l + 1] - A[l]);
            if (s_old == mu && sigma[l] != mu) remove(l);
            else if (s_old != mu && sigma[l] == mu) insert(l);
        }
        diff -= 2 * mu;
        ++swaps;
    }
    return swaps;
}
