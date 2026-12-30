# tests/test_cql.py
import pytest

from democratic_ai import Functor, identity
from democratic_ai.cql import RelationalSchema, migrate_pullback


def test_spivak_database_integrity_and_migration():
    # 1. Schéma source complet (RH)
    hr_schema = RelationalSchema(
        entities=["Emp", "Dept"],
        types={"Str": ("Alice", "Bob", "Charlie", "R&D", "Ventes")},
        arrows=[
            ("emp_name", "Emp", "Str"),
            ("dept_name", "Dept", "Str"),
            ("dept", "Emp", "Dept"),       # Clé étrangère Emp -> Dept
            ("manager", "Emp", "Emp"),     # Auto-référence Emp -> Emp
        ],
        constraints=[
            # Contrainte d'intégrité : le manager d'un employé est dans le même département
            (("manager", "dept"), ("dept",)),
        ],
        max_depth=2,
    )

    # 2. Instance valide
    valid_db = hr_schema.populate(
        tables={"Emp": ["e1", "e2", "e3"], "Dept": ["d1", "d2"]},
        columns={
            "emp_name": {"e1": "Alice", "e2": "Bob", "e3": "Charlie"},
            "dept_name": {"d1": "R&D", "d2": "Ventes"},
            "dept": {"e1": "d1", "e2": "d1", "e3": "d2"},
            "manager": {"e1": "e1", "e2": "e1", "e3": "e3"},  # e1 manage e2 (tous deux en d1)
        },
    )
    assert len(valid_db.sets[hr_schema.entities["Emp"]]) == 3

    # 3. Rejet d'une violation d'intégrité (e3 en Ventes managé par e1 en R&D)
    with pytest.raises(ValueError, match="Composition non respectée"):
        hr_schema.populate(
            tables={"Emp": ["e1", "e3"], "Dept": ["d1", "d2"]},
            columns={
                "emp_name": {"e1": "Alice", "e3": "Charlie"},
                "dept_name": {"d1": "R&D", "d2": "Ventes"},
                "dept": {"e1": "d1", "e3": "d2"},
                "manager": {"e1": "e1", "e3": "e1"},  # Violation de manager;dept == dept !
            },
        )

    # 4. Migration de données Delta_F vers un schéma de vue simplifiée (Annuaire)
    dir_schema = RelationalSchema(
        entities=["Person"],
        types={"Label": ("Alice", "Bob", "Charlie", "R&D", "Ventes")},
        arrows=[("full_name", "Person", "Label")],
        max_depth=1,
    )

    # Foncteur de vue F : dir_schema -> hr_schema
    F = Functor(
        dom=dir_schema.sketch,
        cod=hr_schema.sketch,
        obj_map={
            dir_schema.entities["Person"]: hr_schema.entities["Emp"],
            dir_schema.types["Label"]: hr_schema.types["Str"],
        },
        arr_map={
            identity(dir_schema.entities["Person"]): identity(hr_schema.entities["Emp"]),
            identity(dir_schema.types["Label"]): identity(hr_schema.types["Str"]),
            dir_schema.arrow_map["full_name"]: hr_schema.arrow_map["emp_name"],
        },
    )

    migrated_dir = migrate_pullback(F, valid_db)
    assert migrated_dir.funcs[dir_schema.arrow_map["full_name"]]["e2"] == "Bob"


