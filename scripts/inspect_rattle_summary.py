import json, pathlib

d = json.loads(pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\results\tables\rattle_corpus_audit.json").read_text())
print("=== Rattle Examples ===")
for k, v in sorted(d["crates"].items()):
    if k.startswith("examples/"):
        print(f"  {k:28s}: code={v['code_sloc']:5d} specs={v['specs_sloc']:5d} proofs={v['proofs_sloc']:6d} ratio={v['verif_to_code_ratio']}x fn={v['fn_cnt']} req={v['requires_cnt']} ens={v['ensures_cnt']} unsafe={v['unsafe_cnt']} sorry={v['sorry_cnt']} axiom={v['axiom_cnt']}")
print("\n=== Crates with sorry>0 or axiom>0 ===")
for k, v in sorted(d["crates"].items()):
    if v["sorry_cnt"] > 0 or v["axiom_cnt"] > 0:
        print(f"  {k:32s}: sorry={v['sorry_cnt']} axiom={v['axiom_cnt']}")
