from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from .core import Arrow, CompositiveGraph, Functor, GraphBuilder, Object, SetModel, Sketch, identity

@dataclass(frozen=True, slots=True)
class TrameMorphism:
    """Homomorphisme de trames h : T -> T' (C. Lair, Diagrammes 18, §1, p. 3-4)."""
    dom: Trame
    cod: Trame
    supp: Functor

    def __post_init__(self) -> None:
        if self.supp.dom is not self.dom.supp or self.supp.cod is not self.cod.supp:
            raise ValueError("Le foncteur support de h doit relier supp(T) à supp(T').")

@dataclass(frozen=True, slots=True)
class ProlongementSpec:
    """Élément de H-(T) [co-universel] ou H+(T) [universel] (C. Lair, Diagrammes 18, p. 3-4)."""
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
        for o in self.h.dom.supp.objects:
            if self.F_d.obj_map[self.h.supp.obj_map[o]] != self.F_g.obj_map[o]:
                raise ValueError(f"Triangle de prolongement non commutatif sur {o}.")
        for a in self.h.dom.supp.arrows:
            if self.F_d.arr_map[self.h.supp.arr_map[a]] != self.F_g.arr_map[a]:
                raise ValueError(f"Triangle de prolongement non commutatif sur {a}.")

@dataclass(frozen=True, slots=True)
class Trame:
    """Trame d'ordre n : T = (supp(T), H-(T), H+(T)) (C. Lair, Diagrammes 18, §1, p. 3)."""
    supp: CompositiveGraph
    h_minus: tuple[ProlongementSpec, ...] = field(default_factory=tuple)
    h_plus: tuple[ProlongementSpec, ...] = field(default_factory=tuple)

    @property
    def order(self) -> int:
        if not self.h_minus and not self.h_plus:
            return 0
        sub_orders = [max(p.h.dom.order, p.h.cod.order) for p in (*self.h_minus, *self.h_plus)]
        return 1 + max(sub_orders, default=0)

    def restrict_model(self, model: SetModel, F: Functor) -> SetModel:
        dom_sk = F.dom if isinstance(F.dom, Sketch) else Sketch(
            F.dom.objects, F.dom.arrows, F.dom.composables, composition=F.dom.composition
        )
        return SetModel(
            dom_sk,
            {o: model.sets[F.obj_map[o]] for o in dom_sk.objects},
            {a: model.funcs[F.arr_map[a]] for a in dom_sk.arrows},
        )

@dataclass(frozen=True, slots=True)
class TrameSystem:
    """
    Système de trames Sigma = (Sigma-, Sigma+) et sa clôture héréditaire [Sigma]
    (C. Lair, Diagrammes 18, §3, p. 13).
    """
    sigma_minus: frozenset[TrameMorphism] = field(default_factory=frozenset)
    sigma_plus: frozenset[TrameMorphism] = field(default_factory=frozenset)

    def hereditary_closure(self) -> TrameSystem:
        """
        Engendre le plus petit système héréditaire [Sigma] contenant Sigma :
        pour tout h : T -> T' dans Sigma- U Sigma+ et tout r dans H-(T') [resp. H+(T')],
        h_r : T_gr -> T_dr est ajouté à Sigma- [resp. Sigma+].
        """
        s_minus = set(self.sigma_minus)
        s_plus = set(self.sigma_plus)
        changed = True
        while changed:
            changed = False
            for h in list(s_minus | s_plus):
                for p in h.cod.h_minus:
                    if p.h not in s_minus:
                        s_minus.add(p.h)
                        changed = True
                for q in h.cod.h_plus:
                    if q.h not in s_plus:
                        s_plus.add(q.h)
                        changed = True
        return TrameSystem(frozenset(s_minus), frozenset(s_plus))

