from democratic_ai import (
    Arrow,
    Cocone,
    CompositiveGraph,
    Cone,
    Functor,
    GraphBuilder,
    Object,
    SetModel,
    Sketch,
    identity,
)
from democratic_ai.enriched import JEnrichedSystem, JTensorSystem
from democratic_ai.families import ExtendedSketch
from democratic_ai.logic import EqPath, ForAll, SurjectiveCover, UniqueKey, classify_theory, semantize_cocones
from democratic_ai.patchworks import ComparisonProtocol, Patchwork, PatchworkMorphism, TransformationStandard
from democratic_ai.prototypes import NaturalMetamorphosis, Propagator, generate_prototype
from democratic_ai.trames import TrameSemantics

def test_propagators_and_generated_prototype():
    A, B, P, P1 = Object("A"), Object("B"), Object("P"), Object("P1")
    p_a, p_b = Arrow(P, "pa", A), Arrow(P, "pb", B)
    q_a, q_b = Arrow(P1, "qa", A), Arrow(P1, "qb", B)

    objs, arrs, pairs, comp = GraphBuilder({A, B, P, P1}, {p_a, p_b, q_a, q_b}, max_depth=1).build()
    sk = Sketch(objs, arrs, pairs, composition=comp)

    I1, I2 = Object("i1"), Object("i2")
    disc = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    base_f = Functor(disc, sk, {I1: A, I2: B}, {identity(I1): identity(A), identity(I2): identity(B)})

    c_main = Cone(P, base_f, {I1: p_a, I2: p_b})
    c_alt = Cone(P1, base_f, {I1: q_a, I2: q_b})
    sk.cones = (c_main,)

    proto, prop = generate_prototype(sk, extra_cones=[c_alt], max_depth=2)
    assert any("FactProj(P1->P)" in str(a.value) for a in proto.arrows)

    id_meta = NaturalMetamorphosis(prop, prop, {o: identity(o) for o in sk.objects})
    assert len(id_meta.components) == 4

def test_j_tensor_enriched_and_companion_category():
    J = Object("J")
    id_j = identity(J)
    guide = CompositiveGraph({J}, {id_j})

    U = Object("U")
    f = Arrow(U, "f", U)
    v_cat = CompositiveGraph({U}, {identity(U), f}, composition=lambda a, b: "f" if "f" in (a, b) else "id_U", composable_pairs=[(identity(U), identity(U)), (identity(U), f), (f, identity(U)), (f, f)])

    ts = JTensorSystem(guide, {id_j: v_cat}, {(id_j, id_j): lambda x, y: x}, {J: U})
    es = JEnrichedSystem(
        tensor_sys=ts,
        coords={J: ("obj1", "obj2")},
        hom_objects={(id_j, "obj1", "obj1"): U, (id_j, "obj1", "obj2"): U, (id_j, "obj2", "obj1"): U, (id_j, "obj2", "obj2"): U},
        comp_loc=lambda *_args: identity(U),
        fl_unit={(J, "obj1"): identity(U), (J, "obj2"): identity(U)},
    )
    comp_cat = es.companion_category(J)
    assert len(comp_cat.objects) == 2
    assert Arrow(Object("obj1"), "f", Object("obj2")) in comp_cat.arrows

def test_trame_semantics_and_patchwork_standards():
    X = (1, 2, 3, 4)
    Y = ("a", "b")
    assert TrameSemantics.eval_negation(X, (1, 3)) == (2, 4)
    assert TrameSemantics.eval_conjunction((1, 2, 3), (2, 3, 4)) == (2, 3)
    assert TrameSemantics.eval_disjunction((1, 2), (2, 3)) == (1, 2, 3)
    rel = {(1, "a"), (1, "b"), (2, "a")}
    assert TrameSemantics.eval_existential(X, rel) == (1, 2)
    assert TrameSemantics.eval_universal(X, Y, rel) == (1,)

    # Standard et protocole de comparaison de Patchworks
    S = Object("S")
    sk_S = Sketch({S}, {identity(S)}, [(identity(S), identity(S))], composition=lambda a, b: a)
    pw = Patchwork(sk_S)
    id_fn = Functor(sk_S, sk_S, {S: S}, {identity(S): identity(S)})
    h_id = PatchworkMorphism(pw, id_fn, pw)

    std = TransformationStandard(pw, h_id, pw, pw, id_fn, id_fn)
    m = SetModel(sk_S, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}})
    assert std.verify_conformance(m, m, m) is True

    proto = ComparisonProtocol(std, std, h_id, id_fn, id_fn)
    assert proto.dom_std is std

def test_theory_classification_and_cocone_semantization():
    assert classify_theory([ForAll("x", "A", EqPath(("f",), ("g",)))]) == "theorie_equationnelle"
    assert classify_theory([UniqueKey("A", ("f",))]) == "theorie_substantiellement_algebrique"
    assert classify_theory([SurjectiveCover("B", ("g",))]) == "theorie_existentielle"

    A, B, S = Object("A"), Object("B"), Object("A+B")
    inl, inr = Arrow(A, "inl", S), Arrow(B, "inr", S)
    objs, arrs, pairs, comp = GraphBuilder({A, B, S}, {inl, inr}, max_depth=1).build()
    sk = Sketch(objs, arrs, pairs, composition=comp)
    I1, I2 = Object("i1"), Object("i2")
    disc = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    sk.cocones = (Cocone(S, Functor(disc, sk, {I1: A, I2: B}, {identity(I1): identity(A), identity(I2): identity(B)}), {I1: inl, I2: inr}),)

    formulas = semantize_cocones(ExtendedSketch(sk))
    assert any("∨!" in f for f in formulas)
