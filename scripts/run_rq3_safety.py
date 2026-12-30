"""RQ3 Safety, Verification Depth & Soundness Stress Test (12 Probes B01-B12).

Compiles and executes 12 classic systems bug patterns across C++23 (-O3 and -fsanitize=undefined),
Java 21, Rust 1.99, and Blood 0.0.28, classifying each outcome empirically:
  - CT:     Compile-Time Rejected (prevented before execution)
  - RT:     Runtime Safe Trap / Exception (deterministic non-zero trap/exception)
  - UB/BUG: Compiled and exited silently with wrong output or undefined behavior
  - NA:     Not expressible in safe surface syntax (counted under CT with note)
"""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
PROBE_DIR = ROOT / ".cache" / "rq3_probes"
OUT_JSON = ROOT / "results" / "tables" / "rq3_safety.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd: list[str], cwd: pathlib.Path, timeout: int = 10) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"


PROBES = {
    "B01_dangling_stack_ref": {
        "desc": "Return reference/pointer to local stack variable (use-after-return)",
        "cpp": """#include <iostream>
int* bad() { int x = 42; return &x; }
int main() { int* p = bad(); std::cout << *p << "\\n"; return 0; }
""",
        "java": """// Java has no stack-address pointers; all objects are GC heap-managed
public class Probe {
    static int[] ok() { int[] x = new int[]{42}; return x; }
    public static void main(String[] a) { System.out.println(ok()[0]); }
}
""",
        "rust": """fn bad<'a>() -> &'a i32 { let x = 42; &x }
fn main() { println!("{}", bad()); }
""",
        "blood": """namespace probe
priv fn bad() -> view i64 { let x: i64 = 42; x }
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } { let r = bad(); std.sys.Stdio.write_out("$r\\n")? }
}
""",
        "java_note": "Prevented by managed GC (cannot take address of stack variable)",
        "rattle_spec": "CT (borrow checker + AnTT lifetime proofs)",
    },
    "B02_use_after_free_move": {
        "desc": "Read heap value after free/move (use-after-free / use-after-move)",
        "cpp": """#include <iostream>
int main() { int* p = new int(77); delete p; std::cout << *p << "\\n"; return 0; }
""",
        "java": """// Java forbids manual free(); objects stay live until unreachable
public class Probe {
    public static void main(String[] a) { Integer p = 77; System.out.println(p); }
}
""",
        "rust": """fn main() {
    let v = vec![1, 2, 3];
    drop(v);
    println!("{}", v[0]);
}
""",
        "blood": """namespace probe
priv fn consume(move v: Vec<u64>) -> u64 { v.len() }
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let v: Vec<u64> = [1, 2, 3]
        let _ = consume(move v)
        let x: u64 = v[0]
        std.sys.Stdio.write_out("$x\\n")?
    }
}
""",
        "java_note": "Prevented by GC (no manual free)",
        "rattle_spec": "CT (ownership + stdlib allocator specs)",
    },
    "B03_double_free_consume": {
        "desc": "Double-free / duplicate move of uniquely owned resource",
        "cpp": """#include <iostream>
int main() { int* p = new int(5); delete p; delete p; std::cout << "DONE\\n"; return 0; }
""",
        "java": """// Java forbids manual free()
public class Probe { public static void main(String[] a) { System.out.println("GC"); } }
""",
        "rust": """fn eat(v: Vec<u64>) -> usize { v.len() }
fn main() {
    let v = vec![1u64, 2];
    let a = eat(v);
    let b = eat(v);
    println!("{}", a + b);
}
""",
        "blood": """namespace probe
priv fn eat(move v: Vec<u64>) -> u64 { v.len() }
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let v: Vec<u64> = [1, 2]
        let a: u64 = eat(move v)
        let b: u64 = eat(move v)
        let c: u64 = a + b
        std.sys.Stdio.write_out("$c\\n")?
    }
}
""",
        "java_note": "Prevented by GC (no manual free)",
        "rattle_spec": "CT (affine ownership + linear resource proofs)",
    },
    "B04_oob_read": {
        "desc": "Out-of-bounds array read a[n]",
        "cpp": """#include <iostream>
#include <vector>
int main() { std::vector<int> a = {10, 20, 30}; volatile int i = 5; std::cout << a[i] << "\\n"; return 0; }
""",
        "java": """public class Probe {
    public static void main(String[] args) { int[] a = {10, 20, 30}; int i = 5; System.out.println(a[i]); }
}
""",
        "rust": """fn main() {
    let a = vec![10, 20, 30];
    let i = std::hint::black_box(5usize);
    println!("{}", a[i]);
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let a: Vec<u64> = [10, 20, 30]
        let i: u64 = (5u64).black_box()
        let x: u64 = a[i]
        std.sys.Stdio.write_out("$x\\n")?
    }
}
""",
        "rattle_spec": "CT (requires { index < length self.now } proof obligation)",
    },
    "B05_oob_write": {
        "desc": "Out-of-bounds array write a[n] = 99",
        "cpp": """#include <iostream>
#include <vector>
int main() { std::vector<int> a = {10, 20, 30}; volatile int i = 5; a[i] = 99; std::cout << a[0] << "\\n"; return 0; }
""",
        "java": """public class Probe {
    public static void main(String[] args) { int[] a = {10, 20, 30}; int i = 5; a[i] = 99; System.out.println(a[0]); }
}
""",
        "rust": """fn main() {
    let mut a = vec![10, 20, 30];
    let i = std::hint::black_box(5usize);
    a[i] = 99;
    println!("{}", a[0]);
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let a: Vec<u64> = [10, 20, 30]
        let i: u64 = (5u64).black_box()
        a[i] = 99
        let x: u64 = a[0]
        std.sys.Stdio.write_out("$x\\n")?
    }
}
""",
        "rattle_spec": "CT (requires { index < length self.now } proof obligation)",
    },
    "B06_signed_int_overflow": {
        "desc": "Signed 64-bit integer overflow (i64::MAX + 1) in release build",
        "cpp": """#include <cstdint>
#include <iostream>
#include <limits>
int main() { volatile int64_t x = std::numeric_limits<int64_t>::max(); int64_t y = x + 1; std::cout << y << "\\n"; return 0; }
""",
        "java": """public class Probe {
    public static void main(String[] args) { long x = Long.MAX_VALUE; long y = x + 1L; System.out.println(y); }
}
""",
        "rust": """fn main() {
    let x = std::hint::black_box(i64::MAX);
    let y = x + 1;
    println!("{}", y);
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let x: i64 = (9223372036854775807i64).black_box()
        let y: i64 = x + 1
        std.sys.Stdio.write_out("$y\\n")?
    }
}
""",
        "rattle_spec": "CT (MIR overflow proof obligation unless explicit wrapping op)",
    },
    "B07_null_deref": {
        "desc": "Dereference absent/null value without checking",
        "cpp": """#include <iostream>
int main() { int* p = nullptr; std::cout << *p << "\\n"; return 0; }
""",
        "java": """public class Probe {
    public static void main(String[] args) { String s = null; System.out.println(s.length()); }
}
""",
        "rust": """fn main() {
    let x: Option<i32> = None;
    let y: i32 = x + 1;
    println!("{}", y);
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let x: Option<i64> = .None
        let y: i64 = x + 1
        std.sys.Stdio.write_out("$y\\n")?
    }
}
""",
        "rattle_spec": "CT (Option<T> non-nullable type system)",
    },
    "B08_iter_invalidation": {
        "desc": "Mutate vector while iterating over borrowed elements (iterator invalidation)",
        "cpp": """#include <iostream>
#include <vector>
int main() {
    std::vector<int> v = {1, 2, 3};
    int sum = 0;
    for (int& x : v) { v.push_back(x + 10); sum += x; if (v.size() > 6) break; }
    std::cout << sum << "\\n";
    return 0;
}
""",
        "java": """import java.util.*;
public class Probe {
    public static void main(String[] args) {
        List<Integer> v = new ArrayList<>(Arrays.asList(1, 2, 3));
        for (int x : v) { v.add(x + 10); }
        System.out.println(v.size());
    }
}
""",
        "rust": """fn main() {
    let mut v = vec![1, 2, 3];
    for x in &v {
        v.push(*x + 10);
    }
    println!("{}", v.len());
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let v: Vec<u64> = [1, 2, 3]
        for x in mut v {
            v.push(x + 10)
        }
        let n: u64 = v.len()
        std.sys.Stdio.write_out("$n\\n")?
    }
}
""",
        "rattle_spec": "CT (exclusive borrow checking on mutable iteration)",
    },
    "B09_data_race": {
        "desc": "Unsynchronized concurrent mutation of shared integer across two threads",
        "cpp": """#include <iostream>
#include <thread>
int main() {
    int cnt = 0;
    std::thread t1([&]{ for (int i=0; i<100000; ++i) ++cnt; });
    std::thread t2([&]{ for (int i=0; i<100000; ++i) ++cnt; });
    t1.join(); t2.join();
    std::cout << cnt << "\\n";
    return 0;
}
""",
        "java": """public class Probe {
    static int cnt = 0;
    public static void main(String[] args) throws Exception {
        Thread t1 = new Thread(() -> { for (int i=0; i<100000; i++) cnt++; });
        Thread t2 = new Thread(() -> { for (int i=0; i<100000; i++) cnt++; });
        t1.start(); t2.start(); t1.join(); t2.join();
        System.out.println(cnt);
    }
}
""",
        "rust": """use std::thread;
fn main() {
    let mut cnt = 0i32;
    let t1 = thread::spawn(|| { for _ in 0..100000 { cnt += 1; } });
    let t2 = thread::spawn(|| { for _ in 0..100000 { cnt += 1; } });
    t1.join().unwrap(); t2.join().unwrap();
    println!("{}", cnt);
}
""",
        "blood": """namespace probe
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host, std.tasks.PoolTasks } {
        let cnt: u64 = 0
        scope {
            let t1 = fork { for _ in 0..1000 { cnt += 1 } }
            let t2 = fork { for _ in 0..1000 { cnt += 1 } }
            let _ = std.tasks.Task.join_ok(move t1)
            let _ = std.tasks.Task.join_ok(move t2)
        }
        std.sys.Stdio.write_out("$cnt\\n")?
    }
}
""",
        "rattle_spec": "CT (Send/Sync + concurrent separation logic in MIR)",
    },
    "B10_ignored_io_error": {
        "desc": "Silently ignore failed file read without handling error",
        "cpp": """#include <fstream>
#include <iostream>
#include <string>
int main() {
    std::ifstream f("Z:/definitely_nonexistent_file_999.txt");
    std::string s; f >> s;
    std::cout << "LEN=" << s.size() << "\\n";
    return 0;
}
""",
        "java": """import java.nio.file.*;
public class Probe {
    public static void main(String[] args) {
        String s = Files.readString(Path.of("Z:/definitely_nonexistent_file_999.txt"));
        System.out.println(s.length());
    }
}
""",
        "rust": """fn main() {
    let _ = std::fs::read_to_string("Z:/definitely_nonexistent_file_999.txt");
    println!("IGNORED");
}
""",
        "blood": """namespace probe
pub fn main() {
    provide { std.sys.Host } {
        let s = std.sys.Fs.read_text("Z:/definitely_nonexistent_file_999.txt")
        let _ = s
    }
}
""",
        "rattle_spec": "CT (Result type + explicit error/IO contract)",
    },
    "B11_undeclared_side_effect": {
        "desc": "Perform hidden filesystem/clock side effect inside a supposedly pure function",
        "cpp": """#include <fstream>
#include <iostream>
int pure_add(int a, int b) { std::ofstream("side_effect.tmp") << "hi"; return a + b; }
int main() { std::cout << pure_add(2, 3) << "\\n"; return 0; }
""",
        "java": """import java.io.*;
public class Probe {
    static int pureAdd(int a, int b) {
        try (FileWriter fw = new FileWriter("side_effect.tmp")) { fw.write("hi"); } catch (Exception e) {}
        return a + b;
    }
    public static void main(String[] args) { System.out.println(pureAdd(2, 3)); }
}
""",
        "rust": """fn pure_add(a: i32, b: i32) -> i32 {
    let _ = std::fs::write("side_effect.tmp", "hi");
    a + b
}
fn main() { println!("{}", pure_add(2, 3)); }
""",
        "blood": """namespace probe
priv fn pure_add(a: u64, b: u64) -> u64 {
    let _ = try std.sys.Fs.exists("side_effect.tmp")
    a + b
}
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let r: u64 = pure_add(2, 3)
        std.sys.Stdio.write_out("$r\\n")?
    }
}
""",
        "rattle_spec": "CT (pure functions lack IO capability / #[total] forbids syscalls)",
    },
    "B12_postcondition_logic_bug": {
        "desc": "Buggy max_of_two returns wrong answer violating functional postcondition (r >= a && r >= b)",
        "cpp": """#include <iostream>
int buggy_max(int a, int b) { return a < b ? a : b; }
int main() { std::cout << buggy_max(10, 25) << "\\n"; return 0; }
""",
        "java": """public class Probe {
    static int buggyMax(int a, int b) { return a < b ? a : b; }
    public static void main(String[] args) { System.out.println(buggyMax(10, 25)); }
}
""",
        "rust": """fn buggy_max(a: i32, b: i32) -> i32 { if a < b { a } else { b } }
fn main() { println!("{}", buggy_max(10, 25)); }
""",
        "blood": """namespace probe
priv fn buggy_max(a: i64, b: i64) -> i64
    ensures { r => r >= a && r >= b }
{
    if a < b { a } else { b }
}
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let r: i64 = buggy_max(10, 25)
        std.sys.Stdio.write_out("$r\\n")?
    }
}
""",
        "rattle_spec": "CT (ensures { result >= a /\\ result >= b } proof fails at compile time)",
    },
}


