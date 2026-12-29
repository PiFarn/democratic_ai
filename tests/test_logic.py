from democratic_ai.logic import (
    And,
    EqPath,
    ForAll,
    SurjectiveCover,
    UniqueKey,
    semantize_sketch,
    syntaxize_theory,
)

def test_first_order_syntaxization_and_semantization():
    # Définition purement logique d'un modèle métier :
    # - Tout employé a un email unique (UniqueKey)
    # - Tout département a au moins un employé affecté (SurjectiveCover)
    # - Le manager d'un employé est dans le même département (EqPath)
    axioms = [
        ForAll(
            "e", "Emp",
            And((
                EqPath(("manager", "dept"), ("dept",)),
                UniqueKey("Emp", ("email",)),
                SurjectiveCover("Dept", ("dept",)),
            )),
        )
    ]

    schema, ext_sketch = syntaxize_theory(
        entities=["Emp", "Dept"],
        types={"Str": ("a@co.fr", "b@co.fr")},
        arrows=[
            ("email", "Emp", "Str"),
            ("dept", "Emp", "Dept"),
            ("manager", "Emp", "Emp"),
        ],
        axioms=axioms,
        max_depth=2,
    )

    # Sémantisation inverse E -> Th(E)
    th_formulas = semantize_sketch(ext_sketch)
    assert any("dept(manager(x)) = dept(x)" in f for f in th_formulas)
    assert any("email(x) = email(x')" in f for f in th_formulas)
    assert any("∃ x:Emp, dept(x) = y" in f for f in th_formulas)

    # Validation d'une instance conforme
    db = schema.populate(
        tables={"Emp": ["e1", "e2"], "Dept": ["d1"]},
        columns={
            "email": {"e1": "a@co.fr", "e2": "b@co.fr"},
            "dept": {"e1": "d1", "e2": "d1"},
            "manager": {"e1": "e1", "e2": "e1"},
        },
    )
    assert ext_sketch.validate_model(db) is True
