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

static uint64_t run_kernel(const std::vector<uint8_t>& src,
                           std::vector<uint8_t>& comp,
                           std::vector<uint8_t>& dec) {
    comp.clear();
    dec.clear();
    const size_t n = src.size();
    size_t i = 0;
    while (i < n) {
        size_t run = 1;
        while (i + run < n && src[i + run] == src[i] && run < 130) ++run;
        if (run >= 3) {
            comp.push_back(static_cast<uint8_t>(128 + (run - 3)));
            comp.push_back(src[i]);
            i += run;
        } else {
            size_t lit_start = i;
            size_t lit_len = 0;
            while (i < n && lit_len < 128) {
                if (i + 2 < n && src[i] == src[i + 1] && src[i] == src[i + 2]) break;
                ++i;
                ++lit_len;
            }
            comp.push_back(static_cast<uint8_t>(lit_len - 1));
            for (size_t k = 0; k < lit_len; ++k) comp.push_back(src[lit_start + k]);
        }
    }
    size_t p = 0;
    const size_t cn = comp.size();
    while (p < cn) {
        uint8_t hdr = comp[p++];
        if (hdr >= 128) {
            size_t run = static_cast<size_t>(hdr - 128) + 3;
            uint8_t val = comp[p++];
            for (size_t k = 0; k < run; ++k) dec.push_back(val);
        } else {
            size_t lit = static_cast<size_t>(hdr) + 1;
            for (size_t k = 0; k < lit; ++k) dec.push_back(comp[p++]);
        }
    }
    if (dec.size() != n) return 0;
    uint64_t fnv = 14695981039346656037ULL;
    for (size_t k = 0; k < n; ++k) {
        fnv ^= static_cast<uint64_t>(dec[k]);
        fnv *= 1099511628211ULL;
    }
    return (fnv ^ static_cast<uint64_t>(cn)) & 0x7FFFFFFFFFFFFFFFULL;
}

int main(int argc, char** argv) {
    int warmup = 3, iters = 15;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a(argv[i]);
        if (a == "--warmup") warmup = std::atoi(argv[++i]);
        else if (a == "--iters") iters = std::atoi(argv[++i]);
    }
    const size_t N = 8 * 1024 * 1024;
    std::vector<uint8_t> src;
    src.reserve(N);
    uint64_t s = 777777777ULL;
    while (src.size() < N) {
        uint64_t r = next_lcg(s) >> 32;
        uint64_t mode = r & 3ULL;
        size_t len = static_cast<size_t>((r >> 2) % 48ULL) + 1;
        if (src.size() + len > N) len = N - src.size();
        if (mode < 2) {
            uint8_t v = static_cast<uint8_t>((r >> 10) & 0xFFu);
            for (size_t k = 0; k < len; ++k) src.push_back(v);
        } else {
            for (size_t k = 0; k < len; ++k) src.push_back(static_cast<uint8_t>((next_lcg(s) >> 32) & 0xFFu));
        }
    }
    std::vector<uint8_t> comp, dec;
    comp.reserve(N);
    dec.reserve(N);

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(src, comp, dec);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(src, comp, dec);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k6_rle_lz\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
