import os
import pathlib
import subprocess
from huggingface_hub import HfApi

os.environ["HF_HUB_DISABLE_XET"] = "1"
OUT = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\.cache\gguf")
OUT.mkdir(parents=True, exist_ok=True)
api = HfApi()

CANDIDATES = [
    ("bartowski/Qwen2.5-Coder-7B-Instruct-GGUF", "q4_k_m", "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf"),
    ("Qwen/Qwen3-8B-GGUF", "q4_k_m", "Qwen3-8B-Q4_K_M.gguf"),
]

for repo, pat, out_name in CANDIDATES:
    files = [
        f for f in api.list_repo_files(repo)
        if pat in f.lower() and f.lower().endswith(".gguf") and "-of-" not in f.lower()
    ]
    if not files:
        raise RuntimeError(f"No single-file {pat} gguf in {repo}")
    fname = files[0]
    dst = OUT / out_name
    url = f"https://huggingface.co/{repo}/resolve/main/{fname}"
    print(f"[FETCH] {url} -> {dst}", flush=True)
    subprocess.run(["curl.exe", "-fL", "-C", "-", "--retry", "3", "-o", str(dst), url], check=True)
    print(f"[OK] {dst.name} ({dst.stat().st_size / (1024**3):.2f} GB)", flush=True)
