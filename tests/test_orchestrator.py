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
