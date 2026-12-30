from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from .core import Arrow, Cocone, CompositiveGraph, Functor, Object, Sketch, default_composition, identity

@dataclass(frozen=True, slots=True)
class Pattern:
    """Diagramme (pattern) de composants de niveau n dans une catégorie K_t."""
    name: str
    level: int
    nodes: tuple[Object, ...]
    links: tuple[Arrow, ...] = ()

    def signature(self) -> tuple[frozenset[Any], frozenset[Any]]:
        return (
            frozenset(o.value for o in self.nodes),
            frozenset(a.value for a in self.links),
        )

@dataclass(frozen=True, slots=True)
class ConceptColimit:
    """Concept de niveau n+1 réalisé comme colimite d'un pattern P de niveau n (A. Ehresmann)."""
    concept: Object
    level: int
    patterns: tuple[Pattern, ...]
    cocones: tuple[Cocone, ...]

@dataclass(frozen=True, slots=True)
class TransitionFunctor:
    """Foncteur de transition F_{t, t+1} : K_t -> K_{t+1} entre deux instants."""
    t_from: int
    t_to: int
    functor: Functor
    notes: str = ""

class MemoryEvolutiveSystem:
    """Système Évolutif à Mémoire (MES) d'Andrée Ehresmann & J.-P. Vanbremeersch."""

    def __init__(self, initial_sketch: Sketch | None = None):
        if initial_sketch is None:
            o0 = Object("Root")
            initial_sketch = Sketch({o0}, {identity(o0)}, [(identity(o0), identity(o0))], composition=default_composition)
        self.states: dict[int, Sketch] = {0: initial_sketch}
        self.transitions: list[TransitionFunctor] = []
        self.concepts: dict[str, ConceptColimit] = {}

    @property
    def current_time(self) -> int:
        return max(self.states.keys())

    @property
    def current_sketch(self) -> Sketch:
        return self.states[self.current_time]

    def bind_pattern_to_concept(self, concept_name: str, pattern: Pattern) -> ConceptColimit:
        t_prev = self.current_time
        sk = self.states[t_prev]
        c_obj = Object(concept_name)
        injs: dict[Object, Arrow] = {}
        new_arrows = set(sk.arrows)
        new_pairs = set(sk.composables)

        for node in pattern.nodes:
            if node not in sk.objects:
                raise ValueError(f"Objet {node} absent de l'état courant K_{t_prev}.")
            arr = Arrow(node, f"bind_{pattern.name}_{node.value}_to_{concept_name}", c_obj)
            injs[node] = arr
            new_arrows.add(arr)
            new_pairs.add((identity(node), arr))
            new_pairs.add((arr, identity(c_obj)))

        new_objs = set(sk.objects) | {c_obj}
        new_arrows.add(identity(c_obj))
        new_pairs.add((identity(c_obj), identity(c_obj)))

        next_t = t_prev + 1
        next_sk = Sketch(
            new_objs, new_arrows,
            composable_pairs=frozenset(new_pairs),
            composition=default_composition,
            cones=sk.cones,
            cocones=sk.cocones,
        )
        idx_g = CompositiveGraph(set(pattern.nodes), {identity(n) for n in pattern.nodes})
        base_f = Functor(idx_g, next_sk, {n: n for n in pattern.nodes}, {identity(n): identity(n) for n in pattern.nodes})
        cc = Cocone(c_obj, base_f, injs)
        next_sk.cocones = sk.cocones + (cc,)

        if concept_name in self.concepts:
            existing = self.concepts[concept_name]
            updated = ConceptColimit(
                concept=c_obj,
                level=max(existing.level, pattern.level + 1),
                patterns=existing.patterns + (pattern,),
                cocones=existing.cocones + (cc,),
            )
        else:
            updated = ConceptColimit(concept=c_obj, level=pattern.level + 1, patterns=(pattern,), cocones=(cc,))

        self.concepts[concept_name] = updated
        self.states[next_t] = next_sk
        incl = Functor(sk, next_sk, {o: o for o in sk.objects}, {a: a for a in sk.arrows})
        self.transitions.append(TransitionFunctor(t_prev, next_t, incl, f"Complexification: {concept_name}"))
        return updated

    def find_analogous_patterns(self, pattern_name: str) -> list[Pattern]:
        for col in self.concepts.values():
            if pattern_name in [p.name for p in col.patterns]:
                return [p for p in col.patterns if p.name != pattern_name]
        return []

    def consolidate_new_observations(self, new_nodes: list[str], new_edges: list[tuple[str, str, str]]) -> int:
        t_prev = self.current_time
        sk = self.states[t_prev]
        objs = set(sk.objects)
        arrs = set(sk.arrows)
        pairs = set(sk.composables)

        for n in new_nodes:
            obj = Object(n)
            if obj not in objs:
                objs.add(obj)
                arrs.add(identity(obj))
                pairs.add((identity(obj), identity(obj)))

        for src, label, dst in new_edges:
            o_s, o_d = Object(src), Object(dst)
            for o in (o_s, o_d):
                if o not in objs:
                    objs.add(o)
                    arrs.add(identity(o))
                    pairs.add((identity(o), identity(o)))
            arr = Arrow(o_s, label, o_d)
            arrs.add(arr)
            pairs.add((identity(o_s), arr))
            pairs.add((arr, identity(o_d)))

        t_next = t_prev + 1
        next_sk = Sketch(objs, arrs, composable_pairs=frozenset(pairs), composition=default_composition, cones=sk.cones, cocones=sk.cocones)
        self.states[t_next] = next_sk
        incl = Functor(sk, next_sk, {o: o for o in sk.objects}, {a: a for a in sk.arrows})
        self.transitions.append(TransitionFunctor(t_prev, t_next, incl, "Absorption d'observations"))
        return t_next

import json
from pathlib import Path

def save_mes_to_file(mes: MemoryEvolutiveSystem, filepath: str | Path) -> None:
    """Sauvegarde les concepts-colimites et patterns d'un MES sur disque (JSON)."""
    data = {
        "concepts": {
            cname: {
                "level": col.level,
                "patterns": [
                    {"name": p.name, "level": p.level, "nodes": [str(n.value) for n in p.nodes]}
                    for p in col.patterns
                ],
            }
            for cname, col in mes.concepts.items()
        }
    }
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def load_mes_from_file(filepath: str | Path) -> MemoryEvolutiveSystem:
    """Recharge un MES depuis un fichier JSON persistant."""
    mes = MemoryEvolutiveSystem()
    p = Path(filepath)
    if not p.exists() or p.stat().st_size == 0:
        return mes
    raw = json.loads(p.read_text(encoding="utf-8"))
    for cname, cdata in raw.get("concepts", {}).items():
        for pdata in cdata.get("patterns", []):
            nodes = pdata.get("nodes", [])
            mes.consolidate_new_observations(nodes, [])
            pat = Pattern(pdata["name"], pdata.get("level", 0), tuple(Object(n) for n in nodes))
            mes.bind_pattern_to_concept(cname, pat)
    return mes
