from __future__ import annotations
import html
import json
import os
from pathlib import Path
import re
from typing import Callable
import urllib.parse
import urllib.request

from .agent_orchestrator import PatchworkWebSynthesizer, SynthesisReport

def search_local_docs(query: str, docs_dir: str = ".", max_results: int = 4) -> dict[str, str]:
    """Recherche rapide par mots-clés dans la documentation locale (.md, .rst, .txt, .py) sans réseau."""
    root = Path(docs_dir)
    if not root.exists():
        return {}
    terms = [t.lower() for t in re.findall(r"\w{3,}", query)]
    if not terms:
        return {}
    ignore = {".venv", "venv", ".git", "__pycache__", "node_modules", "build", "dist"}
    scored: list[tuple[int, str, str]] = []
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in {".md", ".rst", ".txt", ".py"} or (set(f.parts) & ignore):
            continue
        try:
            content = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        low = content.lower()
        score = sum(low.count(t) for t in terms)
        if score > 0:
            pos = min((low.find(t) for t in terms if low.find(t) != -1), default=0)
            excerpt = re.sub(r"\s+", " ", content[max(0, pos - 120) : pos + 450]).strip()
            scored.append((score, str(f.relative_to(root)), excerpt))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return {f"Doc_{i} ({name})": snip for i, (_, name, snip) in enumerate(scored[:max_results], 1)}

def fetch_web_snippets(query: str, max_results: int = 4) -> dict[str, str]:
    """
    Récupère des extraits de résultats web via DuckDuckGo Lite (sans clé API, 0 dépendance).
    Retourne {nom_source: texte_extrait}.
    """
    searx_url = os.environ.get("SEARXNG_URL", "").rstrip("/")
    if searx_url:
        try:
            s_url = f"{searx_url}/search?{urllib.parse.urlencode({'q': query, 'format': 'json'})}"
            with urllib.request.urlopen(s_url, timeout=5.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                out = {}
                for i, r in enumerate(data.get("results", [])[:max_results], 1):
                    if r.get("content"):
                        out[f"SearXNG_{i} ({r.get('title', 'Source')[:35]})"] = re.sub(r"\s+", " ", r["content"]).strip()
                if out:
                    return out
        except Exception:
            pass

    encoded = urllib.parse.urlencode({"q": query})
    url = f"https://duckduckgo.com?{encoded}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; democratic_ai/1.1)"})
    with urllib.request.urlopen(req, timeout=8.0) as resp:
        raw_html = resp.read().decode("utf-8", errors="ignore")

    snippets: dict[str, str] = {}
    blocks = re.findall(r'<a class="result__snippet"[^>]*>(.*?)</a>', raw_html, flags=re.DOTALL)
    titles = re.findall(r'<a rel="nofollow" class="result__a"[^>]*>(.*?)</a>', raw_html, flags=re.DOTALL)

    for idx, snip_html in enumerate(blocks[:max_results], 1):
        clean_snip = html.unescape(re.sub(r"<[^>]+>", " ", snip_html)).strip()
        clean_snip = re.sub(r"\s+", " ", clean_snip)
        title = html.unescape(re.sub(r"<[^>]+>", "", titles[idx - 1])).strip() if idx - 1 < len(titles) else f"Source_{idx}"
        if clean_snip:
            snippets[f"Web_{idx} ({title[:35]})"] = clean_snip
    return snippets

def extract_triplets_from_snippets(
    snippets: dict[str, str],
    llm_fn: Callable[[str], str],
) -> dict[str, list[tuple[str, str, str]]]:
    """Extrait des triplets factuels [Entité, Relation, Valeur] pour chaque source récupérée."""
    sources_facts: dict[str, list[tuple[str, str, str]]] = {}
    for src_name, text in snippets.items():
        prompt = (
            "Extrais 2 à 3 faits objectifs du texte sous forme de liste JSON de triplets [Entité, Relation, Valeur].\n"
            "Réponds UNIQUEMENT avec le JSON valide, exemple : [[\"Python\", \"version\", \"3.14\"]].\n"
            f"Texte : {text[:280]}"
        )
        try:
            raw = llm_fn(prompt).strip()
            m = re.search(r"\[.*\]", raw, flags=re.DOTALL)
            if m:
                parsed = json.loads(m.group(0))
                triplets = [
                    (str(t[0]).strip(), str(t[1]).strip(), str(t[2]).strip())
                    for t in parsed
                    if isinstance(t, list) and len(t) == 3 and all(str(x).strip() for x in t)
                ]
                if triplets:
                    sources_facts[src_name] = triplets
        except Exception:
            continue
    return sources_facts

def search_and_synthesize_web(
    query: str,
    llm_fn: Callable[[str], str],
    max_results: int = 2,
    docs_dir: str | None = ".",
) -> SynthesisReport:
    """Pipeline complet : Docs locales + Web/SearXNG -> Extraction de triplets -> Fusion Patchwork."""
    snippets = search_local_docs(query, docs_dir=docs_dir, max_results=max_results) if docs_dir else {}
    if len(snippets) < max_results:
        try:
            web_snips = fetch_web_snippets(query, max_results=max_results - len(snippets))
            snippets.update(web_snips)
        except Exception:
            pass
    if not snippets:
        return SynthesisReport([], [], [], "Aucun résultat web récupéré (vérifiez la connexion réseau).")
    facts = extract_triplets_from_snippets(snippets, llm_fn)
    if not facts:
        fallback = "\n".join(f"- {k} : {v}" for k, v in snippets.items())
        return SynthesisReport([], [], [], f"Extraits bruts récupérés (extraction structurée vide) :\n{fallback}")
    return PatchworkWebSynthesizer().synthesize(facts)
