from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from .core import Arrow, CompositiveGraph, Functor, Object, SetModel, Sketch, identity

@dataclass(frozen=True, slots=True)
class PatchworkTriangle:
    """
    Triangle de degré <= n au-dessus de S : T = (Gamma, lambda_, beta, rho, Delta)
    (C. Lair, Diagrammes 29, §1, Tableau 1, p. 3-4) vérifiant rho o beta = lambda_.
    """
    left_pw: Patchwork
    left_functor: Functor    # lambda : supp(Gamma) -> S
    base_functor: Functor    # beta : supp(Gamma) -> supp(Delta)
    right_functor: Functor   # rho : supp(Delta) -> S
    right_pw: Patchwork

    def __post_init__(self) -> None:
        if self.base_functor.dom is not self.left_pw.support or self.base_functor.cod is not self.right_pw.support:
            raise ValueError("Le foncteur de base beta doit relier supp(Gamma) à supp(Delta).")
        # Vérifier l'équation fondamentale rho o beta == lambda (Tableau 1)
        for o in self.left_pw.support.objects:
            if self.right_functor.obj_map[self.base_functor.obj_map[o]] != self.left_functor.obj_map[o]:
                raise ValueError(f"Triangle de patchwork non commutatif sur l'objet {o}.")
        for a in self.left_pw.support.arrows:
            if self.right_functor.arr_map[self.base_functor.arr_map[a]] != self.left_functor.arr_map[a]:
                raise ValueError(f"Triangle de patchwork non commutatif sur la flèche {a}.")

@dataclass(frozen=True, slots=True)
class PatchworkCone:
    """
    Cône de degré <= n : C = (I, Sigma, projections, opponents, transitions)
    (C. Lair, Diagrammes 29, §1, Tableau 2, p. 4-5) vérifiant tau_i o pi_I = pi_{I'}.
    """
    index: CompositiveGraph
    summit: Patchwork
    projections: dict[Object, Functor]      # pi_I : supp(Sigma) -> supp(Omega_I)
    opponents: dict[Object, Patchwork]      # Omega_I
    transitions: dict[Arrow, Functor]       # tau_i : supp(Omega_I) -> supp(Omega_{I'})

    def __post_init__(self) -> None:
        for i in self.index.objects:
            if i not in self.projections or i not in self.opponents:
                raise ValueError(f"Projection ou opposant manquant pour l'indice {i}.")
            pi_i = self.projections[i]
            opp_i = self.opponents[i]
            if pi_i.dom is not self.summit.support or pi_i.cod is not opp_i.support:
                raise ValueError(f"pi_{i} doit aller de supp(Sigma) vers supp(Omega_{i}).")

        for arr_i in self.index.arrows:
            if str(arr_i.value).startswith("id_"):
                continue
            tau = self.transitions[arr_i]
            pi_dom = self.projections[arr_i.dom]
            pi_cod = self.projections[arr_i.cod]
            # Vérifier tau_i o pi_I == pi_{I'} (p. 5)
            for o in self.summit.support.objects:
                if tau.obj_map[pi_dom.obj_map[o]] != pi_cod.obj_map[o]:
                    raise ValueError(f"Cône de patchwork non commutatif sur {arr_i} en {o}.")

@dataclass(frozen=True, slots=True)
class PatchworkFigure:
    """
    Figure F = (T, alpha, C) de degré <= n au-dessus de S
    (C. Lair, Diagrammes 29, §1, Tableau 3, p. 5-6) :
    alpha : supp(PDROITE(T)) -> supp(SOMMET(C)) est le foncteur arête.
    """
    triangle: PatchworkTriangle
    edge_functor: Functor  # alpha : supp(Delta) -> supp(Sigma)
    cone: PatchworkCone

    def __post_init__(self) -> None:
        if self.edge_functor.dom is not self.triangle.right_pw.support:
            raise ValueError("Le domaine de l'arête alpha doit être supp(PDROITE(T)).")
        if self.edge_functor.cod is not self.cone.summit.support:
            raise ValueError("Le codomaine de l'arête alpha doit être supp(SOMMET(C)).")