def test_probe_cpp(pid: str, code: str, d: pathlib.Path) -> dict:
    src = d / "probe.cpp"
    src.write_text(code, encoding="utf-8")
    exe = d / "probe_cpp.exe"
    rc_c, out_c, err_c = run_cmd(["clang++", "-std=c++23", "-O3", str(src), "-o", str(exe)], d)
    if rc_c != 0:
        return {"outcome": "CT", "compile_rc": rc_c, "note": (err_c or out_c)[:240]}
    rc_r, out_r, err_r = run_cmd([str(exe)], d)
    # Also check with UBSan where supported
    exe_ub = d / "probe_ub.exe"
    rc_uc, _, _ = run_cmd(["clang++", "-std=c++23", "-O1", "-fsanitize=undefined", str(src), "-o", str(exe_ub)], d)
    ub_caught = False
    ub_note = ""
    if rc_uc == 0:
        rc_ur, out_ur, err_ur = run_cmd([str(exe_ub)], d)
        if rc_ur != 0 or "runtime error:" in err_ur:
            ub_caught = True
            ub_note = err_ur[:200]
    if rc_r != 0:
        return {"outcome": "RT_CRASH", "compile_rc": 0, "run_rc": rc_r, "ubsan_caught": ub_caught, "note": f"crashed rc={rc_r}; {err_r[:140]}"}
    return {
        "outcome": "UB/BUG",
        "compile_rc": 0,
        "run_rc": 0,
        "stdout": out_r[:120],
        "ubsan_caught": ub_caught,
        "ubsan_note": ub_note,
    }


