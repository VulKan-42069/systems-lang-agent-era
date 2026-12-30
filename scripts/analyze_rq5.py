import json, pathlib
from collections import Counter

d = json.loads(pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\results\tables\rq5_llm_agent.json").read_text())
print("=== RQ5 Pooled Summary & Error Taxonomy ===")
for arm in ["cpp_zero", "java_zero", "rust_zero", "blood_zero", "blood_skill"]:
    p1 = sum(d["models"][m]["live_arms"][arm]["pass_at_1"] for m in d["models"])
    p4 = sum(d["models"][m]["live_arms"][arm]["pass_at_4"] for m in d["models"])
    statuses = Counter()
    blood_patterns = Counter()
    total_turns = 0
    for m in d["models"]:
        for ep in d["models"][m]["live_arms"][arm]["episodes"]:
            for t in ep["turns"]:
                total_turns += 1
                statuses[t["status"]] += 1
                diag = t.get("diag_snippet", "")
                if arm.startswith("blood") and t["status"] == "compile_error":
                    if "syntax_error" in diag or "OldSyntax" in diag or "let mut" in diag:
                        blood_patterns["syntax/old_syntax"] += 1
                    elif "unbound_name" in diag or "not found" in diag.lower():
                        blood_patterns["unbound_name/api"] += 1
                    elif "type_mismatch" in diag:
                        blood_patterns["type_mismatch"] += 1
                    elif "service_wiring" in diag or "unhandled_failure" in diag:
                        blood_patterns["effect/failure_row"] += 1
                    else:
                        blood_patterns["other_compile"] += 1
    print(f"  {arm:12s} | Pass@1={p1:2d}/16 ({100*p1/16:5.1f}%) | Pass@4={p4:2d}/16 ({100*p4/16:5.1f}%) | turns={total_turns:2d} | {dict(statuses)} | blood_diag={dict(blood_patterns)}")

for arm in ["rattle_zero", "rattle_skill"]:
    scores = [ep["score"] for m in d["models"] for ep in d["models"][m]["rattle_static_arms"][arm]["episodes"]]
    strict = sum(1 for m in d["models"] for ep in d["models"][m]["rattle_static_arms"][arm]["episodes"] if ep["strict_conformant"])
    chk_totals = Counter()
    for m in d["models"]:
        for ep in d["models"][m]["rattle_static_arms"][arm]["episodes"]:
            for k, v in ep["checks"].items():
                if v:
                    chk_totals[k] += 1
    print(f"  {arm:12s} | mean={sum(scores)/len(scores):.2f}/7 | strict={strict:2d}/16 ({100*strict/16:5.1f}%) | checks={dict(chk_totals)}")
