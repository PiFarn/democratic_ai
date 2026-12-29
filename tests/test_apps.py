from democratic_ai import auditer_factures, fusionner_listes_csv, verifier_planning

def test_everyday_user_apps(tmp_path):
    # 1. Audit de contrats & factures
    ok_res = auditer_factures(
        contrats=[{"id": "c1", "num": "C-01", "client": "Dupont", "devise": "EUR"}],
        factures=[{"id": "f1", "num": "F-01", "contrat_id": "c1", "client": "Dupont", "devise": "EUR"}],
    )
    assert ok_res.ok is True

    bad_res = auditer_factures(
        contrats=[{"id": "c1", "num": "C-01", "client": "Dupont", "devise": "EUR"}],
        factures=[{"id": "f1", "num": "F-01", "contrat_id": "c1", "client": "Dupont", "devise": "USD"}],
    )
    assert bad_res.ok is False

    # 2. Fusion de deux fichiers CSV de contacts
    csv_a = tmp_path / "contacts_tel.csv"
    csv_b = tmp_path / "contacts_mail.csv"
    csv_out = tmp_path / "contacts_unifies.csv"

    csv_a.write_text("email,nom,telephone\nalice@test.fr,Alice,0601020304\nbob@test.fr,Bob,0699887766\n", encoding="utf-8")
    csv_b.write_text("email,ville\nalice@test.fr,Paris\ncharlie@test.fr,Lyon\n", encoding="utf-8")

    stats = fusionner_listes_csv(str(csv_a), str(csv_b), str(csv_out), colonne_cle="email")
    assert stats["lignes_unifiees"] == 3
    contenu = csv_out.read_text(encoding="utf-8")
    assert "Alice" in contenu and "Paris" in contenu

    # 3. Vérification de planning
    assert verifier_planning([{"id": "A", "apres": ""}, {"id": "B", "apres": "A"}]).ok is True
    assert verifier_planning([{"id": "A", "apres": "B"}, {"id": "B", "apres": "A"}]).ok is False

def test_fusion_csv_excel_semicolon():
    from democratic_ai.apps import fusionner_textes_csv

    csv1 = "email;nom;tel\nalice@test.fr;Alice;0600000000\n"
    csv2 = "email;ville\nalice@test.fr;Meudon\nbob@test.fr;Paris\n"
    res = fusionner_textes_csv(csv1, csv2, colonne_cle="email")
    assert res["lignes_unifiees"] == 2
    assert "Meudon" in res["csv_text"]