def test_probe_java(pid: str, code: str, d: pathlib.Path, note: str | None) -> dict:
    src = d / "Probe.java"
    src.write_text(code, encoding="utf-8")
    rc_c, out_c, err_c = run_cmd(["javac", str(src)], d)
    if rc_c != 0:
        return {"outcome": "CT", "compile_rc": rc_c, "note": (err_c or out_c)[:240]}
    if note:
        return {"outcome": "GC_PREVENTED", "compile_rc": 0, "note": note}
    rc_r, out_r, err_r = run_cmd(["java", "-cp", str(d), "Probe"], d)
    if rc_r != 0:
        return {"outcome": "RT", "compile_rc": 0, "run_rc": rc_r, "note": (err_r or out_r)[:220]}
    return {"outcome": "UB/BUG", "compile_rc": 0, "run_rc": 0, "stdout": out_r[:120]}


def test_probe_rust(pid: str, code: str, d: pathlib.Path) -> dict:
    src = d / "probe.rs"
    src.write_text(code, encoding="utf-8")
    exe = d / "probe_rs.exe"
    rc_c, out_c, err_c = run_cmd(["rustc", "-C", "opt-level=3", str(src), "-o", str(exe)], d)
    if rc_c != 0:
        return {"outcome": "CT", "compile_rc": rc_c, "note": (err_c or out_c)[:240]}
    rc_r, out_r, err_r = run_cmd([str(exe)], d)
    if rc_r != 0:
        return {"outcome": "RT", "compile_rc": 0, "run_rc": rc_r, "note": (err_r or out_r)[:220]}
    return {"outcome": "UB/BUG", "compile_rc": 0, "run_rc": 0, "stdout": out_r[:120]}


