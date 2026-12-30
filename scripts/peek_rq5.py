import json, pathlib
p = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\results\tables\rq5_llm_agent.json")
if p.exists():
    d = json.loads(p.read_text())
    for m, mv in d["models"].items():
        print(f"=== {m} ===")
        for a, av in mv["live_arms"].items():
            print(f"  {a:12s}: Pass@1={av['pass_at_1']}/8 ({av['pass_at_1_pct']:5.1f}%) | Pass@4={av['pass_at_4']}/8 ({av['pass_at_4_pct']:5.1f}%) | mean_turns={av['mean_turns_when_passed']} | med_wall={av['median_wall_s']}s | med_comp={av['median_comp_ms']}ms")
        for a, av in mv["rattle_static_arms"].items():
            print(f"  {a:12s}: rubric={av['mean_rubric_score']}/7 | strict={av['strict_conformant']}/8 ({av['strict_conformant_pct']}%)")
else:
    print("Not written yet")
