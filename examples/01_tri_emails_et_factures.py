import argparse
from democratic_ai import (
    And,
    CertifiedKnowledgeExtractor,
    EqPath,
    ForAll,
    UniqueKey,
    make_browser_cli_backend,
    make_openai_compat_backend,
    syntaxize_theory,
)

def mock_email_llm(prompt: str) -> str:
    if "ATTENTION" not in prompt:
        return '{"tables": {"Contrat": ["C10"], "Facture": ["F99"]}, "relations": {"devise_c": {"C10": "EUR"}, "lien_c": {"F99": "C10"}, "devise_f": {"F99": "USD"}}}'
    return '{"tables": {"Contrat": ["C10"], "Facture": ["F99"]}, "relations": {"devise_c": {"C10": "EUR"}, "lien_c": {"F99": "C10"}, "devise_f": {"F99": "EUR"}}}'

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=["mock", "openai", "browser"], default="mock")
    p.add_argument("--url", default="http://" + "127.0.0.1:8080/v1")
    p.add_argument("--model", default="qwen2.5-coder-3b-instruct")
    args = p.parse_args()

    axioms = [ForAll("f", "Facture", And((EqPath(("lien_c", "devise_c"), ("devise_f",)), UniqueKey("Facture", ("devise_f",)))))]
    schema, ext = syntaxize_theory(
        entities=["Contrat", "Facture"],
        types={"Devise": ("EUR", "USD")},
        arrows=[("devise_c", "Contrat", "Devise"), ("lien_c", "Facture", "Contrat"), ("devise_f", "Facture", "Devise")],
        axioms=axioms,
        max_depth=2,
    )
    llm = mock_email_llm if args.backend == "mock" else (
        make_browser_cli_backend() if args.backend == "browser" else make_openai_compat_backend(args.url, args.model)
    )
    rep = CertifiedKnowledgeExtractor(schema, ext).extract_from_text("Contrat C10 en EUR, facture F99 liée à C10.", llm)
    print("Résultat certifié :", rep.is_valid, {str(k.value): v for k, v in rep.model.sets.items()} if rep.model else rep.error_message)

if __name__ == "__main__":
    main()
