# democratic_ai/core.py

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

# =====================================================================
# 1. STRUCTURES DE BASE (Immuables, hachables et optimisées mémoire)
# =====================================================================

@dataclass(frozen=True, slots=True)
class Object:
    value: Any

    def __repr__(self) -> str:
        return f"Obj({self.value})"


@dataclass(frozen=True, slots=True)
class Arrow:
    dom: Object
    value: Any
    cod: Object

    def __repr__(self) -> str:
        return f"{self.value}:{self.dom.value}->{self.cod.value}"


def identity(obj: Object) -> Arrow:
    return Arrow(obj, f"id_{obj.value}", obj)


def default_composition(v1: Any, v2: Any) -> Any:
    if isinstance(v1, str) and v1.startswith("id_"):
        return v2
    if isinstance(v2, str) and v2.startswith("id_"):
        return v1
    return f"{v1};{v2}"


# =====================================================================
# 2. GRAPHES COMPOSITIFS ET CATÉGORIES
# =====================================================================

class CompositiveGraph:
    __slots__ = ("objects", "arrows", "composition", "_comp_cache")

    def __init__(
        self,
        objects: Iterable[Object] = (),
        arrows: Iterable[Arrow] = (),
        composition: Callable[[Any, Any], Any] = default_composition,
        composable_pairs: Iterable[tuple[Arrow, Arrow]] = (),
    ):
        self.objects: frozenset[Object] = frozenset(objects)
        self.arrows: frozenset[Arrow] = frozenset(arrows)
        self.composition = composition
        self._comp_cache: dict[tuple[Arrow, Arrow], Arrow] = {}

        for a1, a2 in composable_pairs:
            if a1.cod != a2.dom:
                raise ValueError(f"Flèches non composables : {a1} et {a2}")
            res = Arrow(a1.dom, self.composition(a1.value, a2.value), a2.cod)
            if res not in self.arrows:
                raise ValueError(f"La composée {res} est absente du graphe.")
            self._comp_cache[(a1, a2)] = res

    @property
    def composables(self) -> tuple[tuple[Arrow, Arrow], ...]:
        return tuple(self._comp_cache.keys())

    def dual(self) -> CompositiveGraph:
        """Graphe à composition dual G^op (C. Lair, Diagrammes 45-46, §2.1.b)."""
        dual_arrows = {Arrow(a.cod, a.value, a.dom) for a in self.arrows}
        dual_pairs = [(Arrow(a2.cod, a2.value, a2.dom), Arrow(a1.cod, a1.value, a1.dom)) for a1, a2 in self.composables]
        return CompositiveGraph(
            self.objects,
            dual_arrows,
            composition=lambda v2, v1: self.composition(v1, v2),
            composable_pairs=dual_pairs,
        )

    def compose(self, a1: Arrow, a2: Arrow) -> Arrow:
        # Lookup en O(1) grâce au cache
        try:
            return self._comp_cache[(a1, a2)]
        except KeyError:
            if a1.cod != a2.dom:
                raise ValueError(f"Incomposable: {a1.cod} != {a2.dom}")
            res = Arrow(a1.dom, self.composition(a1.value, a2.value), a2.cod)
            self._comp_cache[(a1, a2)] = res
            return res


