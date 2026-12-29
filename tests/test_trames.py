import pytest
from isi_sketch import Arrow, CompositiveGraph, Functor, GraphBuilder, Object, SetModel, Sketch, identity
from isi_sketch.patchworks import Patchwork, PatchworkCone, PatchworkFigure, PatchworkTriangle
from isi_sketch.trames import LogicTrames

def test_lair_recursive_trames_order_1():
    # 1. Trame de négation autonome (Diagramme 21, sans topos)
    t_neg = LogicTrames.negation_trame()
    assert t_neg.order == 1
    assert len(t_neg.h_minus) == 1
    assert t_neg.h_minus[0].kind == "co_universel"

    # 2. Trame de l'objet des entiers naturels (Diagramme 26)
    t_nat = LogicTrames.nat_trame()
    assert t_nat.order == 1
    assert len(t_nat.h_plus) == 1
    assert t_nat.h_plus[0].kind == "universel"

    # 3. Trame du constructeur List(Y) du lambda-calcul du 2e ordre (Diagramme 29)
    t_list = LogicTrames.list_trame()
    assert t_list.order == 1
    assert t_list.h_plus[0].name == "h_list"

def test_lair_patchwork_zigzags_and_c_connections():
    # Construction d'un Patchwork de degré 1 sur un objet S
    S = Object("S")
    sk_S = Sketch({S}, {identity(S)}, [(identity(S), identity(S))], composition=lambda a, b: a)
    pw_0 = Patchwork(support=sk_S)

    id_S_func = Functor(sk_S, sk_S, {S: S}, {identity(S): identity(S)})
    tri = PatchworkTriangle(pw_0, id_S_func, id_S_func, id_S_func, pw_0)

    # Cône de patchwork d'indexation I : i1 --u--> i2 (2 opposants Omega_1, Omega_2 reliés par transition tau_u)
    I1, I2 = Object("i1"), Object("i2")
    u_idx = Arrow(I1, "u", I2)
    idx_g = CompositiveGraph({I1, I2}, {identity(I1), identity(I2), u_idx})

    # Opposant 1 : (S, f1 : S -> S) ; Opposant 2 : (S, f2 : S -> S)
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

    cone = PatchworkCone(
        index=idx_g,
        summit=pw_0,
        projections={I1: pi1, I2: pi2},
        opponents={I1: pw_opp1, I2: pw_opp2},
        transitions={u_idx: tau_u},
    )
    fig = PatchworkFigure(triangle=tri, edge_functor=id_S_func, cone=cone)
    pw_1 = Patchwork(support=sk_S, figures=(fig,))
    assert pw_1.degree == 1

    # Modèle sur S = {0, 1}
    m_S = SetModel(sk_S, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}})
    # Deux C-factorisations compatibles via tau_u (m_opp2 o tau_u == m_opp1)
    m_opp1 = SetModel(sk_opp1, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}, f1: {0: 0, 1: 0}})
    m_opp2 = SetModel(sk_opp2, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}, f2: {0: 0, 1: 0}})

    assert pw_1.validate_model(m_S, opponent_models={I1: [m_opp1], I2: [m_opp2]}) is True

    # Si m_opp2 ne commute pas avec tau_u, la C-connexion en zigzag échoue !
    m_opp2_bad = SetModel(sk_opp2, {S: (0, 1)}, {identity(S): {0: 0, 1: 1}, f2: {0: 1, 1: 1}})
    with pytest.raises(ValueError, match="C-connectées par zigzag"):
        pw_1.validate_model(m_S, opponent_models={I1: [m_opp1], I2: [m_opp2_bad]})
