from __future__ import annotations
import itertools
from typing import Any, Iterable

from .core import Arrow, Object, SetModel, Sketch


def _depth(t: Any) -> int:
    return 1 + max((_depth(x) for x in t), default=0) if isinstance(t, tuple) else 0


class FreeModelBuilder:
    __slots__ = ("sketch", "seed_sets", "relations", "max_steps")

    def __init__(
        self,
        sketch: Sketch,
        seed_sets: dict[Object, Iterable[Any]] | None = None,
        relations: Iterable[tuple[Object, Any, Any]] = (),
        max_steps: int = 15,
    ):
        self.sketch = sketch
        self.seed_sets = (
            {o: list(seed_sets.get(o, ())) for o in sketch.objects}
            if seed_sets
            else {o: [] for o in sketch.objects}
        )
        self.relations = list(relations)
        self.max_steps = max_steps

    def build(self) -> SetModel:
        cone_by_summit = {c.summit: c for c in self.sketch.cones}
        carrier_objs = [o for o in self.sketch.objects if o not in cone_by_summit]
        parent: dict[Object, dict[Any, Any]] = {o: {} for o in carrier_objs}

        def find(o: Object, x: Any) -> Any:
            p = parent[o]
            if x not in p:
                p[x] = x
            while p[x] != x:
                p[x] = p[p[x]]
                x = p[x]
            return x

        def union(o: Object, x: Any, y: Any) -> bool:
            rx, ry = find(o, x), find(o, y)
            if rx != ry:
                if (_depth(rx), len(str(rx))) <= (_depth(ry), len(str(ry))):
                    parent[o][ry] = rx
                else:
                    parent[o][rx] = ry
                return True
            return False

        for o in carrier_objs:
            for el in self.seed_sets.get(o, ()):
                find(o, el)
        for o, lhs, rhs in self.relations:
            if o in parent:
                union(o, lhs, rhs)

        proj_arrows = {p for c in self.sketch.cones for p in c.projections.values()}
        atomic_arrows = [
            a for a in self.sketch.arrows
            if not str(a.value).startswith("id_") and ";" not in str(a.value) and a not in proj_arrows
        ]
        by_val = {a.value: a for a in atomic_arrows}
        tables: dict[Arrow, dict[Any, Any]] = {a: {} for a in atomic_arrows}

        def norm_term(o: Object, t: Any) -> Any:
            if o not in parent:
                return t
            rt = find(o, t)
            if isinstance(rt, tuple) and len(rt) == 2 and rt[0] in by_val:
                op = by_val[rt[0]]
                arg = rt[1]
                if op.dom in parent:
                    narg = norm_term(op.dom, arg)
                elif op.dom in cone_by_summit and isinstance(arg, tuple):
                    c = cone_by_summit[op.dom]
                    idx = tuple(sorted(c.base.dom.objects, key=lambda o: str(o.value)))
                    narg = tuple(norm_term(c.base.obj_map[i], arg[k]) for k, i in enumerate(idx))
                else:
                    narg = arg
                rebuilt = (rt[0], narg)
                if rebuilt != rt:
                    union(o, rt, rebuilt)
                    rt = find(o, rebuilt)
            return rt

        for _ in range(self.max_steps):
            changed = False
            for o in carrier_objs:
                for x in list(parent[o].keys()):
                    if find(o, x) != norm_term(o, x):
                        changed = True

            for a in atomic_arrows:
                if a.cod not in parent:
                    continue
                if a.dom in cone_by_summit:
                    c = cone_by_summit[a.dom]
                    idx = tuple(sorted(c.base.dom.objects, key=lambda o: str(o.value)))
                    if not idx:
                        if "*" not in tables[a]:
                            term = (a.value,)
                            find(a.cod, term)
                            tables[a]["*"] = term
                            changed = True
                        continue
                    factors = [sorted({find(c.base.obj_map[i], x) for x in parent[c.base.obj_map[i]]}, key=str) for i in idx]
                    for tup in itertools.product(*factors):
                        if tup not in tables[a] and _depth(tup) <= 3:
                            term = (a.value, tup)
                            find(a.cod, term)
                            tables[a][tup] = term
                            changed = True
                elif a.dom in parent:
                    for rx in {find(a.dom, x) for x in parent[a.dom]}:
                        if rx not in tables[a] and _depth(rx) <= 3:
                            term = (a.value, rx)
                            find(a.cod, term)
                            tables[a][rx] = term
                            changed = True

            if "e" in by_val and "m" in by_val:
                m_a = by_val["m"]
                G = m_a.cod
                e_el = find(G, ("e",))
                for rx in {find(G, x) for x in parent[G]}:
                    if (e_el, rx) in tables[m_a] and union(G, tables[m_a][(e_el, rx)], rx):
                        changed = True
                    if (rx, e_el) in tables[m_a] and union(G, tables[m_a][(rx, e_el)], rx):
                        changed = True
                if "inv" in by_val:
                    inv_a = by_val["inv"]
                    for rx in {find(G, x) for x in parent[G]}:
                        if rx in tables[inv_a]:
                            irx = find(G, tables[inv_a][rx])
                            if irx in tables[inv_a] and union(G, tables[inv_a][irx], rx):
                                changed = True
                            if (rx, irx) in tables[m_a] and union(G, tables[m_a][(rx, irx)], e_el):
                                changed = True
                            if (irx, rx) in tables[m_a] and union(G, tables[m_a][(irx, rx)], e_el):
                                changed = True
                    for (x1, x2), prod12 in list(tables[m_a].items()):
                        rprod = find(G, prod12)
                        if rprod in tables[inv_a] and x1 in tables[inv_a] and x2 in tables[inv_a]:
                            ix1, ix2 = find(G, tables[inv_a][x1]), find(G, tables[inv_a][x2])
                            if (ix2, ix1) in tables[m_a] and union(G, tables[inv_a][rprod], tables[m_a][(ix2, ix1)]):
                                changed = True
                        for x3 in {find(G, x) for x in parent[G]}:
                            if (rprod, x3) in tables[m_a] and (x2, x3) in tables[m_a]:
                                prod23 = find(G, tables[m_a][(x2, x3)])
                                if (x1, prod23) in tables[m_a] and union(G, tables[m_a][(rprod, x3)], tables[m_a][(x1, prod23)]):
                                    changed = True

            for a in atomic_arrows:
                if a.cod in parent:
                    for k, v in list(tables[a].items()):
                        nk = norm_term(a.dom, k) if a.dom in parent else (
                            tuple(norm_term(cone_by_summit[a.dom].base.obj_map[i], k[pos]) for pos, i in enumerate(cone_by_summit[a.dom].base.dom.objects))
                            if isinstance(k, tuple) and a.dom in cone_by_summit else k
                        )
                        nv = find(a.cod, v)
                        if nk in tables[a] and union(a.cod, tables[a][nk], nv):
                            changed = True
                        tables[a][nk] = find(a.cod, nv)

            if not changed:
                break

        for o in carrier_objs:
            for x in list(parent[o].keys()):
                norm_term(o, x)

        final_sets: dict[Object, tuple[Any, ...]] = {
            o: tuple(sorted({find(o, x) for x in parent[o]}, key=str))
            for o in carrier_objs
        }
        for summit, cone in cone_by_summit.items():
            idx = tuple(sorted(cone.base.dom.objects, key=lambda o: str(o.value)))
            final_sets[summit] = ("*",) if not idx else tuple(itertools.product(*(final_sets[cone.base.obj_map[i]] for i in idx)))

        final_funcs: dict[Arrow, dict[Any, Any]] = {}
        for o in self.sketch.objects:
            id_a = Arrow(o, f"id_{o.value}", o)
            if id_a in self.sketch.arrows:
                final_funcs[id_a] = {x: x for x in final_sets[o]}

        for summit, cone in cone_by_summit.items():
            idx = tuple(sorted(cone.base.dom.objects, key=lambda o: str(o.value)))
            for pos, i in enumerate(idx):
                final_funcs[cone.projections[i]] = {tup: tup[pos] for tup in final_sets[summit]}

        for a in atomic_arrows:
            if a not in final_funcs and a.cod in parent:
                f_map = {}
                for x in final_sets[a.dom]:
                    if a.dom in parent:
                        key = norm_term(a.dom, x)
                    elif not cone_by_summit[a.dom].base.dom.objects:
                        key = "*"
                    else:
                        c = cone_by_summit[a.dom]
                        key = tuple(norm_term(c.base.obj_map[i], x[k]) for k, i in enumerate(c.base.dom.objects))
                    f_map[x] = find(a.cod, tables[a][key])
                final_funcs[a] = f_map

        progressed = True
        while progressed:
            progressed = False
            by_val_done = {a.value: a for a in final_funcs}
            for a in self.sketch.arrows:
                if a in final_funcs:
                    continue
                if ";" in str(a.value):
                    parts = str(a.value).split(";")
                    if all(p in by_val_done for p in parts):
                        final_funcs[a] = {
                            x: (lambda v: [v := final_funcs[by_val_done[p]][v] for p in parts][-1])(x)
                            for x in final_sets[a.dom]
                        }
                        progressed = True
                elif a.cod in cone_by_summit:
                    cone = cone_by_summit[a.cod]
                    idx = tuple(sorted(cone.base.dom.objects, key=lambda o: str(o.value)))
                    if not idx:
                        final_funcs[a] = {x: "*" for x in final_sets[a.dom]}
                        progressed = True
                    elif a.value == "<m x id>" and "m" in by_val_done:
                        mt = final_funcs[by_val_done["m"]]
                        final_funcs[a] = {x: (mt[(x[0], x[1])], x[2]) for x in final_sets[a.dom]}
                        progressed = True
                    elif a.value == "<id x m>" and "m" in by_val_done:
                        mt = final_funcs[by_val_done["m"]]
                        final_funcs[a] = {x: (x[0], mt[(x[1], x[2])]) for x in final_sets[a.dom]}
                        progressed = True
                    else:
                        pcs = [self.sketch.compose(a, cone.projections[i]) for i in idx]
                        if all(pc in final_funcs for pc in pcs):
                            final_funcs[a] = {x: tuple(final_funcs[pc][x] for pc in pcs) for x in final_sets[a.dom]}
                            progressed = True

        return SetModel(self.sketch, final_sets, final_funcs)