class GraphBuilder:
    """
    Construit un CompositiveGraph saturé par composition à partir de générateurs,
    des identités et d'équations de chemins (u_1, ..., u_n) == (v_1, ..., v_m).
    """
    __slots__ = ("objects", "generators", "equations", "max_depth")

    def __init__(
        self,
        objects: Iterable[Object],
        generators: Iterable[Arrow],
        equations: Iterable[tuple[tuple[Arrow, ...], tuple[Arrow, ...]]] = (),
        max_depth: int = 3,
    ):
        self.objects = set(objects)
        # Inclure systématiquement les identités dans les générateurs
        self.generators = set(generators) | {identity(o) for o in self.objects}
        self.equations = list(equations)
        self.max_depth = max_depth

    
    def build(self) -> tuple[set[Object], set[Arrow], list[tuple[Arrow, Arrow]], Callable[[Any, Any], Any]]:
        parent: dict[tuple[Arrow, ...], tuple[Arrow, ...]] = {}

        def find(p: tuple[Arrow, ...]) -> tuple[Arrow, ...]:
            if p not in parent:
                parent[p] = p
            while parent[p] != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        def union(p1: tuple[Arrow, ...], p2: tuple[Arrow, ...]):
            r1, r2 = find(p1), find(p2)
            if r1 != r2:
                if len(r2) >= len(r1):
                    parent[r2] = r1
                else:
                    parent[r1] = r2

        # 1. Générer tous les chemins composables jusqu'à max_depth
        by_dom: dict[Object, list[Arrow]] = {o: [] for o in self.objects}
        for g in self.generators:
            by_dom[g.dom].append(g)

        paths_by_len: dict[int, list[tuple[Arrow, ...]]] = {
            1: [(g,) for g in self.generators]
        }
        for length in range(2, self.max_depth + 1):
            curr_paths = []
            for p in paths_by_len[length - 1]:
                for nxt in by_dom[p[-1].cod]:
                    curr_paths.append(p + (nxt,))
            paths_by_len[length] = curr_paths

        all_paths = [p for plist in paths_by_len.values() for p in plist]
        for p in all_paths:
            find(p)

        # 2. Ajouter les lois d'identité (id_A ; f == f et f ; id_B == f)
        id_by_obj = {o: identity(o) for o in self.objects}
        for g in self.generators:
            p_id_dom = (id_by_obj[g.dom], g)
            p_id_cod = (g, id_by_obj[g.cod])
            if p_id_dom in parent:
                union((g,), p_id_dom)
            if p_id_cod in parent:
                union((g,), p_id_cod)

        # 3. Saturation par congruence jusqu'au point fixe
        changed = True
        while changed:
            changed = False
            for lhs, rhs in self.equations:
                if find(lhs) != find(rhs):
                    union(lhs, rhs)
                    changed = True

            for p in all_paths:
                if len(p) >= 2:
                    sub_l, sub_r = find(p[:-1]), find(p[1:])
                    cand1 = sub_l + (p[-1],)
                    cand2 = (p[0],) + sub_r
                    if cand1 in parent and find(p) != find(cand1):
                        union(p, cand1)
                        changed = True
                    if cand2 in parent and find(p) != find(cand2):
                        union(p, cand2)
                        changed = True

        # 4. Construire les flèches canoniques et la table de composition
        rep_to_arrow: dict[tuple[Arrow, ...], Arrow] = {}
        for p in all_paths:
            r = find(p)
            if r not in rep_to_arrow:
                if len(r) == 1:
                    rep_to_arrow[r] = r[0]
                else:
                    label = ";".join(str(a.value) for a in r)
                    rep_to_arrow[r] = Arrow(r[0].dom, label, r[-1].cod)

        final_arrows = set(rep_to_arrow.values())
        comp_rules: dict[tuple[Any, Any], Any] = {}
        composable_pairs: list[tuple[Arrow, Arrow]] = []

        for r1, a1 in rep_to_arrow.items():
            for r2, a2 in rep_to_arrow.items():
                if a1.cod == a2.dom:
                    combined = r1 + r2
                    if combined in parent:
                        a3 = rep_to_arrow[find(combined)]
                        comp_rules[(a1.value, a2.value)] = a3.value
                        composable_pairs.append((a1, a2))

        for a in final_arrows:
            id_d = identity(a.dom)
            id_c = identity(a.cod)
            if (id_d.value, a.value) not in comp_rules:
                comp_rules[(id_d.value, a.value)] = a.value
                composable_pairs.append((id_d, a))
            if (a.value, id_c.value) not in comp_rules:
                comp_rules[(a.value, id_c.value)] = a.value
                composable_pairs.append((a, id_c))

        def auto_comp(v1: Any, v2: Any) -> Any:
            return comp_rules[(v1, v2)]

        return self.objects, final_arrows, composable_pairs, auto_comp



class Category(CompositiveGraph):
    __slots__ = ()

    def __init__(
        self,
        objects: Iterable[Object] = (),
        arrows: Iterable[Arrow] = (),
        composition: Callable[[Any, Any], Any] = default_composition,
    ):
        obj_set = set(objects)
        arr_set = set(arrows)
        for o in obj_set:
            arr_set.add(identity(o))

        # Indexation par domaine pour éviter O(|A|^2)
        by_dom: dict[Object, list[Arrow]] = {o: [] for o in obj_set}
        for a in arr_set:
            if a.dom not in by_dom or a.cod not in by_dom:
                raise ValueError(f"Objet manquant pour la flèche {a}")
            by_dom[a.dom].append(a)

        pairs = []
        for a1 in arr_set:
            for a2 in by_dom[a1.cod]:
                pairs.append((a1, a2))

        super().__init__(obj_set, arr_set, composition, pairs)


