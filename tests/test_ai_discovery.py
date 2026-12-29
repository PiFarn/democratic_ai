from isi_sketch import (
    TrameOpenWorldReasoner,
    align_agents_via_patchwork,
    discover_sketch_from_data,
)

def test_discover_sketch_patterns_from_raw_data():
    records = [
        {"id": "c1", "ref": "R-01", "ville": "Paris", "pays": "France"},
        {"id": "c2", "ref": "R-02", "ville": "Lyon", "pays": "France"},
        {"id": "c3", "ref": "R-03", "ville": "Munich", "pays": "Allemagne"},
    ]
    report = discover_sketch_from_data("Commande", records)
    assert "ref" in report.discovered_keys
    assert any("ville ; dep_ville_to_pays = pays" in eq for eq in report.discovered_equations)
    assert report.theory_class == "theorie_substantiellement_algebrique"

def test_patchwork_agent_alignment_and_trame_open_world():
    assert align_agents_via_patchwork(
        shared_entities=("d1", "d2"),
        agent1_mapping={"d1": "Facture", "d2": "Devis"},
        agent2_mapping={"d1": "Invoice", "d2": "Quote"},
        bridge_synonym_map={"Facture": "Invoice", "Devis": "Quote"},
    ) is True

    reasoner = TrameOpenWorldReasoner(
        universe=("e1", "e2", "e3"),
        proven_true=("e1",),
        proven_false=("e2",),
    )
    assert reasoner.unknown_elements() == ("e3",)
    assert reasoner.query_universal_property(("p1", "p2"), {("e1", "p1"), ("e1", "p2"), ("e2", "p1")}) == ("e1",)