@dataclass(frozen=True, slots=True)
class Patchwork:
    """
    Patchwork de degré <= n : P = (S, F) (C. Lair, Diagrammes 29, §1, Tableau 4, p. 6-7).
    """
    support: CompositiveGraph
    figures: tuple[PatchworkFigure, ...] = field(default_factory=tuple)

    @property
    def degree(self) -> int:
        if not self.figures:
            return 0
        sub_degs = [
            max(
                f.triangle.left_pw.degree,
                f.triangle.right_pw.degree,
                f.cone.summit.degree,
                *(opp.degree for opp in f.cone.opponents.values()),
            )
            for f in self.figures
        ]
        return 1 + max(sub_degs, default=0)

    def _restrict(self, model: SetModel, F: Functor) -> tuple[dict[Object, tuple[Any, ...]], dict[Arrow, dict[Any, Any]]]:
        """Restreint un modèle SetModel le long d'un foncteur F."""
        r_sets = {o: model.sets[F.obj_map[o]] for o in F.dom.objects}
        r_funcs = {a: model.funcs[F.arr_map[a]] for a in F.dom.arrows}
        return r_sets, r_funcs

    def validate_model(
        self,
        model: SetModel,
        opponent_models: dict[Object, list[SetModel]] | None = None,
    ) -> bool:
        """
        Valide qu'un modèle m : P -> Set satisfait toutes les figures attachées F = (T, alpha, C)
        (C. Lair, Diagrammes 29, §2, Tableaux 7 & 8, p. 11-13) :
        1. m o FGAUCHE(T) et m o FDROITE(T) sont des modèles valides.
        2. Si m' : SOMMET(C) -> Set vérifie m' o alpha == m o FDROITE(T), alors m' admet
           une C-factorisation m'_I : OPP_I(C) -> Set (m'_I o pi_I == m'), et deux
           C-factorisations quelconques sont C-connectées par un zigzag de transitions.
        """
        if model.sketch is not self.support and set(model.sketch.objects) != set(self.support.objects):
            raise ValueError("Le modèle ne correspond pas au support du patchwork.")

        opp_pool = opponent_models or {}

        for fig in self.figures:
            # 1. Restreindre m le long de rho (FDROITE(T))
            m_right_sets, m_right_funcs = self._restrict(model, fig.triangle.right_functor)

            # 2. Identifier le modèle m' : SOMMET(C) -> Set tel que m' o alpha == m o rho
            # (Dans le cas standard où alpha = Id(supp(Delta)), m' = m o rho)
            alpha = fig.edge_functor
            m_prime_sets: dict[Object, tuple[Any, ...]] = {}
            m_prime_funcs: dict[Arrow, dict[Any, Any]] = {}
            for o_d in alpha.dom.objects:
                m_prime_sets[alpha.obj_map[o_d]] = m_right_sets[o_d]
            for a_d in alpha.dom.arrows:
                m_prime_funcs[alpha.arr_map[a_d]] = m_right_funcs[a_d]

            # 3. Rechercher toutes les C-factorisations m'_I : OPP_I(C) -> Set dans opp_pool
            # telles que m'_I o pi_I == m' (Tableau 8, p. 11)
            factorizations: list[tuple[Object, SetModel]] = []
            for idx_obj, opp_pw in fig.cone.opponents.items():
                pi_i = fig.cone.projections[idx_obj]
                for cand in opp_pool.get(idx_obj, []):
                    c_sets, c_funcs = self._restrict(cand, pi_i)
                    if c_sets == m_prime_sets and c_funcs == m_prime_funcs:
                        factorizations.append((idx_obj, cand))

            if not factorizations:
                raise ValueError(
                    "Figure de patchwork violée : aucune C-factorisation m'_I o pi_I == m' trouvée."
                )

            # 4. Vérifier que deux C-factorisations (H, m'_H) et (K, m'_K) sont C-connectées
            # par un zigzag de transitions tau_i (Tableau 7, p. 10)
            if len(factorizations) >= 2:
                # Construire le graphe de connexion entre (I, cand_I) via les transitions tau_i
                adj: dict[int, set[int]] = {k: set() for k in range(len(factorizations))}
                for idx_a in range(len(factorizations)):
                    i_a, mod_a = factorizations[idx_a]
                    for idx_b in range(len(factorizations)):
                        if idx_a == idx_b:
                            continue
                        i_b, mod_b = factorizations[idx_b]
                        for arr_idx in fig.cone.index.arrows:
                            if str(arr_idx.value).startswith("id_"):
                                continue
                            if arr_idx.dom == i_a and arr_idx.cod == i_b:
                                tau = fig.cone.transitions[arr_idx]
                                if self._restrict(mod_b, tau) == (mod_a.sets, mod_a.funcs):
                                    adj[idx_a].add(idx_b)
                                    adj[idx_b].add(idx_a)

                # Parcours BFS pour vérifier la connexité en zigzag depuis factorizations[0]
                visited = {0}
                queue = [0]
                while queue:
                    curr = queue.pop()
                    for nxt in adj[curr]:
                        if nxt not in visited:
                            visited.add(nxt)
                            queue.append(nxt)
                if len(visited) != len(factorizations):
                    raise ValueError(
                        "Figure de patchwork violée : les C-factorisations ne sont pas toutes C-connectées par zigzag."
                    )

        return True

def _compose_functors(f1: Functor, f2: Functor) -> Functor:
    """Calcule le foncteur composé f2 o f1 : dom(f1) -> cod(f2)."""
    if f1.cod is not f2.dom and set(f1.cod.objects) != set(f2.dom.objects):
        raise ValueError("Foncteurs non composables.")
    return Functor(
        dom=f1.dom,
        cod=f2.cod,
        obj_map={o: f2.obj_map[f1.obj_map[o]] for o in f1.dom.objects},
        arr_map={a: f2.arr_map[f1.arr_map[a]] for a in f1.dom.arrows},
    )

