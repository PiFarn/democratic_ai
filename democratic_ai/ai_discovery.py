from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from .core import Arrow, CompositiveGraph, Functor, Object, SetModel, Sketch, identity
from .cql import RelationalSchema
from .families import ExtendedSketch, ProjectiveFamily
from .logic import EqPath, ForAll, UniqueKey, classify_theory, semantize_sketch, syntaxize_theory
from .patchworks import Patchwork, PatchworkCone, PatchworkFigure, PatchworkTriangle
from .trames import TrameSemantics

@dataclass(frozen=True, slots=True)
class DiscoveredPatternReport:
    schema: RelationalSchema
    extended_sketch: ExtendedSketch
    theory_class: str
    discovered_keys: list[str]
    discovered_equations: list[str]
    logical_axioms: list[str]

def discover_sketch_from_data(
    entity_name: str,
    records: list[dict[str, Any]],
) -> DiscoveredPatternReport:
    """
    Induction d'Esquisse (Pattern Discovery) à partir de données brutes.
    """
    if not records:
        raise ValueError("Impossible d'induire une esquisse depuis une liste vide.")

    cols = [k for k in records[0].keys() if k != "id"]
    row_ids = [str(r.get("id", f"row_{i}")) for i, r in enumerate(records)]

    unique_cols: list[str] = []
    for col in cols:
        vals = [r[col] for r in records]
        if len(set(vals)) == len(records) and len(records) > 1:
            unique_cols.append(col)

    functional_deps: list[tuple[str, str, dict[Any, Any]]] = []
    for col_a in cols:
        for col_b in cols:
            if col_a == col_b or col_b in unique_cols:
                continue
            mapping: dict[Any, Any] = {}
            is_func = True
            for r in records:
                va, vb = r[col_a], r[col_b]
                if va in mapping and mapping[va] != vb:
                    is_func = False
                    break
                mapping[va] = vb
            if is_func and len(set(mapping.values())) < len(mapping):
                functional_deps.append((col_a, col_b, mapping))

    types_dict: dict[str, tuple[Any, ...]] = {
        f"Dom_{col}": tuple(dict.fromkeys(r[col] for r in records))
        for col in cols
    }
    arrows_list: list[tuple[str, str, str]] = [
        (col, entity_name, f"Dom_{col}") for col in cols
    ]
    axioms: list[Any] = [ForAll("x", entity_name, UniqueKey(entity_name, (u,))) for u in unique_cols]
    eq_strings: list[str] = []

    for col_a, col_b, _ in functional_deps:
        dep_name = f"dep_{col_a}_to_{col_b}"
        arrows_list.append((dep_name, f"Dom_{col_a}", f"Dom_{col_b}"))
        axioms.append(ForAll("x", entity_name, EqPath((col_a, dep_name), (col_b,))))
        eq_strings.append(f"{col_a} ; {dep_name} = {col_b}")

    schema, ext_sketch = syntaxize_theory(
        entities=[entity_name],
        types=types_dict,
        arrows=arrows_list,
        axioms=axioms,
        max_depth=2,
    )

    col_data: dict[str, dict[Any, Any]] = {
        col: {row_ids[i]: r[col] for i, r in enumerate(records)}
        for col in cols
    }
    for col_a, col_b, mapping in functional_deps:
        col_data[f"dep_{col_a}_to_{col_b}"] = mapping

    inst = schema.populate(tables={entity_name: row_ids}, columns=col_data)
    ext_sketch.validate_model(inst)

    return DiscoveredPatternReport(
        schema=schema,
        extended_sketch=ext_sketch,
        theory_class=classify_theory(axioms),
        discovered_keys=unique_cols,
        discovered_equations=eq_strings,
        logical_axioms=semantize_sketch(ext_sketch),
    )

