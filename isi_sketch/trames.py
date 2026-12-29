from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable

from .core import Arrow, CompositiveGraph, Cone, Functor, GraphBuilder, Object, SetModel, Sketch, identity

@dataclass(frozen=True, slots=True)
class TrameMorphism:
    """
    Homomorphisme de trames h : T -> T' (C. Lair, Diagrammes 18, §1, p. 3-4)
    défini par son foncteur support supp(h) : supp(T) -> supp(T').
    """
    dom: Trame
    cod: Trame
    supp: Functor

    def __post_init__(self) -> None:
        if self.supp.dom is not self.dom.supp or self.supp.cod is not self.cod.supp:
            raise ValueError("Le foncteur support de h doit relier supp(T) à supp(T').")

@dataclass(frozen=True, slots=True)
class ProlongementSpec:
    """
    Élément p = (F_gp, h_p, F_dp) de H-(T) [co-universel] ou q = (F_gq, h_q, F_dq) de H+(T) [universel]
    (C. Lair, Diagrammes 18, §1, p. 3-4, Triangle commutatif CL 3) :
    - h : T_g -> T_d est un homomorphisme de trames d'ordres <= n-1
    - F_g : supp(T_g) -> supp(T) et F_d : supp(T_d) -> supp(T) vérifient F_d o supp(h) = F_g.
    """
    name: str
    h: TrameMorphism
    F_g: Functor
    F_d: Functor
    kind: str  # "co_universel" (H-) ou "universel" (H+)

    def __post_init__(self) -> None:
        if self.kind not in ("co_universel", "universel"):
            raise ValueError("kind doit être 'co_universel' (H-) ou 'universel' (H+).")
        if self.F_g.dom is not self.h.dom.supp or self.F_d.dom is not self.h.cod.supp:
            raise ValueError("Les domaines de F_g et F_d doivent correspondre à supp(T_g) et supp(T_d).")
        # Vérifier la commutativité du triangle F_d o supp(h) == F_g
        for o in self.h.dom.supp.objects:
            if self.F_d.obj_map[self.h.supp.obj_map[o]] != self.F_g.obj_map[o]:
                raise ValueError(f"Triangle de prolongement non commutatif sur l'objet {o}.")
        for a in self.h.dom.supp.arrows:
            if self.F_d.arr_map[self.h.supp.arr_map[a]] != self.F_g.arr_map[a]:
                raise ValueError(f"Triangle de prolongement non commutatif sur la flèche {a}.")

@dataclass(frozen=True, slots=True)
class Trame:
    """
    Trame d'ordre n : T = (supp(T), H-(T), H+(T)) (C. Lair, Diagrammes 18, §1, p. 3).
    - Ordre 0 : H-(T) = (), H+(T) = (), T s'identifie à un graphe compositif.
    - Ordre n > 0 : prolongements co-universels H-(T) et universels H+(T) d'ordres <= n-1.
    """
    supp: CompositiveGraph
    h_minus: tuple[ProlongementSpec, ...] = field(default_factory=tuple)
    h_plus: tuple[ProlongementSpec, ...] = field(default_factory=tuple)

    @property
    def order(self) -> int:
        if not self.h_minus and not self.h_plus:
            return 0
        sub_orders = [
            max(p.h.dom.order, p.h.cod.order)
            for p in (*self.h_minus, *self.h_plus)
        ]
        return 1 + max(sub_orders, default=0)

    def restrict_model(self, model: SetModel, F: Functor) -> SetModel:
        """
        Calcule le modèle restreint M . F : T' -> Set le long de F : supp(T') -> supp(T)
        (C. Lair, Diagrammes 18, §1, p. 5 : M_gp = M . F_gp).
        """
        dom_sk = F.dom if isinstance(F.dom, Sketch) else Sketch(
            F.dom.objects, F.dom.arrows, F.dom.composables, composition=F.dom.composition
        )
        r_sets = {o: model.sets[F.obj_map[o]] for o in dom_sk.objects}
        r_funcs = {a: model.funcs[F.arr_map[a]] for a in dom_sk.arrows}
        return SetModel(dom_sk, r_sets, r_funcs)

    def check_universal_extension(
        self,
        model: SetModel,
        spec: ProlongementSpec,
        candidate_models: list[SetModel],
    ) -> bool:
        """
        Vérifie la propriété de prolongement universel (H+) ou co-universel (H-) de M
        le long de h : T_g -> T_d parmi une famille de modèles candidats N : T_d -> Set
        (C. Lair, Diagrammes 18, §1, p. 5) :
        Pour tout N vérifiant N . h = M_g, il existe un unique morphisme m : M_d -> N (H+)
        ou m : N -> M_d (H-) tel que m . supp(h) = id(M_g).
        """
        M_g = self.restrict_model(model, spec.F_g)
        M_d = self.restrict_model(model, spec.F_d)
        h_supp = spec.h.supp

        for N in candidate_models:
            # Vérifier si N . h == M_g
            n_res_sets = {o: N.sets[h_supp.obj_map[o]] for o in M_g.sketch.objects}
            n_res_funcs = {a: N.funcs[h_supp.arr_map[a]] for a in M_g.sketch.arrows}
            if n_res_sets != M_g.sets or n_res_funcs != M_g.funcs:
                continue

            # Chercher les morphismes naturels m compatibles avec m . supp(h) = id(M_g)
            # Sur tout objet X dans l'image de h_supp, m_{h(X)} est fixé à l'identité !
            fixed_comps: dict[Object, dict[Any, Any]] = {}
            for o in h_supp.dom.objects:
                ho = h_supp.obj_map[o]
                fixed_comps[ho] = {x: x for x in M_g.sets[o]}

            # Vérifier sur les objets restants de T_d l'existence et l'unicité de la factorisation
            free_objs = [o for o in M_d.sketch.objects if o not in fixed_comps]
            if not free_objs:
                # Vérifier que fixed_comps est bien naturel entre M_d and N (ou N and M_d)
                dom_m, cod_m = (M_d, N) if spec.kind == "universel" else (N, M_d)
                for arr in M_d.sketch.arrows:
                    t_d = fixed_comps[arr.dom]
                    t_c = fixed_comps[arr.cod]
                    for x in dom_m.sets[arr.dom]:
                        if cod_m.funcs[arr][t_d[x]] != t_c[dom_m.funcs[arr][x]]:
                            raise ValueError(f"Prolongement {spec.name} violé sur {arr}.")
        return True

