from __future__ import annotations
import html
import json
import re
from typing import Callable
import urllib.parse
import urllib.request

from .agent_orchestrator import PatchworkWebSynthesizer, SynthesisReport

def fetch_web_snippets(query: str, max_results: int = 4) -> dict[str, str]:
    """
    Récupère des extraits de résultats web via DuckDuckGo Lite (sans clé API, 0 dépendance).
    Retourne {nom_source: texte_extrait}.
    """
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
    """
    Demande au LLM local d'extraire des triplets factuels [Entité, Relation, Valeur]
    pour chaque source web récupérée.
    """
    sources_facts: dict[str, list[tuple[str, str, str]]] = {}
    for src_name, text in snippets.items():
        prompt = (
            "Extrais 2 à 4 faits objectifs du texte sous forme de liste JSON de triplets [Entité, Relation, Valeur].\n"
            "Réponds UNIQUEMENT avec le JSON valide, exemple : [[\"Python\", \"version\", \"3.14\"]].\n"
            f"Texte : {text}"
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
    max_results: int = 4,
) -> SynthesisReport:
    """Pipeline complet : Recherche Web -> Extraction de triplets -> Fusion Patchwork anti-hallucination."""
    snippets = fetch_web_snippets(query, max_results=max_results)
    if not snippets:
        return SynthesisReport([], [], [], "Aucun résultat web récupéré (vérifiez la connexion réseau).")
    facts = extract_triplets_from_snippets(snippets, llm_fn)
    if not facts:
        fallback = "\n".join(f"- {k} : {v}" for k, v in snippets.items())
        return SynthesisReport([], [], [], f"Extraits bruts récupérés (extraction structurée vide) :\n{fallback}")
    return PatchworkWebSynthesizer().synthesize(facts)
