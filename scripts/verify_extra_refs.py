import json
import urllib.request
import xml.etree.ElementTree as ET

DOIS = {
    "mokhov2018build": "10.1145/3236774",
    "demoura2021lean4": "10.1007/978-3-030-79876-5_37",
}
ARXIV = {
    "chen2021codex": "2107.03374",
    "jimenez2024swebench": "2310.06770",
    "hui2024qwen25coder": "2409.12186",
    "yang2025qwen3": "2505.09388",
}

extra = {}
for k, doi in DOIS.items():
    req = urllib.request.Request(f"https://api.crossref.org/works/{doi}", headers={"User-Agent": "SystemsLangStudy/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        it = json.loads(r.read().decode("utf-8"))["message"]
    authors = [f"{a.get('family','')}, {a.get('given','')}" for a in it.get("author", [])[:6]]
    yr = (it.get("published-print") or it.get("published-online") or it.get("issued") or {}).get("date-parts", [[None]])[0][0]
    extra[k] = {"title": it["title"][0], "authors": authors, "venue": it["container-title"][0], "year": yr, "volume": it.get("volume"), "issue": it.get("issue"), "page": it.get("page"), "doi": doi}
    print(f"[DOI OK] {k}: {yr} | {it['title'][0]}")

for k, aid in ARXIV.items():
    req = urllib.request.Request(f"http://export.arxiv.org/api/query?id_list={aid}", headers={"User-Agent": "SystemsLangStudy/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        root = ET.fromstring(r.read())
    ns = {"a": "http://www.w3.org/2005/Atom"}
    ent = root.find("a:entry", ns)
    title = " ".join(ent.find("a:title", ns).text.split())
    pub = ent.find("a:published", ns).text[:4]
    authors = [a.find("a:name", ns).text for a in ent.findall("a:author", ns)][:6]
    extra[k] = {"title": title, "authors": authors, "year": int(pub), "arxiv": aid}
    print(f"[ARXIV OK] {k}: {pub} | {title}")

with open(r"G:\ANTIGRAVITY\Systems-Lang-Study\results\tables\verified_refs_extra.json", "w", encoding="utf-8") as f:
    json.dump(extra, f, indent=2)
