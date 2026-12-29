from democratic_ai import CertifiedKnowledgeExtractor, discover_sketch_from_data

def main():
    donnees_brutes = [
        {"id": "1", "code_postal": "92190", "ville": "Meudon", "departement": "Hauts-de-Seine"},
        {"id": "2", "code_postal": "92100", "ville": "Boulogne", "departement": "Hauts-de-Seine"},
        {"id": "3", "code_postal": "75001", "ville": "Paris", "departement": "Paris"},
    ]
    rapport = discover_sketch_from_data("Adresse", donnees_brutes)
    print("Règles découvertes automatiquement :", rapport.discovered_equations)
    extracteur = CertifiedKnowledgeExtractor(rapport.schema, rapport.extended_sketch)
    print("\n--- Prompt blindé à copier dans ChatGPT / Claude / Qwen ---")
    print(extracteur.build_prompt("Nouveau client habitant à Meudon."))

if __name__ == "__main__":
    main()