class LogicTrames:
    """
    Atlas complet des trames logiques et de types de C. Lair (Diagrammes 18, p. 37-42).
    Chaque construction logique est définie indépendamment sans postuler un topos.
    """

    @staticmethod
    def _wrap_inclusion(Tg: Trame, Td: Trame, name: str, kind: str) -> Trame:
        h = TrameMorphism(
            Tg, Td,
            Functor(Tg.supp, Td.supp, {o: o for o in Tg.supp.objects}, {a: a for a in Tg.supp.arrows}),
        )
        id_Td = Functor(Td.supp, Td.supp, {o: o for o in Td.supp.objects}, {a: a for a in Td.supp.arrows})
        spec = ProlongementSpec(name, h, h.supp, id_Td, kind=kind)
        return Trame(Td.supp, h_minus=(spec,)) if kind == "co_universel" else Trame(Td.supp, h_plus=(spec,))

    @classmethod
    def conjunction_trame(cls) -> Trame:
        """Diagramme 17 (p. 37) : Conjonction h_et (co-universel, H-) des sous-objets S1, S2 de X."""
        S1, S2, X = Object("S1"), Object("S2"), Object("X")
        m1, m2 = Arrow(S1, "m1", X), Arrow(S2, "m2", X)
        g_o, g_a, g_p, g_c = GraphBuilder({S1, S2, X}, {m1, m2}, max_depth=1).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Sp = Object("S'")
        j1, j2 = Arrow(Sp, "j1", S1), Arrow(Sp, "j2", S2)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {S1, S2, Sp, X}, {m1, m2, j1, j2}, equations=[((j1, m1), (j2, m2))], max_depth=2
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_et", "co_universel")

    @classmethod
    def disjunction_trame(cls) -> Trame:
        """Diagramme 18 (p. 37) : Disjonction h_ou (universel, H+) des sous-objets S1, S2 de X."""
        S1, S2, X = Object("S1"), Object("S2"), Object("X")
        m1, m2 = Arrow(S1, "m1", X), Arrow(S2, "m2", X)
        g_o, g_a, g_p, g_c = GraphBuilder({S1, S2, X}, {m1, m2}, max_depth=1).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Sp = Object("S'")
        i1, i2, m_sp = Arrow(S1, "i1", Sp), Arrow(S2, "i2", Sp), Arrow(Sp, "m'", X)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {S1, S2, Sp, X}, {m1, m2, i1, i2, m_sp},
            equations=[((i1, m_sp), (m1,)), ((i2, m_sp), (m2,))],
            max_depth=2,
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_ou", "universel")

    @classmethod
    def existential_trame(cls) -> Trame:
        """Diagramme 19 (p. 38) : Quantification existentielle h_exist (universel, H+)."""
        Sp, XY, X, Y = Object("S'"), Object("XxY"), Object("X"), Object("Y")
        m_sp, p1, p2 = Arrow(Sp, "m'", XY), Arrow(XY, "p1", X), Arrow(XY, "p2", Y)
        g_o, g_a, g_p, g_c = GraphBuilder({Sp, XY, X, Y}, {m_sp, p1, p2}, max_depth=2).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Spp = Object("S''")
        q_ex, m_spp = Arrow(Sp, "q_ex", Spp), Arrow(Spp, "m''", X)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {Sp, Spp, XY, X, Y}, {m_sp, p1, p2, q_ex, m_spp},
            equations=[((m_sp, p1), (q_ex, m_spp))],
            max_depth=2,
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_exist", "universel")

    @classmethod
    def universal_trame(cls) -> Trame:
        """Diagramme 20 (p. 38) : Quantification universelle h_univ (co-universel, H-)."""
        Sp, XY, X, Y = Object("S'"), Object("XxY"), Object("X"), Object("Y")
        m_sp, p1, p2 = Arrow(Sp, "m'", XY), Arrow(XY, "p1", X), Arrow(XY, "p2", Y)
        g_o, g_a, g_p, g_c = GraphBuilder({Sp, XY, X, Y}, {m_sp, p1, p2}, max_depth=2).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Spp, SppY = Object("S''"), Object("S''xY")
        m_spp = Arrow(Spp, "m''", X)
        j_univ = Arrow(SppY, "j_univ", Sp)
        q1, q2 = Arrow(SppY, "q1", Spp), Arrow(SppY, "q2", Y)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {Sp, Spp, SppY, XY, X, Y}, {m_sp, p1, p2, m_spp, j_univ, q1, q2},
            equations=[((j_univ, m_sp, p1), (q1, m_spp)), ((j_univ, m_sp, p2), (q2,))],
            max_depth=3,
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_univ", "co_universel")

    @classmethod
    def negation_trame(cls) -> Trame:
        """Diagramme 21 (p. 38) : Négation autonome h_neg (co-universel, H-, sans topos)."""
        Sp, X = Object("S'"), Object("X")
        m_sp = Arrow(Sp, "m_S'", X)
        g_o, g_a, g_p, g_c = GraphBuilder({Sp, X}, {m_sp}, max_depth=1).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Spp, P0 = Object("S''"), Object("0")
        m_spp = Arrow(Spp, "m_S''", X)
        p1, p2 = Arrow(P0, "p1", Sp), Arrow(P0, "p2", Spp)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {Sp, Spp, X, P0}, {m_sp, m_spp, p1, p2},
            equations=[((p1, m_sp), (p2, m_spp))],
            max_depth=2,
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_neg", "co_universel")

    @classmethod
    def image_trame(cls) -> Trame:
        """Diagramme 22 (p. 39) : Image d'une flèche h_im (universel, H+)."""
        S, Sp = Object("S"), Object("S'")
        s = Arrow(S, "s", Sp)
        g_o, g_a, g_p, g_c = GraphBuilder({S, Sp}, {s}, max_depth=1).build()
        Tg = Trame(CompositiveGraph(g_o, g_a, composition=g_c, composable_pairs=g_p))

        Im = Object("Im(s)")
        e_im, m_im = Arrow(S, "e_im", Im), Arrow(Im, "m_im", Sp)
        d_o, d_a, d_p, d_c = GraphBuilder(
            {S, Sp, Im}, {s, e_im, m_im}, equations=[((e_im, m_im), (s,))], max_depth=2
        ).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_im", "universel")

    @classmethod
    def nat_trame(cls) -> Trame:
        """Diagramme 26 (p. 40) : Objet des entiers naturels h_nno (universel, H+)."""
        T0 = Trame(CompositiveGraph(set(), set()))
        O1, S = Object("1"), Object("S")
        z, s = Arrow(O1, "z", S), Arrow(S, "s", S)
        d_o, d_a, d_p, d_c = GraphBuilder({O1, S}, {z, s}, max_depth=2).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(T0, Td, "h_nno", "universel")

    @classmethod
    def bool_trame(cls) -> Trame:
        """Diagramme 28 (p. 40) : Type Bool = 1 + 1 h_bool (universel, H+)."""
        T0 = Trame(CompositiveGraph(set(), set()))
        O1, X = Object("1"), Object("X")
        v, f = Arrow(O1, "v", X), Arrow(O1, "f", X)
        d_o, d_a, d_p, d_c = GraphBuilder({O1, X}, {v, f}, max_depth=1).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(T0, Td, "h_bool", "universel")

    @classmethod
    def list_trame(cls) -> Trame:
        """Diagramme 29 (p. 40) : Constructeur inductif List(Y) h_list (universel, H+)."""
        Y = Object("Y")
        Tg = Trame(CompositiveGraph({Y}, {identity(Y)}))
        O1, X, XY = Object("1"), Object("X"), Object("XxY")
        eps, c = Arrow(O1, "eps", X), Arrow(XY, "cons", X)
        p1, p2 = Arrow(XY, "p1", X), Arrow(XY, "p2", Y)
        d_o, d_a, d_p, d_c = GraphBuilder({O1, X, Y, XY}, {eps, c, p1, p2}, max_depth=1).build()
        Td = Trame(CompositiveGraph(d_o, d_a, composition=d_c, composable_pairs=d_p))
        return cls._wrap_inclusion(Tg, Td, "h_list", "universel")

