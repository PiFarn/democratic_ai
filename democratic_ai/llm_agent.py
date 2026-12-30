from __future__ import annotations
import inspect
import json
import os
import re
import urllib.request
from typing import Any, Callable

from .core import Functor, identity
from .cql import RelationalSchema, migrate_sigma
from .families import ExtendedSketch
from .guardrail import CategoricalGuardrail, ValidationReport
from .logic import semantize_sketch
from .llm_setup import inspect_hardware_and_llm, _detect_optimal_threads

def init_local_engine(gguf_file: str, ctx_size: int = 4096):
    from llama_cpp import Llama
    hw = inspect_hardware_and_llm()
    gpu_offload = -1 if any(k in hw.gpu_backend for k in ("CUDA", "Metal", "Vulkan")) else 0
    return Llama(model_path=gguf_file, n_ctx=ctx_size, n_threads=hw.recommended_threads, n_gpu_layers=gpu_offload)

def _extract_json_block(raw_text: str) -> dict[str, Any]:
    """Extrait proprement un objet JSON depuis la réponse brute d'un LLM (même entouré de markdown)."""
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
    clean = match.group(1) if match else raw_text.strip()
    start, end = clean.find("{"), clean.rfind("}")
    if start != -1 and end != -1:
        clean = clean[start : end + 1]
    return json.loads(clean)

# --- Adaptateurs LLM universels (0 dépendance obligatoire) ---

def make_llamacpp_backend(model_path: str, n_ctx: int = 2048, n_threads: int | None = None) -> Callable[[str], str]:
    """Adaptateur local pour modèles .gguf (optimisé CPU / iGPU léger via llama-cpp-python)."""
    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise ImportError("Installez llama-cpp-python (`pip install llama-cpp-python`) pour utiliser un fichier .gguf.") from exc

    llm = Llama(
        model_path=model_path,
        n_ctx=n_ctx,
        n_threads=n_threads or max(1, (os.cpu_count() or 4) - 1),
        verbose=False,
    )

    def generate(prompt: str, gbnf_grammar: str | None = None) -> str:
        from llama_cpp import LlamaGrammar
        gram = LlamaGrammar.from_string(gbnf_grammar) if gbnf_grammar else None
        res = llm.create_chat_completion(
            grammar=gram,
            messages=[
                {"role": "system", "content": "Tu es un extracteur de graphes de connaissances strict. Réponds UNIQUEMENT par un objet JSON valide." if gbnf_grammar else "Tu es un ingénieur logiciel Python expert. Réponds UNIQUEMENT par du code Python pur et exécutable, sans JSON ni markdown."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=512,
        )
        return res["choices"][0]["message"]["content"]

    return generate

def make_openai_compat_backend(
    base_url: str | None = None,
    model: str | None = None,
    api_key: str = "not-needed",
    json_mode: bool = True,
) -> Callable[..., str]:
    """Adaptateur auto-adaptatif pour llama-server (avec GBNF), Ollama, LM Studio ou API Cloud."""
    hw = inspect_hardware_and_llm() if (base_url is None or model is None) else None

    resolved_url = base_url or (hw.active_server_url if hw and hw.active_server_url else "http://127.0.0")
    clean_base = resolved_url.rstrip("/")
    if clean_base.endswith("/chat/completions"):
        endpoint = clean_base
    elif clean_base.endswith("/v1"):
        endpoint = clean_base + "/chat/completions"
    else:
        endpoint = clean_base + "/v1/chat/completions"

    if model:
        resolved_model = model
    elif hw and hw.loaded_models:
        rec = hw.recommended_hf_file.removesuffix(".gguf")
        resolved_model = next((m for m in hw.loaded_models if rec in m), hw.loaded_models[0])
    elif hw:
        resolved_model = hw.recommended_hf_file.removesuffix(".gguf")
    else:
        resolved_model = "default"

    def generate(prompt: str, gbnf_grammar: str | None = None) -> str:
        sys_msg = "Tu es un extracteur de graphes de connaissances strict. Réponds UNIQUEMENT par un objet JSON valide." if (gbnf_grammar or json_mode) else "Tu es un ingénieur logiciel Python expert. Réponds UNIQUEMENT par du code Python pur et exécutable, sans JSON ni markdown."
        body: dict[str, Any] = {
            "model": resolved_model,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
        }
        if gbnf_grammar:
            body["grammar"] = gbnf_grammar
        elif json_mode:
            body["response_format"] = {"type": "json_object"}

        req = urllib.request.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]

    return generate

def make_browser_cli_backend() -> Callable[[str], str]:
    """Adaptateur interactif permettant d'utiliser n'importe quel LLM en ligne via copier-coller."""
    def generate(prompt: str) -> str:
        print("\n" + "=" * 70)
        print("COPIEZ CE PROMPT DANS VOTRE LLM (ChatGPT, Claude, Gemini, Mistral...) :")
        print("=" * 70)
        print(prompt)
        print("=" * 70)
        print("Collez le JSON généré par le LLM puis terminez par une ligne vide :")
        lines = []
        while True:
            line = input()
            if not line.strip():
                break
            lines.append(line)
        return "\n".join(lines)

    return generate

# --- Pipeline Neuro-Symbolique d'extraction certifiée ---

def _normalize_llm_payload(raw: dict[str, Any]) -> dict[str, Any]:
    tables: dict[str, list[Any]] = {}
    for k, rows in raw.get("tables", {}).items():
        clean_rows = []
        if isinstance(rows, dict):
            clean_rows = list(rows.keys())
        elif isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict):
                    val = r.get("id") or r.get("name") or next(iter(r.values()), str(r))
                    clean_rows.append(val)
                else:
                    clean_rows.append(r)
        tables[k] = clean_rows

    relations: dict[str, dict[Any, Any]] = {}
    for k, mapping in raw.get("relations", {}).items():
        if isinstance(mapping, dict):
            relations[k] = dict(mapping)
        elif isinstance(mapping, list):
            m_dict = {}
            for item in mapping:
                if isinstance(item, dict) and len(item) >= 2:
                    vals = list(item.values())
                    m_dict[vals[0]] = vals[1]
            relations[k] = m_dict
        else:
            relations[k] = {}
    return {"tables": tables, "relations": relations}

