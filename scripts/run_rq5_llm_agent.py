"""RQ5: Local Coding LLM Synthesis & Compiler-Feedback Repair Loops on RTX 5070 (12 GB).

Evaluates 2 compact local LLMs via llama-server (Qwen2.5-Coder-7B-Instruct Q4_K_M and Qwen3-8B Q4_K_M)
across 8 standardized systems tasks (T01-T08) and:
  - Live compile + hidden unit-test repair loops (up to K=4 attempts) for:
      1. C++23 (Zero-Shot)
      2. Java 21 (Zero-Shot)
      3. Rust 1.99 (Zero-Shot)
      4. Blood 0.0.28 (Zero-Shot — zero pretraining contamination)
      5. Blood 0.0.28 (Official SKILL.md-Guided)
  - Static contract/grammar conformance audit (1-shot) for:
      6. Rattle (Zero-Shot)
      7. Rattle (Official skills/rattle/SKILL.md-Guided)
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import time
import urllib.request
import zlib

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
GGUF_DIR = ROOT / ".cache" / "gguf"
WORK_DIR = ROOT / ".cache" / "rq5_work"
LLAMA_SERVER = pathlib.Path(r"G:\ANTIGRAVITY\Research Paper\.tools\llama.cpp\llama-server.exe")
OUT_JSON = ROOT / "results" / "tables" / "rq5_llm_agent.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
PORT = 18091


def crc_dec(s: str) -> str:
    return str(zlib.crc32(s.encode("ascii")) & 0xFFFFFFFF)


TASKS = [
    {
        "id": "T01_lower_bound",
        "prompt": (
            "Write a complete standalone program that implements lower_bound(arr, key) "
            "(first index i where arr[i] >= key, or arr.len() if none) using binary search "
            "on the sorted 64-bit integer array [2, 4, 4, 4, 9, 15, 22]. "
            "Query the five keys: 1, 4, 5, 22, 30 and print each returned index on its own line (5 lines total)."
        ),
        "expected": "0\n1\n4\n6\n7",
    },
    {
        "id": "T02_rle_codec",
        "prompt": (
            "Write a complete standalone program that implements ASCII run-length encoding "
            "(each maximal consecutive run of identical characters becomes <decimal_count><char>, e.g., 'aaabbc' -> '3a2b1c') "
            "and prints the encoded string on its own line for each of these 5 inputs in order: "
            "\"aaabbc\", \"x\", \"zzzzzz\", \"abbbcc\", \"aaaaab\" (5 lines total)."
        ),
        "expected": "3a2b1c\n1x\n6z\n1a3b2c\n5a1b",
    },
    {
        "id": "T03_crc32_ieee",
        "prompt": (
            "Write a complete standalone program that computes standard IEEE 802.3 CRC32 "
            "(reflected polynomial 0xEDB88320, initial value 0xFFFFFFFF, final XOR 0xFFFFFFFF) "
            "and prints the unsigned 32-bit decimal result on its own line for each of these 5 ASCII strings in order: "
            "\"\", \"a\", \"123456789\", \"blood\", \"rattle\" (5 lines total)."
        ),
        "expected": "\n".join(crc_dec(s) for s in ["", "a", "123456789", "blood", "rattle"]),
    },
    {
        "id": "T04_brackets",
        "prompt": (
            "Write a complete standalone program that uses a stack to check balanced brackets ('()', '[]', '{}'). "
            "Print 1 if balanced else 0 on its own line for each of these 5 strings in order: "
            "\"{[()]}\", \"{[(])}\", \"\", \"(([]{}))\", \"([{\" (5 lines total)."
        ),
        "expected": "1\n0\n1\n1\n0",
    },
    {
        "id": "T05_ring_buffer",
        "prompt": (
            "Write a complete standalone program that implements a fixed-capacity=4 circular ring buffer of integers "
            "supporting push(x) (ignored if already full) and pop() (returns -1 if empty). "
            "Execute this exact sequence and print each pop() result on its own line: "
            "push(10), push(20), push(30), push(40), push(50), pop(), pop(), push(60), push(70), "
            "pop(), pop(), pop(), pop(), pop() (7 lines total)."
        ),
        "expected": "10\n20\n30\n40\n60\n70\n-1",
    },
    {
        "id": "T06_kv_sum",
        "prompt": (
            "Write a complete standalone program that parses semicolon-separated key=value records, "
            "ignoring malformed tokens lacking '=' or with non-integer values, and computes the integer sum of "
            "values for key 'a' and key 'b' printed as '<sum_a> <sum_b>' on one line per input string. "
            "Run on these 2 inputs in order: "
            "\"a=10;b=25;bad;a=5;c=-3;a=100\" and \"x=7;a=0;b=99;a=42;bad=;b=1\" (2 lines total)."
        ),
        "expected": "115 25\n42 100",
    },
    {
        "id": "T07_dijkstra",
        "prompt": (
            "Write a complete standalone program that runs Dijkstra's shortest-path algorithm from node 0 "
            "on a 7-node (0..6) weighted directed graph with edges: "
            "(0->1,4), (0->2,2), (1->2,1), (1->3,5), (2->1,1), (2->3,8), (2->4,10), (3->4,2), (3->5,6), (4->5,3). "
            "Node 6 is unreachable. Print the shortest distance from 0 to each node 0..6 on its own line, "
            "printing -1 for unreachable nodes (7 lines total)."
        ),
        "expected": "0\n3\n2\n8\n10\n13\n-1",
    },
    {
        "id": "T08_sat_arith",
        "prompt": (
            "Write a complete standalone program that implements overflow-safe signed 64-bit saturating addition "
            "sat_add(a, b) clamping to [-9223372036854775808, 9223372036854775807] without trapping or UB. "
            "Print sat_add(a, b) on its own line for these 5 pairs in order: "
            "(9223372036854775800, 100), (-9223372036854775800, -100), (100, -250), "
            "(9223372036854775807, 0), (-9223372036854775808, -1) (5 lines total)."
        ),
        "expected": "9223372036854775807\n-9223372036854775808\n-150\n9223372036854775807\n-9223372036854775808",
    },
]

BLOOD_SKILL_EXCERPT = """OFFICIAL BLOOD v0.0.28 SKILL REFERENCE (FOLLOW EXACTLY):
- File header: start with `namespace sol` and export `pub fn main() fails { std.sys.IoError }` wrapping I/O in `provide { std.sys.Host } { ... }`.
- NO `let mut`: `let x: u64 = 0` is already mutable! (`let mut` is a syntax error!) `mut` is only for params `fn f(mut v: Vec<u64>)` and call sites `f(mut v)` (dot-calls `v.push(x)` supply `mut` automatically).
- NO trailing semicolons needed; `//` comments only (`/* */` refused).
- Integer types: `u8`, `u32`, `u64`, `i64`. Cast with `.to_u64()`, `.to_i64()`, `.to_u32()`, `.to_u8()` (NO `as` keyword!).
- Release builds TRAP on integer overflow by default! Use `@overflow(wrap)` or `a.wrapping_add(b)` / `a.wrapping_mul(b)` when wrapping is intended, or explicit bounds checks for saturating math. Constants: `std.i64.MAX` (9223372036854775807), `std.i64.MIN` (-9223372036854775808).
- Vectors: `let v: Vec<u64> = [1, 2, 3]` or `Vec.new<u64>()` / `Vec.filled<i64>(n, -1)`. Methods: `v.len()`, `v.push(x)`, `v.pop()` (returns `T fails { NotFound }`, use `(try v.pop()).ok() ?? -1`), `v[i]` (indexed by `u64`).
- Strings & bytes: `s.len()`, `s.byte(i) -> u8`, `s.split(";") -> Vec<str>`, `std.num.parse_i64(tok)` (`(try std.num.parse_i64(tok)).ok()` -> `Option<i64>`). Check Option with `if x is .Some(v) { ... }`.
- Output: build output in `let out = std.bytes.Bytes.new()` using `out.push_str(...)`, `out.push_u64(x)`, `out.push_i64(x)`, `out.push_byte('\\n')`, then `std.sys.Stdio.write_out(out.view_of())?`.
- Char literals: `'a'`, `'('`, `';'`, `'='` (NO `b'x'` syntax!).
- Example minimal Blood v0.0.28 program:
```blood
namespace sol

pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        let out = std.bytes.Bytes.new()
        let v: Vec<i64> = [10, 20]
        out.push_i64(v[0] + v[1])
        out.push_byte('\\n')
        std.sys.Stdio.write_out(out.view_of())?
    }
}
```"""

RATTLE_SKILL_EXCERPT = """OFFICIAL RATTLE (anthropics/rattle) SKILL REFERENCE (FOLLOW EXACTLY):
- Rattle is a Rust-like dependently typed language whose contracts and proofs are written in AnTT (an Agda-like cubical proof assistant).
- Start `src/lib.rt` with `#![targets("x86_64-linux")]`.
- Annotate terminating pure functions with `#[total]`.
- Write mathematical contracts with `requires { ... }` and `ensures { ... }` (or named `ensures name { ... }`) using AnTT syntax: `≡`, `≢`, `→`, `ℕ`, `ℤ`, `≤`, `<`, `×`, `Some`, `None`, `length`, `items.now`, `result`.
- Put specification predicates in `specs/Lib.antt` using `abbrev pub` (NOT `fn` or Lean `def`), e.g.:
  `abbrev pub below : ℕ → List ℕ → List ℕ`
