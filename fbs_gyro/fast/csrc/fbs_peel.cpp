// Pareto peel layers in d dimensions (lower is better), longest-chain form:
//   layer(p) = 1 + max layer over rows q that weakly dominate p
// (q <= p in every coordinate, q != p). Identical rows are incomparable and share a
// layer. Matches fbs_gyro/oracle.py for d = 2.
//
// Method: deduplicate rows, sort the unique rows lexicographically (every dominator
// of p precedes p), compress coordinates to ranks, then
//   d = 1  layer = position among distinct values
//   d = 2  one sweep + Fenwick prefix-max over y                     O(n log n)
//   d >= 3 CDQ divide and conquer over the lexicographic index (left half solved
//          before it feeds the right half), with an offline static dominance-max
//          for the contribution step over dims 1..d-1:
//            2 dims left: sort + Fenwick prefix-max                   O(m log m)
//            k > 2 dims: divide and conquer on the first remaining dim
//          Total O(n log^{d-1} n): O(n log^2 n) for d = 3.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <numeric>
#include <vector>

namespace {

struct Ctx {
    uint32_t u = 0, d = 0;
    std::vector<int32_t> R;      // u x d coordinate ranks (row-major)
    std::vector<int32_t> val;    // current layer of each unique row
    std::vector<int32_t> fen;    // Fenwick prefix-max, size u + 1, kept all-zero between uses
    int32_t c(uint32_t i, uint32_t k) const { return R[(size_t)i * d + k]; }
    void fen_upd(int32_t pos, int32_t v) {
        for (int32_t k = pos + 1; k <= (int32_t)u; k += k & -k) if (fen[k] < v) fen[k] = v;
    }
    int32_t fen_q(int32_t pos) const {
        int32_t s = 0;
        for (int32_t k = pos + 1; k > 0; k -= k & -k) if (fen[k] > s) s = fen[k];
        return s;
    }
    void fen_clear(int32_t pos) {
        for (int32_t k = pos + 1; k <= (int32_t)u; k += k & -k) fen[k] = 0;
    }
};

struct Item { uint32_t id; bool src; };

// For every query item q: val[q] = max(val[q], 1 + max{val[s] : s source, s_k <= q_k for
// k in dims[di..]}). Sources' val are final.
void static_max(Ctx& C, std::vector<Item>& items, uint32_t di) {
    const uint32_t nd = C.d - di;
    if (items.empty()) return;
    bool anyq = false, anys = false;
    for (auto& it : items) (it.src ? anys : anyq) = true;
    if (!anyq || !anys) return;
    const uint32_t k0 = di;
    auto by_k0 = [&](const Item& a, const Item& b) {
        int32_t ca = C.c(a.id, k0), cb = C.c(b.id, k0);
        if (ca != cb) return ca < cb;
        return a.src && !b.src;          // sources first on ties (<= is inclusive)
    };
    std::sort(items.begin(), items.end(), by_k0);
    if (nd == 1) {
        int32_t best = 0;
        for (auto& it : items) {
            if (it.src) best = std::max(best, C.val[it.id]);
            else if (best) C.val[it.id] = std::max(C.val[it.id], best + 1);
        }
        return;
    }
    if (nd == 2) {
        const uint32_t k1 = di + 1;
        for (auto& it : items) {
            if (it.src) C.fen_upd(C.c(it.id, k1), C.val[it.id]);
            else {
                int32_t b = C.fen_q(C.c(it.id, k1));
                if (b) C.val[it.id] = std::max(C.val[it.id], b + 1);
            }
        }
        for (auto& it : items) if (it.src) C.fen_clear(C.c(it.id, k1));
        return;
    }
    // nd >= 3: split by position in k0 order; left sources feed right queries on dims di+1..
    if (items.size() < 2) return;
    size_t mid = items.size() / 2;
    std::vector<Item> L(items.begin(), items.begin() + mid), Rr(items.begin() + mid, items.end());
    std::vector<Item> cross;
    cross.reserve(items.size());
    for (auto& it : L) if (it.src) cross.push_back(it);
    for (auto& it : Rr) if (!it.src) cross.push_back(it);
    static_max(C, cross, di + 1);
    static_max(C, L, di);
    static_max(C, Rr, di);
}

void cdq(Ctx& C, uint32_t l, uint32_t r) {
    if (r - l < 2) return;
    uint32_t m = l + (r - l) / 2;
    cdq(C, l, m);
    std::vector<Item> items;
    items.reserve(r - l);
    for (uint32_t i = l; i < m; ++i) items.push_back({i, true});
    for (uint32_t i = m; i < r; ++i) items.push_back({i, false});
    static_max(C, items, 1);   // index order covers dim 0 (lexicographic sort)
    cdq(C, m, r);
}

}  // namespace

extern "C" {
#define PEEL_API __attribute__((visibility("default")))

// X: n x d row-major float64 (C-contiguous). out: n int32 layers (1 = undominated).
PEEL_API void fbs_peel_layers(const double* X, uint32_t n, uint32_t d, int32_t* out) {
    if (n == 0) return;
    if (d == 0) { std::fill(out, out + n, 1); return; }
    std::vector<uint32_t> ord(n);
    std::iota(ord.begin(), ord.end(), 0u);
    auto lexless = [&](uint32_t a, uint32_t b) {
        const double* pa = X + (size_t)a * d; const double* pb = X + (size_t)b * d;
        for (uint32_t k = 0; k < d; ++k) if (pa[k] != pb[k]) return pa[k] < pb[k];
        return false;
    };
    std::sort(ord.begin(), ord.end(), [&](uint32_t a, uint32_t b) {
        if (lexless(a, b)) return true;
        if (lexless(b, a)) return false;
        return a < b;
    });
    // unique rows in lexicographic order; grp[row] = unique index
    std::vector<uint32_t> grp(n), rep;
    rep.reserve(n);
    for (uint32_t t = 0; t < n; ++t) {
        if (t == 0 || lexless(ord[t - 1], ord[t])) rep.push_back(ord[t]);
        grp[ord[t]] = (uint32_t)rep.size() - 1;
    }
    Ctx C;
    C.u = (uint32_t)rep.size();
    C.d = d;
    C.R.assign((size_t)C.u * d, 0);
    std::vector<uint32_t> idx(C.u);
    for (uint32_t k = 0; k < d; ++k) {      // dense coordinate ranks per dimension
        std::iota(idx.begin(), idx.end(), 0u);
        std::sort(idx.begin(), idx.end(), [&](uint32_t a, uint32_t b) {
            return X[(size_t)rep[a] * d + k] < X[(size_t)rep[b] * d + k];
        });
        int32_t r = 0;
        for (uint32_t t = 0; t < C.u; ++t) {
            if (t && X[(size_t)rep[idx[t]] * d + k] != X[(size_t)rep[idx[t - 1]] * d + k]) ++r;
            C.R[(size_t)idx[t] * d + k] = r;
        }
    }
    C.val.assign(C.u, 1);
    if (d == 1) {
        for (uint32_t i = 0; i < C.u; ++i) C.val[i] = (int32_t)i + 1;
    } else if (d == 2) {
        C.fen.assign(C.u + 1, 0);
        for (uint32_t i = 0; i < C.u; ++i) {   // lexicographic sweep: all dominators seen
            int32_t b = C.fen_q(C.c(i, 1));
            C.val[i] = b + 1;
            C.fen_upd(C.c(i, 1), C.val[i]);
        }
    } else {
        C.fen.assign(C.u + 1, 0);
        cdq(C, 0, C.u);
    }
    for (uint32_t i = 0; i < n; ++i) out[i] = C.val[grp[i]];
}

}
