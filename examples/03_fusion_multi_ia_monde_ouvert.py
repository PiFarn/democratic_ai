from democratic_ai import TrameOpenWorldReasoner, align_agents_via_patchwork

def main():
    ok = align_agents_via_patchwork(
        shared_entities=("doc_A", "doc_B"),
        agent1_mapping={"doc_A": "Bon_Commande", "doc_B": "Avoir"},
        agent2_mapping={"doc_A": "Purchase_Order", "doc_B": "Credit_Note"},
        bridge_synonym_map={"Bon_Commande": "Purchase_Order", "Avoir": "Credit_Note"},
    )
    print("Alignement sémantique entre les 2 IA validé :", ok)

    moteur = TrameOpenWorldReasoner(
        universe=("doc_A", "doc_B", "doc_C_non_verifie"),
        proven_true=("doc_A",),
        proven_false=("doc_B",),
    )
    print("Documents restant inconnus (sans invention de l'IA) :", moteur.unknown_elements())

if __name__ == "__main__":
    main()
