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

static uint64_t run_kernel(const std::vector<uint64_t>& arr, uint64_t max_key, size_t queries) {
    uint64_t state = 0x9E3779B97F4A7C15ULL;
    uint64_t acc = 0;
    const size_t n = arr.size();
    for (size_t q = 0; q < queries; ++q) {
        uint64_t key = (next_lcg(state) & 0x3FFFFFFFFFFFFFFFULL) % max_key;
        size_t lo = 0, hi = n;
        while (lo < hi) {
            size_t mid = lo + ((hi - lo) >> 1);
            if (arr[mid] < key) lo = mid + 1;
            else hi = mid;
        }
        acc = (acc * 31ULL + static_cast<uint64_t>(lo)) & 0x7FFFFFFFFFFFFFFFULL;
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
    const size_t N = 2000000;
    const size_t Q = 5000000;
    std::vector<uint64_t> arr(N);
    uint64_t s = 123456789ULL;
    uint64_t cur = 7;
    for (size_t i = 0; i < N; ++i) {
        cur += (next_lcg(s) & 15ULL) + 1ULL;
        arr[i] = cur;
    }
    uint64_t max_key = arr.back() + 10ULL;

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(arr, max_key, Q);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(arr, max_key, Q);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k1_binary_search\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
