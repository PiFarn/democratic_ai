from democratic_ai import (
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

def test_code_architect_ast_audit_and_plan_guardrail():
    from democratic_ai.code_architect import audit_python_package, build_code_architecture_schema
    from democratic_ai import CertifiedKnowledgeExtractor

    rep = audit_python_package("democratic_ai", forbidden_deps=[("core", "web_ui")])
    assert rep.is_valid is True
    assert len(rep.modules) >= 15

    schema = build_code_architecture_schema()
    ext = CertifiedKnowledgeExtractor(schema)
    ok_rep = ext.extract_from_text(
        "Ajout feature",
        lambda _: '{"tables": {"Module": ["library"], "Feature": ["svg"], "UnitTest": ["test_svg"]}, "relations": {"feature_module": {"svg": "library"}, "test_feature": {"test_svg": "svg"}, "test_module": {"test_svg": "library"}}}',
    )
    assert ok_rep.is_valid is True

def test_multilanguage_architecture_audit(tmp_path):
    from democratic_ai.code_architect import audit_python_package

    # Projet C++ avec cycle d includes
    cpp_dir = tmp_path / "engine_cpp"
    cpp_dir.mkdir()
    (cpp_dir / "tensor.hpp").write_text('#include "graph.hpp"\nstruct Tensor { int size; };\n', encoding="utf-8")
    (cpp_dir / "graph.hpp").write_text('#include "tensor.hpp"\nclass Graph {};\n', encoding="utf-8")

    rep_cpp = audit_python_package(str(cpp_dir))
    assert "C/C++" in rep_cpp.languages
    assert rep_cpp.is_valid is False
    assert len(rep_cpp.cycles) >= 1

    # Projet Rust sain
    rs_dir = tmp_path / "rust_core"
    rs_dir.mkdir()
    (rs_dir / "lib.rs").write_text("use crate::sketch;\npub fn run() {}\n", encoding="utf-8")
    (rs_dir / "sketch.rs").write_text("pub struct Sketch {}\n", encoding="utf-8")

    rep_rs = audit_python_package(str(rs_dir))
    assert "Rust" in rep_rs.languages
    assert rep_rs.is_valid is True

def test_multilanguage_architecture_audit(tmp_path):
    from democratic_ai.code_architect import audit_python_package

    cpp_dir = tmp_path / "engine_cpp"
    cpp_dir.mkdir()
    (cpp_dir / "tensor.hpp").write_text('#include "graph.hpp"\nstruct Tensor { int size; };\n', encoding="utf-8")
    (cpp_dir / "graph.hpp").write_text('#include "tensor.hpp"\nclass Graph {};\n', encoding="utf-8")

    rep_cpp = audit_python_package(str(cpp_dir))
    assert "C/C++" in rep_cpp.languages and rep_cpp.is_valid is False

    rs_dir = tmp_path / "rust_core"
    rs_dir.mkdir()
    (rs_dir / "lib.rs").write_text("use crate::sketch;\npub fn run() {}\n", encoding="utf-8")
    (rs_dir / "sketch.rs").write_text("pub struct Sketch {}\n", encoding="utf-8")

    rep_rs = audit_python_package(str(rs_dir))
    assert "Rust" in rep_rs.languages and rep_rs.is_valid is True
