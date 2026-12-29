"""
Exemple 1 : Extraire des données fiables depuis des emails/textes bruts sans hallucination.
Usage :
  - Simulation (sans IA)      : python examples/1_extracteur_emails_contrats.py --backend mock
  - Serveur local llama.cpp   : python examples/1_extracteur_emails_contrats.py --backend local
  - ChatGPT / Claude / Gemini : python examples/1_extracteur_emails_contrats.py --backend browser
"""
import argparse
from democratic_ai import (
    And, CertifiedKnowledgeExtractor, EqPath, ForAll, UniqueKey,
    make_browser_cli_backend, make_openai_compat_backend, syntaxize_theory,
)

EMAIL_THREAD = """
De: sophie@acme.fr | Objet: Accord cadre 2026
Bonjour, nous confirmons le contrat cadre c_2026 en EUR.
---
De: compta@acme.fr | Objet: Facturation
La facture f_101 rattachée au contrat c_2026 vient d'être émise.
"""

def mock_llm_with_hallucination(prompt: str) -> str:
    if "ATTENTION" not in prompt:
        # 1er essai : l'IA se trompe de devise (USD au lieu de EUR)
        return '{"tables": {"Contrat": ["c_2026"], "Facture": ["f_101"]}, "relations": {"devise_contrat": {"c_2026": "EUR"}, "contrat_lie": {"f_101": "c_2026"}, "devise_facture": {"f_101": "USD"}}}'
    # 2e essai : l'IA corrige après le diagnostic de l'esquisse
    return '{"tables": {"Contrat": ["c_2026"], "Facture": ["f_101"]}, "relations": {"devise_contrat": {"c_2026": "EUR"}, "contrat_lie": {"f_101": "c_2026"}, "devise_facture": {"f_101": "EUR"}}}'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=["mock", "local", "browser"], default="mock")
    parser.add_argument("--url", default="http://" + "127.0.0.1" + ":" + "8080" + "/v1")
    parser.add_argument("--model", default="qwen2.5-coder-3b-instruct")
    args = parser.parse_args()

    # 1. Règles métier simples compilées en esquisse
    regles = [
        ForAll("f", "Facture", And((
            EqPath(("contrat_lie", "devise_contrat"), ("devise_facture",)),
            UniqueKey("Facture", ("devise_facture",)),
        )))
    ]
    schema, ext_sketch = syntaxize_theory(
        entities=["Contrat", "Facture"],
        types={"Devise": ("EUR", "USD")},
        arrows=[
            ("devise_contrat", "Contrat", "Devise"),
            ("contrat_lie", "Facture", "Contrat"),
            ("devise_facture", "Facture", "Devise"),
        ],
        axioms=regles,
        max_depth=2,
    )

    # 2. Choix du moteur IA
    if args.backend == "local":
        llm_fn = make_openai_compat_backend(base_url=args.url, model=args.model)
    elif args.backend == "browser":
        llm_fn = make_browser_cli_backend()
    else:
        llm_fn = mock_llm_with_hallucination

    # 3. Extraction + boucle d'auto-correction anti-hallucination
    extractor = CertifiedKnowledgeExtractor(schema, ext_sketch)
    rapport = extractor.extract_from_text(EMAIL_THREAD, llm_fn, max_retries=3)

    if rapport.is_valid and rapport.model:
        print("\n✅ Extraction certifiée sans hallucination :")
        for table, lignes in rapport.model.sets.items():
            print(f"  - {table.value} : {lignes}")
    else:
        print("\n❌ Échec :", rapport.error_message)

if __name__ == "__main__":
    main()
