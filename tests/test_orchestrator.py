from democratic_ai import (
    InteractiveConeClarifier,
    PatchworkWebSynthesizer,
    SketchGuidedCoder,
)

def test_interactive_cone_clarifier():
    clarifier = InteractiveConeClarifier({
        "langage": "Quel langage cible souhaitez-vous ?",
        "module": "Dans quel fichier faut-il l'ajouter ?",
    })
    s1 = clarifier.evaluate({"langage": "Python"})
    assert s1.is_complete is False
    assert s1.missing_slots == ("module",)
    assert "fichier" in s1.next_question

    s2 = clarifier.evaluate({"langage": "Python", "module": "core.py"})
    assert s2.is_complete is True
    assert "core.py" in s2.compiled_brief

def test_patchwork_web_synthesizer():
    synth = PatchworkWebSynthesizer()
    rep = synth.synthesize({
        "source_A": [("Python", "version", "3.14"), ("Lair", "domaine", "Esquisses")],
        "source_B": [("Python", "version", "3.14"), ("Lair", "domaine", "Topologie")],
    })
    assert ("Python", "version", "3.14") in rep.consensus_facts
    assert len(rep.conflicts) == 1
    assert rep.conflicts[0]["entity"] == "Lair"

def test_sketch_guided_coder_self_correction():
    coder = SketchGuidedCoder("democratic_ai")
    attempts = {"n": 0}
    def fake_llm(prompt: str) -> str:
        attempts["n"] += 1
        if attempts["n"] == 1:
            return "from .web_ui import launch_web_ui\ndef helper(): pass\n"
        return "def helper(x: int) -> int:\n    return x + 1\n"

    res = coder.run_step("Implémentation", "core.py", "Ajouter helper(x)", fake_llm)
    assert res.is_valid is True
    assert attempts["n"] == 2

def test_mes_persistence_and_natural_language_cone(tmp_path):
    from democratic_ai.agent_orchestrator import WebMemoryStore, extract_cone_slots_from_text

    mem_file = tmp_path / "mes_state.json"
    store1 = WebMemoryStore(str(mem_file))
    store1.record_and_recall("Auth", "JWT", ["Token", "Secret"])

    # Rechargement depuis disque après redémarrage simulé
    store2 = WebMemoryStore(str(mem_file))
    res = store2.record_and_recall("Auth", "OAuth2", ["ClientID", "RedirectURI"])
    assert res["total_patterns"] == 2
    assert "JWT" in res["analogous_patterns"]

    # Auto-remplissage du cône depuis une phrase libre
    clar = InteractiveConeClarifier({"lang": "Langage ?", "cible": "Fichier cible ?"})
    step = extract_cone_slots_from_text(
        clar,
        "Je veux coder en Rust",
        lambda _: "{\"lang\": \"Rust\", \"cible\": \"\"}",
    )
    assert step.is_complete is False
    assert step.known_slots == {"lang": "Rust"}
    assert step.missing_slots == ("cible",)

def test_web_researcher_triplet_extraction_and_synthesis():
    from democratic_ai.web_researcher import extract_triplets_from_snippets

    snippets = {
        "Web_1": "Python 3.14 was released with deferred annotations.",
        "Web_2": "Python 3.14 introduces free-threaded improvements.",
    }
    def fake_llm(prompt: str) -> str:
        if "deferred" in prompt:
            return '[["Python", "version", "3.14"], ["Python", "feature", "deferred annotations"]]'
        return '[["Python", "version", "3.14"], ["Python", "feature", "free-threaded"]]'

    facts = extract_triplets_from_snippets(snippets, fake_llm)
    rep = PatchworkWebSynthesizer().synthesize(facts)
    assert ("Python", "version", "3.14") in rep.consensus_facts
    assert len(rep.conflicts) == 1
