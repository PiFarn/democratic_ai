from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from .core import (
    Arrow,
    Cocone,
    CompositiveGraph,
    Cone,
    Functor,
    Object,
    SetModel,
    Sketch,
    identity,
)

@dataclass(frozen=True, slots=True)
class ProjectiveFamily:
    """
    Famille projective (monomorphe potentielle) f = (f_i : F -> alpha(i))_{i in I}.
    Impose que l'application médiatrice F -> prod_i alpha(i) soit injective.
    """
    summit: Object
    arrows: tuple[Arrow, ...]

    def __post_init__(self) -> None:
        if not self.arrows:
            raise ValueError("Une famille projective doit contenir au moins une flèche.")
        for a in self.arrows:
            if a.dom != self.summit:
                raise ValueError(f"La flèche {a} n'a pas pour domaine le sommet {self.summit}.")

@dataclass(frozen=True, slots=True)
class InductiveFamily:
    """
    Famille inductive (épimorphe potentielle) g = (g_i : beta(i) -> G)_{i in I}.
    Impose que tout élément de G soit atteint par au moins une flèche g_i.
    """
    summit: Object
    arrows: tuple[Arrow, ...]

    def __post_init__(self) -> None:
        for a in self.arrows:
            if a.cod != self.summit:
                raise ValueError(f"La flèche {a} n'a pas pour codomaine le sommet {self.summit}.")

@dataclass(slots=True)
class ExtendedSketch:
    """
    Esquisse générale E = (Supp(E), CP(E), CI(E), FP(E), FI(E)) au sens de Molinier (Chap. 3).
    """
    base: Sketch
    mono_families: tuple[ProjectiveFamily, ...] = field(default_factory=tuple)
    epi_families: tuple[InductiveFamily, ...] = field(default_factory=tuple)

    def validate_model(self, model: SetModel) -> bool:
        if model.sketch is not self.base:
            raise ValueError("Le modèle ne correspond pas au support de l'esquisse.")

        for fp in self.mono_families:
            seen: dict[tuple[Any, ...], Any] = {}
            for x in model.sets[fp.summit]:
                sig = tuple(model.funcs[a][x] for a in fp.arrows)
                if sig in seen and seen[sig] != x:
                    raise ValueError(
                        f"Famille monomorphe violée en {fp.summit.value} : "
                        f"collision entre {seen[sig]} et {x} sur {sig}."
                    )
                seen[sig] = x

        for fi in self.epi_families:
            covered: set[Any] = set()
            for a in fi.arrows:
                covered.update(model.funcs[a].values())
            missing = set(model.sets[fi.summit]) - covered
            if missing:
                raise ValueError(
                    f"Famille épimorphe violée en {fi.summit.value} : "
                    f"éléments non couverts {sorted(missing, key=str)}."
                )

        return True

    def purify(self) -> Sketch:
        """
        Purification Pure(E) complète (Molinier, Déf. 3.3.2, Fig. 3.1 & Fig. 3.2) :
        - Convertit toute famille monomorphe (à n flèches) en cône projectif limite (Fig. 3.1).
        - Convertit toute famille épimorphe non vide en cône inductif colimite (Fig. 3.2).
        """
        new_cones = list(self.base.cones)
        new_cocones = list(self.base.cocones)

        # 1. Familles monomorphes -> Cônes projectifs (Figure 3.1, p. 51)
        for idx, fp in enumerate(self.mono_families):
            I1, I2 = Object(f"_m1_{idx}"), Object(f"_m2_{idx}")
            idx_objs = {I1, I2}
            idx_arrows = {identity(I1), identity(I2)}
            idx_pairs = []
            obj_map = {I1: fp.summit, I2: fp.summit}
            arr_map = {identity(I1): identity(fp.summit), identity(I2): identity(fp.summit)}
            projs = {I1: identity(fp.summit), I2: identity(fp.summit)}

            for k, f in enumerate(fp.arrows):
                IA = Object(f"_ma_{idx}_{k}")
                i1 = Arrow(I1, f"_mi1_{idx}_{k}", IA)
                i2 = Arrow(I2, f"_mi2_{idx}_{k}", IA)
                idx_objs.add(IA)
                idx_arrows.update({identity(IA), i1, i2})
                idx_pairs.extend([(identity(I1), i1), (i1, identity(IA)), (identity(I2), i2), (i2, identity(IA))])
                obj_map[IA] = f.cod
                arr_map[identity(IA)] = identity(f.cod)
                arr_map[i1] = f
                arr_map[i2] = f
                projs[IA] = f

            idx_g = CompositiveGraph(idx_objs, idx_arrows, composable_pairs=idx_pairs)
            base_f = Functor(idx_g, self.base, obj_map, arr_map)
            new_cones.append(Cone(fp.summit, base_f, projs))

        # 2. Familles épimorphes non vides -> Cônes inductifs (Figure 3.2, p. 52)
        for idx, fi in enumerate(self.epi_families):
            if not fi.arrows:
                continue
            J1, J2 = Object(f"_e1_{idx}"), Object(f"_e2_{idx}")
            idx_objs = {J1, J2}
            idx_arrows = {identity(J1), identity(J2)}
            idx_pairs = []
            obj_map = {J1: fi.summit, J2: fi.summit}
            arr_map = {identity(J1): identity(fi.summit), identity(J2): identity(fi.summit)}
            injs = {J1: identity(fi.summit), J2: identity(fi.summit)}

            for k, g in enumerate(fi.arrows):
                JB = Object(f"_eb_{idx}_{k}")
                j1 = Arrow(JB, f"_ej1_{idx}_{k}", J1)
                j2 = Arrow(JB, f"_ej2_{idx}_{k}", J2)
                idx_objs.add(JB)
                idx_arrows.update({identity(JB), j1, j2})
                idx_pairs.extend([(identity(JB), j1), (j1, identity(J1)), (identity(JB), j2), (j2, identity(J2))])
                obj_map[JB] = g.dom
                arr_map[identity(JB)] = identity(g.dom)
                arr_map[j1] = g
                arr_map[j2] = g
                injs[JB] = g

            idx_g = CompositiveGraph(idx_objs, idx_arrows, composable_pairs=idx_pairs)
            base_f = Functor(idx_g, self.base, obj_map, arr_map)
            new_cocones.append(Cocone(fi.summit, base_f, injs))

        return Sketch(
            self.base.objects,
            self.base.arrows,
            self.base.composables,
            composition=self.base.composition,
            cones=new_cones,
            cocones=new_cocones,
        )

    def polarize(self) -> ExtendedSketch:
        """
        Polarisation Pol(E) (Molinier, Déf. 3.4.2, p. 52-54) :
        Élimine tous les cônes inductifs (CI = ()) en les convertissant en familles
        épimorphes d'inductions (q_J : psi(J) -> Q)_{J in Ob(J)}.
        """
        new_epi = list(self.epi_families)
        for cc in self.base.cocones:
            idx_objs = tuple(sorted(cc.base.dom.objects, key=lambda o: str(o.value)))
            new_epi.append(InductiveFamily(cc.summit, tuple(cc.injections[i] for i in idx_objs)))

        polar_base = Sketch(
            self.base.objects,
            self.base.arrows,
            self.base.composables,
            composition=self.base.composition,
            cones=self.base.cones,
            cocones=(),
        )
        return ExtendedSketch(polar_base, mono_families=self.mono_families, epi_families=tuple(new_epi))
