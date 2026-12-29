# tests/test_io_and_cli.py

from democratic_ai import (
    StandardSketches,
    find_isomorphism,
    load_model_json,
    load_sketch_json,
    save_model_json,
    save_sketch_json,
)
from democratic_ai.__main__ import main as cli_main
from democratic_ai.library import build_finite_group_model


def test_sketch_json_roundtrip(tmp_path):
    cat_sketch, _ = StandardSketches.category()
    json_file = tmp_path / "cat_sketch.json"

    save_sketch_json(cat_sketch, str(json_file))
    reloaded = load_sketch_json(str(json_file))

    assert reloaded.objects == cat_sketch.objects
    assert reloaded.arrows == cat_sketch.arrows
    assert len(reloaded.cones) == len(cat_sketch.cones)


def test_model_json_roundtrip(tmp_path):
    group_sketch, sym = StandardSketches.group()
    z3 = build_finite_group_model(
        group_sketch, sym, (0, 1, 2), 0, lambda a, b: (a + b) % 3, lambda a: (-a) % 3
    )

    model_file = tmp_path / "z3_model.json"
    save_model_json(z3, str(model_file))
    reloaded_z3 = load_model_json(str(model_file))

    assert reloaded_z3.sets[sym["G"]] == (0, 1, 2)
    assert find_isomorphism(z3, reloaded_z3) is not None


def test_cli_end_to_end(tmp_path, capsys):
    # 1. info
    rc = cli_main(["info", "--preset", "group"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Objets (4)" in out

    # 2. save-preset & export-html
    sk_json = tmp_path / "ring.json"
    html_out = tmp_path / "ring.html"
    assert cli_main(["save-preset", "ring", "-o", str(sk_json)]) == 0
    assert cli_main(["export-html", "--file", str(sk_json), "-o", str(html_out)]) == 0
    assert html_out.exists()

    # 3. validate & compare sur deux modèles JSON
    group_sketch, sym = StandardSketches.group()
    z4_a = build_finite_group_model(
        group_sketch, sym, (0, 1, 2, 3), 0, lambda a, b: (a + b) % 4, lambda a: (-a) % 4
    )
    z4_m = build_finite_group_model(
        group_sketch, sym, (1, 2, 3, 4), 1, lambda a, b: (a * b) % 5, lambda a: pow(a, -1, 5)
    )

    f1 = tmp_path / "z4_a.json"
    f2 = tmp_path / "z4_m.json"
    cmp_html = tmp_path / "cmp.html"
    save_model_json(z4_a, str(f1))
    save_model_json(z4_m, str(f2))

    assert cli_main(["validate", "--model", str(f1)]) == 0
    assert (
        cli_main(
            [
                "compare",
                "--model1",
                str(f1),
                "--model2",
                str(f2),
                "--carrier",
                "G",
                "--op",
                "m",
                "-o",
                str(cmp_html),
            ]
        )
        == 0
    )
    cmp_out = capsys.readouterr().out
    assert "ISOMORPHES" in cmp_out
    assert cmp_html.exists()


def test_cli_migrate_command(tmp_path):
    from democratic_ai import Functor, RelationalSchema, identity, save_functor_json, save_model_json

    s1 = RelationalSchema(entities=["Emp", "Intern"], types={}, arrows=[], max_depth=1)
    s2 = RelationalSchema(entities=["Staff"], types={}, arrows=[], max_depth=1)
    f_map = Functor(
        s1.sketch,
        s2.sketch,
        {s1.entities["Emp"]: s2.entities["Staff"], s1.entities["Intern"]: s2.entities["Staff"]},
        {
            identity(s1.entities["Emp"]): identity(s2.entities["Staff"]),
            identity(s1.entities["Intern"]): identity(s2.entities["Staff"]),
        },
    )
    inst = s1.populate(tables={"Emp": ["Alice"], "Intern": ["Bob"]}, columns={})

    f_inst = tmp_path / "inst.json"
    f_func = tmp_path / "func.json"
    f_out = tmp_path / "migrated.json"
    f_html = tmp_path / "report.html"

    save_model_json(inst, str(f_inst))
    save_functor_json(f_map, str(f_func))

    rc = cli_main([
        "migrate",
        "--kind", "sigma",
        "--instance", str(f_inst),
        "--mapping", str(f_func),
        "--output-model", str(f_out),
        "--report-html", str(f_html),
    ])
    assert rc == 0
    assert f_out.exists()
    assert f_html.exists()
    reloaded = load_model_json(str(f_out))
    assert len(reloaded.sets[s2.entities["Staff"]]) == 2
