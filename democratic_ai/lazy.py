# democratic_ai/lazy.py

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable
from itertools import islice

from .core import (
    Object, Arrow, Sketch, SetModel, GraphBuilder,
    CompositiveGraph, Functor, Cone, identity
)

class LazySetModel:
    """
    Modèle d'esquisse dans Set supportant des ensembles infinis et des Callables.
    - sets : Object -> Iterable (fini ou infini) ou Callable retournant un Iterable
    - funcs : Arrow -> Callable[[Any], Any] (ou dict)
    - sample_size : nombre maximal d'éléments testés par ensemble pour la validation
    """
    __slots__ = ("sketch", "sets", "funcs", "sample_size")

    def __init__(
        self,
        sketch: Sketch,
        sets: dict[Object, Iterable[Any] | Callable[[], Iterable[Any]]],
        funcs: dict[Arrow, Callable[[Any], Any] | dict[Any, Any]],
        sample_size: int = 25,
    ):
        self.sketch = sketch
        self.sample_size = sample_size
        self.sets: dict[Object, tuple[Any, ...]] = {}
        for o in sketch.objects:
            raw = sets[o]() if callable(sets[o]) else sets[o]
            self.sets[o] = tuple(islice(raw, sample_size))

        self.funcs: dict[Arrow, Callable[[Any], Any]] = {}
        for a in sketch.arrows:
            f = funcs[a]
            self.funcs[a] = f if callable(f) else (lambda x, d=f: d[x])

        self._validate_graph()
        self._validate_cones()
        self._validate_cocones()

    def _validate_graph(self):
        for a1, a2 in self.sketch.composables:
            a3 = self.sketch.compose(a1, a2)
            f1, f2, f3 = self.funcs[a1], self.funcs[a2], self.funcs[a3]
            for x in self.sets[a1.dom]:
                if f2(f1(x)) != f3(x):
                    raise ValueError(
                        f"Axiome violé sur {a1.value} ; {a2.value} == {a3.value} "
                        f"pour x={x} : {f2(f1(x))} != {f3(x)}"
                    )

    def _validate_cones(self):
        for cone in self.sketch.cones:
            idx_objs = tuple(cone.base.dom.objects)
            if not idx_objs:
                # Cône vide (objet terminal 1) : doit être un singleton
                if len(self.sets[cone.summit]) != 1:
                    raise ValueError(f"Cône terminal violé sur {cone.summit} : cardinal != 1")
                continue

            # Vérifier la commutativité des projections sur l'échantillon
            for u in cone.base.dom.arrows:
                pi = self.funcs[cone.projections[u.dom]]
                pj = self.funcs[cone.projections[u.cod]]
                fu = self.funcs[cone.base.arr_map[u]]
                for s in self.sets[cone.summit]:
                    if fu(pi(s)) != pj(s):
                        raise ValueError(f"Projection non-commutative sur {u} pour {s}")

    def _validate_cocones(self):
        """Vérifie que chaque cocône est une colimite inductive sur l'échantillon."""
        for cocone in self.sketch.cocones:
            idx_objs = tuple(cocone.base.dom.objects)
            parent: dict[tuple[Object, Any], tuple[Object, Any]] = {}

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def union(x, y):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[rx] = ry

            for o in idx_objs:
                for el in self.sets[cocone.base.obj_map[o]]:
                    parent[(o, el)] = (o, el)

            for u in cocone.base.dom.arrows:
                fu = self.funcs[cocone.base.arr_map[u]]
                for el in self.sets[cocone.base.obj_map[u.dom]]:
                    target = fu(el)
                    if (u.cod, target) in parent:
                        union((u.dom, el), (u.cod, target))

            num_classes = sum(1 for k, v in parent.items() if k == v)
            summit_el = set(self.sets[cocone.summit])
            if len(summit_el) != num_classes:
                raise ValueError(
                    f"Cocône non-colimite sur {cocone.summit} : {len(summit_el)} != {num_classes}"
                )

            images_by_root: dict[tuple[Object, Any], Any] = {}
            for o in idx_objs:
                q = self.funcs[cocone.injections[o]]
                for el in self.sets[cocone.base.obj_map[o]]:
                    root = find((o, el))
                    val = q(el)
                    if root in images_by_root and images_by_root[root] != val:
                        raise ValueError(f"Cocône non-commutatif sur {cocone.summit}")
                    images_by_root[root] = val

            if set(images_by_root.values()) != summit_el:
                raise ValueError(f"Cocône non-surjectif sur {cocone.summit}")

    @classmethod
    def from_generators(
        cls,
        sketch: Sketch,
        base_sets: dict[Object, Iterable[Any] | Callable[[], Iterable[Any]]],
        base_funcs: dict[Arrow, Callable[[Any], Any]],
        sample_size: int = 25,
    ) -> LazySetModel:
        """
        Construit un LazySetModel en déduisant automatiquement :
        1. Les ensembles sommets des cônes limites (ex: 1, M2 = M x M, M3 = M x M x M).
        2. Les projections et flèches médiatrices universelles via les équations de l'esquisse.
        """
        sets: dict[Object, Any] = dict(base_sets)
        funcs: dict[Arrow, Callable[[Any], Any]] = dict(base_funcs)

        for o in sketch.objects:
            funcs.setdefault(identity(o), lambda x: x)

        # 1. Résoudre les sommets des cônes discrets (produits et objet terminal)
        for cone in sketch.cones:
            if cone.summit in sets:
                continue
            idx_objs = tuple(cone.base.dom.objects)
            if not idx_objs:
                sets[cone.summit] = ("*",)
                for idx, o in enumerate(idx_objs):
                    funcs[cone.projections[o]] = lambda tup, i=idx: tup[i]
                continue

            # Produit cartésien paresseux des facteurs échantillonnés
            factors = []
            for o in idx_objs:
                target_o = cone.base.obj_map[o]
                raw = sets[target_o]() if callable(sets[target_o]) else sets[target_o]
                factors.append(tuple(islice(raw, sample_size)))

            import itertools
            sets[cone.summit] = lambda facs=factors: itertools.product(*facs)
            for idx, o in enumerate(idx_objs):
                funcs[cone.projections[o]] = lambda tup, i=idx: tup[i]

        # 2. Résoudre les flèches manquantes par point fixe (compositions et médiatrices de cônes)
        by_val = {a.value: a for a in sketch.arrows}
        changed = True
        while changed:
            changed = False
            # 2a. Flèches composées "f;g" dont tous les morceaux sont connus
            for arr in sketch.arrows:
                if arr not in funcs and ";" in str(arr.value):
                    parts = str(arr.value).split(";")
                    if all(by_val[p] in funcs for p in parts):
                        def make_chain(ps):
                            def chain(x):
                                for p in ps:
                                    x = funcs[by_val[p]](x)
                                return x
                            return chain
                        funcs[arr] = make_chain(parts)
                        changed = True

            # 2b. Flèches médiatrices atomiques u : X -> Summit dont chaque projection (u ; p_i) est connue
            for cone in sketch.cones:
                idx_objs = tuple(cone.base.dom.objects)
                for arr in sketch.arrows:
                    if arr not in funcs and ";" not in str(arr.value) and arr.cod == cone.summit:
                        if not idx_objs:
                            funcs[arr] = lambda _: "*"
                            changed = True
                            continue
                        comp_arrows = [sketch.compose(arr, cone.projections[o]) for o in idx_objs]
                        if all(ca in funcs for ca in comp_arrows):
                            def make_mediator(cas):
                                def med(x):
                                    return tuple(funcs[ca](x) for ca in cas)
                                return med
                            funcs[arr] = make_mediator(comp_arrows)
                            changed = True


        missing = [a for a in sketch.arrows if a not in funcs]
        if missing:
            raise ValueError(f"Impossible de déduire automatiquement les flèches : {missing}")

        return cls(sketch=sketch, sets=sets, funcs=funcs, sample_size=sample_size)



