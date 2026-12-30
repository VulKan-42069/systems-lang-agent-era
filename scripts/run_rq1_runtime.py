"""RQ1 Live Benchmark Runner: Warmed Steady-State, Cold-Start + Peak RSS, Binary Size, and Overflow-Check Parity.

Measures C++23 (Clang 23.1.7 -O3), Java 21 LTS (OpenJDK HotSpot C2), Rust 1.99.1 (-O3),
and Blood 0.0.28 (--opt 3), plus overflow-semantics parity variants on k2 & k3.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import math
import pathlib
import statistics
import subprocess
import time

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
BENCH = ROOT / "benchmarks"
BIN = ROOT / ".cache" / "bin"
JAVA_BIN = BIN / "java"
OUT_JSON = ROOT / "results" / "tables" / "rq1_runtime.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

KERNELS = [
    ("k1_binary_search", "K1BinarySearch"),
    ("k2_quicksort", "K2Quicksort"),
    ("k3_crc32_hash", "K3Crc32Hash"),
    ("k4_json_scan", "K4JsonScan"),
    ("k5_graph_bfs", "K5GraphBfs"),
    ("k6_rle_lz", "K6RleLz"),
    ("k7_nbody_numeric", "K7NbodyNumeric"),
]


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


_psapi = ctypes.WinDLL("psapi", use_last_error=True)
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_psapi.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wt.DWORD]
_psapi.GetProcessMemoryInfo.restype = wt.BOOL


def run_with_peak_rss(cmd: list[str]) -> tuple[str, float, float]:
    """Spawn process, wait to completion, read PeakWorkingSetSize before closing handle."""
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = proc.communicate()
    t1 = time.perf_counter()
    if proc.returncode != 0:
        raise RuntimeError(f"Failed {cmd}: rc={proc.returncode}\n{out}\n{err}")

    pmc = PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
    peak_mib = float("nan")
    # proc._handle is still valid until Popen.__del__ on Windows!
    if hasattr(proc, "_handle") and proc._handle:
        if _psapi.GetProcessMemoryInfo(int(proc._handle), ctypes.byref(pmc), pmc.cb):
            peak_mib = pmc.PeakWorkingSetSize / (1024.0 * 1024.0)
    return out.strip(), (t1 - t0) * 1000.0, peak_mib


def summarize(vals: list[float]) -> dict:
    s = sorted(vals)
    n = len(s)
    med = statistics.median(s)
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    return {
        "n": n,
        "median": round(med, 3),
        "iqr": round(q3 - q1, 3),
        "mean": round(statistics.mean(s), 3),
        "min": round(s[0], 3),
        "max": round(s[-1], 3),
        "raw": [round(v, 3) for v in vals],
    }


def build_blood_wrap_variants():
    """Create and compile @overflow(wrap) Blood variants for k2 and k3 parity ablation."""
    bdb = ROOT / ".cache" / "blood-dbs" / "bench"
    for kname in ("k2_quicksort", "k3_crc32_hash"):
        src = (BENCH / "blood" / f"{kname}.blood").read_text(encoding="utf-8")
        wrap_name = f"{kname}_wrap"
        wsrc = src.replace(f"namespace {kname}", f"namespace {wrap_name}")
        wsrc = wsrc.replace("priv fn run_kernel(", "@overflow(wrap)\npriv fn run_kernel(")
        wsrc = wsrc.replace("priv fn quicksort(", "@overflow(wrap)\npriv fn quicksort(")
        wsrc = wsrc.replace("priv fn insertion_sort(", "@overflow(wrap)\npriv fn insertion_sort(")
        wsrc = wsrc.replace(f'"lang":"blood"', '"lang":"blood_wrap"')
        wpath = BENCH / "blood" / f"{wrap_name}.blood"
        wpath.write_text(wsrc, encoding="utf-8")
        p = subprocess.run(
            ["blood", "--db", str(bdb), "build", f"{wrap_name}.main", "--opt", "3", "-o", str(BIN / f"{wrap_name}.exe")],
            cwd=BENCH / "blood",
            capture_output=True,
            text=True,
        )
        if p.returncode != 0:
            raise RuntimeError(f"Blood wrap build failed for {wrap_name}:\n{p.stdout}\n{p.stderr}")


def count_source_metrics(path: pathlib.Path) -> dict:
    txt = path.read_text(encoding="utf-8")
    lines = txt.splitlines()
    sloc = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("//"))
    tokens = len([t for t in txt.replace("(", " ").replace(")", " ").replace("{", " ").replace("}", " ").replace(";", " ").split() if t])
    return {"total_lines": len(lines), "sloc": sloc, "bytes": len(txt.encode("utf-8")), "tokens": tokens}


def main():
    build_blood_wrap_variants()

    results = {
        "kernels": {},
        "overflow_parity": {},
        "source_metrics": {},
    }

    for kname, jname in KERNELS:
        print(f"\n=== RQ1 Kernel: {kname} ===")
        src_paths = {
            "cpp": BENCH / "cpp" / f"{kname}.cpp",
            "java": BENCH / "java" / f"{jname}.java",
            "rust": BENCH / "rust" / f"{kname}.rs",
            "blood": BENCH / "blood" / f"{kname}.blood",
        }
        results["source_metrics"][kname] = {lang: count_source_metrics(p) for lang, p in src_paths.items()}

        cmds = {
            "cpp": [str(BIN / f"{kname}_cpp.exe")],
            "java": ["java", "-cp", str(JAVA_BIN), jname],
            "rust": [str(BIN / f"{kname}_rust.exe")],
            "blood": [str(BIN / f"{kname}_blood.exe")],
        }
        bin_kib = {
            "cpp": round((BIN / f"{kname}_cpp.exe").stat().st_size / 1024.0, 2),
            "java": round((JAVA_BIN / f"{jname}.class").stat().st_size / 1024.0, 2),
            "rust": round((BIN / f"{kname}_rust.exe").stat().st_size / 1024.0, 2),
            "blood": round((BIN / f"{kname}_blood.exe").stat().st_size / 1024.0, 2),
        }

        kres = {}
        checksums = {}
        for lang, base_cmd in cmds.items():
            # 1. Warmed steady-state: 3 warmup + 15 measured inside one process
            out_w, _, rss_w = run_with_peak_rss(base_cmd + ["--warmup", "3", "--iters", "15"])
            obj_w = json.loads(out_w.splitlines()[-1])
            checksums[lang] = obj_w["checksum"]
            warm_stats = summarize([float(x) for x in obj_w["times_ms"]])

            # 2. Cold-start single-invocation: 7 full process spawns (warmup=0, iters=1)
            cold_wall = []
            cold_rss = []
            cold_kern = []
            for _ in range(7):
                out_c, wall_ms, rss_c = run_with_peak_rss(base_cmd + ["--warmup", "0", "--iters", "1"])
                obj_c = json.loads(out_c.splitlines()[-1])
                assert obj_c["checksum"] == checksums[lang]
                cold_wall.append(wall_ms)
                cold_rss.append(rss_c)
                cold_kern.append(float(obj_c["times_ms"][0]))

            kres[lang] = {
                "checksum": checksums[lang],
                "binary_kib": bin_kib[lang],
                "warmed_ms": warm_stats,
                "cold_wall_ms": summarize(cold_wall),
                "cold_kernel_ms": summarize(cold_kern),
                "peak_rss_mib": summarize(cold_rss),
                "warmed_peak_rss_mib": round(rss_w, 2),
            }
            print(
                f"  {lang:6s} | warmed={warm_stats['median']:7.2f}ms (IQR {warm_stats['iqr']:5.2f}) "
                f"| cold_wall={kres[lang]['cold_wall_ms']['median']:7.2f}ms "
                f"| RSS={kres[lang]['peak_rss_mib']['median']:5.1f}MiB | bin={bin_kib[lang]:7.1f}KiB"
            )

        assert len(set(checksums.values())) == 1, f"Checksum mismatch on {kname}: {checksums}"
        results["kernels"][kname] = kres

    # Overflow-semantics parity ablation on k2_quicksort & k3_crc32_hash
    print("\n=== RQ1 Overflow-Semantics Parity Ablation ===")
    for kname in ("k2_quicksort", "k3_crc32_hash"):
        variants = {
            "cpp_o3": [str(BIN / f"{kname}_cpp.exe")],
            "rust_default": [str(BIN / f"{kname}_rust.exe")],
            "rust_ovf_chk": [str(BIN / f"{kname}_rust_ovf.exe")],
            "blood_default_trap": [str(BIN / f"{kname}_blood.exe")],
            "blood_ovf_wrap": [str(BIN / f"{kname}_wrap.exe")],
        }
        vres = {}
        for vname, cmd in variants.items():
            out_w, _, _ = run_with_peak_rss(cmd + ["--warmup", "3", "--iters", "15"])
            obj = json.loads(out_w.splitlines()[-1])
            st = summarize([float(x) for x in obj["times_ms"]])
            vres[vname] = {"checksum": obj["checksum"], "warmed_ms": st}
            print(f"  {kname:15s} | {vname:20s} | warmed={st['median']:7.2f}ms (IQR {st['iqr']:5.2f})")
        results["overflow_parity"][kname] = vres

    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[SAVED] {OUT_JSON}")


if __name__ == "__main__":
    main()
