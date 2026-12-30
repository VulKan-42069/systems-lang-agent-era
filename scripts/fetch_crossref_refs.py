import json
import urllib.parse
import urllib.request

QUERIES = [
    ("jung2018rustbelt", "RustBelt: securing the foundations of the Rust programming language"),
    ("leroy2009compcert", "Formal verification of a realistic compiler Leroy"),
    ("lattuada2023verus", "Verus: Verifying Rust Programs using Linear Ghost Types"),
    ("denis2022creusot", "Creusot: a Foundry for the Deductive Verification of Rust Programs"),
    ("leijen2017koka", "Type directed compilation of row-typed algebraic effects"),
    ("mokhov2018build", "Build systems a la carte Mokhov Mitchell Peyton Jones"),
    ("paleczny2001hotspot", "The Java HotSpot Server Compiler Paleczny"),
    ("cassano2023multiple", "MultiPL-E: A Scalable and Polyglot Approach to Benchmarking Neural Code Generation"),
    ("demoura2021lean4", "The Lean 4 Theorem Prover and Programming Language"),
    ("chen2021codex", "Evaluating Large Language Models Trained on Code"),
    ("jimenez2024swebench", "SWE-bench: Can Language Models Resolve Real-World GitHub Issues"),
    ("pereira2017energy", "Energy efficiency across programming languages: how do energy, time, and memory relate"),
    ("blackburn2006dacapo", "The DaCapo Benchmarks: Java Benchmarking Development and Analysis"),
    ("matsakis2014rust", "The Rust language Matsakis Klock"),
    ("stroustrup2020cpp", "Thriving in a crowded and changing world: C++ 2006–2020"),
    ("leijen2019mimalloc", "Mimalloc: Free List Sharding in Action"),
    ("ramananandro2019everparse", "EverParse: Verified Secure Zero-Copy Parsers for Authenticated Message Formats"),
    ("hui2024qwen25coder", "Qwen2.5-Coder Technical Report"),
]

results = {}
for key, q in QUERIES:
    url = "https://api.crossref.org/works?rows=1&query=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"User-Agent": "SystemsLangStudy/1.0 (mailto:amirhafizi443@gmail.com)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            items = json.loads(r.read().decode("utf-8"))["message"]["items"]
        if items:
            it = items[0]
            authors = [f"{a.get('family','')}, {a.get('given','')}" for a in it.get("author", [])[:6]]
            yr = (it.get("published-print") or it.get("published-online") or it.get("issued") or {}).get("date-parts", [[None]])[0][0]
            results[key] = {
                "title": (it.get("title") or [""])[0],
                "authors": authors,
                "venue": (it.get("container-title") or [""])[0],
                "year": yr,
                "volume": it.get("volume"),
                "issue": it.get("issue"),
                "page": it.get("page"),
                "doi": it.get("DOI"),
            }
            print(f"[OK] {key:24s} | {yr} | {results[key]['doi']} | {results[key]['title'][:65]}")
    except Exception as e:
        print(f"[ERR] {key}: {e}")

with open(r"G:\ANTIGRAVITY\Systems-Lang-Study\results\tables\verified_refs_crossref.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
