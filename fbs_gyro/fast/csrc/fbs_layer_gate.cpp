// gate_Layer and d(sigma, Layer(P)) in C++ (no n x n matrix).
//   fbs_gate_layer:     stable counting sort of sigma by layer, O(n + L)
//   fbs_layer_distance: #pairs placed in decreasing layer order, Fenwick over layer
//                       values, O(n log L)
// Layers are positive int32 (1 = front). sigma is a permutation of 0..n-1 (int64).
#include <algorithm>
#include <cstdint>
#include <vector>

extern "C" {
#define LG_API __attribute__((visibility("default")))

LG_API void fbs_gate_layer(const int64_t* sigma, const int32_t* layer, uint64_t n, int64_t* out) {
    if (n == 0) return;
    int32_t mx = 0;
    for (uint64_t i = 0; i < n; ++i) mx = std::max(mx, layer[sigma[i]]);
    std::vector<uint64_t> start((size_t)mx + 2, 0);
    for (uint64_t i = 0; i < n; ++i) ++start[(size_t)layer[sigma[i]] + 1];
    for (size_t v = 1; v < start.size(); ++v) start[v] += start[v - 1];
    for (uint64_t i = 0; i < n; ++i) out[start[(size_t)layer[sigma[i]]]++] = sigma[i];
}

LG_API uint64_t fbs_layer_distance(const int64_t* sigma, const int32_t* layer, uint64_t n) {
    if (n == 0) return 0;
    int32_t mx = 0;
    for (uint64_t i = 0; i < n; ++i) mx = std::max(mx, layer[sigma[i]]);
    std::vector<uint64_t> tree((size_t)mx + 1, 0);
    uint64_t inv = 0;
    for (uint64_t i = 0; i < n; ++i) {
        int32_t r = layer[sigma[i]];
        uint64_t s = 0;
        for (int32_t k = r; k > 0; k -= k & -k) s += tree[k];
        inv += i - s;                       // earlier entries with a larger layer
        for (int32_t k = r; k <= mx; k += k & -k) ++tree[k];
    }
    return inv;
}
}
