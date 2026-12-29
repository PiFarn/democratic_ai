from __future__ import annotations
from typing import Any

from .core import Arrow, CompositiveGraph, Functor, Object, identity

def tensor_square(g1: CompositiveGraph, g2: CompositiveGraph) -> CompositiveGraph:
    """
    Produit tensoriel creux G1 [] G2 (C. Lair, Diagrammes 47-48, §2.1.a) :
    - Objets : paires (X, Y)
    - Flèches : (f, Y) : (X1, Y) -> (X2, Y) et (X, g) : (X, Y1) -> (X, Y2)
    - Sans diagonale forcée : les carrés (f, Y2).(X1, g) et (X2, g).(f, Y1) sont distincts.
    """
    objs = {Object((x.value, y.value)) for x in g1.objects for y in g2.objects}
    arrows: set[Arrow] = set()
    pairs: list[tuple[Arrow, Arrow]] = []
    comp_map: dict[tuple[Any, Any], Any] = {}

    def pair_obj(x: Object, y: Object) -> Object:
        return Object((x.value, y.value))

    # Flèches horizontales (f, Y) et verticales (X, g)
    for f in g1.arrows:
        for y in g2.objects:
            arrows.add(Arrow(pair_obj(f.dom, y), (f.value, ("obj", y.value)), pair_obj(f.cod, y)))
    for x in g1.objects:
        for g in g2.arrows:
            arrows.add(Arrow(pair_obj(x, g.dom), (("obj", x.value), g.value), pair_obj(x, g.cod)))

    # Compositions horizontales
    for f1, f2 in g1.composables:
        f3 = g1.compose(f1, f2)
        for y in g2.objects:
            a1 = Arrow(pair_obj(f1.dom, y), (f1.value, ("obj", y.value)), pair_obj(f1.cod, y))
            a2 = Arrow(pair_obj(f2.dom, y), (f2.value, ("obj", y.value)), pair_obj(f2.cod, y))
            res_v = (f3.value, ("obj", y.value))
            comp_map[(a1.value, a2.value)] = res_v
            pairs.append((a1, a2))

    # Compositions verticales
    for x in g1.objects:
        for g1_arr, g2_arr in g2.composables:
            g3_arr = g2.compose(g1_arr, g2_arr)
            b1 = Arrow(pair_obj(x, g1_arr.dom), (("obj", x.value), g1_arr.value), pair_obj(x, g1_arr.cod))
            b2 = Arrow(pair_obj(x, g2_arr.dom), (("obj", x.value), g2_arr.value), pair_obj(x, g2_arr.cod))
            res_v = (("obj", x.value), g3_arr.value)
            comp_map[(b1.value, b2.value)] = res_v
            pairs.append((b1, b2))

    return CompositiveGraph(objs, arrows, composition=lambda v1, v2: comp_map[(v1, v2)], composable_pairs=pairs)

def tensor_full(g1: CompositiveGraph, g2: CompositiveGraph) -> CompositiveGraph:
    """
    Produit tensoriel plein G1 [x] G2 (C. Lair, Diagrammes 47-48, §2.1.c) :
    Ajoute les flèches diagonales (f, g) : (X1, Y1) -> (X2, Y2) telles que
    (f, Y2) . (X1, g) = (f, g) = (X2, g) . (f, Y1) (commutativité des carrés).
    """
    sq = tensor_square(g1, g2)
    objs = set(sq.objects)
    arrows = set(sq.arrows)
    pairs = list(sq.composables)
    comp_map = {(a1.value, a2.value): sq.compose(a1, a2).value for a1, a2 in pairs}

    def pair_obj(x: Object, y: Object) -> Object:
        return Object((x.value, y.value))

    # Ajouter les diagonales (f, g)
    for f in g1.arrows:
        for g in g2.arrows:
            diag = Arrow(pair_obj(f.dom, g.dom), ("diag", f.value, g.value), pair_obj(f.cod, g.cod))
            arrows.add(diag)

            # (X1, g) ; (f, Y2) = (f, g)
            v1 = Arrow(pair_obj(f.dom, g.dom), (("obj", f.dom.value), g.value), pair_obj(f.dom, g.cod))
            h2 = Arrow(pair_obj(f.dom, g.cod), (f.value, ("obj", g.cod.value)), pair_obj(f.cod, g.cod))
            comp_map[(v1.value, h2.value)] = diag.value
            pairs.append((v1, h2))

            # (f, Y1) ; (X2, g) = (f, g)
            h1 = Arrow(pair_obj(f.dom, g.dom), (f.value, ("obj", g.dom.value)), pair_obj(f.cod, g.dom))
            v2 = Arrow(pair_obj(f.cod, g.dom), (("obj", f.cod.value), g.value), pair_obj(f.cod, g.cod))
            comp_map[(h1.value, v2.value)] = diag.value
            pairs.append((h1, v2))

    # Composition des diagonales entre elles
    for f1, f2 in g1.composables:
        f3 = g1.compose(f1, f2)
        for g1_arr, g2_arr in g2.composables:
            g3_arr = g2.compose(g1_arr, g2_arr)
            d1 = Arrow(pair_obj(f1.dom, g1_arr.dom), ("diag", f1.value, g1_arr.value), pair_obj(f1.cod, g1_arr.cod))
            d2 = Arrow(pair_obj(f2.dom, g2_arr.dom), ("diag", f2.value, g2_arr.value), pair_obj(f2.cod, g2_arr.cod))
            comp_map[(d1.value, d2.value)] = ("diag", f3.value, g3_arr.value)
            pairs.append((d1, d2))

    return CompositiveGraph(objs, arrows, composition=lambda v1, v2: comp_map[(v1, v2)], composable_pairs=pairs)

