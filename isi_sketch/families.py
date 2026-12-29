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
    Dans Set, impose que l'application médiatrice F -> prod_i alpha(i) soit injective
    (contraintes de clé primaire / unicité conjointe).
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
    Dans Set, impose que tout élément de G soit atteint par au moins une flèche g_i
    (contrainte de couverture / surjectivité conjointe).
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
    Esquisse générale E = (Supp(E), CP(E), CI(E), FP(E), FI(E)) au sens de Molinier (Chap. 3),
    combinant cônes projectifs/inductifs et familles monomorphes/épimorphes.
    """
    base: Sketch
    mono_families: tuple[ProjectiveFamily, ...] = field(default_factory=tuple)
    epi_families: tuple[InductiveFamily, ...] = field(default_factory=tuple)

    def validate_model(self, model: SetModel) -> bool:
        """Valide un SetModel sur les cônes et les familles monomorphes/épimorphes."""
        if model.sketch is not self.base:
            raise ValueError("Le modèle ne correspond pas au support de l'esquisse.")

        # 1. Vérifier les familles monomorphes (injectivité conjointe)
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

        # 2. Vérifier les familles épimorphes (surjectivité conjointe)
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
        Purification Pure(E) (Molinier, Déf. 3.3.2 & Prop. C.4.1) :
        Elimine les familles monomorphes en les convertissant en cônes projectifs limites
        d'auto-intersection (F est le produit fibré de f avec f : id_F . f == id_F . f).
        """
        new_cones = list(self.base.cones)
        for idx, fp in enumerate(self.mono_families):
            if len(fp.arrows) == 1:
                f = fp.arrows[0]
                I0, I1, I2 = Object(f"_p0_{idx}"), Object(f"_p1_{idx}"), Object(f"_p2_{idx}")
                i1, i2 = Arrow(I1, f"_i1_{idx}", I0), Arrow(I2, f"_i2_{idx}", I0)
                idx_g = CompositiveGraph(
                    {I0, I1, I2},
                    {identity(I0), identity(I1), identity(I2), i1, i2},
                    composable_pairs=[
                        (identity(I1), i1), (i1, identity(I0)),
                        (identity(I2), i2), (i2, identity(I0)),
                    ],
                )
                base_f = Functor(
                    dom=idx_g,
                    cod=self.base,
                    obj_map={I0: f.cod, I1: fp.summit, I2: fp.summit},
                    arr_map={
                        identity(I0): identity(f.cod),
                        identity(I1): identity(fp.summit),
                        identity(I2): identity(fp.summit),
                        i1: f,
                        i2: f,
                    },
                )
                id_s = identity(fp.summit)
                new_cones.append(Cone(fp.summit, base_f, {I0: f, I1: id_s, I2: id_s}))

        purified = Sketch(
            self.base.objects,
            self.base.arrows,
            self.base.composables,
            composition=self.base.composition,
            cones=new_cones,
            cocones=self.base.cocones,
        )
        return purified
