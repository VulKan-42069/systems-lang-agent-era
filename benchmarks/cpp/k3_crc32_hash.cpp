#include <array>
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

static uint64_t run_kernel(const std::vector<uint8_t>& buf, const std::array<uint32_t, 256>& table, int passes) {
    uint32_t crc = 0xFFFFFFFFu;
    uint64_t fnv = 14695981039346656037ULL;
    const size_t n = buf.size();
    for (int p = 0; p < passes; ++p) {
        for (size_t i = 0; i < n; ++i) {
            uint8_t b = buf[i];
            crc = (crc >> 8) ^ table[(crc ^ b) & 0xFFu];
            fnv ^= static_cast<uint64_t>(b);
            fnv *= 1099511628211ULL;
        }
    }
    crc ^= 0xFFFFFFFFu;
    return (fnv ^ (static_cast<uint64_t>(crc) << 16)) & 0x7FFFFFFFFFFFFFFFULL;
}

int main(int argc, char** argv) {
    int warmup = 3, iters = 15;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a(argv[i]);
        if (a == "--warmup") warmup = std::atoi(argv[++i]);
        else if (a == "--iters") iters = std::atoi(argv[++i]);
    }
    std::array<uint32_t, 256> table{};
    for (uint32_t i = 0; i < 256; ++i) {
        uint32_t c = i;
        for (int k = 0; k < 8; ++k) c = (c & 1u) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
        table[i] = c;
    }
    const size_t N = 16 * 1024 * 1024;
    std::vector<uint8_t> buf(N);
    uint64_t s = 42424242ULL;
    for (size_t i = 0; i < N; ++i) buf[i] = static_cast<uint8_t>((next_lcg(s) >> 32) & 0xFFu);

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(buf, table, 5);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(buf, table, 5);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k3_crc32_hash\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
