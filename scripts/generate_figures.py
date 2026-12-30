"""Generate publication-grade vector PDF figures (Fig 1 - Fig 5) from empirical JSON tables."""

from __future__ import annotations

import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
TDIR = ROOT / "results" / "tables"
FDIR = ROOT / "paper" / "figures"
FDIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.7,
    "grid.color": "#E0E0E0",
    "grid.linewidth": 0.5,
    "legend.frameon": True,
    "legend.framealpha": 0.92,
    "legend.edgecolor": "#CCCCCC",
    "pdf.fonttype": 42,
})

COLORS = {
    "cpp": "#2B5B84",
    "java": "#D97706",
    "rust": "#C2410C",
    "blood": "#991B1B",
    "rattle": "#0F766E",
}
LABELS = {
    "cpp": "C++23 (Clang 23)",
    "java": "Java 21 (HotSpot)",
    "rust": "Rust 1.99",
    "blood": "Blood 0.0.28",
    "rattle": "Rattle (Spec)",
}


def make_fig1():
    d = json.loads((TDIR / "rq1_runtime.json").read_text())
    kernels = [
        ("k1_binary_search", "K1\nBinSearch"),
        ("k2_quicksort", "K2\nQuicksort"),
        ("k3_crc32_hash", "K3\nCRC32+FNV"),
        ("k4_json_scan", "K4\nNDJSON"),
        ("k5_graph_bfs", "K5\nCSR BFS"),
        ("k6_rle_lz", "K6\nRLE Codec"),
        ("k7_nbody_numeric", "K7\nN-Body f64"),
    ]
    langs = ["cpp", "java", "rust", "blood"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.8), gridspec_kw={"width_ratios": [1.35, 1.0]})

    x = np.arange(len(kernels))
    w = 0.20
    for idx, lg in enumerate(langs):
        ratios = []
        for k, _ in kernels:
            base = d["kernels"][k]["cpp"]["warmed_ms"]["median"]
            val = d["kernels"][k][lg]["warmed_ms"]["median"]
            ratios.append(val / base)
        bars = ax1.bar(x + (idx - 1.5) * w, ratios, width=w, color=COLORS[lg], label=LABELS[lg], edgecolor="white", linewidth=0.4)
        for b, r in zip(bars, ratios):
            if r >= 1.22 or r <= 0.94:
                ax1.text(b.get_x() + b.get_width() / 2, r + 0.02, f"{r:.2f}x", ha="center", va="bottom", fontsize=6.4, color="#222222")

    ax1.axhline(1.0, color="#444444", linestyle="--", linewidth=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in kernels], fontsize=7.8)
    ax1.set_ylabel("Normalized Warmed Runtime (vs. C++23 = 1.00x)")
    ax1.set_title("(a) Warmed Steady-State Runtime (Lower is Faster)")
    ax1.set_ylim(0, 1.88)
    ax1.grid(axis="y", linestyle=":", alpha=0.8)
    ax1.legend(loc="upper left", fontsize=7.2, ncol=2)

    # Panel (b): Cold-Start Latency vs Peak RSS across short CLI-scale kernels (K2, K4, K5, K6, K7)
    short_k = ["k2_quicksort", "k4_json_scan", "k5_graph_bfs", "k6_rle_lz", "k7_nbody_numeric"]
    for lg in langs:
        xs = [d["kernels"][k][lg]["cold_wall_ms"]["median"] for k in short_k]
        ys = [d["kernels"][k][lg]["peak_rss_mib"]["median"] for k in short_k]
        ax2.scatter(xs, ys, s=55, color=COLORS[lg], label=LABELS[lg], alpha=0.88, edgecolors="white", linewidth=0.6, zorder=4)
        ax2.scatter([np.median(xs)], [np.median(ys)], s=130, marker="D", color=COLORS[lg], edgecolors="black", linewidth=0.8, zorder=5)

    ax2.annotate("Java 21 CLI cold start\n(3.3x-7.5x slower, 4-6x RSS)", xy=(115, 65), xytext=(58, 56),
                 fontsize=7.2, color="#92400E", arrowprops=dict(arrowstyle="->", color="#92400E", lw=0.8))
    ax2.annotate("AOT Native Cluster\n(C++, Rust, Blood:\n16-45ms, 5-25 MiB)", xy=(31, 14), xytext=(52, 22),
                 fontsize=7.2, color="#1F2937", arrowprops=dict(arrowstyle="->", color="#374151", lw=0.8))
    ax2.set_xlabel("Cold-Start End-to-End Process Latency (ms)")
    ax2.set_ylabel("Peak Working Set RSS (MiB)")
    ax2.set_title("(b) Cold-Start CLI Latency vs. Memory (K2, K4-K7)")
    ax2.set_xlim(5, 138)
    ax2.set_ylim(0, 76)
    ax2.grid(True, linestyle=":", alpha=0.8)

    fig.tight_layout()
    fig.savefig(FDIR / "fig1_runtime_and_coldstart.pdf", bbox_inches="tight")
    fig.savefig(FDIR / "fig1_runtime_and_coldstart.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig2():
    d2 = json.loads((TDIR / "rq2_incremental.json").read_text())
    d1 = json.loads((TDIR / "rq1_runtime.json").read_text())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.6), gridspec_kw={"width_ratios": [1.25, 1.0]})

    scenarios = [
        ("Cold Clean\nBuild", "cold_clean_build"),
        ("1-Line Body\nType-Check", "inc_body_check"),
        ("1-Line Body\nIncr. Build", "inc_body_build"),
        ("Cross-Mod\nSig. Edit", "inc_sig_build"),
    ]
    langs = ["cpp", "java", "rust", "blood"]
    x = np.arange(len(scenarios))
    w = 0.20
    for idx, lg in enumerate(langs):
        meds = [d2[lg][k]["median_ms"] for _, k in scenarios]
        iqrs = [d2[lg][k]["iqr_ms"] / 2.0 for _, k in scenarios]
        bars = ax1.bar(x + (idx - 1.5) * w, meds, width=w, yerr=iqrs, capsize=2.2,
                       color=COLORS[lg], label=LABELS[lg], edgecolor="white", linewidth=0.4, error_kw={"lw": 0.7})
        for b, m, e in zip(bars, meds, iqrs):
            ax1.text(b.get_x() + b.get_width() / 2, m + e + 16, f"{m:.0f}", ha="center", va="bottom", fontsize=6.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels([s for s, _ in scenarios], fontsize=7.8)
    ax1.set_ylabel("Median Wall-Clock Time (ms)")
    ax1.set_title("(a) 6-Module Incremental Edit-Verify Velocity (RQ2)")
    ax1.set_ylim(0, 1140)
    ax1.grid(axis="y", linestyle=":", alpha=0.8)
    ax1.legend(loc="upper center", fontsize=7.1, ncol=2)

    # Panel (b): Overflow-semantics parity ablation on K2 & K3 (normalized to C++ -O3)
    variants = [
        ("cpp_o3", "C++23\n(-O3)", "#2B5B84"),
        ("rust_default", "Rust\n(wrap)", "#EA580C"),
        ("rust_ovf_chk", "Rust\n(ovf-chk)", "#9A3412"),
        ("blood_default_trap", "Blood\n(default trap)", "#991B1B"),
        ("blood_ovf_wrap", "Blood\n(@wrap)", "#DC2626"),
    ]
    xk = np.arange(2)
    wk = 0.16
    for idx, (vk, vlbl, col) in enumerate(variants):
        vals = [
            d1["overflow_parity"]["k2_quicksort"][vk]["warmed_ms"]["median"] / d1["overflow_parity"]["k2_quicksort"]["cpp_o3"]["warmed_ms"]["median"],
            d1["overflow_parity"]["k3_crc32_hash"][vk]["warmed_ms"]["median"] / d1["overflow_parity"]["k3_crc32_hash"]["cpp_o3"]["warmed_ms"]["median"],
        ]
        bars = ax2.bar(xk + (idx - 2.0) * wk, vals, width=wk, color=col, label=vlbl.replace("\n", " "), edgecolor="white", linewidth=0.4)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.2f}x", ha="center", va="bottom", fontsize=6.4)

    ax2.axhline(1.0, color="#444444", linestyle="--", linewidth=0.8)
    ax2.set_xticks(xk)
    ax2.set_xticklabels(["K2: Quicksort\n(500k u64)", "K3: CRC32+FNV\n(80 MiB)"], fontsize=8.2)
    ax2.set_ylabel("Normalized Runtime (vs. C++23 -O3)")
    ax2.set_title("(b) Integer Overflow-Check Semantics Parity")
    ax2.set_ylim(0.75, 1.15)
    ax2.grid(axis="y", linestyle=":", alpha=0.8)
    ax2.legend(loc="lower right", fontsize=6.8, ncol=1)

    fig.tight_layout()
    fig.savefig(FDIR / "fig2_incremental_velocity.pdf", bbox_inches="tight")
    fig.savefig(FDIR / "fig2_incremental_velocity.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig3():
    d3 = json.loads((TDIR / "rq3_safety.json").read_text())
    probes = [
        ("B01_dangling_stack_ref", "B01: Dangling Stack Ref"),
        ("B02_use_after_free_move", "B02: Use-After-Free / Move"),
        ("B03_double_free_consume", "B03: Double-Free / Consume"),
        ("B04_oob_read", "B04: Out-of-Bounds Read"),
        ("B05_oob_write", "B05: Out-of-Bounds Write"),
        ("B06_signed_int_overflow", "B06: Signed Int Overflow (Rel)"),
        ("B07_null_deref", "B07: Null / Absent Deref"),
        ("B08_iter_invalidation", "B08: Iterator Invalidation"),
        ("B09_data_race", "B09: Cross-Thread Data Race"),
        ("B10_ignored_io_error", "B10: Ignored I/O Error"),
        ("B11_undeclared_side_effect", "B11: Undeclared Side Effect"),
        ("B12_postcondition_logic_bug", "B12: Postcondition Logic Bug"),
    ]
    cols = ["C++23\n(-O3)", "Java 21\n(HotSpot)", "Rust 1.99\n(-O3)", "Blood 0.0.28\n(--opt 3)", "Rattle\n(Spec/Audit*)"]

    # Map outcomes to numeric codes & colors
    # 3 = CT (deep teal), 2 = GC_PREVENTED (blue), 1 = RT (amber), 0 = UB/BUG (crimson)
    cmap_dict = {3: "#0F766E", 2: "#2563EB", 1: "#D97706", 0: "#DC2626"}
    text_dict = {3: "CT", 2: "GC", 1: "RT", 0: "UB/BUG"}

    mat = np.zeros((len(probes), 5), dtype=int)
    for r, (pid, _) in enumerate(probes):
        row = d3[pid]
        for c, lg in enumerate(["cpp", "java", "rust", "blood"]):
            out = row[lg]["outcome"]
            if out == "CT":
                mat[r, c] = 3
            elif out == "GC_PREVENTED":
                mat[r, c] = 2
            elif out == "RT":
                mat[r, c] = 1
            else:
                mat[r, c] = 0
        mat[r, 4] = 3  # Rattle spec: all 12 compile/proof time

    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    for r in range(len(probes)):
        for c in range(5):
            val = mat[r, c]
            rect = plt.Rectangle((c, len(probes) - 1 - r), 1, 1, facecolor=cmap_dict[val], edgecolor="white", linewidth=1.5)
            ax.add_patch(rect)
            lbl = text_dict[val]
            if c == 0 and d3[probes[r][0]]["cpp"].get("ubsan_caught"):
                lbl = "UB (UBSan)"
            ax.text(c + 0.5, len(probes) - 0.5 - r, lbl, ha="center", va="center", color="white", fontweight="bold", fontsize=7.6)

    ax.set_xlim(0, 5)
    ax.set_ylim(0, len(probes))
    ax.set_xticks(np.arange(5) + 0.5)
    ax.set_xticklabels(cols, fontsize=8.3, fontweight="bold")
    ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(probes)) + 0.5)
    ax.set_yticklabels([lbl for _, lbl in reversed(probes)], fontsize=8.0)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)

    legend_elems = [
        Patch(facecolor="#0F766E", label="CT: Compile/Proof-Time Rejected"),
        Patch(facecolor="#2563EB", label="GC: Prevented by Managed Runtime"),
        Patch(facecolor="#D97706", label="RT: Safe Runtime Trap / Exception"),
        Patch(facecolor="#DC2626", label="UB/BUG: Silent UB or Wrong Answer"),
    ]
    ax.legend(handles=legend_elems, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=7.6)
    fig.suptitle("RQ3: 12-Probe Safety & Verification Depth Matrix (*Rattle from Spec/Threat-Model Audit)", fontsize=9.5, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(FDIR / "fig3_safety_heatmap.pdf", bbox_inches="tight")
    fig.savefig(FDIR / "fig3_safety_heatmap.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig4():
    dr = json.loads((TDIR / "rattle_corpus_audit.json").read_text())
    d1 = json.loads((TDIR / "rq1_runtime.json").read_text())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.8), gridspec_kw={"width_ratios": [1.3, 1.0]})

    crates = [
        ("examples/rounding", "examples/rounding\n(IEEE f64, 216 SLOC)", "#0F766E"),
        ("library/heap", "library/heap\n(170 unsafe, 2.9k)", "#0F766E"),
        ("examples/exprc", "examples/exprc\n(Compiler, 713)", "#0D9488"),
        ("library/alloc", "library/alloc\n(70 unsafe, 2.6k)", "#0D9488"),
        ("examples/ray_tracer", "examples/ray_tracer\n(0 unsafe, 4.6k)", "#14B8A6"),
        ("library/core", "library/core\n(304 unsafe, 37k)", "#14B8A6"),
        ("compiler/backend", "compiler/backend\n(O3, 407k SLOC)", "#0284C7"),
        ("examples/zlib", "examples/zlib\n(0 unsafe, 4.7k)", "#0284C7"),
        ("library/std", "library/std\n(670 unsafe, 41k)", "#0284C7"),
        ("compiler/borrowck", "compiler/borrowck\n(Frontend, 26k)", "#64748B"),
        ("compiler/resolve", "compiler/resolve\n(Frontend, 50k)", "#64748B"),
        ("compiler/driver", "compiler/driver\n(Frontend, 22k)", "#94A3B8"),
    ]
    y = np.arange(len(crates))
    ratios = [dr["crates"][k]["verif_to_code_ratio"] for k, _, _ in crates]
    cols = [c for _, _, c in crates]
    bars = ax1.barh(y, ratios, color=cols, edgecolor="white", linewidth=0.5)
    for b, r in zip(bars, ratios):
        ax1.text(r + 0.25, b.get_y() + b.get_height() / 2, f"{r:.2f}x", va="center", ha="left", fontsize=7.2, fontweight="bold")
    ax1.set_yticks(y)
    ax1.set_yticklabels([lbl for _, lbl, _ in crates], fontsize=7.0)
    ax1.invert_yaxis()
    ax1.set_xlabel("Verification-to-Code Ratio ((specs + proofs + lemmas) / .rt SLOC)")
    ax1.set_title("(a) Rattle Empirical Proof Overhead Gradient (RQ4)")
    ax1.set_xlim(0, 22.8)
    ax1.grid(axis="x", linestyle=":", alpha=0.8)

    # Panel (b): Implementation SLOC across K1-K7 for C++, Java, Rust, Blood
    kernels = ["k1_binary_search", "k2_quicksort", "k3_crc32_hash", "k4_json_scan", "k5_graph_bfs", "k6_rle_lz", "k7_nbody_numeric"]
    klbls = ["K1", "K2", "K3", "K4", "K5", "K6", "K7"]
    langs = ["cpp", "java", "rust", "blood"]
    xk = np.arange(len(kernels))
    w = 0.20
    for idx, lg in enumerate(langs):
        slocs = [d1["source_metrics"][k][lg]["sloc"] for k in kernels]
        ax2.bar(xk + (idx - 1.5) * w, slocs, width=w, color=COLORS[lg], label=LABELS[lg], edgecolor="white", linewidth=0.4)
    ax2.set_xticks(xk)
    ax2.set_xticklabels(klbls, fontsize=8.0)
    ax2.set_ylabel("Non-Blank, Non-Comment SLOC")
    ax2.set_title("(b) Cross-Language Kernel SLOC (K1-K7)")
    ax2.set_ylim(0, 185)
    ax2.grid(axis="y", linestyle=":", alpha=0.8)
    ax2.legend(loc="upper left", fontsize=7.0, ncol=2)

    fig.tight_layout()
    fig.savefig(FDIR / "fig4_rattle_proof_corpus.pdf", bbox_inches="tight")
    fig.savefig(FDIR / "fig4_rattle_proof_corpus.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig5():
    rq5_path = TDIR / "rq5_llm_agent.json"
    if not rq5_path.exists():
        print("[SKIP] fig5 (rq5_llm_agent.json not ready yet)")
        return
    d5 = json.loads(rq5_path.read_text())
    models = list(d5["models"].keys())
    mlbls = {"qwen25_coder_7b": "Qwen2.5-Coder-7B (Q4)", "qwen3_8b": "Qwen3-8B (Q4)"}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.8), gridspec_kw={"width_ratios": [1.45, 1.0]})

    arms = [
        ("cpp_zero", "C++23\n(Zero)"),
        ("java_zero", "Java 21\n(Zero)"),
        ("rust_zero", "Rust 1.99\n(Zero)"),
        ("blood_zero", "Blood\n(Zero)"),
        ("blood_skill", "Blood\n(SKILL.md)"),
    ]
    x = np.arange(len(arms))
    w = 0.19
    mcols = ["#1D4ED8", "#0F766E"]
    mcols_light = ["#93C5FD", "#5EEAD4"]

    for mi, m in enumerate(models):
        p1 = [d5["models"][m]["live_arms"][a]["pass_at_1_pct"] for a, _ in arms]
        p4 = [d5["models"][m]["live_arms"][a]["pass_at_4_pct"] for a, _ in arms]
        off = (mi - 0.5) * (2 * w + 0.04)
        b1 = ax1.bar(x + off - w / 2, p1, width=w, color=mcols_light[mi], edgecolor=mcols[mi], linewidth=0.7,
                     label=f"{mlbls.get(m, m)} Pass@1")
        b4 = ax1.bar(x + off + w / 2, p4, width=w, color=mcols[mi], edgecolor="white", linewidth=0.5,
                     label=f"{mlbls.get(m, m)} Pass@4")
        for b, v in zip(b4, p4):
            ax1.text(b.get_x() + b.get_width() / 2, v + 2.0, f"{v:.0f}%", ha="center", va="bottom", fontsize=6.4, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in arms], fontsize=7.8)
    ax1.set_ylabel("Functional Unit-Test Pass Rate (%)")
    ax1.set_title("(a) Live Compile + Repair Loops (8 Tasks, K=4 Attempts)")
    ax1.set_ylim(0, 118)
    ax1.grid(axis="y", linestyle=":", alpha=0.8)
    ax1.legend(loc="upper right", fontsize=6.5, ncol=2)

    # Panel (b): Rattle Contract/AnTT Structural Rubric Score (0-7) Zero-Shot vs SKILL.md
    xr = np.arange(len(models))
    wr = 0.30
    z_scores = [d5["models"][m]["rattle_static_arms"]["rattle_zero"]["mean_rubric_score"] for m in models]
    s_scores = [d5["models"][m]["rattle_static_arms"]["rattle_skill"]["mean_rubric_score"] for m in models]
    bz = ax2.bar(xr - wr / 2, z_scores, width=wr, color="#94A3B8", label="Rattle Zero-Shot", edgecolor="white")
    bs = ax2.bar(xr + wr / 2, s_scores, width=wr, color="#0F766E", label="Rattle + SKILL.md", edgecolor="white")
    for b, v in zip(bz, z_scores):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}/7", ha="center", va="bottom", fontsize=7.5)
    for b, v in zip(bs, s_scores):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}/7", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#0F766E")

    ax2.set_xticks(xr)
    ax2.set_xticklabels([mlbls.get(m, m) for m in models], fontsize=8.0)
    ax2.set_ylabel("Mean Rattle/AnTT Contract Rubric Score (out of 7)")
    ax2.set_title("(b) Rattle Contract Conformance: Zero-Shot vs. SKILL.md")
    ax2.set_ylim(0, 8.0)
    ax2.grid(axis="y", linestyle=":", alpha=0.8)
    ax2.legend(loc="upper right", fontsize=7.4)

    fig.tight_layout()
    fig.savefig(FDIR / "fig5_rq5_llm_agent.pdf", bbox_inches="tight")
    fig.savefig(FDIR / "fig5_rq5_llm_agent.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main():
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("[OK] Generated publication figures in", FDIR)


if __name__ == "__main__":
    main()
