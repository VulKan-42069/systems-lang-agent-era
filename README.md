# Systems Programming in the Agent Era: Blood, Rattle, Rust, Java, and C++

**Author:** Amir Hafizi Bin Musa (Universiti Teknologi MARA (UiTM), Malaysia)  
**Web:** https://yiorzhe.dev · **ORCID:** [`0009-0001-8174-054X`](https://orcid.org/0009-0001-8174-054X)  
**Manuscript PDF:** [`paper/Systems_Lang_Agent_Era_2026.pdf`](paper/Systems_Lang_Agent_Era_2026.pdf) (12 pages, arXiv `cs.PL`/`cs.SE` & Diamond Open Access ready)

## Study Highlights
- **RQ1 (Live Runtime, Cold-Start, Peak RSS & Binary Size):** 7 bit-exact checksum-verified systems kernels across **C++23** (Clang 23.1.7), **Java 21 LTS** (Temurin HotSpot), **Rust 1.99.1**, and **Blood 0.0.28** on bare-metal AMD Ryzen 7 7700 (`results/tables/rq1_runtime.json`).
- **RQ2 (Incremental Edit-Verify Velocity):** 6-module project measuring cold clean builds, 1-line leaf-body edits, and cross-module signature edits (`results/tables/rq2_incremental.json`).
- **RQ3 (12-Probe Safety & Soundness Audit):** 12 live bug probes (`B01`–`B12`) verifying genuine semantic diagnostics (`results/tables/rq3_safety.json`).
- **RQ4 (100% Programmatic Rattle Proof-Corpus Audit):** Full git-object audit of `anthropics/rattle` (`@3237c1496b`, 59,151 files, 10.75M SLOC) quantifying empirical verification-to-code ratios (`results/tables/rattle_corpus_audit.json`).
- **RQ5 (Local Coding LLM Synthesis & Compiler-Repair Loops):** 112 episodes (251 turns) on NVIDIA RTX 5070 (12 GB) across `Qwen2.5-Coder-7B-Instruct` and `Qwen3-8B` comparing zero-shot vs. official `SKILL.md`-guided generation (`results/tables/rq5_llm_agent.json`).