def tensor_cartesian(g1: CompositiveGraph, g2: CompositiveGraph) -> CompositiveGraph:
    """
    Produit tensoriel cartésien G1 x G2 (C. Lair, Diagrammes 47-48, §2.1.e) :
    - Objets : (X, Y)
    - Flèches : uniquement les paires (f, g) : (X1, Y1) -> (X2, Y2)
    """
    objs = {Object((x.value, y.value)) for x in g1.objects for y in g2.objects}
    arrows: set[Arrow] = set()
    pairs: list[tuple[Arrow, Arrow]] = []
    comp_map: dict[tuple[Any, Any], Any] = {}

    def pair_obj(x: Object, y: Object) -> Object:
        return Object((x.value, y.value))

    for f in g1.arrows:
        for g in g2.arrows:
            arrows.add(Arrow(pair_obj(f.dom, g.dom), (f.value, g.value), pair_obj(f.cod, g.cod)))

    for f1, f2 in g1.composables:
        f3 = g1.compose(f1, f2)
        for g1_arr, g2_arr in g2.composables:
            g3_arr = g2.compose(g1_arr, g2_arr)
            a1 = Arrow(pair_obj(f1.dom, g1_arr.dom), (f1.value, g1_arr.value), pair_obj(f1.cod, g1_arr.cod))
            a2 = Arrow(pair_obj(f2.dom, g2_arr.dom), (f2.value, g2_arr.value), pair_obj(f2.cod, g2_arr.cod))
            comp_map[(a1.value, a2.value)] = (f3.value, g3_arr.value)
            pairs.append((a1, a2))

    return CompositiveGraph(objs, arrows, composition=lambda v1, v2: comp_map[(v1, v2)], composable_pairs=pairs)