# =====================================================================
# 3. FONCTEURS, CÔNES ET COCÔNES
# =====================================================================

class Functor:
    __slots__ = ("dom", "cod", "obj_map", "arr_map")

    def __init__(
        self,
        dom: CompositiveGraph,
        cod: CompositiveGraph,
        obj_map: dict[Object, Object],
        arr_map: dict[Arrow, Arrow],
    ):
        self.dom = dom
        self.cod = cod
        self.obj_map = dict(obj_map)
        self.arr_map = dict(arr_map)

        # Validation rapide O(|O| + |A| + |C|)
        for o in dom.objects:
            if self.obj_map.get(o) not in cod.objects:
                raise ValueError(f"Objet {o} mal mappé.")

        for a in dom.arrows:
            fa = self.arr_map.get(a)
            if fa not in cod.arrows:
                raise ValueError(f"Flèche {a} mal mappée.")
            if fa.dom != self.obj_map[a.dom] or fa.cod != self.obj_map[a.cod]:
                raise ValueError(f"Incohérence domaine/codomaine pour {a} -> {fa}")

        for a1, a2 in dom.composables:
            lhs = self.arr_map[dom.compose(a1, a2)]
            rhs = cod.compose(self.arr_map[a1], self.arr_map[a2])
            if lhs != rhs:
                raise ValueError(f"Fonctorialité violée pour ({a1}, {a2}): {lhs} != {rhs}")


    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Functor):
            return False
        return (
            self.dom == other.dom
            and self.cod == other.cod
            and self.obj_map == other.obj_map
            and self.arr_map == other.arr_map
        )

    def __hash__(self) -> int:
        return hash((
            self.dom,
            self.cod,
            tuple(sorted(self.obj_map.items(), key=lambda kv: str(kv[0].value))),
            tuple(sorted(self.arr_map.items(), key=lambda kv: str(kv[0].value))),
        ))

    def __hash__(self) -> int:
        return hash((
            self.dom,
            self.cod,
            tuple(sorted(self.obj_map.items(), key=lambda kv: str(kv[0].value))),
            tuple(sorted(self.arr_map.items(), key=lambda kv: str(kv[0].value))),
        ))

    def dual(self) -> Functor:
        """Foncteur dual f^op : G^op -> G'^op (C. Lair, Diagrammes 45-46, §2.2.b)."""
        return Functor(
            dom=self.dom.dual(),
            cod=self.cod.dual(),
            obj_map=dict(self.obj_map),
            arr_map={
                Arrow(k.cod, k.value, k.dom): Arrow(v.cod, v.value, v.dom)
                for k, v in self.arr_map.items()
            },
        )

@dataclass(frozen=True, slots=True)
class Cone:
    """Cône projectif : sommet S et projections p_i : S -> Base(i)."""
    summit: Object
    base: Functor
    projections: dict[Object, Arrow]

    def __post_init__(self):
        target = self.base.cod
        for i in self.base.dom.objects:
            p = self.projections.get(i)
            if p is None or p.dom != self.summit or p.cod != self.base.obj_map[i]:
                raise ValueError(f"Projection invalide au sommet {i}")

        # Commutativité des triangles : Base(u) o p_i == p_j pour u: i -> j
        for u in self.base.dom.arrows:
            pi = self.projections[u.dom]
            pj = self.projections[u.cod]
            fu = self.base.arr_map[u]
            if target.compose(pi, fu) != pj:
                raise ValueError(f"Le cône ne commute pas sur la flèche {u}")


@dataclass(frozen=True, slots=True)
class Cocone:
    """Cocône inductif : sommet S et injections q_i : Base(i) -> S."""
    summit: Object
    base: Functor
    injections: dict[Object, Arrow]

    def __post_init__(self):
        target = self.base.cod
        for i in self.base.dom.objects:
            q = self.injections.get(i)
            if q is None or q.cod != self.summit or q.dom != self.base.obj_map[i]:
                raise ValueError(f"Injection invalide au sommet {i}")

        # Commutativité des triangles : q_j o Base(u) == q_i pour u: i -> j
        for u in self.base.dom.arrows:
            qi = self.injections[u.dom]
            qj = self.injections[u.cod]
            fu = self.base.arr_map[u]
            if target.compose(fu, qj) != qi:
                raise ValueError(f"Le cocône ne commute pas sur la flèche {u}")


