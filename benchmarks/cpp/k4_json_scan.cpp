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

static uint64_t parse_u64_at(const std::vector<uint8_t>& data, size_t& pos, size_t end) {
    uint64_t v = 0;
    while (pos < end) {
        uint8_t c = data[pos];
        if (c >= '0' && c <= '9') {
            v = v * 10ULL + static_cast<uint64_t>(c - '0');
            ++pos;
        } else break;
    }
    return v;
}

static uint64_t run_kernel(const std::vector<uint8_t>& data) {
    uint64_t reg_sum[4] = {0, 0, 0, 0};
    uint64_t ok_cnt = 0;
    const size_t n = data.size();
    size_t i = 0;
    while (i < n) {
        size_t line_end = i;
        while (line_end < n && data[line_end] != '\n') ++line_end;
        // Format: {"id":123,"region":"MY","val":456,"ok":1}
        size_t p = i;
        uint64_t id = 0, val = 0, ok = 0;
        int reg = 0;
        while (p < line_end) {
            if (data[p] == '"') {
                ++p;
                size_t ks = p;
                while (p < line_end && data[p] != '"') ++p;
                size_t kl = p - ks;
                if (p < line_end) ++p; // skip '"'
                if (p < line_end && data[p] == ':') ++p;
                if (kl == 2 && data[ks] == 'i' && data[ks + 1] == 'd') {
                    id = parse_u64_at(data, p, line_end);
                } else if (kl == 6 && data[ks] == 'r') {
                    if (p < line_end && data[p] == '"') ++p;
                    if (p + 1 < line_end) {
                        uint8_t c0 = data[p], c1 = data[p + 1];
                        if (c0 == 'M' && c1 == 'Y') reg = 0;
                        else if (c0 == 'J' && c1 == 'P') reg = 1;
                        else if (c0 == 'U' && c1 == 'S') reg = 2;
                        else reg = 3;
                    }
                    while (p < line_end && data[p] != '"') ++p;
                    if (p < line_end) ++p;
                } else if (kl == 3 && data[ks] == 'v') {
                    val = parse_u64_at(data, p, line_end);
                } else if (kl == 2 && data[ks] == 'o' && data[ks + 1] == 'k') {
                    ok = parse_u64_at(data, p, line_end);
                }
            } else {
                ++p;
            }
        }
        if (ok == 1) {
            reg_sum[reg] += val + (id & 255ULL);
            ++ok_cnt;
        }
        i = line_end + 1;
    }
    uint64_t acc = ok_cnt;
    for (int r = 0; r < 4; ++r) acc = (acc * 1315423911ULL + reg_sum[r]) & 0x7FFFFFFFFFFFFFFFULL;
    return acc;
}

int main(int argc, char** argv) {
    int warmup = 3, iters = 15;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a(argv[i]);
        if (a == "--warmup") warmup = std::atoi(argv[++i]);
        else if (a == "--iters") iters = std::atoi(argv[++i]);
    }
    const size_t LINES = 150000;
    const char* regs[4] = {"MY", "JP", "US", "DE"};
    std::string text;
    text.reserve(LINES * 48);
    uint64_t s = 135792468ULL;
    for (size_t k = 0; k < LINES; ++k) {
        uint64_t r1 = next_lcg(s);
        uint64_t r2 = next_lcg(s);
        int reg = static_cast<int>((r1 >> 32) & 3ULL);
        uint64_t val = (r2 >> 32) % 100000ULL;
        uint64_t ok = (r1 >> 40) & 1ULL;
        text += "{\"id\":";
        text += std::to_string(k);
        text += ",\"region\":\"";
        text += regs[reg];
        text += "\",\"val\":";
        text += std::to_string(val);
        text += ",\"ok\":";
        text += std::to_string(ok);
        text += "}\n";
    }
    std::vector<uint8_t> data(text.begin(), text.end());

    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(data);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(data);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k4_json_scan\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