@dataclass(frozen=True, slots=True)
class SetModelMorphism:
    """
    Morphisme alpha : M => N dans la catégorie Mod(S, Set).
    Supporte la composition (beta @ alpha) et l'identité (SetModelMorphism.identity(M)).
    """
    dom: SetModel | LazySetModel
    cod: SetModel | LazySetModel
    components: dict[Object, Callable[[Any], Any] | dict[Any, Any]]

    def __post_init__(self):
        if self.dom.sketch.objects != self.cod.sketch.objects or self.dom.sketch.arrows != self.cod.sketch.arrows:
            raise ValueError("Les modèles doivent partager la même esquisse.")

        sketch = self.dom.sketch
        norm_comp: dict[Object, Callable[[Any], Any]] = {}
        for o in sketch.objects:
            c = self.components.get(o)
            if c is None:
                raise ValueError(f"Composante manquante sur {o}")
            norm_comp[o] = c if callable(c) else (lambda x, d=c: d[x])

        object.__setattr__(self, "components", norm_comp)

        # Validation de la naturalité : N(f)(alpha_A(x)) == alpha_B(M(f)(x))
        for f in sketch.arrows:
            alpha_dom = norm_comp[f.dom]
            alpha_cod = norm_comp[f.cod]
            m_f = self.dom.funcs[f] if callable(self.dom.funcs[f]) else (lambda x, d=self.dom.funcs[f]: d[x])
            n_f = self.cod.funcs[f] if callable(self.cod.funcs[f]) else (lambda x, d=self.cod.funcs[f]: d[x])

            for x in self.dom.sets[f.dom]:
                if n_f(alpha_dom(x)) != alpha_cod(m_f(x)):
                    raise ValueError(f"Naturalité violée sur {f} pour x={x}")

    @staticmethod
    def identity(model: SetModel | LazySetModel) -> SetModelMorphism:
        return SetModelMorphism(
            dom=model,
            cod=model,
            components={o: (lambda x: x) for o in model.sketch.objects},
        )

    def __matmul__(self, other: SetModelMorphism) -> SetModelMorphism:
        """Composition catégorique : (self @ other)(x) = self(other(x))."""
        if not isinstance(other, SetModelMorphism):
            return NotImplemented
        if other.cod is not self.dom:
            raise ValueError("Morphismes non composables : cod(other) != dom(self)")

        composed = {
            o: (lambda x, f=other.components[o], g=self.components[o]: g(f(x)))
            for o in self.dom.sketch.objects
        }
        return SetModelMorphism(dom=other.dom, cod=self.cod, components=composed)