# =====================================================================
# 4. ESQUISSE (SKETCH) ET MODÈLE DANS SET
# =====================================================================

class Sketch(CompositiveGraph):
    __slots__ = ("cones", "cocones")

    def __init__(
        self,
        objects: Iterable[Object] = (),
        arrows: Iterable[Arrow] = (),
        composable_pairs: Iterable[tuple[Arrow, Arrow]] = (),
        cones: Iterable[Cone] = (),
        cocones: Iterable[Cocone] = (),
        composition: Callable[[Any, Any], Any] = default_composition,
    ):
        super().__init__(objects, arrows, composition, composable_pairs)
        self.cones: tuple[Cone, ...] = tuple(cones)
        self.cocones: tuple[Cocone, ...] = tuple(cocones)
    def to_dot(self, include_identities: bool = False) -> str:
        lines = [
            "digraph Sketch {",
            '  rankdir=LR;',
            '  node [shape=ellipse, style=filled, fillcolor="#eef6ff", fontname="Helvetica"];',
            '  edge [fontname="Helvetica", fontsize=10];',
        ]
        for o in sorted(self.objects, key=lambda x: str(x.value)):
            lines.append(f'  "{o.value}" [label="{o.value}"];')

        for a in sorted(self.arrows, key=lambda x: (str(x.dom.value), str(x.value))):
            val_str = str(a.value)
            if not include_identities and val_str.startswith("id_"):
                continue
            style = "dashed,color=gray50" if ";" in val_str else "solid,color=black"
            lines.append(f'  "{a.dom.value}" -> "{a.cod.value}" [label="{val_str}", style={style}];')

        for idx, cone in enumerate(self.cones):
            lines.append(f'  subgraph cluster_cone_{idx} {{')
            lines.append(f'    label="Cone Limite (sommet: {cone.summit.value})";')
            lines.append('    style=dashed; color="#2b7bba";')
            for i, p in cone.projections.items():
                lines.append(
                    f'    "{p.dom.value}" -> "{p.cod.value}" '
                    f'[label="{p.value} [proj:{i.value}]", color="#2b7bba", penwidth=1.5];'
                )
            lines.append("  }")

        for idx, cocone in enumerate(self.cocones):
            lines.append(f'  subgraph cluster_cocone_{idx} {{')
            lines.append(f'    label="Cocone Colimite (sommet: {cocone.summit.value})";')
            lines.append('    style=dashed; color="#c94a4a";')
            for i, q in cocone.injections.items():
                lines.append(
                    f'    "{q.dom.value}" -> "{q.cod.value}" '
                    f'[label="{q.value} [inj:{i.value}]", color="#c94a4a", penwidth=1.5];'
                )
            lines.append("  }")

        lines.append("}")
        return "\n".join(lines)

    def render_svg(self, output_path: str = "sketch.svg", include_identities: bool = False) -> str:
        """Génère un fichier SVG si l'outil système 'dot' (Graphviz) est installé."""
        import shutil
        import subprocess

        dot_bin = shutil.which("dot")
        if dot_bin is None:
            raise RuntimeError(
                "L'exécutable Graphviz 'dot' est introuvable. Utilisez sketch.save_html() à la place."
            )
        dot_src = self.to_dot(include_identities=include_identities)
        svg_bytes = subprocess.check_output([dot_bin, "-Tsvg"], input=dot_src.encode("utf-8"))
        with open(output_path, "wb") as f:
            f.write(svg_bytes)
        return output_path

    def save_html(self, output_path: str = "sketch.html", include_identities: bool = False) -> str:
        """Génère une page HTML autonome affichant le graphe vectoriel sans installation locale."""
        import json

        dot_src = self.to_dot(include_identities=include_identities)
        viz_cdn = "https://" + "cdn.jsdelivr.net/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"
        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Visualisation de l'esquisse</title>
  <script src="{viz_cdn}"></script>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 20px; background: #f8fafc; }}
    #graph {{ background: white; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px; overflow: auto; }}
  </style>
