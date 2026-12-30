#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

static inline uint64_t next_lcg(uint64_t& s) {
    s = s * 6364136223846793005ULL + 1442695040888963407ULL;
    return s;
}

static uint64_t run_kernel(size_t n, int steps) {
    std::vector<double> x(n), y(n), z(n), vx(n), vy(n), vz(n), m(n);
    uint64_t s = 31415926535ULL;
    for (size_t i = 0; i < n; ++i) {
        x[i] = static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5;
        y[i] = static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5;
        z[i] = static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5;
        vx[i] = (static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5) * 0.1;
        vy[i] = (static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5) * 0.1;
        vz[i] = (static_cast<double>(next_lcg(s) & 0xFFFFFULL) / 1048576.0 - 0.5) * 0.1;
        m[i] = 0.001 + static_cast<double>(next_lcg(s) & 0xFFFFULL) / 65536000.0;
    }
    const double dt = 0.01;
    const double eps2 = 1e-4;
    for (int st = 0; st < steps; ++st) {
        for (size_t i = 0; i < n; ++i) {
            double xi = x[i], yi = y[i], zi = z[i], mi = m[i];
            double vxi = vx[i], vyi = vy[i], vzi = vz[i];
            for (size_t j = i + 1; j < n; ++j) {
                double dx = xi - x[j];
                double dy = yi - y[j];
                double dz = zi - z[j];
                double d2 = dx * dx + dy * dy + dz * dz + eps2;
                double dist = std::sqrt(d2);
                double mag = dt / (d2 * dist);
                double mj = m[j] * mag;
                double mi_m = mi * mag;
                vxi -= dx * mj;
                vyi -= dy * mj;
                vzi -= dz * mj;
                vx[j] += dx * mi_m;
                vy[j] += dy * mi_m;
                vz[j] += dz * mi_m;
            }
            vx[i] = vxi;
            vy[i] = vyi;
            vz[i] = vzi;
        }
        for (size_t i = 0; i < n; ++i) {
            x[i] += dt * vx[i];
            y[i] += dt * vy[i];
            z[i] += dt * vz[i];
        }
    }
    double energy = 0.0;
    for (size_t i = 0; i < n; ++i) {
        energy += 0.5 * m[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i]);
        for (size_t j = i + 1; j < n; ++j) {
            double dx = x[i] - x[j];
            double dy = y[i] - y[j];
            double dz = z[i] - z[j];
            energy -= (m[i] * m[j]) / std::sqrt(dx * dx + dy * dy + dz * dz + eps2);
        }
    }
    return static_cast<uint64_t>(std::llround(std::fabs(energy) * 1e9));
}

int main(int argc, char** argv) {
    int warmup = 3, iters = 15;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a(argv[i]);
        if (a == "--warmup") warmup = std::atoi(argv[++i]);
        else if (a == "--iters") iters = std::atoi(argv[++i]);
    }
    volatile uint64_t sink = 0;
    for (int w = 0; w < warmup; ++w) sink = run_kernel(256, 150);

    std::vector<double> times;
    times.reserve(iters);
    uint64_t checksum = 0;
    for (int it = 0; it < iters; ++it) {
        auto t0 = std::chrono::steady_clock::now();
        checksum = run_kernel(256, 150);
        auto t1 = std::chrono::steady_clock::now();
        sink = checksum;
        times.push_back(std::chrono::duration<double, std::milli>(t1 - t0).count());
    }
    (void)sink;
    std::cout << "{\"kernel\":\"k7_nbody_numeric\",\"lang\":\"cpp\",\"checksum\":" << checksum
              << ",\"warmup\":" << warmup << ",\"iters\":" << iters << ",\"times_ms\":[";
    for (size_t i = 0; i < times.size(); ++i) {
        if (i) std::cout << ",";
        std::cout << times[i];
    }
    std::cout << "]}\n";
    return 0;
}
