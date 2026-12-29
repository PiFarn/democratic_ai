"""
Exemple 4 (Spécial Développeur) :
1. Audite l'architecture réelle du package `democratic_ai` (détection de cycles d'imports & violations de couches).
2. Valide un plan de création de fonctionnalité/tests généré par `qwen2.5-coder` avant écriture du code.
Usage :
  python examples/4_architecte_code_ia.py --backend mock
  python examples/4_architecte_code_ia.py --backend local --model qwen2.5-coder-1.5b-instruct
"""
import argparse
from democratic_ai import CertifiedKnowledgeExtractor, make_openai_compat_backend
from democratic_ai.code_architect import audit_python_package, build_code_architecture_schema

SPEC_DEV = """
On veut ajouter la fonctionnalité 'export_svg' dans le module 'library'.
Il faut aussi créer le test unitaire 'test_export_svg' qui teste la fonctionnalité 'export_svg'.
"""

def mock_coder_llm(prompt: str) -> str:
    if "ATTENTION" not in prompt:
        # 1er essai : le LLM associe le test au mauvais module ('core' au lieu de 'library')
        return '{"tables": {"Module": ["library", "core"], "Feature": ["export_svg"], "UnitTest": ["test_export_svg"]}, "relations": {"feature_module": {"export_svg": "library"}, "test_feature": {"test_export_svg": "export_svg"}, "test_module": {"test_export_svg": "core"}}}'
    # 2e essai : correction après diagnostic catégorique
    return '{"tables": {"Module": ["library", "core"], "Feature": ["export_svg"], "UnitTest": ["test_export_svg"]}, "relations": {"feature_module": {"export_svg": "library"}, "test_feature": {"test_export_svg": "export_svg"}, "test_module": {"test_export_svg": "library"}}}'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=["mock", "local"], default="mock")
    parser.add_argument("--url", default="http://" + "127.0.0.1" + ":" + "8080" + "/v1")
    parser.add_argument("--model", default="qwen2.5-coder-1.5b-instruct")
    args = parser.parse_args()

    # 1. Audit réel du code source de democratic_ai
    arch = audit_python_package(
        "democratic_ai",
        forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")],
    )
    print(f"=== 1. AUDIT ARCHITECTURAL DE democratic_ai ({len(arch.modules)} modules, {len(arch.imports)} imports) ===")
    print("Architecture saine (0 cycle, 0 violation de couche) :", arch.is_valid)

    # 2. Validation d'un plan de développement IA avec qwen2.5-coder
    print("\n=== 2. GARDE-FOU SUR PLAN DE GÉNÉRATION DE CODE IA ===")
    schema = build_code_architecture_schema()
    llm_fn = make_openai_compat_backend(base_url=args.url, model=args.model) if args.backend == "local" else mock_coder_llm
    report = CertifiedKnowledgeExtractor(schema).extract_from_text(SPEC_DEV, llm_fn, max_retries=3)

    if report.is_valid and report.model:
        print("✅ Plan de code validé (cohérence Feature -> Module == Test -> Module garantie) !")
        for obj, items in report.model.sets.items():
            print(f"  - {obj.value} : {items}")
    else:
        print("❌ Plan rejeté :", report.error_message)

if __name__ == "__main__":
    main()
