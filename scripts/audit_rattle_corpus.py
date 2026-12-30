"""Programmatic full-corpus audit of anthropics/rattle directly from git HEAD.

Reads blobs via `git ls-tree -r HEAD` + `git cat-file --batch` so even filenames
incompatible with Windows NTFS (e.g., `con.rs`, `Con.antt`, `pushout_iso*.antt`)
are audited with 100% completeness.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
from collections import Counter, defaultdict

ROOT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study")
RATTLE_REPO = ROOT / "repos" / "rattle"
OUT_JSON = ROOT / "results" / "tables" / "rattle_corpus_audit.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

TEXT_EXTS = {".rt", ".antt", ".lean", ".rs", ".md", ".bazel", ".bzl", ".sh", ".py", ".c", ".h", ".toml", ".txt", ".json"}


def iter_git_blobs(repo: pathlib.Path):
    ls = subprocess.run(
        ["git", "ls-tree", "-r", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    entries = []
    for line in ls.stdout.splitlines():
        meta, path = line.split("\t", 1)
        parts = meta.split()
        obj_type, sha = parts[1], parts[2]
        if obj_type == "blob":
            entries.append((sha, path))

    chunk_size = 250
    for start in range(0, len(entries), chunk_size):
        chunk = entries[start : start + chunk_size]
        inp = "".join(f"{sha}\n" for sha, _ in chunk).encode("ascii")
        p = subprocess.run(
            ["git", "cat-file", "--batch"],
            cwd=repo,
            input=inp,
            capture_output=True,
            check=True,
        )
        buf = p.stdout
        pos = 0
        for sha, path in chunk:
            nl = buf.index(b"\n", pos)
            hdr = buf[pos:nl].decode("utf-8", errors="replace").strip()
            size = int(hdr.split()[2])
            data_start = nl + 1
            data_end = data_start + size
            yield path, buf[data_start:data_end]
            pos = data_end + 1


def count_sloc(text: str, ext: str) -> tuple[int, int]:
    lines = text.splitlines()
    total = len(lines)
    sloc = 0
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if ext in {".rt", ".rs", ".c", ".h"} and s.startswith("//"):
            continue
        if ext in {".antt", ".lean"} and s.startswith("--"):
            continue
        if ext in {".py", ".sh", ".bazel", ".bzl", ".toml"} and s.startswith("#"):
            continue
        sloc += 1
    return total, sloc


def subsystem_of(path: str) -> str:
    parts = path.split("/")
    if parts[0] == "rattle" and len(parts) >= 2:
        top = parts[1]
        if top in {"compiler", "library", "logic", "examples", "tests", "bootstrap", "reference", "tools", "docs", "third_party", "bazel", "antt"}:
            return f"rattle/{top}"
        return "rattle/root"
    if parts[0] in {"antt", "x86-model", "skills"}:
        return parts[0]
    return "root"


def main():
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=RATTLE_REPO, capture_output=True, text=True, check=True
    ).stdout.strip()

    subsystems = defaultdict(lambda: {"files": 0, "total_lines": 0, "sloc": 0, "bytes": 0, "by_ext_sloc": Counter()})
    by_ext = defaultdict(lambda: {"files": 0, "total_lines": 0, "sloc": 0, "bytes": 0})
    ntfs_incompatible = []

    # Per-crate breakdown for rattle/examples/*, rattle/library/*, rattle/tests/programs/*, rattle/compiler/*
    crates = defaultdict(lambda: {
        "src_rt_sloc": 0,
        "specs_sloc": 0,
        "proofs_sloc": 0,
        "lemmas_sloc": 0,
        "other_rt_sloc": 0,
        "other_antt_sloc": 0,
        "rt_files": 0,
        "antt_files": 0,
        "requires_cnt": 0,
        "ensures_cnt": 0,
        "total_attr_cnt": 0,
        "unsafe_cnt": 0,
        "fn_cnt": 0,
        "auto_tactic_cnt": 0,
        "grind_tactic_cnt": 0,
        "axiom_cnt": 0,
        "sorry_cnt": 0,
    })

    global_rt = Counter()
    global_antt = Counter()

    re_req = re.compile(r"\brequires\s*\{")
    re_ens = re.compile(r"\bensures\s*\{")
    re_tot = re.compile(r"#\[total\]")
    re_uns = re.compile(r"\bunsafe\s*\{")
    re_fn = re.compile(r"\b(?:pub\s+)?fn\s+[A-Za-z_][A-Za-z0-9_]*")
    re_auto = re.compile(r"\bauto\b")
    re_grind = re.compile(r"\bgrind\b")
    re_axiom = re.compile(r"^\s*axiom\b", re.MULTILINE)
    re_sorry = re.compile(r"\b(sorry|admit)\b")

    for path, raw in iter_git_blobs(RATTLE_REPO):
        base = path.rsplit("/", 1)[-1]
        stem = base.split(".", 1)[0].lower()
        if stem in {"con", "prn", "aux", "nul"} or "*" in base or ":" in base or "?" in base:
            ntfs_incompatible.append(path)

        ext = pathlib.Path(base).suffix.lower()
        if base in {"BUILD.bazel", "MODULE.bazel", "REPO.bazel"}:
            ext = ".bazel"
        sub = subsystem_of(path)
        subsystems[sub]["files"] += 1
        subsystems[sub]["bytes"] += len(raw)
        by_ext[ext or "(none)"]["files"] += 1
        by_ext[ext or "(none)"]["bytes"] += len(raw)

        if ext not in TEXT_EXTS and not base.endswith("README.md"):
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue

        tot, sloc = count_sloc(text, ext)
        subsystems[sub]["total_lines"] += tot
        subsystems[sub]["sloc"] += sloc
        subsystems[sub]["by_ext_sloc"][ext] += sloc
        by_ext[ext]["total_lines"] += tot
        by_ext[ext]["sloc"] += sloc

        # Determine crate group
        crate_key = None
        parts = path.split("/")
        if len(parts) >= 3 and parts[0] == "rattle" and parts[1] in {"examples", "library", "compiler"}:
            crate_key = f"{parts[1]}/{parts[2]}"
        elif len(parts) >= 4 and parts[0] == "rattle" and parts[1] == "tests" and parts[2] == "programs":
            crate_key = f"tests/programs/{parts[3]}"

        if ext == ".rt":
            req_n = len(re_req.findall(text))
            ens_n = len(re_ens.findall(text))
            tot_n = len(re_tot.findall(text))
            uns_n = len(re_uns.findall(text))
            fn_n = len(re_fn.findall(text))
            global_rt["files"] += 1
            global_rt["sloc"] += sloc
            global_rt["requires"] += req_n
            global_rt["ensures"] += ens_n
            global_rt["total_attr"] += tot_n
            global_rt["unsafe"] += uns_n
            global_rt["fn"] += fn_n

            if crate_key:
                c = crates[crate_key]
                c["rt_files"] += 1
                if "/src/" in f"/{path}":
                    c["src_rt_sloc"] += sloc
                else:
                    c["other_rt_sloc"] += sloc
                c["requires_cnt"] += req_n
                c["ensures_cnt"] += ens_n
                c["total_attr_cnt"] += tot_n
                c["unsafe_cnt"] += uns_n
                c["fn_cnt"] += fn_n

        elif ext == ".antt":
            auto_n = len(re_auto.findall(text))
            grind_n = len(re_grind.findall(text))
            ax_n = len(re_axiom.findall(text))
            sor_n = len(re_sorry.findall(text))
            global_antt["files"] += 1
            global_antt["sloc"] += sloc
            global_antt["auto"] += auto_n
            global_antt["grind"] += grind_n
            global_antt["axiom"] += ax_n
            global_antt["sorry"] += sor_n

            if crate_key:
                c = crates[crate_key]
                c["antt_files"] += 1
                if "/specs/" in f"/{path}":
                    c["specs_sloc"] += sloc
                elif "/proofs/" in f"/{path}":
                    c["proofs_sloc"] += sloc
                elif "/lemmas/" in f"/{path}":
                    c["lemmas_sloc"] += sloc
                else:
                    c["other_antt_sloc"] += sloc
                c["auto_tactic_cnt"] += auto_n
                c["grind_tactic_cnt"] += grind_n
                c["axiom_cnt"] += ax_n
                c["sorry_cnt"] += sor_n

    # Compute proof-to-code ratios per crate
    crate_rows = {}
    for k, c in sorted(crates.items()):
        code_sloc = c["src_rt_sloc"] + c["other_rt_sloc"]
        verif_sloc = c["specs_sloc"] + c["proofs_sloc"] + c["lemmas_sloc"] + c["other_antt_sloc"]
        c["code_sloc"] = code_sloc
        c["verif_sloc"] = verif_sloc
        c["verif_to_code_ratio"] = round(verif_sloc / code_sloc, 2) if code_sloc > 0 else None
        crate_rows[k] = c

    out = {
        "repo": "anthropics/rattle",
        "commit": commit,
        "ntfs_incompatible_paths": ntfs_incompatible,
        "global_rt": dict(global_rt),
        "global_antt": dict(global_antt),
        "subsystems": {
            k: {
                "files": v["files"],
                "total_lines": v["total_lines"],
                "sloc": v["sloc"],
                "bytes": v["bytes"],
                "by_ext_sloc": dict(v["by_ext_sloc"]),
            }
            for k, v in sorted(subsystems.items())
        },
        "by_ext": {k: dict(v) for k, v in sorted(by_ext.items())},
        "crates": crate_rows,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(f"Audited anthropics/rattle @ {commit[:10]}")
    print(f"NTFS-incompatible Linux paths ({len(ntfs_incompatible)}): {ntfs_incompatible}")
    print("\n=== Subsystems ===")
    for k, v in sorted(out["subsystems"].items(), key=lambda x: -x[1]["sloc"]):
        print(f"  {k:22s}: {v['files']:5d} files | {v['sloc']:8d} SLOC | {v['by_ext_sloc']}")
    print("\n=== Global .rt & .antt ===")
    print("  .rt  :", out["global_rt"])
    print("  .antt:", out["global_antt"])
    print("\n=== Top Verified Examples & Libraries (Verif/Code Ratio) ===")
    for k, c in sorted(crate_rows.items(), key=lambda x: -(x[1]["code_sloc"] + x[1]["verif_sloc"]))[:20]:
        if c["code_sloc"] > 0:
            print(
                f"  {k:32s}: code={c['code_sloc']:6d} | specs={c['specs_sloc']:5d} | "
                f"proofs={c['proofs_sloc']:6d} | ratio={c['verif_to_code_ratio']:5.2f}x | "
                f"fn={c['fn_cnt']:4d} req={c['requires_cnt']:4d} ens={c['ensures_cnt']:4d} unsafe={c['unsafe_cnt']:3d}"
            )


if __name__ == "__main__":
    main()