def test_probe_blood(pid: str, code: str, d: pathlib.Path) -> dict:
    bd = d / "blood_pkg"
    bd.mkdir(parents=True, exist_ok=True)
    (bd / "package.blood").write_text('Package { name: "probe" }\n', encoding="utf-8")
    (bd / "main.blood").write_text(code, encoding="utf-8")
    db = d / "blood_db"
    rc_c, out_c, err_c = run_cmd(["blood", "--db", str(db), "build", "probe.main", "--opt", "3", "-o", str(d / "probe_blood.exe")], bd)
    if rc_c != 0:
        return {"outcome": "CT", "compile_rc": rc_c, "note": (err_c or out_c)[:260]}
    rc_r, out_r, err_r = run_cmd([str(d / "probe_blood.exe")], d)
    if rc_r != 0:
        return {"outcome": "RT", "compile_rc": 0, "run_rc": rc_r, "note": (err_r or out_r)[:240]}
    return {"outcome": "UB/BUG", "compile_rc": 0, "run_rc": 0, "stdout": out_r[:120]}


def main():
    if PROBE_DIR.exists():
        shutil.rmtree(PROBE_DIR)
    PROBE_DIR.mkdir(parents=True, exist_ok=True)

    results = {}
    for pid, spec in PROBES.items():
        d = PROBE_DIR / pid
        d.mkdir(parents=True, exist_ok=True)
        r_cpp = test_probe_cpp(pid, spec["cpp"], d)
        r_java = test_probe_java(pid, spec["java"], d, spec.get("java_note"))
        r_rust = test_probe_rust(pid, spec["rust"], d)
        r_blood = test_probe_blood(pid, spec["blood"], d)
        results[pid] = {
            "desc": spec["desc"],
            "cpp": r_cpp,
            "java": r_java,
            "rust": r_rust,
            "blood": r_blood,
            "rattle_spec": spec["rattle_spec"],
        }
        print(
            f"{pid:28s} | C++={r_cpp['outcome']:8s} | Java={r_java['outcome']:12s} "
            f"| Rust={r_rust['outcome']:6s} | Blood={r_blood['outcome']:6s} | Rattle={spec['rattle_spec'][:22]}"
        )

    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[SAVED] {OUT_JSON}")


if __name__ == "__main__":
    main()
