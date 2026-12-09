// Exact weak-dominance counting (CDQ divide and conquer + Fenwick), used for the exact
// BrokenLocks count and the 231 certificate (fbs_gyro/lock_cert.py).
// Not thread-safe: the recursion keeps its working state in file-level variables.
// fbs_count_le(n, m, Y, out): out[u] = #{ v != u : Y[v][t] <= Y[u][t] for all t < m }.
// Y holds dense ranks in [0, n). Identical vectors count each other (caller subtracts).
// Complexity O(n log^{m-1} n) for m >= 2 (O(n log n) for m <= 2).
#include <algorithm>
#include <cstdint>
#include <vector>
using std::int64_t; using std::vector;

namespace {
int M;                       // dims
const int32_t* Yu;           // unique points, row-major, nu x M
const int64_t* W;            // weights (multiplicity)
int64_t* C;                  // per-unique-point counts
vector<int64_t> fen;         // Fenwick over ranks
int FN;

struct It { int32_t id; int32_t src; };   // src: 1 source, 0 query (one item may appear twice)
inline int32_t y(int id, int t) { return Yu[(int64_t)id * M + t]; }
inline void fadd(int i, int64_t w) { for (++i; i <= FN; i += i & -i) fen[i] += w; }
inline int64_t fsum(int i) { int64_t s = 0; for (++i; i > 0; i -= i & -i) s += fen[i]; return s; }

const int LEAF = 48;

// count pairs (source s, query q) with y(s,t) <= y(q,t) for t in [k, M)
void rb(vector<It>& a, int k) {
    size_t ns = 0; for (auto& e : a) ns += e.src;
    if (ns == 0 || ns == a.size()) return;
    if (k == M) {
        int64_t tot = 0; for (auto& e : a) if (e.src) tot += W[e.id];
        for (auto& e : a) if (!e.src) C[e.id] += tot;
        return;
    }
    if ((int64_t)ns * (int64_t)(a.size() - ns) <= LEAF * LEAF / 2) {
        for (auto& q : a) if (!q.src)
            for (auto& s : a) if (s.src) {
                bool ok = true;
                for (int t = k; t < M; ++t) if (y(s.id, t) > y(q.id, t)) { ok = false; break; }
                if (ok) C[q.id] += W[s.id];
            }
        return;
    }
    std::sort(a.begin(), a.end(), [k](const It& p, const It& q) {
        int32_t yp = y(p.id, k), yq = y(q.id, k);
        if (yp != yq) return yp < yq;
        return p.src > q.src;            // sources first on ties (weak <=)
    });
    if (k == M - 1) {
        int64_t acc = 0;
        for (auto& e : a) { if (e.src) acc += W[e.id]; else C[e.id] += acc; }
        return;
    }
    if (k == M - 2) {
        for (auto& e : a) { if (e.src) fadd(y(e.id, k + 1), W[e.id]); else C[e.id] += fsum(y(e.id, k + 1)); }
        for (auto& e : a) if (e.src) fadd(y(e.id, k + 1), -W[e.id]);
        return;
    }
    size_t h = a.size() / 2;
    {
        vector<It> cross; cross.reserve(a.size());
        for (size_t i = 0; i < h; ++i) if (a[i].src) cross.push_back(a[i]);
        for (size_t i = h; i < a.size(); ++i) if (!a[i].src) cross.push_back(a[i]);
        rb(cross, k + 1);
    }
    vector<It> A(a.begin(), a.begin() + h), B(a.begin() + h, a.end());
    a.clear(); a.shrink_to_fit();
    rb(A, k); { vector<It>().swap(A); }
    rb(B, k);
}

// unique points sorted lexicographically, ids lo..hi-1: v < u in index => v lex-smaller
void cdq(int lo, int hi) {
    if (hi - lo <= 1) return;
    if (hi - lo <= LEAF) {
        for (int u = lo; u < hi; ++u) for (int v = lo; v < u; ++v) {
            bool ok = true;
            for (int t = 1; t < M; ++t) if (y(v, t) > y(u, t)) { ok = false; break; }
            if (ok) C[u] += W[v];
        }
        return;
    }
    int mid = (lo + hi) / 2;
    cdq(lo, mid); cdq(mid, hi);
    vector<It> a; a.reserve(hi - lo);
    for (int i = lo; i < mid; ++i) a.push_back({i, 1});
    for (int i = mid; i < hi; ++i) a.push_back({i, 0});
    rb(a, 1);
}
}  // namespace

extern "C" {
__attribute__((visibility("default")))
void fbs_count_le(int32_t n, int32_t m, const int32_t* Y, int64_t* out) {
    if (n == 0) return;
    vector<int32_t> ord(n);
    for (int i = 0; i < n; ++i) ord[i] = i;
    std::sort(ord.begin(), ord.end(), [&](int a, int b) {
        for (int t = 0; t < m; ++t) {
            int32_t ya = Y[(int64_t)a * m + t], yb = Y[(int64_t)b * m + t];
            if (ya != yb) return ya < yb;
        }
        return a < b;
    });
    vector<int32_t> uy; vector<int64_t> w; vector<int32_t> grp(n);
    uy.reserve((size_t)n * m);
    for (int i = 0; i < n; ++i) {
        int r = ord[i];
        bool same = i > 0;
        if (same) { int p = ord[i - 1];
            for (int t = 0; t < m; ++t) if (Y[(int64_t)r * m + t] != Y[(int64_t)p * m + t]) { same = false; break; } }
        if (!same) { for (int t = 0; t < m; ++t) uy.push_back(Y[(int64_t)r * m + t]); w.push_back(0); }
        w.back() += 1; grp[r] = (int)w.size() - 1;
    }
    int nu = (int)w.size();
    vector<int64_t> c(nu, 0);
    M = m; Yu = uy.data(); W = w.data(); C = c.data();
    FN = n + 1; fen.assign(FN + 1, 0);
    cdq(0, nu);
    for (int i = 0; i < n; ++i) out[i] = c[grp[i]] + w[grp[i]] - 1;
}
}
