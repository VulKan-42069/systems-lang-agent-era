# Preregistered Experimental Protocol: Systems Programming in the Agent Era (C++23, Java 21, Rust 1.99, Blood 0.0.28, and Rattle)

**Author:** Amir Hafizi Bin Musa (Universiti Teknologi MARA (UiTM), Malaysia)  
**Date Locked:** 2026-12-30  
**Hardware Platform:** AMD Ryzen 7 7700 (8C/16T, AVX2), 47.2 GB RAM, NVIDIA GeForce RTX 5070 (12 GB VRAM), Windows 11 x86-64.  
**Target Venues:** arXiv (`cs.PL` / `cs.SE`) preprint + Diamond Open Access journal (*The Art, Science, and Engineering of Programming* `<Programming>` or *Journal of Object Technology*).

---

## 1. Compiler & Runtime Toolchains (Exact Versions)

| Language | Compiler / Runtime | Release Flags | Notes |
|---|---|---|---|
| **C++23** | Clang/LLVM 23.1.7 (`x86_64-pc-windows-msvc`) | `-std=c++23 -O3 -DNDEBUG` | Same LLVM 23 backend family; also tested with `-fsanitize=address,undefined` in RQ3 |
| **Java 21 LTS** | Eclipse Temurin OpenJDK 21.0.7 (`javac`/`java`) | HotSpot C2 JIT (default) | Measured in BOTH cold-start single invocation and warmed in-process steady state |
| **Rust** | `rustc 1.99.1` / `cargo 1.99.1` | `-C opt-level=3` (`--release`) | Also tested with `-C overflow-checks=yes` for overflow-semantics parity with Blood |
| **Blood** | `blood 0.0.28` (`#905363dd`, `anomalyco/blood`) | `blood build --opt 3` | Default keeps `@overflow(trap)`; also tested with `@overflow(wrap)` parity |
| **Rattle** | `anthropics/rattle` (`HEAD` Dec 17, 2026) | Source & proof-corpus audit | Audited quantitatively across 100% of git `HEAD` (no 6-hr x86-64 Linux bootstrap claimed) |

---

## 2. Research Questions & Metrics

### RQ1: Runtime Performance, Warmup, Memory Footprint & Binary Size
Seven deterministic systems kernels producing bit-exact checksums verified across all four live languages:
1. `k1_binary_search`: 2,000,000 sorted `u64` array + 5,000,000 deterministic binary-search queries.
2. `k2_quicksort`: In-place Hoare/iterative quicksort of 1,000,000 deterministic LCG `u64` keys + sortedness checksum.
3. `k3_crc32_hash`: IEEE CRC32 (256-entry table) + FNV-1a streaming over a deterministic 16 MiB byte buffer (5 passes = 80 MiB).
4. `k4_json_scan`: Streaming parse & key/metric aggregation over 150,000 deterministic NDJSON telemetry records (~14 MiB).
5. `k5_graph_bfs`: Compressed Sparse Row (CSR) graph ($V=150{,}000$, $E=1{,}200{,}000$), 20 deterministic BFS traversals.
6. `k6_rle_lz`: Deterministic 8 MiB structured telemetry byte stream compressed via identical LZ-style backref + literal codec, decompressed, and round-trip verified.
7. `k7_nbody_numeric`: 256-body 3D pairwise `f64` gravitational N-body simulation for 100 steps (6.55M interactions), energy checksum verified to $10^{-9}$.

**Measurements:**
- **In-process warmed kernel time:** 3 warmup iterations + 15 measured iterations (median, IQR, min/max in ms).
- **Cold-start end-to-end process latency & Peak RSS:** 10 full process spawns per kernel (median wall-clock ms, peak working set MiB via Win32 `GetProcessMemoryInfo`), plus release binary / `.class` jar size (KiB).
- **Overflow-check parity ablation (`k2`, `k3`):** Blood default (`@overflow(trap)`) vs. Blood `@overflow(wrap)` vs. Rust default vs. Rust `-C overflow-checks=yes` vs. C++ `-O3` vs. Java 21.

### RQ2: Compilation & Incremental Edit-Verify Velocity
Identical 5-module (~800–1,000 LOC) multi-file project in C++23, Java 21, Rust (Cargo workspace), and Blood (store-backed project):
- `cold_clean`: Clean build from empty build/cache directory (5 trials, median + IQR).
- `inc_body`: 1-line edit inside a leaf function body → check/compile latency (10 trials, median + IQR).
- `inc_sig`: 1-line edit to a shared public function signature / struct across modules → check/compile latency (10 trials).

### RQ3: Safety, Verification Depth & Soundness Stress Test
12 self-contained systems bug probes (`B01`–`B12`) classified into 4 outcomes: **Compile-Time Rejected (`CT`)**, **Runtime Safe Trap/Exception (`RT`)**, **Sanitizer-Only (`SAN`)**, or **Silent UB / Wrong Output (`UB/BUG`)**:
- `B01` Dangling stack reference (use-after-return)
- `B02` Use-after-move / heap use-after-free
- `B03` Double-free / duplicate linear consumption
- `B04` Out-of-bounds read (`a[n]`)
- `B05` Out-of-bounds write (`a[n] = x`)
- `B06` Signed integer overflow (`i64::MAX + 1`)
- `B07` Null / absent value dereference
- `B08` Aliasing mutation during iteration (`for x in xs { xs.push(...) }`)
- `B09` Unsynchronized cross-thread data race
- `B10` Ignored fallible I/O error
- `B11` Undeclared side effect (filesystem/clock inside pure function)
- `B12` Functional postcondition bug (off-by-one binary search / unsorted output violating contract)

### RQ4: Quantitative Rattle Proof-Corpus & Cross-Language Specification Tax Audit
- Full programmatic inventory of `anthropics/rattle` git `HEAD` across every subsystem (`compiler`, `library`, `logic`, `examples`, `tests`, `bootstrap`, `antt`, `x86-model`).
- Quantify implementation `.rt` LOC, `specs/` LOC, `proofs/` LOC, `requires`/`ensures` density, `unsafe` block density, tactic breakdown (`auto` vs. `grind` vs. manual proofs), and trust-boundary analysis from `THREAT_MODEL.md`.
- Cross-language LOC, token count, and safety/effect/contract annotation ratios across all 7 kernels (`k1`–`k7`).

### RQ5: Local Coding LLM Synthesis & Compiler-Feedback Repair Loops (RTX 5070)
- **Models:** Two compact local coding LLMs via `llama-server` on RTX 5070 12 GB (`Qwen2.5-Coder-7B-Instruct` Q4_K_M and `Qwen3-8B` Q4_K_M, temperature `0.2`, deterministic seed).
- **Tasks:** 10 self-contained systems tasks (`T01`–`T10`) with automated hidden unit-test harnesses.
- **Languages & Conditions:**
  - Live compile + test execution across **C++23, Java 21, Rust 1.99, and Blood 0.0.28**, under **Zero-Shot** vs. **Skill-Guided** (injecting concise official `SKILL.md` syntax/idiom rules for Blood!) with up to **$K=5$ compiler-error feedback turns**.
  - **Rattle** evaluated under **Zero-Shot** vs. **Skill-Guided** (`skills/rattle/SKILL.md`) via deterministic contract/grammar/AnTT static conformance checker (explicitly labeled as static contract conformance, not full AnTT proof discharge).
- **Metrics:** Pass@1, Pass@5, mean repair turns, total wall-clock agent-loop seconds (LLM + compiler), and failure mode taxonomy.
