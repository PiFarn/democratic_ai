from democratic_ai import MemoryEvolutiveSystem, Object, Pattern

def test_memory_evolutive_system_multiplicity_and_complexification():
    mes = MemoryEvolutiveSystem()
    # t=1 : Absorption d'observations de niveau 0 (deux procédures d'authentification)
    t1 = mes.consolidate_new_observations(
        new_nodes=["TokenJWT", "CleSSH", "CertificatTLS"],
        new_edges=[("TokenJWT", "verifie", "CertificatTLS")],
    )
    assert t1 == 1

    # t=2 & t=3 : Principe de multiplicité (2 patterns distincts -> même concept-colimite "AuthSecurisee")
    p_web = Pattern(name="PatternWeb", level=0, nodes=(Object("TokenJWT"), Object("CertificatTLS")))
    p_cli = Pattern(name="PatternTerminal", level=0, nodes=(Object("CleSSH"),))

    mes.bind_pattern_to_concept("AuthSecurisee", p_web)
    col = mes.bind_pattern_to_concept("AuthSecurisee", p_cli)

    assert col.level == 1
    assert len(col.patterns) == 2
    analogues = mes.find_analogous_patterns("PatternWeb")
    assert [p.name for p in analogues] == ["PatternTerminal"]
    assert len(mes.transitions) == 3