def transform_triangle(tri: PatchworkTriangle, f: Functor) -> PatchworkTriangle:
    """
    Transformé f(T) = (Gamma, f o lambda, beta, f o rho, Delta) d'un triangle T
    par un foncteur f : S -> S' (C. Lair, Diagrammes 29, §1, Tableau 5, p. 7).
    """
    return PatchworkTriangle(
        left_pw=tri.left_pw,
        left_functor=_compose_functors(tri.left_functor, f),
        base_functor=tri.base_functor,
        right_functor=_compose_functors(tri.right_functor, f),
        right_pw=tri.right_pw,
    )

def transform_figure(fig: PatchworkFigure, f: Functor) -> PatchworkFigure:
    """
    Transformée f(F) = (f(T), alpha, C) d'une figure F par un foncteur f : S -> S'
    (C. Lair, Diagrammes 29, §1, Tableau 6, p. 7-8).
    """
    return PatchworkFigure(
        triangle=transform_triangle(fig.triangle, f),
        edge_functor=fig.edge_functor,
        cone=fig.cone,
    )

@dataclass(frozen=True, slots=True)
class PatchworkMorphism:
    """
    Homomorphisme de patchworks h = (P, f, P') : P -> P'
    (C. Lair, Diagrammes 29, §1, p. 8) :
    pour toute figure attachée F in FIGAT(P), la transformée f(F) appartient à FIGAT(P').
    """
    dom: Patchwork
    supp: Functor
    cod: Patchwork

    def __post_init__(self) -> None:
        if self.supp.dom is not self.dom.support or self.supp.cod is not self.cod.support:
            raise ValueError("Le foncteur support de h doit relier SUPP(P) à SUPP(P').")
        cod_figs = self.cod.figures
        for fig in self.dom.figures:
            if transform_figure(fig, self.supp) not in cod_figs:
                raise ValueError(
                    "Homomorphisme de patchworks invalide : la transformée f(F) n'est pas attachée à P'."
                )

    def compose(self, other: PatchworkMorphism) -> PatchworkMorphism:
        """Composé h' o h : P -> P'' (p. 8)."""
        if self.cod is not other.dom:
            raise ValueError("Homomorphismes de patchworks non consécutifs.")
        return PatchworkMorphism(self.dom, _compose_functors(self.supp, other.supp), other.cod)

@dataclass(frozen=True, slots=True)
class TransformationStandard:
    """
    A-Standard catégorique de transformations D = (P, theta, Ecat, Eob, phi, U, mu)
    (C. Lair, Diagrammes 29, §2, Tableau 9, p. 13-15).
    Définit les transformations conformes t = (m1, n, m2) : m1 ->_D m2 vérifiant
    n o phi(e_DOM) = m1 o theta et n o phi(e_CODOM) = m2 o theta.
    """
    ref_patchwork: Patchwork
    co_weakening: PatchworkMorphism  # theta : phi(E_OB) -> P
    corep_ob: Patchwork
    corep_fl: Patchwork
    e_dom: Functor  # supp(E_OB) -> supp(E_FL)
    e_codom: Functor  # supp(E_OB) -> supp(E_FL)

    def verify_conformance(self, m1: SetModel, weak_n: SetModel, m2: SetModel) -> bool:
        """Vérifie que t = (m1, weak_n, m2) est conforme au standard D (Tableau 9, p. 15)."""
        theta_f = self.co_weakening.supp
        m1_theta = self.ref_patchwork._restrict(m1, theta_f)
        m2_theta = self.ref_patchwork._restrict(m2, theta_f)
        n_dom = self.corep_fl._restrict(weak_n, self.e_dom)
        n_codom = self.corep_fl._restrict(weak_n, self.e_codom)
        if n_dom != m1_theta or n_codom != m2_theta:
            raise ValueError("Transformation non conforme au A-standard D (bords domaine/codomaine incompatibles).")
        return True

@dataclass(frozen=True, slots=True)
class ComparisonProtocol:
    """
    A-Protocole fonctoriel de comparaison d = (D, h, nu, D') : D -> D'
    (C. Lair, Diagrammes 29, §2, Tableau 10, p. 16-17) vérifiant h o COAFF(D) = COAFF(D') o nu(E_OB).
    """
    dom_std: TransformationStandard
    cod_std: TransformationStandard
    patchwork_map: PatchworkMorphism  # h : PATCH(D) -> PATCH(D')
    nu_ob: Functor
    nu_fl: Functor

    def __post_init__(self) -> None:
        lhs = _compose_functors(self.dom_std.co_weakening.supp, self.patchwork_map.supp)
        rhs = _compose_functors(self.nu_ob, self.cod_std.co_weakening.supp)
        if lhs != rhs:
            raise ValueError("Protocole de comparaison invalide : h o COAFF(D) != COAFF(D') o nu(E_OB).")
