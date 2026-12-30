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

def test_feature_orchestrator_multi_file_and_mes(tmp_path):
    from democratic_ai import FeatureOrchestrator

    mem_file = tmp_path / "auto_mes.json"
    orch = FeatureOrchestrator("democratic_ai", memory_path=str(mem_file))

    def fake_llm(prompt: str) -> str:
        if "pytest" in prompt:
            return "def test_math_helper():\n    assert 2 + 2 == 4\n"
        return "def add_numbers(a: int, b: int) -> int:\n    return a + b\n"

    delivery = orch.build_and_memorize(
        feature_name="Arithmetique",
        module_file="math_helper.py",
        specification="Addition de deux entiers",
        llm_fn=fake_llm,
    )
    assert delivery.is_valid is True
    assert "math_helper.py" in delivery.files_generated
    assert "test_math_helper.py" in delivery.files_generated
    assert delivery.memory_record["concept"] == "Feature_Arithmetique"
    assert mem_file.exists()


def test_verify_with_pytest_and_self_repair(tmp_path):
    from democratic_ai import FeatureOrchestrator
    from democratic_ai.agent_orchestrator import _verify_with_pytest

    ok, out = _verify_with_pytest("democratic_ai", {
        "calc_ok.py": "def double(x: int) -> int:\n    return x * 2\n",
        "test_calc_ok.py": "from calc_ok import double\n\ndef test_double():\n    assert double(3) == 6\n",
    })
    assert ok is True and "1 passed" in out

    bad_ok, bad_out = _verify_with_pytest("democratic_ai", {
        "calc_bad.py": "def double(x: int) -> int:\n    return x + 1\n",
        "test_calc_bad.py": "from calc_bad import double\n\ndef test_double():\n    assert double(3) == 6\n",
    })
    assert bad_ok is False and "AssertionError" in bad_out

    mem_file = tmp_path / "mes_repair.json"
    orch = FeatureOrchestrator("democratic_ai", memory_path=str(mem_file))
    calls = {"n": 0}

    def buggy_then_fixed_llm(prompt: str) -> str:
        if "Écris les tests unitaires" in prompt:
            return "def test_triple():\n    assert triple(4) == 12\n"
        calls["n"] += 1
        if calls["n"] == 1:
            return "def triple(x: int) -> int:\n    return x * 2\n"
        return "def triple(x: int) -> int:\n    return x * 3\n"

    delivery = orch.build_and_memorize("Triple", "triple_mod.py", "Triple un entier", buggy_then_fixed_llm)
    assert delivery.is_valid is True and calls["n"] == 2


def test_multi_language_sandbox_cpp_and_js(tmp_path):
    from democratic_ai.agent_orchestrator import _verify_in_sandbox

    ok_cpp, out_cpp = _verify_in_sandbox(str(tmp_path), {
        "add.hpp": "#pragma once\ninline int add_cpp(int a, int b) { return a + b; }\n",
        "test_add.cpp": '#include <cassert>\n#include "add.hpp"\nint main() { assert(add_cpp(2, 3) == 5); return 0; }\n',
    })
    assert ok_cpp is True

    bad_cpp, bad_out = _verify_in_sandbox(str(tmp_path), {
        "add.hpp": "#pragma once\ninline int add_cpp(int a, int b) { return a - b; }\n",
        "test_add.cpp": '#include <cassert>\n#include "add.hpp"\nint main() { assert(add_cpp(2, 3) == 5); return 0; }\n',
    })
    assert bad_cpp is False and ("Assertion" in bad_out or "Code retour" in bad_out)
