# tests/test_democratic_ai.py

import pytest

from democratic_ai import (
    Arrow,
    Cocone,
    CompositiveGraph,
    Cone,
    FreeModelBuilder,
    Functor,
    GraphBuilder,
    LazySetModel,
    Object,
    SetModel,
    SetModelMorphism,
    Sketch,
    StandardSketches,
    find_isomorphism,
    identity,
)
from democratic_ai.library import build_category_model, build_finite_group_model


def test_graph_builder_saturation():
    A, B, C = Object("A"), Object("B"), Object("C")
    f = Arrow(A, "f", B)
    g = Arrow(B, "g", C)
    h = Arrow(A, "h", C)

    objs, arrows, pairs, comp = GraphBuilder({A, B, C}, {f, g, h}, [((f, g), (h,))], max_depth=2).build()
    sk = Sketch(objs, arrows, pairs, composition=comp)

    assert sk.compose(f, g) == h
    assert sk.compose(identity(A), f) == f
    assert sk.compose(f, identity(B)) == f


def test_group_isomorphism_and_non_isomorphism():
    group_sketch, sym = StandardSketches.group()

    Z4_add = build_finite_group_model(
        group_sketch, sym, (0, 1, 2, 3), 0, lambda a, b: (a + b) % 4, lambda a: (-a) % 4
    )
    Z4_mul = build_finite_group_model(
        group_sketch, sym, (1, 2, 3, 4), 1, lambda a, b: (a * b) % 5, lambda a: pow(a, -1, 5)
    )
    V4 = build_finite_group_model(
        group_sketch,
        sym,
        ((0, 0), (0, 1), (1, 0), (1, 1)),
        (0, 0),
        lambda a, b: ((a[0] + b[0]) % 2, (a[1] + b[1]) % 2),
        lambda a: a,
    )

    iso = find_isomorphism(Z4_add, Z4_mul)
    assert iso is not None
    assert iso.components[sym["G"]](0) == 1

    assert find_isomorphism(Z4_add, V4) is None


def test_category_sketch_pullback():
    cat_sketch, sym = StandardSketches.category()
    obs = ["X", "Y"]
    arrs = {"id_X": ("X", "X"), "id_Y": ("Y", "Y"), "u": ("X", "Y")}
    comps = {
        ("id_X", "id_X"): "id_X",
        ("id_Y", "id_Y"): "id_Y",
        ("id_X", "u"): "u",
        ("u", "id_Y"): "u",
    }

    model = build_category_model(cat_sketch, sym, obs, arrs, comps)
    assert len(model.sets[sym["Ar2"]]) == 4

    with pytest.raises(ValueError):
        build_category_model(cat_sketch, sym, obs, arrs, {("id_X", "id_X"): "id_X"})


def test_lazy_model_and_morphism_composition():
    group_sketch, sym = StandardSketches.group()
    O_G = sym["G"]

    def make_z_model(step: int) -> LazySetModel:
        return LazySetModel.from_generators(
            sketch=group_sketch,
            base_sets={O_G: lambda: (k * step for k in range(-10, 11))},
            base_funcs={
                sym["e"]: lambda _: 0,
                sym["m"]: lambda xy: xy[0] + xy[1],
                sym["inv"]: lambda x: -x,
                sym["assoc_l"]: lambda xyz: (xyz[0] + xyz[1], xyz[2]),
                sym["assoc_r"]: lambda xyz: (xyz[0], xyz[1] + xyz[2]),
            },
            sample_size=15,
        )

    Z1 = make_z_model(1)
    Z2 = make_z_model(2)
    Z4 = make_z_model(4)

    f = SetModelMorphism(
        Z1, Z2,
        {sym["1"]: lambda x: x, O_G: lambda x: 2 * x, sym["G2"]: lambda xy: (2 * xy[0], 2 * xy[1]), sym["G3"]: lambda xyz: (2 * xyz[0], 2 * xyz[1], 2 * xyz[2])},
    )
    g = SetModelMorphism(
        Z2, Z4,
        {sym["1"]: lambda x: x, O_G: lambda x: 2 * x, sym["G2"]: lambda xy: (2 * xy[0], 2 * xy[1]), sym["G3"]: lambda xyz: (2 * xyz[0], 2 * xyz[1], 2 * xyz[2])},
    )

    h = g @ f
    assert h.components[O_G](3) == 12


def test_cocone_colimit_validation():
    A, B, S = Object("A"), Object("B"), Object("A+B")
    q1 = Arrow(A, "inl", S)
    q2 = Arrow(B, "inr", S)
    sk = Sketch({A, B, S}, {identity(A), identity(B), identity(S), q1, q2})

    I1, I2 = Object("i1"), Object("i2")
    disc = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    cocone = Cocone(
        summit=S,
        base=Functor(disc, sk, {I1: A, I2: B}, {identity(I1): identity(A), identity(I2): identity(B)}),
        injections={I1: q1, I2: q2},
    )
    sk.cocones = (cocone,)

    # Somme disjointe valide
    m_ok = SetModel(
        sk,
        {A: (1, 2), B: (3,), S: (("L", 1), ("L", 2), ("R", 3))},
        {
            identity(A): {1: 1, 2: 2},
            identity(B): {3: 3},
            identity(S): {x: x for x in (("L", 1), ("L", 2), ("R", 3))},
            q1: {1: ("L", 1), 2: ("L", 2)},
            q2: {3: ("R", 3)},
        },
    )
    assert len(m_ok.sets[S]) == 3

    # Rejet si les images se chevauchent (non-disjoint)
    with pytest.raises(ValueError):
        SetModel(
            sk,
            {A: (1, 2), B: (3,), S: (1, 2)},
            {
                identity(A): {1: 1, 2: 2},
                identity(B): {3: 3},
                identity(S): {1: 1, 2: 2},
                q1: {1: 1, 2: 2},
                q2: {3: 1},
            },
        )


def test_free_model_builder_cyclic_group():
    group_sketch, sym = StandardSketches.group()
    O_G = sym["G"]

    g_squared = ("m", ("g", "g"))
    g_cubed = ("m", (g_squared, "g"))

    free_z3 = FreeModelBuilder(
        sketch=group_sketch,
        seed_sets={O_G: ["g"]},
        relations=[
            (O_G, g_cubed, ("e",)),
            (O_G, ("m", (g_squared, g_squared)), "g"),
            (O_G, ("inv", ("e",)), ("e",)),
            (O_G, ("inv", "g"), g_squared),
            (O_G, ("inv", g_squared), "g"),
        ],
        max_steps=20,
    ).build()

    assert len(free_z3.sets[O_G]) == 3
    Z3_ref = build_finite_group_model(
        group_sketch, sym, (0, 1, 2), 0, lambda a, b: (a + b) % 3, lambda a: (-a) % 3
    )
    assert find_isomorphism(free_z3, Z3_ref) is not None
