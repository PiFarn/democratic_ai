import pytest
from democratic_ai import (
    Arrow,
    CompositiveGraph,
    Functor,
    GraphBuilder,
    Object,
    SetModel,
    Sketch,
    identity,
)
from democratic_ai.families import ExtendedSketch, InductiveFamily, ProjectiveFamily
from democratic_ai.patchworks import (
    Patchwork,
    PatchworkCone,
    PatchworkFigure,
    PatchworkMorphism,
    PatchworkTriangle,
    transform_figure,
)
from democratic_ai.tensor import tensor_full_functors, tensor_square_functors
from democratic_ai.trames import LogicTrames, TrameSystem

def test_duality_and_tensor_functors():
    A, B = Object("A"), Object("B")
    f = Arrow(A, "f", B)
    g = CompositiveGraph({A, B}, {identity(A), identity(B), f})

    # Dualité G^op et f^op
    g_op = g.dual()
    assert Arrow(B, "f", A) in g_op.arrows
    F_id = Functor(g, g, {A: A, B: B}, {a: a for a in g.arrows})
    F_op = F_id.dual()
    assert F_op.arr_map[Arrow(B, "f", A)] == Arrow(B, "f", A)

    # Foncteurs tensoriels f [] f' et f [x] f'
    f_sq = tensor_square_functors(F_id, F_id)
    f_full = tensor_full_functors(F_id, F_id)
    assert len(f_sq.obj_map) == 4
    assert len(f_full.arr_map) > len(f_sq.arr_map)

def test_full_purification_and_polarization():
    A, B, C = Object("A"), Object("B"), Object("C")
    f1, f2 = Arrow(A, "f1", B), Arrow(A, "f2", C)
    g1 = Arrow(B, "g1", A)
    objs, arrs, pairs, comp = GraphBuilder({A, B, C}, {f1, f2, g1}, max_depth=1).build()
    sk = Sketch(objs, arrs, pairs, composition=comp)

    ext = ExtendedSketch(
        base=sk,
        mono_families=(ProjectiveFamily(A, (f1, f2)),),
        epi_families=(InductiveFamily(A, (g1,)),),
    )
    pure = ext.purify()
    assert len(pure.cones) == 1
    assert len(pure.cocones) == 1

    polar = ext.polarize()
    assert len(polar.base.cocones) == 0
    assert len(polar.epi_families) == 1

def test_lair_full_logic_trames_and_hereditary_system():
    trames = [
        LogicTrames.conjunction_trame(),
        LogicTrames.disjunction_trame(),
        LogicTrames.existential_trame(),
        LogicTrames.universal_trame(),
        LogicTrames.negation_trame(),
        LogicTrames.image_trame(),
        LogicTrames.nat_trame(),
        LogicTrames.bool_trame(),
        LogicTrames.list_trame(),
    ]
    assert all(t.order == 1 for t in trames)

    # Clôture héréditaire [Sigma]
    sys = TrameSystem(sigma_minus=frozenset({LogicTrames.negation_trame().h_minus[0].h}))
    closed = sys.hereditary_closure()
    assert len(closed.sigma_minus) == 1

def test_lair_patchwork_morphisms_and_zigzags():
    S = Object("S")
    sk_S = Sketch({S}, {identity(S)}, [(identity(S), identity(S))], composition=lambda a, b: a)
    pw_0 = Patchwork(support=sk_S)

    id_S_func = Functor(sk_S, sk_S, {S: S}, {identity(S): identity(S)})
    tri = PatchworkTriangle(pw_0, id_S_func, id_S_func, id_S_func, pw_0)

    I1, I2 = Object("i1"), Object("i2")
    u_idx = Arrow(I1, "u", I2)
    idx_g = CompositiveGraph({I1, I2}, {identity(I1), identity(I2), u_idx})

    f1 = Arrow(S, "f1", S)
    o1, a1, p1, c1 = GraphBuilder({S}, {f1}, equations=[((f1, f1), (f1,))], max_depth=1).build()
    sk_opp1 = Sketch(o1, a1, p1, composition=c1)
    pw_opp1 = Patchwork(support=sk_opp1)

    f2 = Arrow(S, "f2", S)
    o2, a2, p2, c2 = GraphBuilder({S}, {f2}, equations=[((f2, f2), (f2,))], max_depth=1).build()
    sk_opp2 = Sketch(o2, a2, p2, composition=c2)
    pw_opp2 = Patchwork(support=sk_opp2)

    pi1 = Functor(sk_S, sk_opp1, {S: S}, {identity(S): identity(S)})
    pi2 = Functor(sk_S, sk_opp2, {S: S}, {identity(S): identity(S)})
    tau_u = Functor(sk_opp1, sk_opp2, {S: S}, {identity(S): identity(S), f1: f2})

    cone = PatchworkCone(idx_g, pw_0, {I1: pi1, I2: pi2}, {I1: pw_opp1, I2: pw_opp2}, {u_idx: tau_u})
    fig = PatchworkFigure(triangle=tri, edge_functor=id_S_func, cone=cone)
    pw_1 = Patchwork(support=sk_S, figures=(fig,))

    # Homomorphisme identité entre patchworks préservant les figures attachées
    h_id = PatchworkMorphism(pw_1, id_S_func, pw_1)
    assert h_id.compose(h_id).dom is pw_1

    # Validation par C-factorisations et C-connexion en zigzag
    m_S = SetModel(sk_S, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}})
    m_opp1 = SetModel(sk_opp1, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}, f1: {0: 0, 1: 0}})
    m_opp2 = SetModel(sk_opp2, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}, f2: {0: 0, 1: 0}})
    assert pw_1.validate_model(m_S, opponent_models={I1: [m_opp1], I2: [m_opp2]}) is True