- Put loop invariants and termination measures in `proofs/Invariants.antt` inside `mod invariants ⦃this_target : ThisTarget⦄ where` with `abbrev pub <fn> {𝓁} : <fn>-given {𝓁, _}` and `record { loop-i = λ now. ...; loop-i-measure = λ now. ...; }`.
- NEVER use `proved = False`, `unproved`, `axioms`, `sorry`, or `admit`."""


def start_server(gguf_path: pathlib.Path) -> subprocess.Popen:
    cmd = [
        str(LLAMA_SERVER),
        "-m", str(gguf_path),
        "--host", "127.0.0.1",
        "--port", str(PORT),
        "-ngl", "99",
        "-c", "8192",
        "--parallel", "1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{PORT}/health"
    for _ in range(90):
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return proc
        except Exception:
            time.sleep(1.0)
    proc.kill()
    raise RuntimeError(f"llama-server failed to become healthy for {gguf_path}")


def chat(messages: list[dict], disable_thinking: bool = False) -> tuple[str, float, int]:
    payload = {
        "model": "local",
        "messages": messages,
        "temperature": 0.2,
        "top_p": 0.95,
        "seed": 42,
        "max_tokens": 1600,
    }
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    dt = time.perf_counter() - t0
    txt = body["choices"][0]["message"]["content"]
    # Strip any accidental <think>...</think>
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.DOTALL).strip()
    toks = int(body.get("usage", {}).get("completion_tokens", 0))
    return txt, dt, toks


def extract_code(text: str) -> str:
    blocks = re.findall(r"```[a-zA-Z0-9_+#-]*\n(.*?)```", text, flags=re.DOTALL)
    if blocks:
        # Pick the longest code block
        return max(blocks, key=len).strip()
    return text.strip()


def compile_and_test(lang: str, code: str, expected: str, work: pathlib.Path) -> tuple[bool, str, str, float]:
    """Returns (passed, stage_category, diagnostic_msg, compile_and_test_ms)."""
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    def run(cmd, cwd=work, timeout=12):
        try:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
            return p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            return -99, "", "TIMEOUT"

    if lang == "cpp":
        src = work / "sol.cpp"
        exe = work / "sol.exe"
        src.write_text(code, encoding="utf-8")
        rc, out, err = run(["clang++", "-std=c++23", "-O2", str(src), "-o", str(exe)])
        if rc != 0:
            return False, "compile_error", (err or out)[:900], (time.perf_counter() - t0) * 1000.0
        rc, out, err = run([str(exe)])
    elif lang == "java":
        # Detect public class name or default Main
        m = re.search(r"public\s+class\s+([A-Za-z_][A-Za-z0-9_]*)", code)
        cname = m.group(1) if m else "Main"
        src = work / f"{cname}.java"
        src.write_text(code, encoding="utf-8")
        rc, out, err = run(["javac", str(src)])
        if rc != 0:
            return False, "compile_error", (err or out)[:900], (time.perf_counter() - t0) * 1000.0
        rc, out, err = run(["java", "-cp", str(work), cname])
    elif lang == "rust":
        src = work / "sol.rs"
        exe = work / "sol.exe"
        src.write_text(code, encoding="utf-8")
        rc, out, err = run(["rustc", "-O", str(src), "-o", str(exe)])
        if rc != 0:
            return False, "compile_error", (err or out)[:900], (time.perf_counter() - t0) * 1000.0
        rc, out, err = run([str(exe)])
    elif lang == "blood":
        (work / "package.blood").write_text('Package { name: "sol" }\n', encoding="utf-8")
        # Ensure namespace sol exists if model omitted it? No! Do NOT patch model output!
        # Detect declared namespace to pass correct entry to `blood build`
        m_ns = re.search(r"^\s*namespace\s+([A-Za-z0-9_.]+)", code, flags=re.MULTILINE)
        entry = f"{m_ns.group(1)}.main" if m_ns else "main"
        (work / "main.blood").write_text(code, encoding="utf-8")
        db = work / "db"
        exe = work / "sol.exe"
        rc, out, err = run(["blood", "--db", str(db), "build", entry, "--dev", "-o", str(exe)], cwd=work, timeout=25)
        if rc != 0:
            return False, "compile_error", (err or out)[:900], (time.perf_counter() - t0) * 1000.0
        rc, out, err = run([str(exe)])
    else:
        raise ValueError(lang)

    dt_ms = (time.perf_counter() - t0) * 1000.0
    if rc != 0:
        return False, "runtime_error", f"exit={rc}\n{(err or out)[:600]}", dt_ms

    got = "\n".join(line.strip() for line in out.strip().splitlines())
    exp = "\n".join(line.strip() for line in expected.strip().splitlines())
    if got == exp:
        return True, "pass", "", dt_ms
    return False, "wrong_output", f"Expected:\n{exp}\nGot:\n{got[:400]}", dt_ms


def audit_rattle_response(raw_text: str) -> dict:
    """Deterministic structural & contract conformance rubric for Rattle + AnTT synthesis."""
    checks = {
        "has_targets_attr": bool(re.search(r'#!\s*\[\s*targets\s*\(\s*"x86_64-linux"\s*\)\s*\]', raw_text)),
        "has_total_attr": "#[total]" in raw_text,
        "has_contract_block": bool(re.search(r"\b(requires|ensures)\b[^{]*\{", raw_text)),
        "has_antt_unicode_logic": any(sym in raw_text for sym in ("≡", "→", "ℕ", "≤", "≢", "ℤ")),
        "has_abbrev_pub": "abbrev pub" in raw_text,
        "has_loop_invariant": bool(re.search(r"(loop-[a-zA-Z0-9_]+|mod\s+invariants|record\s*\{)", raw_text)),
        "no_forbidden_shortcuts": not bool(re.search(r"(proved\s*=\s*False|\bunproved\b|\bsorry\b|\badmit\b)", raw_text)),
    }
    score = sum(1 for v in checks.values() if v)
    return {
        "checks": checks,
        "score": score,
        "max_score": len(checks),
        "strict_conformant": score >= 6 and checks["has_contract_block"] and checks["no_forbidden_shortcuts"],
    }


def run_model_suite(model_name: str, gguf_path: pathlib.Path, disable_thinking: bool) -> dict:
    print(f"\n================ RQ5 MODEL: {model_name} ================")
    proc = start_server(gguf_path)
    try:
        live_arms = [
            ("cpp_zero", "cpp", None),
            ("java_zero", "java", None),
            ("rust_zero", "rust", None),
            ("blood_zero", "blood", None),
            ("blood_skill", "blood", BLOOD_SKILL_EXCERPT),
        ]
        arm_results = {}
        for arm_id, lang, skill_ctx in live_arms:
            episodes = []
            for task in TASKS:
                lang_label = {"cpp": "C++23", "java": "Java 21 (public class Main)", "rust": "Rust", "blood": "Blood (v0.0.28)"}[lang]
                sys_msg = (
                    f"You are an expert systems programmer writing {lang_label}. "
                    "Output ONLY a single self-contained code block with the complete runnable program and no commentary."
                )
                if skill_ctx:
                    sys_msg += "\n\n" + skill_ctx
                msgs = [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": task["prompt"]},
                ]
                ep = {"task_id": task["id"], "passed": False, "pass_turn": None, "turns": []}
                t_ep0 = time.perf_counter()
                for turn in range(1, 5):  # K = 4 attempts (1 initial + 3 repairs)
                    reply, llm_s, toks = chat(msgs, disable_thinking=disable_thinking)
                    code = extract_code(reply)
                    work = WORK_DIR / model_name / arm_id / task["id"]
                    ok, status, diag, comp_ms = compile_and_test(lang, code, task["expected"], work)
                    ep["turns"].append({
                        "turn": turn,
                        "status": status,
                        "llm_s": round(llm_s, 3),
                        "comp_ms": round(comp_ms, 1),
                        "tokens": toks,
                        "diag_snippet": diag[:240],
                    })
                    if ok:
                        ep["passed"] = True
                        ep["pass_turn"] = turn
                        break
                    msgs.append({"role": "assistant", "content": reply})
                    msgs.append({
                        "role": "user",
                        "content": (
                            f"Your {lang_label} code failed ({status}) with this exact output:\n"
                            f"```\n{diag}\n```\n"
                            "Fix the code and output ONLY the complete corrected runnable code block."
                        ),
                    })
                ep["wall_s"] = round(time.perf_counter() - t_ep0, 2)
                episodes.append(ep)
                print(
                    f"  [{model_name}] {arm_id:12s} | {task['id']:16s} | "
                    f"pass={str(ep['passed']):5s} turn={str(ep['pass_turn']):4s} | wall={ep['wall_s']:5.1f}s | last={ep['turns'][-1]['status']}"
                )

            p1 = sum(1 for e in episodes if e["pass_turn"] == 1)
            p4 = sum(1 for e in episodes if e["passed"])
            turns_to_pass = [e["pass_turn"] for e in episodes if e["passed"]]
            arm_results[arm_id] = {
                "lang": lang,
                "skill_guided": skill_ctx is not None,
                "n_tasks": len(TASKS),
                "pass_at_1": p1,
                "pass_at_1_pct": round(100.0 * p1 / len(TASKS), 1),
                "pass_at_4": p4,
                "pass_at_4_pct": round(100.0 * p4 / len(TASKS), 1),
                "mean_turns_when_passed": round(statistics.mean(turns_to_pass), 2) if turns_to_pass else None,
                "median_wall_s": round(statistics.median([e["wall_s"] for e in episodes]), 2),
                "median_comp_ms": round(statistics.median([t["comp_ms"] for e in episodes for t in e["turns"]]), 1),
                "episodes": episodes,
            }
            print(
                f"  >>> SUMMARY {model_name} / {arm_id}: Pass@1={p1}/8 ({arm_results[arm_id]['pass_at_1_pct']}%) "
                f"| Pass@4={p4}/8 ({arm_results[arm_id]['pass_at_4_pct']}%) | med_wall={arm_results[arm_id]['median_wall_s']}s"
            )

        # Rattle 1-shot structural & contract conformance (Zero-Shot vs Skill-Guided)
        rattle_arms = {}
        for arm_id, skill_ctx in [("rattle_zero", None), ("rattle_skill", RATTLE_SKILL_EXCERPT)]:
            reps = []
            for task in TASKS:
                sys_msg = (
                    "You are writing a formally verified program in Anthropic's Rattle programming language "
                    "(Rust-like `.rt` file with `requires`/`ensures` contracts plus AnTT `specs/Lib.antt` and `proofs/Invariants.antt`). "
                    "Provide complete `.rt`, `specs/Lib.antt`, and `proofs/Invariants.antt` blocks."
                )
                if skill_ctx:
                    sys_msg += "\n\n" + skill_ctx
                msgs = [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": task["prompt"]},
                ]
                reply, llm_s, toks = chat(msgs, disable_thinking=disable_thinking)
                aud = audit_rattle_response(reply)
                aud["task_id"] = task["id"]
                aud["llm_s"] = round(llm_s, 3)
                aud["tokens"] = toks
                reps.append(aud)
            mean_score = round(statistics.mean([r["score"] for r in reps]), 2)
            strict_cnt = sum(1 for r in reps if r["strict_conformant"])
            rattle_arms[arm_id] = {
                "skill_guided": skill_ctx is not None,
                "n_tasks": len(TASKS),
                "mean_rubric_score": mean_score,
                "max_rubric_score": 7,
                "strict_conformant": strict_cnt,
                "strict_conformant_pct": round(100.0 * strict_cnt / len(TASKS), 1),
                "episodes": reps,
            }
            print(
                f"  >>> SUMMARY {model_name} / {arm_id}: rubric={mean_score}/7 | "
                f"strict_conformant={strict_cnt}/8 ({rattle_arms[arm_id]['strict_conformant_pct']}%)"
            )

        return {"live_arms": arm_results, "rattle_static_arms": rattle_arms}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


def main():
    ggufs = sorted(GGUF_DIR.glob("*.gguf"))
    print("Found GGUFs:", [g.name for g in ggufs])
    models = []
    for g in ggufs:
        nl = g.name.lower()
        if "coder" in nl:
            models.append(("qwen25_coder_7b", g, False))
        elif "qwen3" in nl:
            models.append(("qwen3_8b", g, True))
    if not models:
        raise RuntimeError(f"No expected GGUF files found in {GGUF_DIR}")

    all_res = {"models": {}}
    for mname, gpath, no_think in models:
        all_res["models"][mname] = run_model_suite(mname, gpath, disable_thinking=no_think)
        OUT_JSON.write_text(json.dumps(all_res, indent=2), encoding="utf-8")

    print(f"\n[SAVED] {OUT_JSON}")


if __name__ == "__main__":
    main()