class CertifiedKnowledgeExtractor:
    """
    Extrait un graphe de connaissances depuis un texte brut à l'aide de n'importe quel LLM,
    vérifie la cohérence relationnelle via une esquisse (CategoricalGuardrail + ExtendedSketch),
    et force l'auto-correction en cas d'hallucination.
    """

    def __init__(self, schema: RelationalSchema, ext_sketch: ExtendedSketch | None = None):
        self.schema = schema
        self.ext_sketch = ext_sketch
        self.guardrail = CategoricalGuardrail(schema)

    def build_prompt(self, text: str, feedback: str | None = None) -> str:
        entities_desc = {k: list(v) for k, v in self.schema.type_domains.items()}
        arrows_desc = [
            f"- {name} : {arr.dom.value} -> {arr.cod.value}"
            for name, arr in self.schema.arrow_map.items()
        ]
        axioms_desc = semantize_sketch(self.ext_sketch) if self.ext_sketch else []

        prompt = (
            f"Extrais les entités et relations du texte suivant au format JSON strict.\n"
            f"Entités attendues : {list(self.schema.entities.keys())}\n"
            f"Domaines de valeurs autorisés : {entities_desc}\n"
            f"Relations attendues :\n" + "\n".join(arrows_desc) + "\n"
        )
        if axioms_desc:
            prompt += "Contraintes logiques obligatoires :\n" + "\n".join(f"  * {ax}" for ax in axioms_desc) + "\n"

        tables_skeleton = {ent: [] for ent in self.schema.entities.keys()}
        rels_skeleton = {name: {} for name in self.schema.arrow_map.keys()}
        skeleton_json = json.dumps({"tables": tables_skeleton, "relations": rels_skeleton}, ensure_ascii=False)
        prompt += (
            "Format JSON obligatoire (remplis exactement cette structure sans changer les clés) :\n"
            f"{skeleton_json}\n"
            f"\nTexte à analyser :\n\"\"\"\n{text}\n\"\"\"\n"
        )
        if feedback:
            prompt += f"\nATTENTION - Ta réponse précédente a été rejetée :\n{feedback}\nCorrige le JSON."
        return prompt
        
    def extract_from_text(
        self,
        text: str,
        llm_fn: Callable[..., str],
        max_retries: int = 3,
        use_gbnf: bool = True,
    ) -> ValidationReport:
        
        gbnf = self.schema.to_gbnf() if (use_gbnf and hasattr(self.schema, "to_gbnf")) else None
        accepts_gbnf = "gbnf_grammar" in inspect.signature(llm_fn).parameters

        def attempt(feedback: str | None) -> dict[str, Any]:
            prompt = self.build_prompt(text, feedback)
            raw = llm_fn(prompt, gbnf_grammar=gbnf) if (gbnf and accepts_gbnf) else llm_fn(prompt)
            return _normalize_llm_payload(_extract_json_block(raw))


        # Boucle de raffinement avec validation de l'esquisse étendue (unicité + couverture)
        feedback: str | None = None
        last_report = ValidationReport(is_valid=False, error_message="Échec d'extraction.")
        for _ in range(max_retries):
            try:
                candidate = attempt(feedback)
                report = self.guardrail.verify(candidate)
                if report.is_valid and report.model is not None and self.ext_sketch is not None:
                    self.ext_sketch.validate_model(report.model)
                if report.is_valid:
                    return report
                last_report = report
                feedback = report.error_message
            except Exception as exc:
                feedback = f"Erreur de structure ou contrainte violée : {exc}"
                last_report = ValidationReport(is_valid=False, error_message=feedback)
        return last_report
