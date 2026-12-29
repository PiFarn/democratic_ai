import pytest
from isi_sketch import Arrow, CompositiveGraph, Cone, Functor, GraphBuilder, Object, SetModel, Sketch, identity
from isi_sketch.trames import ExponentialSpec, Patchwork, StandardTransformation, Trame

def test_trame_exponential_and_patchwork_standard_transformation():
    # 1. Trame avec objet exponentiel Z = Y^X où |X|=2, |Y|=2 => |Z|=4
    X, Y, Z, ZX = Object("X"), Object("Y"), Object("Z"), Object("ZxX")
    p1, p2 = Arrow(ZX, "p1", Z), Arrow(ZX, "p2", X)
    app = Arrow(ZX, "app", Y)

    objs, arrs, pairs, comp = GraphBuilder({X, Y, Z, ZX}, {p1, p2, app}, max_depth=1).build()
    sk = Sketch(objs, arrs, pairs, composition=comp)

    I1, I2 = Object("i1"), Object("i2")
    disc = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    base_f = Functor(disc, sk, {I1: Z, I2: X}, {identity(I1): identity(Z), identity(I2): identity(X)})
    sk.cones = (Cone(ZX, base_f, {I1: p1, I2: p2}),)

    trame = Trame(sk, exponentials=(ExponentialSpec(Z, Y, X, ZX, app),))

    el_X = (0, 1)
    el_Y = ("a", "b")
    el_Z = (("a", "a"), ("a", "b"), ("b", "a"), ("b", "b"))
    el_ZX = tuple((z, x) for z in el_Z for x in el_X)

    m_exp = SetModel(
        sk,
        sets={X: el_X, Y: el_Y, Z: el_Z, ZX: el_ZX},
        funcs={
            identity(X): {x: x for x in el_X},
            identity(Y): {y: y for y in el_Y},
            identity(Z): {z: z for z in el_Z},
            identity(ZX): {zx: zx for zx in el_ZX},
            p1: {zx: zx[0] for zx in el_ZX},
            p2: {zx: zx[1] for zx in el_ZX},
            app: {zx: zx[0][zx[1]] for zx in el_ZX},
        },
    )
    assert trame.validate_model(m_exp) is True

    # 2. Patchwork & StandardTransformation (morphisme lax préservant un préordre <=)
    pw = Patchwork(support=sk)
    assert pw.support is sk

    st = StandardTransformation(
        dom=m_exp,
        cod=m_exp,
        components={o: (lambda v: v) for o in sk.objects},
        weakening_rel=lambda _obj, a, b: a <= b,
    )
    assert st.dom is m_exp
