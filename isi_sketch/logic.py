from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

from .cql import RelationalSchema
from .families import ExtendedSketch, InductiveFamily, ProjectiveFamily

@dataclass(frozen=True, slots=True)
class Formula:
    pass

@dataclass(frozen=True, slots=True)
class EqPath(Formula):
    """Égalité de chemins : f_k(...f_1(x)) = g_m(...g_1(x))."""
    lhs: tuple[str, ...]
    rhs: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class UniqueKey(Formula):
    """Axiome d'unicité : forall x, y : S, f(x) = f(y) => x = y."""
    sort: str
    arrows: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class SurjectiveCover(Formula):
    """Axiome de couverture : forall y : T, exists x : S, f(x) = y."""
    target_sort: str
    arrows: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class And(Formula):
    clauses: tuple[Formula, ...]

@dataclass(frozen=True, slots=True)
class ForAll(Formula):
    var: str
    sort: str
    body: Formula

def syntaxize_theory(
    entities: Iterable[str],
    types: dict[str, Iterable[object]],
    arrows: Iterable[tuple[str, str, str]],
    axioms: Iterable[Formula],
    max_depth: int = 3,
) -> tuple[RelationalSchema, ExtendedSketch]:
    """
    Syntaxisation (Molinier, Chapitre 5) :
    Compile une théorie logique du premier ordre (signature + axiomes) en un schéma relationnel
    et une esquisse étendue E_T = (Supp, CP, CI, FP, FI).
    """
    equations: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    mono_specs: list[tuple[str, tuple[str, ...]]] = []
    epi_specs: list[tuple[str, tuple[str, ...]]] = []

    def compile_formula(phi: Formula) -> None:
        if isinstance(phi, ForAll):
            compile_formula(phi.body)
        elif isinstance(phi, And):
            for c in phi.clauses:
                compile_formula(c)
        elif isinstance(phi, EqPath):
            equations.append((phi.lhs, phi.rhs))
        elif isinstance(phi, UniqueKey):
            mono_specs.append((phi.sort, phi.arrows))
        elif isinstance(phi, SurjectiveCover):
            epi_specs.append((phi.target_sort, phi.arrows))
        else:
            raise TypeError(f"Formule non supportée : {phi}")

    for ax in axioms:
        compile_formula(ax)

    schema = RelationalSchema(
        entities=entities,
        types=types,
        arrows=arrows,
        constraints=equations,
        max_depth=max_depth,
    )

    mono_fams = tuple(
        ProjectiveFamily(schema.all_objs[s], tuple(schema.arrow_map[a] for a in arr_names))
        for s, arr_names in mono_specs
    )
    epi_fams = tuple(
        InductiveFamily(schema.all_objs[s], tuple(schema.arrow_map[a] for a in arr_names))
        for s, arr_names in epi_specs
    )

    ext_sketch = ExtendedSketch(schema.sketch, mono_families=mono_fams, epi_families=epi_fams)
    return schema, ext_sketch

def semantize_sketch(ext_sketch: ExtendedSketch) -> list[str]:
    """
    Sémantisation Th(E) (Molinier, Chapitre 6, §6.1) :
    Génère la liste des axiomes logiques du premier ordre associés à une esquisse.
    """
    formulas: list[str] = []
    sk = ext_sketch.base

    for o in sorted(sk.objects, key=lambda x: str(x.value)):
        formulas.append(f"∀ x:{o.value}, id_{o.value}(x) = x")

    for a1, a2 in sorted(sk.composables, key=lambda p: (str(p[0].value), str(p[1].value))):
        if str(a1.value).startswith("id_") or str(a2.value).startswith("id_"):
            continue
        a3 = sk.compose(a1, a2)
        formulas.append(f"∀ x:{a1.dom.value}, {a2.value}({a1.value}(x)) = {a3.value}(x)")

    for fp in ext_sketch.mono_families:
        conds = " ∧ ".join(f"{a.value}(x) = {a.value}(x')" for a in fp.arrows)
        formulas.append(f"∀ x, x':{fp.summit.value}, ({conds}) => x = x'")

    for fi in ext_sketch.epi_families:
        disj = " ∨ ".join(f"∃ x:{a.dom.value}, {a.value}(x) = y" for a in fi.arrows)
        formulas.append(f"∀ y:{fi.summit.value}, ({disj})")

    for c in sk.cones:
        idx = tuple(sorted(c.base.dom.objects, key=lambda o: str(o.value)))
        if not idx:
            formulas.append(f"∃! x:{c.summit.value}, x = x")
        else:
            vars_str = ", ".join(f"y_{i.value}:{c.base.obj_map[i].value}" for i in idx)
            eqs_str = " ∧ ".join(f"{c.projections[i].value}(x) = y_{i.value}" for i in idx)
            formulas.append(f"∀ {vars_str}, ∃! x:{c.summit.value}, ({eqs_str})")

    return formulas
