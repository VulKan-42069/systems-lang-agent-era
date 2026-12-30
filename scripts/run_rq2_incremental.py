"""RQ2 Benchmark: Cold Clean vs. Incremental Edit-Verify Velocity across C++23, Java 21, Rust 1.99, and Blood 0.0.28.

Creates a standardized 6-module (~600-LOC) multi-file project in each language and measures:
  1. cold_clean: Full clean build from empty build/cache/store directory (5 trials)
  2. inc_body:   1-line edit inside a leaf function body (8 trials)
  3. inc_sig:    1-line edit to a shared public signature / struct field across modules (8 trials)
"""

from __future__ import annotations

import json
import pathlib
import shutil
import statistics
import subprocess
import time

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
PROJ = ROOT / ".cache" / "rq2_proj"
OUT_JSON = ROOT / "results" / "tables" / "rq2_incremental.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def timed_run(cmd: list[str], cwd: pathlib.Path) -> float:
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    dt = (time.perf_counter() - t0) * 1000.0
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")
    return dt


def summarize(vals: list[float]) -> dict:
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "median_ms": round(statistics.median(s), 2),
        "iqr_ms": round(s[(3 * n) // 4] - s[n // 4], 2),
        "mean_ms": round(statistics.mean(s), 2),
        "min_ms": round(s[0], 2),
        "max_ms": round(s[-1], 2),
        "raw_ms": [round(v, 2) for v in vals],
    }


def gen_cpp_project(base: pathlib.Path, body_val: int = 1, extra_field: bool = False):
    base.mkdir(parents=True, exist_ok=True)
    field_decl = "    uint64_t tag = 7;\n" if extra_field else ""
    (base / "types.hpp").write_text(
        f"#pragma once\n#include <cstdint>\nstruct Metric {{\n    uint64_t id;\n    uint64_t val;\n{field_decl}}};\n"
        "uint64_t leaf_mix(uint64_t x);\n"
        "uint64_t mod1_run(const Metric& m);\n"
        "uint64_t mod2_run(const Metric& m);\n"
        "uint64_t mod3_run(const Metric& m);\n"
        "uint64_t mod4_run(const Metric& m);\n",
        encoding="utf-8",
    )
    # Leaf module with ~100 lines of pure helper functions
    leaf_fns = "\n".join(
        f"static uint64_t helper_{i}(uint64_t x) {{ return (x * {i * 17 + 3}ULL) ^ (x >> {(i % 7) + 1}); }}"
        for i in range(40)
    )
    leaf_calls = " + ".join(f"helper_{i}(x)" for i in range(40))
    (base / "leaf.cpp").write_text(
        f'#include "types.hpp"\n{leaf_fns}\nuint64_t leaf_mix(uint64_t x) {{ return ({leaf_calls}) + {body_val}ULL; }}\n',
        encoding="utf-8",
    )
    for idx in range(1, 5):
        fns = "\n".join(
            f"static uint64_t m{idx}_h{k}(uint64_t a) {{ return (a + {k * 13 + idx}ULL) ^ (a << {(k % 5) + 1}); }}"
            for k in range(30)
        )
        calls = " ^ ".join(f"m{idx}_h{k}(acc)" for k in range(30))
        extra_use = " + m.tag" if extra_field else ""
        (base / f"mod{idx}.cpp").write_text(
            f'#include "types.hpp"\n{fns}\nuint64_t mod{idx}_run(const Metric& m) {{\n'
            f"    uint64_t acc = leaf_mix(m.id + m.val{extra_use});\n"
            f"    return acc ^ ({calls});\n}}\n",
            encoding="utf-8",
        )
    (base / "main.cpp").write_text(
        '#include "types.hpp"\n#include <iostream>\nint main() {\n'
        "    Metric m{42, 99};\n"
        "    uint64_t r = mod1_run(m) ^ mod2_run(m) ^ mod3_run(m) ^ mod4_run(m);\n"
        '    std::cout << r << "\\n";\n    return 0;\n}\n',
        encoding="utf-8",
    )


def gen_java_project(base: pathlib.Path, body_val: int = 1, extra_field: bool = False):
    src = base / "src"
    src.mkdir(parents=True, exist_ok=True)
    field_decl = "    public long tag = 7L;\n" if extra_field else ""
    (src / "Metric.java").write_text(
        f"public class Metric {{\n    public long id;\n    public long val;\n{field_decl}"
        "    public Metric(long id, long val) { this.id = id; this.val = val; }\n}\n",
        encoding="utf-8",
    )
    leaf_fns = "\n".join(
        f"    static long helper_{i}(long x) {{ return (x * {i * 17 + 3}L) ^ (x >>> {(i % 7) + 1}); }}"
        for i in range(40)
    )
    leaf_calls = " + ".join(f"helper_{i}(x)" for i in range(40))
    (src / "Leaf.java").write_text(
        f"public class Leaf {{\n{leaf_fns}\n    public static long mix(long x) {{ return ({leaf_calls}) + {body_val}L; }}\n}}\n",
        encoding="utf-8",
    )
    for idx in range(1, 5):
        fns = "\n".join(
            f"    static long h{k}(long a) {{ return (a + {k * 13 + idx}L) ^ (a << {(k % 5) + 1}); }}"
            for k in range(30)
        )
        calls = " ^ ".join(f"h{k}(acc)" for k in range(30))
        extra_use = " + m.tag" if extra_field else ""
        (src / f"Mod{idx}.java").write_text(
            f"public class Mod{idx} {{\n{fns}\n    public static long run(Metric m) {{\n"
            f"        long acc = Leaf.mix(m.id + m.val{extra_use});\n"
            f"        return acc ^ ({calls});\n    }}\n}}\n",
            encoding="utf-8",
        )
    (src / "Main.java").write_text(
        "public class Main {\n    public static void main(String[] args) {\n"
        "        Metric m = new Metric(42L, 99L);\n"
        "        long r = Mod1.run(m) ^ Mod2.run(m) ^ Mod3.run(m) ^ Mod4.run(m);\n"
        "        System.out.println(r);\n    }\n}\n",
        encoding="utf-8",
    )


def gen_rust_project(base: pathlib.Path, body_val: int = 1, extra_field: bool = False):
    src = base / "src"
    src.mkdir(parents=True, exist_ok=True)
    (base / "Cargo.toml").write_text(
        '[package]\nname = "rq2_bench"\nversion = "0.1.0"\nedition = "2021"\n',
        encoding="utf-8",
    )
    field_decl = "    pub tag: u64,\n" if extra_field else ""
    (src / "types.rs").write_text(
        f"pub struct Metric {{\n    pub id: u64,\n    pub val: u64,\n{field_decl}}}\n",
        encoding="utf-8",
    )
    leaf_fns = "\n".join(
        f"fn helper_{i}(x: u64) -> u64 {{ x.wrapping_mul({i * 17 + 3}) ^ (x >> {(i % 7) + 1}) }}"
        for i in range(40)
    )
    leaf_calls = " .wrapping_add( ".join(f"helper_{i}(x)" for i in range(40)) + ")" * 39
    (src / "leaf.rs").write_text(
        f"{leaf_fns}\npub fn leaf_mix(x: u64) -> u64 {{ ({leaf_calls}).wrapping_add({body_val}) }}\n",
        encoding="utf-8",
    )
    for idx in range(1, 5):
        fns = "\n".join(
            f"fn h{k}(a: u64) -> u64 {{ a.wrapping_add({k * 13 + idx}) ^ (a << {(k % 5) + 1}) }}"
            for k in range(30)
        )
        calls = " ^ ".join(f"h{k}(acc)" for k in range(30))
        extra_use = ".wrapping_add(m.tag)" if extra_field else ""
        (src / f"mod{idx}.rs").write_text(
            f"use crate::types::Metric;\nuse crate::leaf::leaf_mix;\n{fns}\n"
            f"pub fn run(m: &Metric) -> u64 {{\n"
            f"    let acc = leaf_mix(m.id.wrapping_add(m.val){extra_use});\n"
            f"    acc ^ ({calls})\n}}\n",
            encoding="utf-8",
        )
    init_tag = ", tag: 7" if extra_field else ""
    (src / "main.rs").write_text(
        "mod types;\nmod leaf;\nmod mod1;\nmod mod2;\nmod mod3;\nmod mod4;\n"
        "fn main() {\n"
        f"    let m = types::Metric {{ id: 42, val: 99{init_tag} }};\n"
        "    let r = mod1::run(&m) ^ mod2::run(&m) ^ mod3::run(&m) ^ mod4::run(&m);\n"
        '    println!("{}", r);\n}\n',
        encoding="utf-8",
    )


def gen_blood_project(base: pathlib.Path, body_val: int = 1, extra_field: bool = False):
    base.mkdir(parents=True, exist_ok=True)
    (base / "package.blood").write_text('Package { name: "rq2" }\n', encoding="utf-8")
    field_decl = "    pub tag: u64 = 7\n" if extra_field else ""
    (base / "types.blood").write_text(
        f"namespace rq2.types\n\npub struct Metric {{\n    pub id: u64\n    pub val: u64\n{field_decl}}}\n",
        encoding="utf-8",
    )
    leaf_fns = "\n".join(
        f"priv fn helper_{i}(x: u64) -> u64 {{ x.wrapping_mul({i * 17 + 3}) ^ (x >> {(i % 7) + 1}) }}"
        for i in range(40)
    )
    leaf_body = "\n".join(f"    acc = acc.wrapping_add(helper_{i}(x))" for i in range(40))
    (base / "leaf.blood").write_text(
        f"namespace rq2.leaf\n\n{leaf_fns}\n\npub fn leaf_mix(x: u64) -> u64 {{\n    let acc: u64 = {body_val}\n{leaf_body}\n    acc\n}}\n",
        encoding="utf-8",
    )
    for idx in range(1, 5):
        fns = "\n".join(
            f"priv fn h{k}(a: u64) -> u64 {{ a.wrapping_add({k * 13 + idx}) ^ (a << {(k % 5) + 1}) }}"
            for k in range(30)
        )
        body = "\n".join(f"    out = out ^ h{k}(acc)" for k in range(30))
        extra_use = ".wrapping_add(m.tag)" if extra_field else ""
        (base / f"mod{idx}.blood").write_text(
            f"namespace rq2.mod{idx}\n\n{fns}\n\npub fn run(m: rq2.types.Metric) -> u64 {{\n"
            f"    let acc: u64 = rq2.leaf.leaf_mix(m.id.wrapping_add(m.val){extra_use})\n"
            f"    let out: u64 = acc\n{body}\n    out\n}}\n",
            encoding="utf-8",
        )
    (base / "main.blood").write_text(
        "namespace rq2.app\n\n"
        "pub fn main() fails { std.sys.IoError } {\n"
        "    provide { std.sys.Host } {\n"
        "        let m = rq2.types.Metric { id: 42, val: 99 }\n"
        "        let r: u64 = rq2.mod1.run(m) ^ rq2.mod2.run(m) ^ rq2.mod3.run(m) ^ rq2.mod4.run(m)\n"
        '        std.sys.Stdio.write_out("$r\\n")?\n'
        "    }\n}\n\n"
        'test "smoke_rq2" {\n'
        "    let m = rq2.types.Metric { id: 42, val: 99 }\n"
        "    let r: u64 = rq2.mod1.run(m) ^ rq2.mod2.run(m)\n"
        "    assert r > 0\n}\n",
        encoding="utf-8",
    )


def bench_cpp():
    d = PROJ / "cpp"
    if d.exists():
        shutil.rmtree(d)
    gen_cpp_project(d, 1, False)
    obj = d / "obj"

    cold = []
    for _ in range(5):
        if obj.exists():
            shutil.rmtree(obj)
        obj.mkdir()
        t0 = time.perf_counter()
        for f in ("leaf.cpp", "mod1.cpp", "mod2.cpp", "mod3.cpp", "mod4.cpp", "main.cpp"):
            timed_run(["clang++", "-std=c++23", "-O2", "-c", f, "-o", f"obj/{f}.o"], d)
        timed_run(["clang++", "obj/leaf.cpp.o", "obj/mod1.cpp.o", "obj/mod2.cpp.o", "obj/mod3.cpp.o", "obj/mod4.cpp.o", "obj/main.cpp.o", "-o", "obj/app.exe"], d)
        cold.append((time.perf_counter() - t0) * 1000.0)

    inc_body_check, inc_body_build = [], []
    for t in range(8):
        gen_cpp_project(d, 10 + t, False)
        dt_chk = timed_run(["clang++", "-std=c++23", "-fsyntax-only", "leaf.cpp"], d)
        inc_body_check.append(dt_chk)
        t0 = time.perf_counter()
        timed_run(["clang++", "-std=c++23", "-O2", "-c", "leaf.cpp", "-o", "obj/leaf.cpp.o"], d)
        timed_run(["clang++", "obj/leaf.cpp.o", "obj/mod1.cpp.o", "obj/mod2.cpp.o", "obj/mod3.cpp.o", "obj/mod4.cpp.o", "obj/main.cpp.o", "-o", "obj/app.exe"], d)
        inc_body_build.append((time.perf_counter() - t0) * 1000.0)

    inc_sig = []
    for t in range(8):
        gen_cpp_project(d, 100 + t, (t % 2 == 0))
        t0 = time.perf_counter()
        for f in ("leaf.cpp", "mod1.cpp", "mod2.cpp", "mod3.cpp", "mod4.cpp", "main.cpp"):
            timed_run(["clang++", "-std=c++23", "-O2", "-c", f, "-o", f"obj/{f}.o"], d)
        timed_run(["clang++", "obj/leaf.cpp.o", "obj/mod1.cpp.o", "obj/mod2.cpp.o", "obj/mod3.cpp.o", "obj/mod4.cpp.o", "obj/main.cpp.o", "-o", "obj/app.exe"], d)
        inc_sig.append((time.perf_counter() - t0) * 1000.0)

    return {
        "cold_clean_build": summarize(cold),
        "inc_body_check": summarize(inc_body_check),
        "inc_body_build": summarize(inc_body_build),
        "inc_sig_build": summarize(inc_sig),
    }


def bench_java():
    d = PROJ / "java"
    if d.exists():
        shutil.rmtree(d)
    gen_java_project(d, 1, False)
    out = d / "out"
    all_src = [f"src/{f}" for f in ("Metric.java", "Leaf.java", "Mod1.java", "Mod2.java", "Mod3.java", "Mod4.java", "Main.java")]

    cold = []
    for _ in range(5):
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        cold.append(timed_run(["javac", "-d", "out"] + all_src, d))

    inc_body = []
    for t in range(8):
        gen_java_project(d, 10 + t, False)
        inc_body.append(timed_run(["javac", "-cp", "out", "-d", "out", "src/Leaf.java"], d))

    inc_sig = []
    for t in range(8):
        gen_java_project(d, 100 + t, (t % 2 == 0))
        inc_sig.append(timed_run(["javac", "-d", "out"] + all_src, d))

    return {
        "cold_clean_build": summarize(cold),
        "inc_body_check": summarize(inc_body),
        "inc_body_build": summarize(inc_body),
        "inc_sig_build": summarize(inc_sig),
    }


def bench_rust():
    d = PROJ / "rust"
    if d.exists():
        shutil.rmtree(d)
    gen_rust_project(d, 1, False)
    tdir = d / "target"

    cold_dev, cold_rel = [], []
    for _ in range(5):
        if tdir.exists():
            shutil.rmtree(tdir)
        cold_dev.append(timed_run(["cargo", "build", "--target-dir", str(tdir)], d))
        if tdir.exists():
            shutil.rmtree(tdir)
        cold_rel.append(timed_run(["cargo", "build", "--release", "--target-dir", str(tdir)], d))

    # Warm dev target
    timed_run(["cargo", "build", "--target-dir", str(tdir)], d)
    inc_body_check, inc_body_dev = [], []
    for t in range(8):
        gen_rust_project(d, 10 + t, False)
        inc_body_check.append(timed_run(["cargo", "check", "--target-dir", str(tdir)], d))
        gen_rust_project(d, 50 + t, False)
        inc_body_dev.append(timed_run(["cargo", "build", "--target-dir", str(tdir)], d))

    inc_sig_check, inc_sig_dev = [], []
    for t in range(8):
        gen_rust_project(d, 100 + t, (t % 2 == 0))
        inc_sig_check.append(timed_run(["cargo", "check", "--target-dir", str(tdir)], d))
        gen_rust_project(d, 200 + t, (t % 2 == 1))
        inc_sig_dev.append(timed_run(["cargo", "build", "--target-dir", str(tdir)], d))

    return {
        "cold_clean_dev": summarize(cold_dev),
        "cold_clean_build": summarize(cold_rel),
        "inc_body_check": summarize(inc_body_check),
        "inc_body_build": summarize(inc_body_dev),
        "inc_sig_check": summarize(inc_sig_check),
        "inc_sig_build": summarize(inc_sig_dev),
    }


def bench_blood():
    d = PROJ / "blood"
    if d.exists():
        shutil.rmtree(d)
    gen_blood_project(d, 1, False)
    db = PROJ / "blood_db"

    cold_check, cold_build = [], []
    for _ in range(5):
        if db.exists():
            shutil.rmtree(db)
        cold_check.append(timed_run(["blood", "--db", str(db), "check"], d))
        if db.exists():
            shutil.rmtree(db)
        cold_build.append(timed_run(["blood", "--db", str(db), "build", "rq2.app.main", "--opt", "3", "-o", str(d / "app.exe")], d))

    # Warm store
    timed_run(["blood", "--db", str(db), "check"], d)
    timed_run(["blood", "--db", str(db), "test"], d)

    inc_body_check, inc_body_test, inc_body_build = [], [], []
    for t in range(8):
        gen_blood_project(d, 10 + t, False)
        inc_body_check.append(timed_run(["blood", "--db", str(db), "check"], d))
        gen_blood_project(d, 30 + t, False)
        inc_body_test.append(timed_run(["blood", "--db", str(db), "test"], d))
        gen_blood_project(d, 60 + t, False)
        inc_body_build.append(timed_run(["blood", "--db", str(db), "build", "rq2.app.main", "--dev", "-o", str(d / "app.exe")], d))

    inc_sig_check, inc_sig_build = [], []
    for t in range(8):
        gen_blood_project(d, 100 + t, (t % 2 == 0))
        inc_sig_check.append(timed_run(["blood", "--db", str(db), "check"], d))
        gen_blood_project(d, 200 + t, (t % 2 == 1))
        inc_sig_build.append(timed_run(["blood", "--db", str(db), "build", "rq2.app.main", "--dev", "-o", str(d / "app.exe")], d))

    return {
        "cold_clean_check": summarize(cold_check),
        "cold_clean_build": summarize(cold_build),
        "inc_body_check": summarize(inc_body_check),
        "inc_body_test": summarize(inc_body_test),
        "inc_body_build": summarize(inc_body_build),
        "inc_sig_check": summarize(inc_sig_check),
        "inc_sig_build": summarize(inc_sig_build),
    }


def main():
    res = {}
    for name, fn in [("cpp", bench_cpp), ("java", bench_java), ("rust", bench_rust), ("blood", bench_blood)]:
        print(f"=== RQ2 Incremental Benchmark: {name} ===")
        res[name] = fn()
        for k, v in res[name].items():
            print(f"  {k:20s}: median={v['median_ms']:7.1f} ms (IQR {v['iqr_ms']:5.1f} ms)")
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"\n[SAVED] {OUT_JSON}")


if __name__ == "__main__":
    main()