def functor_graph(
    functors: Iterable[Functor],
    nat_transforms: Iterable[tuple[Functor, Functor, str, dict[Object, Arrow]]],
    target_cat: CompositiveGraph,
) -> CompositiveGraph:
    """
    Graphe à composition exponentiation Fonc(G, C) (C. Lair, Diagrammes 47-48, §3.1.b) :
    - Points : foncteurs F : G -> C
    - Flèches : transformations naturelles theta : F1 => F2 vérifiant F2(g) . theta_X = theta_Y . F1(g).
    """
    fn_list = list(functors)
    objs = {Object(f"F_{i}") for i in range(len(fn_list))}
    fn_to_obj = {fn: Object(f"F_{i}") for i, fn in enumerate(fn_list)}

    arrows: set[Arrow] = set()
    nt_data: dict[Any, dict[Object, Arrow]] = {}

    for fn in fn_list:
        o = fn_to_obj[fn]
        id_nt = Arrow(o, f"id_{o.value}", o)
        arrows.add(id_nt)
        nt_data[id_nt.value] = {x: identity(fn.obj_map[x]) for x in fn.dom.objects}

    for f1, f2, name, comps in nat_transforms:
        # Vérification de naturalité sur chaque flèche g : X -> Y du domaine
        for g in f1.dom.arrows:
            if ";" in str(g.value):
                continue
            lhs = target_cat.compose(comps[g.dom], f2.arr_map[g])
            rhs = target_cat.compose(f1.arr_map[g], comps[g.cod])
            if lhs != rhs:
                raise ValueError(f"Transformation '{name}' non naturelle sur {g} : {lhs} != {rhs}")
        arr = Arrow(fn_to_obj[f1], name, fn_to_obj[f2])
        arrows.add(arr)
        nt_data[name] = dict(comps)

    # Saturation des compositions intérieures de transformations naturelles
    pairs: list[tuple[Arrow, Arrow]] = []
    comp_map: dict[tuple[Any, Any], Any] = {}
    arr_list = list(arrows)
    for t1 in arr_list:
        for t2 in arr_list:
            if t1.cod == t2.dom:
                if str(t1.value).startswith("id_"):
                    comp_map[(t1.value, t2.value)] = t2.value
                    pairs.append((t1, t2))
                elif str(t2.value).startswith("id_"):
                    comp_map[(t1.value, t2.value)] = t1.value
                    pairs.append((t1, t2))
                else:
                    comp_comps = {
                        x: target_cat.compose(nt_data[t1.value][x], nt_data[t2.value][x])
                        for x in nt_data[t1.value]
                    }
                    # Chercher si cette composée existe déjà
                    existing = next(
                        (a for a in arrows if a.dom == t1.dom and a.cod == t2.cod and nt_data.get(a.value) == comp_comps),
                        None,
                    )
                    if existing is not None:
                        comp_map[(t1.value, t2.value)] = existing.value
                        pairs.append((t1, t2))

    return CompositiveGraph(objs, arrows, composition=lambda v1, v2: comp_map[(v1, v2)], composable_pairs=pairs)

def tensor_square_functors(f1: Functor, f2: Functor) -> Functor:
    """Foncteur produit tensoriel creux f1 [] f2 (C. Lair, Diagrammes 47-48, §2.1.b)."""
    dom_sq = tensor_square(f1.dom, f2.dom)
    cod_sq = tensor_square(f1.cod, f2.cod)
    omap = {
        Object((x.value, y.value)): Object((f1.obj_map[x].value, f2.obj_map[y].value))
        for x in f1.dom.objects for y in f2.dom.objects
    }
    amap: dict[Arrow, Arrow] = {}
    for g in f1.dom.arrows:
        fg = f1.arr_map[g]
        for y in f2.dom.objects:
            fy = f2.obj_map[y]
            src_a = Arrow(Object((g.dom.value, y.value)), (g.value, ("obj", y.value)), Object((g.cod.value, y.value)))
            dst_a = Arrow(Object((fg.dom.value, fy.value)), (fg.value, ("obj", fy.value)), Object((fg.cod.value, fy.value)))
            amap[src_a] = dst_a
    for x in f1.dom.objects:
        fx = f1.obj_map[x]
        for h in f2.dom.arrows:
            fh = f2.arr_map[h]
            src_a = Arrow(Object((x.value, h.dom.value)), (("obj", x.value), h.value), Object((x.value, h.cod.value)))
            dst_a = Arrow(Object((fx.value, fh.dom.value)), (("obj", fx.value), fh.value), Object((fx.value, fh.cod.value)))
            amap[src_a] = dst_a
    return Functor(dom_sq, cod_sq, omap, amap)

def tensor_full_functors(f1: Functor, f2: Functor) -> Functor:
    """Foncteur produit tensoriel plein f1 [x] f2 (C. Lair, Diagrammes 47-48, §2.1.d)."""
    sq_fn = tensor_square_functors(f1, f2)
    dom_full = tensor_full(f1.dom, f2.dom)
    cod_full = tensor_full(f1.cod, f2.cod)
    amap = dict(sq_fn.arr_map)
    for g in f1.dom.arrows:
        fg = f1.arr_map[g]
        for h in f2.dom.arrows:
            fh = f2.arr_map[h]
            src_d = Arrow(Object((g.dom.value, h.dom.value)), ("diag", g.value, h.value), Object((g.cod.value, h.cod.value)))
            dst_d = Arrow(Object((fg.dom.value, fh.dom.value)), ("diag", fg.value, fh.value), Object((fg.cod.value, fh.cod.value)))
            amap[src_d] = dst_d
    return Functor(dom_full, cod_full, sq_fn.obj_map, amap)