def test_adjoint_migrations_sigma_and_pi():
    from democratic_ai.cql import migrate_pi, migrate_sigma

    # 1. Test de Sigma_F (Colimite : fusion de deux tables Emp et Intern en Staff)
    src_schema = RelationalSchema(
        entities=["Emp", "Intern"],
        types={},
        arrows=[],
        max_depth=1,
    )
    tgt_schema = RelationalSchema(
        entities=["Staff"],
        types={},
        arrows=[],
        max_depth=1,
    )

    f_merge = Functor(
        dom=src_schema.sketch,
        cod=tgt_schema.sketch,
        obj_map={
            src_schema.entities["Emp"]: tgt_schema.entities["Staff"],
            src_schema.entities["Intern"]: tgt_schema.entities["Staff"],
        },
        arr_map={
            identity(src_schema.entities["Emp"]): identity(tgt_schema.entities["Staff"]),
            identity(src_schema.entities["Intern"]): identity(tgt_schema.entities["Staff"]),
        },
    )

    inst_src = src_schema.populate(
        tables={"Emp": ["Alice", "Bob"], "Intern": ["Charlie"]},
        columns={},
    )
    merged_db = migrate_sigma(f_merge, inst_src)
    assert len(merged_db.sets[tgt_schema.entities["Staff"]]) == 3

    # 2. Test de Pi_F (Limite : jointure / produit cartésien via foncteur vide -> point)
    empty_schema = RelationalSchema(entities=[], types={}, arrows=[], max_depth=1)
    pair_schema = RelationalSchema(entities=["Pair"], types={}, arrows=[], max_depth=1)

    # Le foncteur unique de l'esquisse vide vers pair_schema :
    # (Pair | F) est vide, donc Pi_F(I)(Pair) est le singleton {()} (limite vide = 1)
    f_empty = Functor(
        dom=empty_schema.sketch,
        cod=pair_schema.sketch,
        obj_map={},
        arr_map={},
    )
    inst_empty = empty_schema.populate(tables={}, columns={})
    pi_db = migrate_pi(f_empty, inst_empty)
    assert pi_db.sets[pair_schema.entities["Pair"]] == ((),)

    # Test de Pi_F avec jointure non triviale : F : (A -f-> B <-g- C) -> (Join)
    join_src = RelationalSchema(
        entities=["Orders", "Users", "Depts"],
        types={},
        arrows=[
            ("order_user", "Orders", "Users"),
            ("dept_lead", "Depts", "Users"),
        ],
        max_depth=1,
    )
    # Le foncteur F projette tout sur un seul objet "Summary" :
    # Pi_F(I)(Summary) calcule la jointure naturelle Orders |><| Depts sur Users !
    summary_tgt = RelationalSchema(entities=["Summary"], types={}, arrows=[], max_depth=1)
    O_sum = summary_tgt.entities["Summary"]

    f_join = Functor(
        dom=join_src.sketch,
        cod=summary_tgt.sketch,
        obj_map={
            join_src.entities["Orders"]: O_sum,
            join_src.entities["Users"]: O_sum,
            join_src.entities["Depts"]: O_sum,
        },
        arr_map={
            identity(join_src.entities["Orders"]): identity(O_sum),
            identity(join_src.entities["Users"]): identity(O_sum),
            identity(join_src.entities["Depts"]): identity(O_sum),
            join_src.arrow_map["order_user"]: identity(O_sum),
            join_src.arrow_map["dept_lead"]: identity(O_sum),
        },
    )

    inst_join = join_src.populate(
        tables={
            "Orders": ["o1", "o2", "o3"],
            "Users": ["u_alice", "u_bob"],
            "Depts": ["d_tech", "d_hr"],
        },
        columns={
            "order_user": {"o1": "u_alice", "o2": "u_alice", "o3": "u_bob"},
            "dept_lead": {"d_tech": "u_alice", "d_hr": "u_bob"},
        },
    )

    joined_db = migrate_pi(f_join, inst_join)
    # 3 paires compatibles (Order, User, Dept) : (o1, alice, tech), (o2, alice, tech), (o3, bob, hr)
    assert len(joined_db.sets[O_sum]) == 3


def test_migration_html_report(tmp_path):
    from democratic_ai import RelationalSchema, export_migration_report, migrate_sigma

    s1 = RelationalSchema(entities=["A"], types={}, arrows=[], max_depth=1)
    s2 = RelationalSchema(entities=["B"], types={}, arrows=[], max_depth=1)
    f = Functor(
        s1.sketch,
        s2.sketch,
        {s1.entities["A"]: s2.entities["B"]},
        {identity(s1.entities["A"]): identity(s2.entities["B"])},
    )
    inst = s1.populate(tables={"A": ["row1", "row2"]}, columns={})
    mig = migrate_sigma(f, inst)

    out_html = tmp_path / "mig.html"
    export_migration_report(f, inst, mig, migration_kind="Sigma_F", output_path=str(out_html))
    assert out_html.exists()
    content = out_html.read_text(encoding="utf-8")
    assert "row1" in content and "Sigma_F" in content


def test_relational_schema_to_gbnf():
    from democratic_ai.cql import RelationalSchema

    schema = RelationalSchema(
        entities=["Facture"],
        types={"Statut": ("Payée", "En attente")},
        arrows=[("statut", "Facture", "Statut")],
    )
    strict_gbnf = schema.to_gbnf(strict_domains=True)
    assert "root ::=" in strict_gbnf
    assert r'"\"Facture\""' in strict_gbnf
    assert r'val-statut ::= "\"Payée\"" | "\"En attente\""' in strict_gbnf

    open_gbnf = schema.to_gbnf(strict_domains=True, open_types={"Statut"})
    assert "val-statut ::=" not in open_gbnf
    assert r'"\"statut\"" ws ":" ws kv-map' in open_gbnf
