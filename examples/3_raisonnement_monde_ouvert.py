"""
Exemple 3 : Éviter que l'IA n'invente des réponses quand l'info manque (Monde Ouvert).
Utilise les Trames de C. Lair (Diagrammes 18) : sépare strictement Vrai, Faux et Inconnu.
Usage : python examples/3_raisonnement_monde_ouvert.py
"""
from democratic_ai import TrameOpenWorldReasoner

def main():
    # Univers des dossiers extraits d'un lot de PDF par un LLM
    tous_les_dossiers = ("Dossier_A", "Dossier_B", "Dossier_C", "Dossier_D")

    # Faits explicitement trouvés dans les textes par l'IA :
    # - Dossier_A est explicitement marqué "Payé"
    # - Dossier_B est explicitement marqué "Impayé"
    # - Dossier_C et Dossier_D ne mentionnent rien sur le paiement !
    raisonneur = TrameOpenWorldReasoner(
        universe=tous_les_dossiers,
        proven_true=("Dossier_A",),
        proven_false=("Dossier_B",),
    )

    print("Prouvés conformes (Vrai) :", raisonneur.proven_true)
    print("Prouvés non-conformes (Faux) :", raisonneur.proven_false)
    print("Inconnus (à ne surtout pas inventer par l'IA) :", raisonneur.unknown_elements())

    # Requête universelle : quels dossiers ont validé TOUTES les étapes ("signe", "paye") ?
    etapes_requises = ("signe", "paye")
    faits_observes = {
        ("Dossier_A", "signe"), ("Dossier_A", "paye"),
        ("Dossier_B", "signe"),
        ("Dossier_C", "signe"),
    }
    dossiers_complets = raisonneur.query_universal_property(etapes_requises, faits_observes)
    print("Dossiers ayant validé 100% des critères :", dossiers_complets)

if __name__ == "__main__":
    main()