</head>
<body>
  <h2>Diagramme de l'esquisse</h2>
  <div id="graph">Rendu du graphe en cours...</div>
  <script>
    const dot = {json.dumps(dot_src)};
    Viz.instance().then(viz => {{
      const svg = viz.renderSVGElement(dot);
      const container = document.getElementById("graph");
      container.innerHTML = "";
      container.appendChild(svg);
    }});
  </script>
</body>
</html>"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        return output_path




class SetModel:
    """
    Réalisation (Modèle) d'une esquisse dans la catégorie FinSet.
    - sets : Object -> frozenset (ou tuple) d'éléments
    - funcs : Arrow -> dict représentant l'application (x -> f(x))
    """
    __slots__ = ("sketch", "sets", "funcs")

    def __init__(
        self,
        sketch: Sketch,
        sets: dict[Object, Iterable[Any]],
        funcs: dict[Arrow, dict[Any, Any]],
    ):
        self.sketch = sketch
        self.sets = {o: tuple(sets[o]) for o in sketch.objects}
        self.funcs = funcs

        self._validate_graph()
        self._validate_cones()
        self._validate_cocones()

    def _validate_graph(self):
        for a in self.sketch.arrows:
            f = self.funcs[a]
            dom_el = self.sets[a.dom]
            cod_el = set(self.sets[a.cod])
            if len(f) != len(dom_el) or any(f[x] not in cod_el for x in dom_el):
                raise ValueError(f"Fonction invalide pour {a}")

        for a1, a2 in self.sketch.composables:
            a3 = self.sketch.compose(a1, a2)
            f1, f2, f3 = self.funcs[a1], self.funcs[a2], self.funcs[a3]
            if any(f2[f1[x]] != f3[x] for x in self.sets[a1.dom]):
                raise ValueError(f"Composition non respectée dans Set pour {a1}; {a2}")

    def _validate_cones(self):
        """Vérifie que chaque cône est transformé en limite projective dans Set."""
        for cone in self.sketch.cones:
            idx_objs = tuple(cone.base.dom.objects)
            idx_pos = {o: k for k, o in enumerate(idx_objs)}
            base_arrows = cone.base.dom.arrows

            # Calcul de la limite canonique par backtracking élagué
            limit_tuples: set[tuple[Any, ...]] = set()
            current = [None] * len(idx_objs)

            def backtrack(k: int):
                if k == len(idx_objs):
                    limit_tuples.add(tuple(current))
                    return
                obj_k = idx_objs[k]
                for val in self.sets[cone.base.obj_map[obj_k]]:
                    current[k] = val
                    # Vérifier immédiatement les contraintes déjà instanciées
                    ok = True
                    for u in base_arrows:
                        i, j = idx_pos[u.dom], idx_pos[u.cod]
                        if i <= k and j <= k:
                            fu = self.funcs[cone.base.arr_map[u]]
                            if fu[current[i]] != current[j]:
                                ok = False
                                break
                    if ok:
                        backtrack(k + 1)

            backtrack(0)
            # L'application universelle S -> Lim doit être une bijection
            summit_el = self.sets[cone.summit]
            if len(summit_el) != len(limit_tuples):
                raise ValueError(
                    f"Cône non-limite (cardinalité) : {len(summit_el)} != {len(limit_tuples)}"
                )

            seen = set()
            projs = [self.funcs[cone.projections[o]] for o in idx_objs]
            for s in summit_el:
                tup = tuple(p[s] for p in projs)
                if tup not in limit_tuples or tup in seen:
                    raise ValueError(
                        f"Cône non-limite : l'élément {s} donne {tup} invalide ou dupliqué"
                    )
                seen.add(tup)

    def _validate_cocones(self):
        """Vérifie que chaque cocône est transformé en colimite inductive dans Set."""
        for cocone in self.sketch.cocones:
            idx_objs = tuple(cocone.base.dom.objects)
            # Union-Find sur la somme disjointe des ensembles de la base
            parent: dict[tuple[Object, Any], tuple[Object, Any]] = {}

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def union(x, y):
                rx, ry = find(x), find(y)
                if rx != ry:
                    parent[rx] = ry

            for o in idx_objs:
                for el in self.sets[cocone.base.obj_map[o]]:
                    parent[(o, el)] = (o, el)

            for u in cocone.base.dom.arrows:
                fu = self.funcs[cocone.base.arr_map[u]]
                for el in self.sets[cocone.base.obj_map[u.dom]]:
                    union((u.dom, el), (u.cod, fu[el]))

            num_classes = sum(1 for k, v in parent.items() if k == v)
            summit_el = set(self.sets[cocone.summit])
            if len(summit_el) != num_classes:
                raise ValueError(
                    f"Cocône non-colimite : {len(summit_el)} != {num_classes}"
                )

            # Vérifier que l'application universelle Colim -> S est bijective
            images_by_root: dict[tuple[Object, Any], Any] = {}
            for o in idx_objs:
                q = self.funcs[cocone.injections[o]]
                for el in self.sets[cocone.base.obj_map[o]]:
                    root = find((o, el))
                    val = q[el]
                    if root in images_by_root and images_by_root[root] != val:
                        raise ValueError("Cocône non-commutatif dans Set")
                    images_by_root[root] = val

            if set(images_by_root.values()) != summit_el:
                raise ValueError("Cocône non-colimite : non surjectif")