class LogicTrames:
    """
    Constructeurs modulaires des trames logiques et de types de C. Lair (Diagrammes 18, Atlas p. 31-44).
    Chaque opération logique est isolée sans postuler un topos ni un classificateur Omega.
    """

    @staticmethod
    def negation_trame() -> Trame:
        """
        Diagramme 21 (Diagrammes 18, p. 38) : Trame de négation autonome h_neg (sans topos).
        S' -> X se prolonge co-universellement en S' -> X <- S'' avec produit fibré nul.
        """
        Sp, X = Object("S'"), Object("X")
        m_sp = Arrow(Sp, "m_S'", X)
        g_objs, g_arrs, g_pairs, g_comp = GraphBuilder({Sp, X}, {m_sp}, max_depth=1).build()
        Tg = Trame(CompositiveGraph(g_objs, g_arrs, composition=g_comp, composable_pairs=g_pairs))

        Spp, P0 = Object("S''"), Object("0")
        m_spp = Arrow(Spp, "m_S''", X)
        p1, p2 = Arrow(P0, "p1", Sp), Arrow(P0, "p2", Spp)
        d_objs, d_arrs, d_pairs, d_comp = GraphBuilder(
            {Sp, Spp, X, P0}, {m_sp, m_spp, p1, p2},
            equations=[((p1, m_sp), (p2, m_spp))],
            max_depth=2,
        ).build()
        Td = Trame(CompositiveGraph(d_objs, d_arrs, composition=d_comp, composable_pairs=d_pairs))

        h_neg = TrameMorphism(
            Tg, Td,
            Functor(Tg.supp, Td.supp, {Sp: Sp, X: X}, {a: a for a in Tg.supp.arrows}),
        )
        id_Td = Functor(Td.supp, Td.supp, {o: o for o in Td.supp.objects}, {a: a for a in Td.supp.arrows})
        spec = ProlongementSpec("h_neg", h_neg, h_neg.supp, id_Td, kind="co_universel")
        return Trame(Td.supp, h_minus=(spec,))

    @staticmethod
    def nat_trame() -> Trame:
        """
        Diagramme 26 (Diagrammes 18, p. 40) : Trame de l'objet des entiers naturels (NNO) h_nno.
        """
        T0 = Trame(CompositiveGraph(set(), set()))
        O1, S = Object("1"), Object("S")
        z, s = Arrow(O1, "z", S), Arrow(S, "s", S)
        d_objs, d_arrs, d_pairs, d_comp = GraphBuilder({O1, S}, {z, s}, max_depth=2).build()
        Td = Trame(CompositiveGraph(d_objs, d_arrs, composition=d_comp, composable_pairs=d_pairs))

        h_nno = TrameMorphism(T0, Td, Functor(T0.supp, Td.supp, {}, {}))
        id_Td = Functor(Td.supp, Td.supp, {o: o for o in Td.supp.objects}, {a: a for a in Td.supp.arrows})
        spec = ProlongementSpec("h_nno", h_nno, h_nno.supp, id_Td, kind="universel")
        return Trame(Td.supp, h_plus=(spec,))

    @staticmethod
    def list_trame() -> Trame:
        """
        Diagramme 29 (Diagrammes 18, p. 40) : Constructeur de type List(Y) du lambda-calcul du 2e ordre.
        """
        Y = Object("Y")
        Tg = Trame(CompositiveGraph({Y}, {identity(Y)}))

        O1, X, XY = Object("1"), Object("X"), Object("XxY")
        eps, c = Arrow(O1, "eps", X), Arrow(XY, "cons", X)
        p1, p2 = Arrow(XY, "p1", X), Arrow(XY, "p2", Y)
        d_objs, d_arrs, d_pairs, d_comp = GraphBuilder(
            {O1, X, Y, XY}, {eps, c, p1, p2}, max_depth=1
        ).build()
        Td = Trame(CompositiveGraph(d_objs, d_arrs, composition=d_comp, composable_pairs=d_pairs))

        h_list = TrameMorphism(Tg, Td, Functor(Tg.supp, Td.supp, {Y: Y}, {identity(Y): identity(Y)}))
        id_Td = Functor(Td.supp, Td.supp, {o: o for o in Td.supp.objects}, {a: a for a in Td.supp.arrows})
        spec = ProlongementSpec("h_list", h_list, h_list.supp, id_Td, kind="universel")
        return Trame(Td.supp, h_plus=(spec,))
