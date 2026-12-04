// fbs_core: compiled port of the frozen FBS Algorithm 1 loop (fbs_gyro/fbs.py).
// Same policy (k* = head of the FIFO list L, inserts at the tail), same tie rule
// (sigma = 0 is never eligible), same arithmetic on the same doubles, so the output
// order is identical to the frozen reference. fbs.py itself is not touched.
#include <algorithm>
#include <cstdint>
#include <vector>

#define API extern "C" __attribute__((visibility("default")))

static inline int sgn(double x) { return (x > 0) - (x < 0); }

// Strictly discordant pairs (i<j, a[i] > a[j]) by bottom-up merge sort, and tied pairs.
API void fbs_counts(int64_t n, const double* a, int64_t* n_down, int64_t* n_tied) {
    std::vector<double> arr(a, a + n), buf(n);
    int64_t inv = 0;
    for (int64_t w = 1; w < n; w *= 2) {
        for (int64_t lo = 0; lo < n; lo += 2 * w) {
            int64_t mid = std::min(lo + w, n), hi = std::min(lo + 2 * w, n);
            int64_t i = lo, j = mid, k = lo;
            while (i < mid && j < hi) {
                if (arr[j] < arr[i]) { buf[k++] = arr[j++]; inv += mid - i; }
                else buf[k++] = arr[i++];
            }
            while (i < mid) buf[k++] = arr[i++];
            while (j < hi) buf[k++] = arr[j++];
        }
        arr.swap(buf);
    }
    *n_down = inv;
    // arr is now sorted ascending: count runs of equal values.
    int64_t tied = 0, run = 1;
    for (int64_t i = 1; i <= n; ++i) {
        if (i < n && arr[i] == arr[i - 1]) ++run;
        else { tied += run * (run - 1) / 2; run = 1; }
    }
    *n_tied = n > 0 ? tied : 0;
}

// Alg.1 L5-L24 on A (attribute in rs order) and R (item ids in rs order), in place.
// diff = N_up - N_down at the start; returns the number of swaps, or -1 if L empties early.
API int64_t fbs_fifo(int64_t n, double* A, int64_t* R, int mu, int64_t diff, int64_t d_star) {
    const int64_t m = n > 1 ? n - 1 : 0;
    std::vector<int8_t> sigma(m);
    std::vector<int64_t> nxt(m, -1), prv(m, -1);
    int64_t head = -1, tail = -1, swaps = 0;
    for (int64_t k = 0; k < m; ++k) sigma[k] = (int8_t)sgn(A[k + 1] - A[k]);
    auto insert = [&](int64_t k) {
        prv[k] = tail; nxt[k] = -1;
        if (tail == -1) head = k; else nxt[tail] = k;
        tail = k;
    };
    auto remove = [&](int64_t k) {
        int64_t p = prv[k], q = nxt[k];
        if (p == -1) head = q; else nxt[p] = q;
        if (q == -1) tail = p; else prv[q] = p;
        prv[k] = nxt[k] = -1;
    };
    if (mu != 0)
        for (int64_t k = 0; k < m; ++k) if (sigma[k] == mu) insert(k);
    while ((diff < 0 ? -diff : diff) > d_star) {
        int64_t ks = head;
        if (ks == -1) return -1;
        std::swap(R[ks], R[ks + 1]);
        std::swap(A[ks], A[ks + 1]);
        for (int64_t l = ks - 1; l <= ks + 1; ++l) {
            if (l < 0 || l >= m) continue;
            int s_old = sigma[l];
            if (l == ks) sigma[l] = (int8_t)(-sigma[l]);
            else sigma[l] = (int8_t)sgn(A[l + 1] - A[l]);
            if (s_old == mu && sigma[l] != mu) remove(l);
            else if (s_old != mu && sigma[l] == mu) insert(l);
        }
        diff -= 2 * mu;
        ++swaps;
    }
    return swaps;
}