@dataclass(frozen=True, slots=True)
class SetModelMorphism:
    """
    Morphisme entre deux modèles M et N d'une même esquisse dans Set.
    components : Object -> dict associant chaque x in M(O) à alpha_O(x) in N(O).
    """
    dom: SetModel
    cod: SetModel
    components: dict[Object, dict[Any, Any]]

    def __post_init__(self):
        if self.dom.sketch is not self.cod.sketch:
            raise ValueError("Les deux modèles doivent partager la même esquisse.")

        sketch = self.dom.sketch

        # 1. Vérifier que chaque composante est une application bien définie M(O) -> N(O)
        for o in sketch.objects:
            alpha_o = self.components.get(o)
            dom_set = self.dom.sets[o]
            cod_set = set(self.cod.sets[o])
            if alpha_o is None or len(alpha_o) != len(dom_set):
                raise ValueError(f"Composante manquante ou incomplète sur {o}")
            if any(alpha_o[x] not in cod_set for x in dom_set):
                raise ValueError(f"Image hors codomaine pour la composante sur {o}")

        # 2. Condition de naturalité : N(f) o alpha_A == alpha_B o M(f)
        for f in sketch.arrows:
            alpha_dom = self.components[f.dom]
            alpha_cod = self.components[f.cod]
            m_f = self.dom.funcs[f]
            n_f = self.cod.funcs[f]

            for x in self.dom.sets[f.dom]:
                if n_f[alpha_dom[x]] != alpha_cod[m_f[x]]:
                    raise ValueError(
                        f"Naturalité violée sur {f} pour x={x} : "
                        f"{n_f[alpha_dom[x]]} != {alpha_cod[m_f[x]]}"
                    )