def align_agents_via_patchwork(
    shared_entities: tuple[Any, ...],
    agent1_mapping: dict[Any, Any],
    agent2_mapping: dict[Any, Any],
    bridge_synonym_map: dict[Any, Any],
) -> bool:
    """
    Alignement sémantique souple entre deux agents IA via un Patchwork de degré 1
    et une C-connexion en zigzag (C. Lair, Diagrammes 29).
    """
    S, T = Object("Entity"), Object("Tag")
    sk_S = Sketch({S}, {identity(S)}, [(identity(S), identity(S))], composition=lambda a, b: a)
    pw_0 = Patchwork(support=sk_S)
    id_S = Functor(sk_S, sk_S, {S: S}, {identity(S): identity(S)})
    tri = PatchworkTriangle(pw_0, id_S, id_S, id_S, pw_0)

    I1, I2 = Object("Agent1"), Object("Agent2")
    u_bridge = Arrow(I1, "synonym_bridge", I2)
    idx_g = CompositiveGraph({I1, I2}, {identity(I1), identity(I2), u_bridge})

    f1, f2 = Arrow(S, "tag_1", T), Arrow(S, "tag_2", T)
    sk_1 = Sketch({S, T}, {identity(S), identity(T), f1}, [(identity(S), identity(S)), (identity(T), identity(T)), (identity(S), f1), (f1, identity(T))], composition=lambda a, b: "tag_1" if "tag_1" in (a, b) else a)
    sk_2 = Sketch({S, T}, {identity(S), identity(T), f2}, [(identity(S), identity(S)), (identity(T), identity(T)), (identity(S), f2), (f2, identity(T))], composition=lambda a, b: "tag_2" if "tag_2" in (a, b) else a)

    pi1 = Functor(sk_S, sk_1, {S: S}, {identity(S): identity(S)})
    pi2 = Functor(sk_S, sk_2, {S: S}, {identity(S): identity(S)})
    tau = Functor(sk_1, sk_2, {S: S, T: T}, {identity(S): identity(S), identity(T): identity(T), f1: f2})

    cone = PatchworkCone(idx_g, pw_0, {I1: pi1, I2: pi2}, {I1: Patchwork(sk_1), I2: Patchwork(sk_2)}, {u_bridge: tau})
    pw_align = Patchwork(support=sk_S, figures=(PatchworkFigure(tri, id_S, cone),))

    m_base = SetModel(sk_S, {S: shared_entities}, {identity(S): {e: e for e in shared_entities}})
    translated_1 = {e: bridge_synonym_map.get(agent1_mapping[e], agent1_mapping[e]) for e in shared_entities}
    tags_2 = {e: agent2_mapping[e] for e in shared_entities}
    all_tags = tuple(dict.fromkeys([*translated_1.values(), *tags_2.values()]))

    m_opp1 = SetModel(sk_1, {S: shared_entities, T: all_tags}, {identity(S): {e: e for e in shared_entities}, identity(T): {t: t for t in all_tags}, f1: translated_1})
    m_opp2 = SetModel(sk_2, {S: shared_entities, T: all_tags}, {identity(S): {e: e for e in shared_entities}, identity(T): {t: t for t in all_tags}, f2: tags_2})

    return pw_align.validate_model(m_base, opponent_models={I1: [m_opp1], I2: [m_opp2]})

class TrameOpenWorldReasoner:
    """
    Moteur de raisonnement IA sous hypothèse de monde ouvert (Open World Assumption)
    utilisant la sémantique catégorique des Trames de C. Lair (Diagrammes 18).
    """

    def __init__(self, universe: tuple[Any, ...], proven_true: tuple[Any, ...], proven_false: tuple[Any, ...]):
        if set(proven_true) & set(proven_false):
            raise ValueError("Contradiction logique : un élément est simultanément prouvé vrai et prouvé faux.")
        self.universe = universe
        self.proven_true = proven_true
        self.proven_false = proven_false

    def unknown_elements(self) -> tuple[Any, ...]:
        known = TrameSemantics.eval_disjunction(self.proven_true, self.proven_false)
        return TrameSemantics.eval_negation(self.universe, known)

    def query_universal_property(self, properties: tuple[Any, ...], relations: set[tuple[Any, Any]]) -> tuple[Any, ...]:
        return TrameSemantics.eval_universal(self.universe, properties, relations)