class TrameSemantics:
    """
    Sémantique catégorique effective d'un système de trames dans Ens (C. Lair, Diagrammes 18, §3–4, p. 13-22).
    Calcule concrètement les prolongements co-universels a_h(M) et universels b_h(M).
    """

    @staticmethod
    def eval_negation(universe_X: tuple[Any, ...], subset_S: tuple[Any, ...]) -> tuple[Any, ...]:
        """Prolongement co-universel h_neg (Diag. 21, p. 38) : complémentaire S'' = X \\ S'."""
        s_set = set(subset_S)
        return tuple(x for x in universe_X if x not in s_set)

    @staticmethod
    def eval_conjunction(s1: tuple[Any, ...], s2: tuple[Any, ...]) -> tuple[Any, ...]:
        """Prolongement co-universel h_et (Diag. 17, p. 37) : intersection S' = S1 n S2."""
        s2_set = set(s2)
        return tuple(x for x in s1 if x in s2_set)

    @staticmethod
    def eval_disjunction(s1: tuple[Any, ...], s2: tuple[Any, ...]) -> tuple[Any, ...]:
        """Prolongement universel h_ou (Diag. 18, p. 37) : réunion S' = S1 U S2."""
        seen = set(s1)
        return tuple(list(s1) + [x for x in s2 if x not in seen])

    @staticmethod
    def eval_existential(universe_X: tuple[Any, ...], rel_XY: set[tuple[Any, Any]]) -> tuple[Any, ...]:
        """Prolongement universel h_exist (Diag. 19, p. 38) : {x in X | exists y, (x, y) in S'}."""
        proj = {x for (x, _y) in rel_XY}
        return tuple(x for x in universe_X if x in proj)

    @staticmethod
    def eval_universal(
        universe_X: tuple[Any, ...],
        universe_Y: tuple[Any, ...],
        rel_XY: set[tuple[Any, Any]],
    ) -> tuple[Any, ...]:
        """Prolongement co-universel h_univ (Diag. 20, p. 38) : {x in X | forall y in Y, (x, y) in S'}."""
        return tuple(x for x in universe_X if all((x, y) in rel_XY for y in universe_Y))