if __name__ == "__main__":
    print("=" * 65)
    print("ÉTAPE 1 : DÉFINITION DES GÉNÉRATEURS ET ÉQUATIONS DE L'ESQUISSE")
    print("=" * 65)

    O_1, O_M, O_M2 = Object("1"), Object("M"), Object("M2")
    id_1, id_M, id_M2 = identity(O_1), identity(O_M), identity(O_M2)

    e = Arrow(O_1, "e", O_M)
    m = Arrow(O_M2, "m", O_M)
    p1 = Arrow(O_M2, "p1", O_M)
    p2 = Arrow(O_M2, "p2", O_M)
    t_M = Arrow(O_M, "!", O_1)
    u_left = Arrow(O_M, "<e!, id>", O_M2)

    equations = [
        ((u_left, p1), (t_M, e)),  # p1 o <e!, id> = e o !
        ((u_left, p2), (id_M,)),   # p2 o <e!, id> = id_M
        ((u_left, m), (id_M,)),    # m o <e!, id> = id_M (axiome d'unité à gauche)
    ]

    print("Objets :", {O_1, O_M, O_M2})
    print("Générateurs :", [e, m, p1, p2, t_M, u_left])
    print("Équations imposées :")
    for lhs, rhs in equations:
        lhs_str = " ; ".join(a.value for a in lhs)
        rhs_str = " ; ".join(a.value for a in rhs)
        print(f"  - ({lhs_str})  ==  ({rhs_str})")

    print("\n" + "=" * 65)
    print("ÉTAPE 2 : CLÔTURE PAR COMPOSITION (GraphBuilder)")
    print("=" * 65)

    objs, arrows, pairs, auto_comp = GraphBuilder(
        objects={O_1, O_M, O_M2},
        generators={e, m, p1, p2, t_M, u_left},
        equations=equations,
        max_depth=2,
    ).build()

    sketch = Sketch(objs, arrows, pairs, composition=auto_comp)

    print(f"Nombre total de flèches après saturation : {len(sketch.arrows)}")
    for arr in sorted(sketch.arrows, key=lambda a: (a.dom.value, a.value)):
        print(f"  - {arr}")

    print(f"\nRègles de composition non-triviales ({len(sketch.composables)} paires au total) :")
    for a1, a2 in sorted(sketch.composables, key=lambda p: (p[0].value, p[1].value)):
        if not a1.value.startswith("id_") and not a2.value.startswith("id_"):
            res = sketch.compose(a1, a2)
            print(f"  - ({a1.value}) ; ({a2.value})  =  {res.value}")

    print("\n" + "=" * 65)
    print("ÉTAPE 3 : AJOUT DU CÔNE PRODUIT (M2 = M x M)")
    print("=" * 65)

    I1, I2 = Object("i1"), Object("i2")
    disc_2 = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    cone_prod = Cone(
        summit=O_M2,
        base=Functor(
            disc_2,
            sketch,
            {I1: O_M, I2: O_M},
            {identity(I1): id_M, identity(I2): id_M},
        ),
        projections={I1: p1, I2: p2},
    )
    sketch.cones = (cone_prod,)
    print(f"Cône créé : sommet={cone_prod.summit}, projections={cone_prod.projections}")

    print("\n" + "=" * 65)
    print("ÉTAPE 4 : INSTANCIATION DES MODÈLES (Z/4Z, +) ET (Z/2Z, +)")
    print("=" * 65)

    def make_zn_model(n: int) -> SetModel:
        zn = tuple(range(n))
        zn2 = tuple((a, b) for a in zn for b in zn)
        dom_sets = {O_1: ("*",), O_M: zn, O_M2: zn2}

        base_funcs = {
            id_1: {"*": "*"},
            id_M: {x: x for x in zn},
            id_M2: {xy: xy for xy in zn2},
            e: {"*": 0},
            m: {(a, b): (a + b) % n for (a, b) in zn2},
            p1: {(a, b): a for (a, b) in zn2},
            p2: {(a, b): b for (a, b) in zn2},
            t_M: {x: "*" for x in zn},
            u_left: {x: (0, x) for x in zn},
        }
        gen_by_val = {g.value: g for g in base_funcs}

        full_funcs = dict(base_funcs)
        for arr in sketch.arrows:
            if arr not in full_funcs:
                parts = arr.value.split(";")
                res_map = {}
                for x in dom_sets[arr.dom]:
                    curr = x
                    for p in parts:
                        curr = base_funcs[gen_by_val[p]][curr]
                    res_map[x] = curr
                full_funcs[arr] = res_map

        return SetModel(sketch, dom_sets, full_funcs)

    Z4 = make_zn_model(4)
    print("Modèle Z4 validé :")
    print(f"  - Z4(1)  = {Z4.sets[O_1]}")
    print(f"  - Z4(M)  = {Z4.sets[O_M]}")
    print(f"  - Z4(M2) = {len(Z4.sets[O_M2])} couples {Z4.sets[O_M2][:4]}...")
    print(f"  - Table Z4(m) : {Z4.funcs[m]}")

    Z2 = make_zn_model(2)
    print("\nModèle Z2 validé :")
    print(f"  - Z2(M)  = {Z2.sets[O_M]}")
    print(f"  - Table Z2(m) : {Z2.funcs[m]}")

    print("\n" + "=" * 65)
    print("ÉTAPE 5 : VÉRIFICATION DU MORPHISME f : Z/4Z -> Z/2Z")
    print("=" * 65)

    hom = SetModelMorphism(
        dom=Z4,
        cod=Z2,
        components={
            O_1: {"*": "*"},
            O_M: {x: x % 2 for x in range(4)},
            O_M2: {(a, b): (a % 2, b % 2) for a in range(4) for b in range(4)},
        },
    )

    print("Morphisme validé (tous les diagrammes de naturalité commutent) !")
    print(f"  - Composante sur M : {hom.components[O_M]}")
