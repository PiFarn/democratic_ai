"""
Exemple 2 : Découvrir les règles cachées d'un fichier brut et fusionner les résultats de 2 IA.
Usage : python examples/2_decouverte_patterns_et_fusion_ia.py
"""
from democratic_ai import (
    Functor,
    RelationalSchema,
    align_agents_via_patchwork,
    discover_sketch_from_data,
    identity,
    migrate_sigma,
)

def main():
    # --- PARTIE A : Découverte automatique de patterns sur un export brut ---
    donnees_brutes = [
        {"id": "1", "code_projet": "PRJ-A", "ville": "Meudon", "departement": "92"},
        {"id": "2", "code_projet": "PRJ-B", "ville": "Boulogne", "departement": "92"},
        {"id": "3", "code_projet": "PRJ-C", "ville": "Lyon", "departement": "69"},
    ]
    rapport = discover_sketch_from_data("Projet", donnees_brutes)
    print("=== 1. RÈGLES CACHÉES DÉCOUVERTES AUTOMATIQUEMENT ===")
    print("Clés uniques identifiées :", rapport.discovered_keys)
    print("Dépendances fonctionnelles :", rapport.discovered_equations)
    print("Axiomes logiques générés pour guider un LLM :")
    for ax in rapport.logical_axioms:
        if "dep_" in ax or "=>" in ax:
            print("  *", ax)

    # --- PARTIE B : Réconcilier et fusionner les fiches de 2 IA différentes ---
    print("\n=== 2. FUSION DE RÉSULTATS DE 2 IA (QWEN LOCAL + CHATGPT) ===")
    # Qwen a classé en français, ChatGPT en anglais : on vérifie la compatibilité par Patchwork
    compatible = align_agents_via_patchwork(
        shared_entities=("doc_1", "doc_2"),
        agent1_mapping={"doc_1": "Facture", "doc_2": "Devis"},
        agent2_mapping={"doc_1": "Invoice", "doc_2": "Quote"},
        bridge_synonym_map={"Facture": "Invoice", "Devis": "Quote"},
    )
    print("Compatibilité sémantique vérifiée (Patchwork C-connexion) :", compatible)

    # Fusion par colimite (Sigma_F) des entités extraites par les deux IA
    s_ia = RelationalSchema(entities=["Qwen_Items", "GPT_Items"], types={}, arrows=[], max_depth=1)
    s_global = RelationalSchema(entities=["Base_Unifiee"], types={}, arrows=[], max_depth=1)
    F_fusion = Functor(
        s_ia.sketch, s_global.sketch,
        {s_ia.entities["Qwen_Items"]: s_global.entities["Base_Unifiee"], s_ia.entities["GPT_Items"]: s_global.entities["Base_Unifiee"]},
        {identity(s_ia.entities["Qwen_Items"]): identity(s_global.entities["Base_Unifiee"]), identity(s_ia.entities["GPT_Items"]): identity(s_global.entities["Base_Unifiee"])},
    )
    extractions = s_ia.populate(
        tables={"Qwen_Items": ["Client_Dupont", "Projet_Alpha"], "GPT_Items": ["Client_Martin"]},
        columns={},
    )
    base_unifiee = migrate_sigma(F_fusion, extractions)
    print("Base de connaissances unifiée :", base_unifiee.sets[s_global.entities["Base_Unifiee"]])

if __name__ == "__main__":
    main()
