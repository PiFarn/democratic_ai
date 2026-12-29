from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from .core import Arrow, Cocone, CompositiveGraph, Cone, Functor, GraphBuilder, Object, Sketch, identity

@dataclass(frozen=True, slots=True)
class Propagator:
    """
    Propagateur p : E -> E' entre deux esquisses (C. Lair, Diagrammes 49-50, §3.2.a, p. 22) :
    foncteur supp(p) : supp(E) -> supp(E') préservant les cônes projectifs et inductifs distingués.
    """
    dom: Sketch
    cod: Sketch
    supp: Functor

    def __post_init__(self) -> None:
        if self.supp.dom is not self.dom or self.supp.cod is not self.cod:
            raise ValueError("Le foncteur support doit relier dom à cod.")

        cod_cones = self.cod.cones
        for c in self.dom.cones:
            img_c = self.image_cone(c)
            if img_c not in cod_cones:
                raise ValueError(f"Propagateur invalide : le cône projectif {c.summit} n'est pas préservé dans cod.")

        cod_cocones = self.cod.cocones
        for cc in self.dom.cocones:
            img_cc = self.image_cocone(cc)
            if img_cc not in cod_cocones:
                raise ValueError(f"Propagateur invalide : le cône inductif {cc.summit} n'est pas préservé dans cod.")

    def image_cone(self, c: Cone) -> Cone:
        """Cône projectif image p(c) (Diagrammes 49-50, §2.1.b, p. 7)."""
        new_base = Functor(
            dom=c.base.dom,
            cod=self.cod,
            obj_map={i: self.supp.obj_map[o] for i, o in c.base.obj_map.items()},
            arr_map={a: self.supp.arr_map[fa] for a, fa in c.base.arr_map.items()},
        )
        return Cone(
            summit=self.supp.obj_map[c.summit],
            base=new_base,
            projections={i: self.supp.arr_map[p] for i, p in c.projections.items()},
        )

    def image_cocone(self, cc: Cocone) -> Cocone:
        """Cône inductif image p(c'') (Diagrammes 49-50, §2.1.d, p. 9-10)."""
        new_base = Functor(
            dom=cc.base.dom,
            cod=self.cod,
            obj_map={i: self.supp.obj_map[o] for i, o in cc.base.obj_map.items()},
            arr_map={a: self.supp.arr_map[fa] for a, fa in cc.base.arr_map.items()},
        )
        return Cocone(
            summit=self.supp.obj_map[cc.summit],
            base=new_base,
            injections={i: self.supp.arr_map[inj] for i, inj in cc.injections.items()},
        )

    def compose(self, other: Propagator) -> Propagator:
        """Propagateur composé p' o p : E -> E'' (§3.2.d, p. 25)."""
        if self.cod is not other.dom:
            raise ValueError("Propagateurs non composables.")
        comp_supp = Functor(
            dom=self.dom,
            cod=other.cod,
            obj_map={o: other.supp.obj_map[self.supp.obj_map[o]] for o in self.dom.objects},
            arr_map={a: other.supp.arr_map[self.supp.arr_map[a]] for a in self.dom.arrows},
        )
        return Propagator(self.dom, other.cod, comp_supp)

@dataclass(frozen=True, slots=True)
class NaturalMetamorphosis:
    """
    Métamorphose naturelle m : p1 => p2 : E -> E' entre propagateurs (Diagrammes 49-50, §3.3, p. 26).
    """
    dom_prop: Propagator
    cod_prop: Propagator
    components: dict[Object, Arrow]

    def __post_init__(self) -> None:
        if self.dom_prop.dom is not self.cod_prop.dom or self.dom_prop.cod is not self.cod_prop.cod:
            raise ValueError("Les propagateurs doivent avoir mêmes domaine et codomaine.")
        cod_sk = self.dom_prop.cod
        for o in self.dom_prop.dom.objects:
            if o not in self.components:
                raise ValueError(f"Composante manquante pour {o}.")
        for f in self.dom_prop.dom.arrows:
            if ";" in str(f.value):
                continue
            lhs = cod_sk.compose(self.components[f.dom], self.cod_prop.supp.arr_map[f])
            rhs = cod_sk.compose(self.dom_prop.supp.arr_map[f], self.components[f.cod])
            if lhs != rhs:
                raise ValueError(f"Métamorphose non naturelle sur {f} : {lhs} != {rhs}")

def generate_prototype(sketch: Sketch, extra_cones: list[Cone] | None = None, max_depth: int = 3) -> tuple[Sketch, Propagator]:
    """
    Prototype engendré ProtoEng(E) (C. Lair, Diagrammes 49-50, §4.2–4.5, p. 32–47) :
    Complète E en saturant par factorisations distinguées FactProjDist(c'1, c') et équations
    d'unicité CongrFactIdent, puis retourne (ProtoEng(E), propagateur canonique E -> ProtoEng(E)).
    """
    objs = set(sketch.objects)
    gen_arrows = {a for a in sketch.arrows if not str(a.value).startswith("id_") and ";" not in str(a.value)}
    equations: list[tuple[tuple[Arrow, ...], tuple[Arrow, ...]]] = []

    # Adjoindre les flèches de factorisation distinguées FactProjDist(c1, c) pour tout cône parallèle c1
    for c in sketch.cones:
        idx_objs = tuple(sorted(c.base.dom.objects, key=lambda o: str(o.value)))
        for c1 in (extra_cones or []):
            if c1.base.dom == c.base.dom and c1.base.obj_map == c.base.obj_map:
                fact = Arrow(c1.summit, f"FactProj({c1.summit.value}->{c.summit.value})", c.summit)
                gen_arrows.add(fact)
                for i in idx_objs:
                    equations.append(((fact, c.projections[i]), (c1.projections[i],)))

    sat_objs, sat_arrs, sat_pairs, sat_comp = GraphBuilder(
        objs, gen_arrows, equations=equations, max_depth=max_depth
    ).build()

    proto = Sketch(sat_objs, sat_arrs, sat_pairs, composition=sat_comp)
    proto.cones = tuple(
        Cone(c.summit, Functor(c.base.dom, proto, dict(c.base.obj_map), dict(c.base.arr_map)), dict(c.projections))
        for c in sketch.cones
    )
    proto.cocones = tuple(
        Cocone(cc.summit, Functor(cc.base.dom, proto, dict(cc.base.obj_map), dict(cc.base.arr_map)), dict(cc.injections))
        for cc in sketch.cocones
    )
    inj_supp = Functor(
        dom=sketch,
        cod=proto,
        obj_map={o: o for o in sketch.objects},
        arr_map={a: Arrow(a.dom, sat_comp(a.value, f"id_{a.cod.value}") if a not in sat_arrs else a.value, a.cod) for a in sketch.arrows},
    )
    return proto, Propagator(sketch, proto, inj_supp)
