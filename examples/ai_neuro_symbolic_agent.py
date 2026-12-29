"""
Démonstration d'un agent IA neuro-symbolique anti-hallucination (democratic_ai).
Adaptable :
  - Local GGUF (CPU/iGPU léger) : python examples/ai_neuro_symbolic_agent.py --backend gguf --model ../isi_ia/isi_lair/models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf
  - Ollama / API OpenAI        : python examples/ai_neuro_symbolic_agent.py --backend openai --url http://localhost:11434/v1 --model qwen2.5-coder:1.5b
  - Navigateur (ChatGPT/Claude): python examples/ai_neuro_symbolic_agent.py --backend browser
  - Simulation sans modèle     : python examples/ai_neuro_symbolic_agent.py --backend mock
"""

import argparse
from pathlib import Path

from democratic_ai import (
    And,
    EqPath,
    ForAll,
    Functor,
    RelationalSchema,
    UniqueKey,
    export_migration_report,
    identity,
    migrate_sigma,
    syntaxize_theory,
)
from democratic_ai.llm_agent import (
    CertifiedKnowledgeExtractor,
    make_browser_cli_backend,
    make_llamacpp_backend,
    make_openai_compat_backend,
)

def make_mock_llm():
    """Simule un LLM qui fait une hallucination au 1er essai puis se corrige au 2e."""
    state = {"calls": 0}

    def generate(prompt: str) -> str:
        state["calls"] += 1
        if "ATTENTION" not in prompt:
            # Hallucination : rattache la facture inv_101 (USD) au contrat c_2025 (EUR) !
            return """```json
{
  "tables": {"Contract": ["c_2025"], "Invoice": ["inv_101"]},
  "relations": {
    "contract_currency": {"c_2025": "EUR"},
    "invoice_contract": {"inv_101": "c_2025"},
    "invoice_currency": {"inv_101": "USD"}
  }
}
```"""
        # Auto-correction après diagnostic catégorique
        return """```json
{
  "tables": {"Contract": ["c_2025"], "Invoice": ["inv_101"]},
  "relations": {
    "contract_currency": {"c_2025": "EUR"},
    "invoice_contract": {"inv_101": "c_2025"},
    "invoice_currency": {"inv_101": "EUR"}
  }
}
```"""

    return generate

def main() -> None:
    parser = argparse.ArgumentParser(description="Agent IA Neuro-Symbolique avec democratic_ai")
    parser.add_argument("--backend", choices=["mock", "gguf", "openai", "browser"], default="mock")
    parser.add_argument("--model", default="../isi_ia/isi_lair/models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf")
    parser.add_argument("--url", default="http://localhost:11434/v1")
    args = parser.parse_args()

    # 1. Compilation des règles métier (Logique du 1er Ordre -> Esquisse)
    axioms = [
        ForAll(
            "inv", "Invoice",
            And((
                EqPath(("invoice_contract", "contract_currency"), ("invoice_currency",)),
                UniqueKey("Invoice", ("invoice_currency",)),
            )),
        )
    ]
    schema, ext_sketch = syntaxize_theory(
        entities=["Contract", "Invoice"],
        types={"Currency": ("EUR", "USD")},
        arrows=[
            ("contract_currency", "Contract", "Currency"),
            ("invoice_contract", "Invoice", "Contract"),
            ("invoice_currency", "Invoice", "Currency"),
        ],
        axioms=axioms,
        max_depth=2,
    )

    # 2. Sélection du backend LLM
    if args.backend == "gguf":
        model_file = Path(args.model)
        if not model_file.exists():
            raise FileNotFoundError(f"Modèle introuvable : {model_file}")
        print(f"Chargement du modèle GGUF léger : {model_file.name} ...")
        llm_fn = make_llamacpp_backend(str(model_file))
    elif args.backend == "openai":
        llm_fn = make_openai_compat_backend(base_url=args.url, model=args.model)
    elif args.backend == "browser":
        llm_fn = make_browser_cli_backend()
    else:
        print("Mode simulation (--backend mock) : démonstration de la boucle anti-hallucination.")
        llm_fn = make_mock_llm()

    # 3. Extraction certifiée depuis un texte brut
    texte_metier = (
        "Le contrat cadre c_2025 est libellé en EUR. "
        "La facture inv_101 rattachée à c_2025 a été émise pour la prestation de conseil."
    )
    extractor = CertifiedKnowledgeExtractor(schema, ext_sketch)
    report = extractor.extract_from_text(texte_metier, llm_fn, max_retries=3)

    if not report.is_valid or report.model is None:
        print(f"Échec après tentatives : {report.error_message}")
        return

    print("\nExtraction certifiée valide (modèle SetModel conforme à l'esquisse) !")
    for obj, elems in report.model.sets.items():
        print(f"  - Table {obj.value} : {elems}")

    # 4. Consolidation GraphRAG via migration adjointe Sigma_F
    target_schema = RelationalSchema(entities=["ArchiveItem"], types={}, arrows=[], max_depth=1)
    O_arch = target_schema.entities["ArchiveItem"]
    F_archive = Functor(
        schema.sketch,
        target_schema.sketch,
        {
            schema.entities["Contract"]: O_arch,
            schema.entities["Invoice"]: O_arch,
            schema.types["Currency"]: O_arch,
        },
        {a: identity(O_arch) for a in schema.sketch.arrows},
    )
    archived = migrate_sigma(F_archive, report.model)
    print(f"Consolidation GraphRAG (Sigma_F) : {len(archived.sets[O_arch])} noeuds unifiés.")

if __name__ == "__main__":
    main()
