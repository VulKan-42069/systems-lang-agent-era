#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

static inline uint64_t next_lcg(uint64_t& s) {
    s = s * 6364136223846793005ULL + 1442695040888963407ULL;
    return s;
}

static void insertion_sort(std::vector<uint64_t>& a, size_t lo, size_t hi) {
    for (size_t i = lo + 1; i <= hi; ++i) {
        uint64_t key = a[i];
        size_t j = i;
        while (j > lo && a[j - 1] > key) {
            a[j] = a[j - 1];
            --j;
        }
        a[j] = key;
    }
}

static void quicksort(std::vector<uint64_t>& a) {
    if (a.size() <= 1) return;
    std::vector<size_t> stk;
    stk.reserve(128);
    stk.push_back(0);
    stk.push_back(a.size() - 1);
    while (!stk.empty()) {
        size_t hi = stk.back(); stk.pop_back();
        size_t lo = stk.back(); stk.pop_back();
        if (hi - lo <= 16) {
            insertion_sort(a, lo, hi);
            continue;
        }
        size_t mid = lo + ((hi - lo) >> 1);
        if (a[mid] < a[lo]) std::swap(a[lo], a[mid]);
        if (a[hi] < a[lo]) std::swap(a[lo], a[hi]);
        if (a[hi] < a[mid]) std::swap(a[mid], a[hi]);
        uint64_t pivot = a[mid];
        size_t i = lo, j = hi;
        while (true) {
            while (a[i] < pivot) ++i;
            while (a[j] > pivot) --j;
            if (i >= j) break;
            std::swap(a[i], a[j]);
            ++i;
            --j;
        }
        if (j > lo) { stk.push_back(lo); stk.push_back(j); }
        if (j + 1 < hi) { stk.push_back(j + 1); stk.push_back(hi); }
    }
}

static uint64_t run_kernel(const std::vector<uint64_t>& base, std::vector<uint64_t>& work) {
    work = base;
    quicksort(work);
    uint64_t acc = 0;
    for (size_t i = 0; i < work.size(); ++i) {
        if (i > 0 && work[i - 1] > work[i]) return 0;
        acc = (acc * 1315423911ULL + work[i]) & 0x7FFFFFFFFFFFFFFFULL;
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
    const size_t N = 500000;
    std::vector<uint64_t> base(N), work(N);
    uint64_t s = 987654321ULL;
    for (size_t i = 0; i < N; ++i) base[i] = next_lcg(s) & 0x3FFFFFFFFFFFFFFFULL;

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(base, work);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(base, work);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k2_quicksort\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
