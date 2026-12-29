from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable

from .core import Arrow, CompositiveGraph, Functor, Object, identity

@dataclass(frozen=True, slots=True)
class JTensorSystem:
    """
    J-Système tensoriel V = ((V_j)_{j in Fl(J)}, (- (x)_{j,j'} -))
    (C. Lair, Diagrammes 43-44, §2.1, p. 6-18).
    """
    guide: CompositiveGraph
    components: dict[Arrow, CompositiveGraph]
    tensors: dict[tuple[Arrow, Arrow], Callable[[Any, Any], Any]]
    units: dict[Object, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for j in self.guide.arrows:
            if j not in self.components:
                raise ValueError(f"Catégorie composante V_j manquante pour {j}.")
        for j1, j2 in self.guide.composables:
            if (j1, j2) not in self.tensors:
                raise ValueError(f"Foncteur de tensorisation manquant pour {(j1, j2)}.")

    def tensor_points(self, j1: Arrow, j2: Arrow, v1: Any, v2: Any) -> Any:
        return self.tensors[(j1, j2)](v1, v2)

    def reindex(self, lam: Functor) -> JTensorSystem:
        """Système tensoriel déduit par changement d'indexation W_lambda (§2.3.a, p. 23)."""
        new_comps = {j: self.components[lam.arr_map[j]] for j in lam.dom.arrows}
        new_tens = {
            (j1, j2): self.tensors[(lam.arr_map[j1], lam.arr_map[j2])]
            for j1, j2 in lam.dom.composables
        }
        new_units = {o: self.units[lam.obj_map[o]] for o in lam.dom.objects if lam.obj_map[o] in self.units}
        return JTensorSystem(lam.dom, new_comps, new_tens, new_units)

@dataclass(frozen=True, slots=True)
class JEnrichedSystem:
    """
    J-Système V-enrichi A = ((A_J), (A_j(-,-)), CompLoc, FlUnit)
    (C. Lair, Diagrammes 43-44, §3.1 & §3.5, p. 25-40).
    """
    tensor_sys: JTensorSystem
    coords: dict[Object, tuple[Any, ...]]
    hom_objects: dict[tuple[Arrow, Any, Any], Any]
    comp_loc: Callable[[Arrow, Arrow, Any, Any, Any], Arrow]
    fl_unit: dict[tuple[Object, Any], Arrow]

    def companion_category(self, pt_j: Object) -> CompositiveGraph:
        """
        Catégorie compagnon Compagn(A, J) = A*_J (Diagrammes 43-44, §3.5.a, p. 38-40) :
        - Objets : A_J
        - Flèches a : A1 -> A2 : flèches PtQUnit(V, J) -> A_{Id(J)}(A1, A2) dans V_{Id(J)}.
        """
        id_j = identity(pt_j)
        v_id = self.tensor_sys.components[id_j]
        unit_obj = self.tensor_sys.units[pt_j]
        a_pts = {Object(a) for a in self.coords[pt_j]}

        comp_arrows: set[Arrow] = set()
        for a1 in self.coords[pt_j]:
            for a2 in self.coords[pt_j]:
                hom_obj = self.hom_objects[(id_j, a1, a2)]
                for v_arr in v_id.arrows:
                    if v_arr.dom == unit_obj and v_arr.cod == hom_obj:
                        comp_arrows.add(Arrow(Object(a1), v_arr.value, Object(a2)))

        return CompositiveGraph(a_pts, comp_arrows)
