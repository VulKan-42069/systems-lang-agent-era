import pathlib
import tarfile
import zstandard

src = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\.cache\tmp\clang+llvm-23.1.7-x86_64-pc-windows-msvc.tar.zst")
dst = pathlib.Path(r"G:\ANTIGRAVITY\Systems-Lang-Study\.tools\llvm")
dst.mkdir(parents=True, exist_ok=True)

KEEP_DIRS = {"bin", "lib", "include"}
SKIP_PREFIXES = ("lib/cmake", "lib/ocaml", "include/llvm", "include/clang", "include/lld", "include/mlir")

dctx = zstandard.ZstdDecompressor(max_window_size=2**31)
extracted = 0
with open(src, "rb") as fh:
    with dctx.stream_reader(fh) as reader:
        with tarfile.open(fileobj=reader, mode="r|") as tf:
            for member in tf:
                parts = member.name.split("/")
                if len(parts) < 2:
                    continue
                rel = "/".join(parts[1:])
                top = parts[1]
                if top not in KEEP_DIRS:
                    continue
                if any(rel.startswith(sp) for sp in SKIP_PREFIXES):
                    continue
                # Keep compiler runtime libs & clang resource headers, skip huge static LLVM .lib archives
                if top == "lib" and not rel.startswith("lib/clang/"):
                    continue
                if top == "bin" and member.isfile():
                    name_l = parts[-1].lower()
                    if not (
                        name_l.startswith(("clang", "lld", "llvm-ar", "llvm-obj", "llvm-strip", "llvm-size", "llvm-nm", "llvm-symbolizer", "ld.lld"))
                        or name_l.endswith(".dll")
                    ):
                        continue
                member.name = rel
                tf.extract(member, dst, filter="data")
                extracted += 1

print(f"Extracted {extracted} LLVM entries to {dst}")