if __name__ == "__main__":
    # 1. Objets : 1 (terminal), M (porteur), M2 (M x M), M3 (M x M x M)
    O_1, O_M, O_M2, O_M3 = Object("1"), Object("M"), Object("M2"), Object("M3")
    id_1, id_M, id_M2, id_M3 = identity(O_1), identity(O_M), identity(O_M2), identity(O_M3)

    # Générateurs principaux
    e = Arrow(O_1, "e", O_M)
    m = Arrow(O_M2, "m", O_M)
    t_M = Arrow(O_M, "!", O_1)

    # Projections de M2 = M x M et M3 = M x M x M
    p1, p2 = Arrow(O_M2, "p1", O_M), Arrow(O_M2, "p2", O_M)
    q1, q2, q3 = Arrow(O_M3, "q1", O_M), Arrow(O_M3, "q2", O_M), Arrow(O_M3, "q3", O_M)

    # Flèches médiatrices pour les axiomes :
    u_left = Arrow(O_M, "<e!, id>", O_M2)       # x -> (0, x)
    u_right = Arrow(O_M, "<id, e!>", O_M2)      # x -> (x, 0)
    assoc_l = Arrow(O_M3, "<m x id>", O_M2)     # (x, y, z) -> (m(x, y), z)
    assoc_r = Arrow(O_M3, "<id x m>", O_M2)     # (x, y, z) -> (x, m(y, z))

    generators = {e, m, t_M, p1, p2, q1, q2, q3, u_left, u_right, assoc_l, assoc_r}

    # Équations complètes (incluant les projections de assoc_l et assoc_r pour la déduction universelle)
    equations = [
        # Unité à gauche : m(e, x) = x
        ((u_left, p1), (t_M, e)),
        ((u_left, p2), (id_M,)),
        ((u_left, m), (id_M,)),
        # Unité à droite : m(x, e) = x
        ((u_right, p1), (id_M,)),
        ((u_right, p2), (t_M, e)),
        ((u_right, m), (id_M,)),
        # Associativité : m(m(x, y), z) = m(x, m(y, z))
        ((assoc_l, m), (assoc_r, m)),
    ]


    objs, arrows, pairs, auto_comp = GraphBuilder(
        objects={O_1, O_M, O_M2, O_M3},
        generators=generators,
        equations=equations,
        max_depth=2,
    ).build()

    sketch = Sketch(objs, arrows, pairs, composition=auto_comp)

    # Ajout des 3 cônes limites : 1 (terminal), M2 (produit binaire), M3 (produit ternaire)
    I1, I2, I3 = Object("i1"), Object("i2"), Object("i3")
    disc_2 = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    disc_3 = CompositiveGraph({I1, I2, I3}, {identity(I1), identity(I2), identity(I3)})

    cone_term = Cone(O_1, Functor(CompositiveGraph(), sketch, {}, {}), {})
    cone_m2 = Cone(
        O_M2,
        Functor(disc_2, sketch, {I1: O_M, I2: O_M}, {identity(I1): id_M, identity(I2): id_M}),
        {I1: p1, I2: p2},
    )
    cone_m3 = Cone(
        O_M3,
        Functor(disc_3, sketch, {I1: O_M, I2: O_M, I3: O_M}, {identity(I1): id_M, identity(I2): id_M, identity(I3): id_M}),
        {I1: q1, I2: q2, I3: q3},
    )
    sketch.cones = (cone_term, cone_m2, cone_m3)

    # =================================================================
    # METTEZ LE BLOC ICI (remplace l'ancien export et make_infinite_additive_monoid)
    # =================================================================
    def inf_nats(step: int = 1):
        n = 0
        while True:
            yield n
            n += step

    # 1. Déclaration minimale : uniquement M, e et m (plus assoc_l/assoc_r) !
    N_monoid = LazySetModel.from_generators(
        sketch=sketch,
        base_sets={O_M: lambda: inf_nats(1)},
        base_funcs={
            e: lambda _: 0,
            m: lambda xy: xy[0] + xy[1],
            assoc_l: lambda xyz: (xyz[0] + xyz[1], xyz[2]),
            assoc_r: lambda xyz: (xyz[0], xyz[1] + xyz[2]),
        },
        sample_size=15,
    )
    print("Modèle (N, +) déduit automatiquement depuis (N, 0, +) !")

    # Même chose pour 2N et 4N en une seule ligne chacun :
    Even_monoid = LazySetModel.from_generators(
        sketch=sketch,
        base_sets={O_M: lambda: inf_nats(2)},
        base_funcs={
            e: lambda _: 0,
            m: lambda xy: xy[0] + xy[1],
            assoc_l: lambda xyz: (xyz[0] + xyz[1], xyz[2]),
            assoc_r: lambda xyz: (xyz[0], xyz[1] + xyz[2]),
        },
        sample_size=15,
    )
    FourN_monoid = LazySetModel.from_generators(
        sketch=sketch,
        base_sets={O_M: lambda: inf_nats(4)},
        base_funcs={
            e: lambda _: 0,
            m: lambda xy: xy[0] + xy[1],
            assoc_l: lambda xyz: (xyz[0] + xyz[1], xyz[2]),
            assoc_r: lambda xyz: (xyz[0], xyz[1] + xyz[2]),
        },
        sample_size=15,
    )

    # 2. Export visuel HTML autonome
    html_file = sketch.save_html("monoid_sketch.html")
    print(f"Graphe interactif sauvegardé dans : {html_file}")

    f_times2 = SetModelMorphism(
        dom=N_monoid,
        cod=Even_monoid,
        components={
            O_1: lambda x: x,
            O_M: lambda x: 2 * x,
            O_M2: lambda xy: (2 * xy[0], 2 * xy[1]),
            O_M3: lambda xyz: (2 * xyz[0], 2 * xyz[1], 2 * xyz[2]),
        },
    )
    g_times2 = SetModelMorphism(
        dom=Even_monoid,
        cod=FourN_monoid,
        components={
            O_1: lambda x: x,
            O_M: lambda x: 2 * x,
            O_M2: lambda xy: (2 * xy[0], 2 * xy[1]),
            O_M3: lambda xyz: (2 * xyz[0], 2 * xyz[1], 2 * xyz[2]),
        },
    )

    h_times4 = g_times2 @ f_times2
    id_N = SetModelMorphism.identity(N_monoid)
    assert h_times4.components[O_M](7) == 28
    assert (h_times4 @ id_N).components[O_M](7) == 28
    print("Composition de morphismes (g @ f) et identité validées : 7 ->", h_times4.components[O_M](7))

    # 5. Test de rejet d'un NON-MONOÏDE : (Z, -, 0) (la soustraction n'est ni associative ni unitaire à gauche)
    print("\n=== TEST DE REJET D'UN NON-MONOÏDE : (Z, -, 0) ===")
    try:
        sub_base = {
            id_1: lambda x: x, id_M: lambda x: x, id_M2: lambda xy: xy, id_M3: lambda xyz: xyz,
            e: lambda _: 0,
            m: lambda xy: xy[0] - xy[1],  # Soustraction !
            t_M: lambda _: "*",
            p1: lambda xy: xy[0], p2: lambda xy: xy[1],
            q1: lambda xyz: xyz[0], q2: lambda xyz: xyz[1], q3: lambda xyz: xyz[2],
            u_left: lambda x: (0, x), u_right: lambda x: (x, 0),
            assoc_l: lambda xyz: (xyz[0] - xyz[1], xyz[2]),
            assoc_r: lambda xyz: (xyz[0], xyz[1] - xyz[2]),
        }
        by_val_sub = {g.value: fn for g, fn in sub_base.items()}
        full_sub = dict(sub_base)
        for arr in sketch.arrows:
            if arr not in full_sub:
                parts = arr.value.split(";")
                full_sub[arr] = lambda x, ps=parts: (lambda v: [v := by_val_sub[p](v) for p in ps][-1])(x)

        LazySetModel(
            sketch=sketch,
            sets={
                O_1: ("*",),
                O_M: range(-5, 6),
                O_M2: [(a, b) for a in range(-3, 4) for b in range(-3, 4)],
                O_M3: [(a, b, c) for a in range(-2, 3) for b in range(-2, 3) for c in range(-2, 3)],
            },
            funcs=full_sub,
        )
    except ValueError as err:
        print(f"Rejet réussi comme prévu -> {err}")
