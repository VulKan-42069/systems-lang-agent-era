#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

static inline uint64_t next_lcg(uint64_t& s) {
    s = s * 6364136223846793005ULL + 1442695040888963407ULL;
    return s;
}

static uint64_t run_kernel(const std::vector<uint32_t>& row_ptr,
                           const std::vector<uint32_t>& col_idx,
                           std::vector<int32_t>& dist,
                           std::vector<uint32_t>& queue,
                           uint32_t v_cnt, int runs) {
    uint64_t acc = 0;
    for (int r = 0; r < runs; ++r) {
        std::fill(dist.begin(), dist.end(), -1);
        uint32_t root = static_cast<uint32_t>((static_cast<uint64_t>(r) * 104729ULL + 17ULL) % v_cnt);
        size_t head = 0, tail = 0;
        dist[root] = 0;
        queue[tail++] = root;
        while (head < tail) {
            uint32_t u = queue[head++];
            int32_t nd = dist[u] + 1;
            uint32_t e0 = row_ptr[u], e1 = row_ptr[u + 1];
            for (uint32_t e = e0; e < e1; ++e) {
                uint32_t v = col_idx[e];
                if (dist[v] < 0) {
                    dist[v] = nd;
                    queue[tail++] = v;
                }
            }
        }
        uint64_t run_sum = 0;
        for (uint32_t u = 0; u < v_cnt; ++u) {
            if (dist[u] >= 0) {
                run_sum += static_cast<uint64_t>(dist[u] + 1) * static_cast<uint64_t>(u + 1);
            }
        }
        acc = (acc * 31ULL + run_sum) & 0x7FFFFFFFFFFFFFFFULL;
    }
    return acc;
}

int main(int argc, char** argv) {
    int warmup = 3, iters = 15;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a(argv[i]);
        if (a == "--warmup") warmup = std::atoi(argv[++i]);
        else if (a == "--iters") iters = std::atoi(argv[++i]);
    }
    const uint32_t V = 150000;
    const uint32_t DEG = 8;
    std::vector<uint32_t> row_ptr(V + 1);
    std::vector<uint32_t> col_idx(static_cast<size_t>(V) * DEG);
    uint64_t s = 246813579ULL;
    for (uint32_t u = 0; u < V; ++u) {
        row_ptr[u] = u * DEG;
        for (uint32_t k = 0; k < DEG; ++k) {
            uint32_t v = static_cast<uint32_t>((next_lcg(s) >> 32) % V);
            col_idx[static_cast<size_t>(u) * DEG + k] = v;
        }
    }
    row_ptr[V] = V * DEG;

    std::vector<int32_t> dist(V);
    std::vector<uint32_t> queue(V);

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(row_ptr, col_idx, dist, queue, V, 12);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(row_ptr, col_idx, dist, queue, V, 12);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k5_graph_bfs\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
