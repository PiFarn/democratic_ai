from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable

from .core import Arrow, Functor, Object, SetModel, Sketch

@dataclass(frozen=True, slots=True)
class ExponentialSpec:
    """
    Spécification d'un objet exponentiel Z = Y^X dans une trame (C. Lair, Diagrammes 18, Diag. 24) :
    - exp_obj : Z (l'espace de fonctions Y^X)
    - base_obj : Y (codomaine)
    - exp_arg_obj : X (domaine)
    - prod_obj : Z x X
    - eval_arrow : app : Z x X -> Y
    """
    exp_obj: Object
    base_obj: Object
    exp_arg_obj: Object
    prod_obj: Object
    eval_arrow: Arrow

@dataclass(slots=True)
class Trame:
    """
    Trame d'ordre supérieur (C. Lair, Diagrammes 18, §1 & §2) :
    Étend une esquisse avec des prolongements universels (exponentielles Y^X, etc.).
    """
    sketch: Sketch
    exponentials: tuple[ExponentialSpec, ...] = field(default_factory=tuple)

    def validate_model(self, model: SetModel) -> bool:
        """
        Vérifie que chaque objet exponentiel Z = Y^X est isomorphe à l'ensemble complet Hom_Set(X, Y)
        et que app(f, x) == f(x).
        """
        if model.sketch is not self.sketch:
            raise ValueError("Le modèle ne correspond pas au support de la trame.")

        for spec in self.exponentials:
            X = model.sets[spec.exp_arg_obj]
            Y = model.sets[spec.base_obj]
            Z = model.sets[spec.exp_obj]
            eval_fn = model.funcs[spec.eval_arrow]

            expected_card = len(Y) ** len(X)
            if len(Z) != expected_card:
                raise ValueError(
                    f"Exponentielle {spec.exp_obj.value} invalide : cardinal {len(Z)} != |Y|^|X| ({expected_card})."
                )

            # Chaque élément z in Z induit une fonction X -> Y via app(z, x) ; elles doivent être deux à deux distinctes
            induced_tables = set()
            for z in Z:
                table = tuple(eval_fn[(z, x)] for x in X)
                induced_tables.add(table)
            if len(induced_tables) != expected_card:
                raise ValueError(f"Exponentielle {spec.exp_obj.value} non fidèle (fonctions induites non distinctes).")

        return True

@dataclass(frozen=True, slots=True)
class PatchworkFigure:
    """
    Figure F = (T, alpha, C) attachée à un patchwork (C. Lair, Diagrammes 29, §1, Tableau 3).
    """
    name: str
    triangle_left: Functor
    triangle_right: Functor
    cone_summit: Object

@dataclass(slots=True)
class Patchwork:
    """
    Patchwork généralisant les esquisses (C. Lair, Diagrammes 29, §1, Tableau 4).
    """
    support: Sketch
    figures: tuple[PatchworkFigure, ...] = field(default_factory=tuple)

@dataclass(frozen=True, slots=True)
class StandardTransformation:
    """
    Transformation t : m1 ->_D m2 conforme à un standard D d'affaiblissement (Diagrammes 29, §2, Tableau 9).
    Permet des comparaisons lax/pseudo-naturelles entre modèles où la commutativité est relâchée
    par une relation d'affaiblissement (ex: préordre, approximation sémantique en IA).
    """
    dom: SetModel
    cod: SetModel
    components: dict[Object, Callable[[Any], Any]]
    weakening_rel: Callable[[Object, Any, Any], bool]

    def __post_init__(self) -> None:
        if self.dom.sketch is not self.cod.sketch:
            raise ValueError("Les modèles doivent partager le même support de patchwork.")
        for o in self.dom.sketch.objects:
            if o not in self.components:
                raise ValueError(f"Composante manquante pour {o}.")
        for arr in self.dom.sketch.arrows:
            t_dom = self.components[arr.dom]
            t_cod = self.components[arr.cod]
            f_m1 = self.dom.funcs[arr]
            f_m2 = self.cod.funcs[arr]
            for x in self.dom.sets[arr.dom]:
                lhs = f_m2[t_dom(x)]
                rhs = t_cod(f_m1[x])
                if not self.weakening_rel(arr.cod, lhs, rhs):
                    raise ValueError(
                        f"Transformation non conforme au standard sur {arr} en {x} : {lhs} !~ {rhs}"
                    )
