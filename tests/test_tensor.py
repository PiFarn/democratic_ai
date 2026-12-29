import pytest
from democratic_ai import Arrow, CompositiveGraph, Functor, GraphBuilder, Object, identity
from democratic_ai.tensor import functor_graph, tensor_cartesian, tensor_full, tensor_square

def test_lair_tensor_products_and_functor_graph():
    A, B = Object("A"), Object("B")
    f = Arrow(A, "f", B)
    e = Arrow(A, "e", A)
    objs, arrs, pairs, comp = GraphBuilder(
        {A, B}, {f, e}, equations=[((e, e), (e,))], max_depth=2
    ).build()
    g2 = CompositiveGraph(objs, arrs, composition=comp, composable_pairs=pairs)

    sq = tensor_square(g2, g2)
    full = tensor_full(g2, g2)
    cart = tensor_cartesian(g2, g2)

    assert len(sq.objects) == 4
    assert len(full.arrows) > len(sq.arrows)
    assert len(cart.arrows) == len(g2.arrows) ** 2

    F_id = Functor(g2, g2, {A: A, B: B}, {a: a for a in g2.arrows})
    fg = functor_graph([F_id], [(F_id, F_id, "eta_id", {A: identity(A), B: identity(B)})], g2)
    assert len(fg.objects) == 1

    # Rejet d'une transformation non naturelle : eta_A = e, eta_B = id_B => id_B . e != f . e
    with pytest.raises(ValueError, match="non naturelle"):
        functor_graph([F_id], [(F_id, F_id, "bad_eta", {A: e, B: identity(B)})], g2)
