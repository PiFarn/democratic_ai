# democratic_ai/cql.py

from __future__ import annotations
from typing import Any, Iterable

from .core import Arrow, Functor, GraphBuilder, Object, SetModel, Sketch, identity


class RelationalSchema:
    """
    Constructeur ergonomique de schéma relationnel catégorique (à la Spivak).
    - entities : noms des tables (ex: ["Employee", "Department"])
    - types : domaines de valeurs finis (ex: {"Name": ("Alice", "Bob")})
    - foreign_keys / attributes : flèches (nom, dom, cod)
    - constraints : équations de chemins (ex: [("manager", "dept"), ("dept",)])
    """

    def __init__(
        self,
        entities: Iterable[str],
        types: dict[str, Iterable[Any]],
        arrows: Iterable[tuple[str, str, str]],
        constraints: Iterable[tuple[tuple[str, ...], tuple[str, ...]]] = (),
        max_depth: int = 3,
    ):
        self.entities = {name: Object(name) for name in entities}
        self.types = {name: Object(name) for name in types}
        self.type_domains = {self.types[k]: tuple(v) for k, v in types.items()}
        self.all_objs = {**self.entities, **self.types}

        self.arrow_map: dict[str, Arrow] = {}
        for name, dom_name, cod_name in arrows:
            arr = Arrow(self.all_objs[dom_name], name, self.all_objs[cod_name])
            self.arrow_map[name] = arr

        eqs = [
            (tuple(self.arrow_map[x] for x in lhs), tuple(self.arrow_map[y] for y in rhs))
            for lhs, rhs in constraints
        ]

        objs, saturated_arrows, pairs, comp = GraphBuilder(
            objects=set(self.all_objs.values()),
            generators=set(self.arrow_map.values()),
            equations=eqs,
            max_depth=max_depth,
        ).build()

        self.sketch = Sketch(objs, saturated_arrows, pairs, composition=comp)

    def populate(
        self,
        tables: dict[str, Iterable[Any]],
        columns: dict[str, dict[Any, Any]],
    ) -> SetModel:
        """
        Instancie une base de données (SetModel) et vérifie automatiquement
        toutes les clés étrangères et contraintes d'intégrité référentielle.
        """
        sets: dict[Object, tuple[Any, ...]] = dict(self.type_domains)
        for ent_name, rows in tables.items():
            sets[self.entities[ent_name]] = tuple(rows)

        funcs: dict[Arrow, dict[Any, Any]] = {}
        for o in self.sketch.objects:
            funcs[identity(o)] = {x: x for x in sets[o]}

        for col_name, mapping in columns.items():
            funcs[self.arrow_map[col_name]] = dict(mapping)

        # Saturation des chemins composés (ex: "manager;dept")
        by_val = {a.value: a for a in funcs}
        for arr in self.sketch.arrows:
            if arr not in funcs:
                parts = str(arr.value).split(";")
                res = {}
                for row in sets[arr.dom]:
                    curr = row
                    for p in parts:
                        curr = funcs[by_val[p]][curr]
                    res[row] = curr
                funcs[arr] = res

        return SetModel(self.sketch, sets, funcs)

    def to_gbnf(self, strict_domains: bool = True, open_types: set[str] | None = None) -> str:
        """Compile le schéma en grammaire GBNF souple (UTF-8, nombres/booléens, domaines optionnels)."""
        open_set = open_types or set()
        rules = [
            'root ::= "{" ws "\\"tables\\"" ws ":" ws tables-obj ws "," ws "\\"relations\\"" ws ":" ws rels-obj ws "}"',
            'ws ::= [ \\t\\n]*',
            'str ::= "\\"" [^"\\\\\\n\\r]+ "\\""',
            'prim ::= str | "-"? [0-9]+ ("." [0-9]+)? | "true" | "false"',
            'str-list ::= "[" ws "]" | "[" ws str (ws "," ws str)* ws "]"',
            'kv-map ::= "{" ws "}" | "{" ws str ws ":" ws prim (ws "," ws str ws ":" ws prim)* ws "}"',
        ]
        t_fields = [f'"\\"{ent}\\"" ws ":" ws str-list' for ent in self.entities]
        rules.append(f'tables-obj ::= "{{" ws {" ws \",\" ws ".join(t_fields) if t_fields else ""} ws "}}"')
    
        r_fields = []
        for name, arr in self.arrow_map.items():
            cod_name = arr.cod.value
            domain = self.type_domains.get(arr.cod)
            if strict_domains and domain and cod_name not in open_set:
                allowed = " | ".join(
                    f'"\\"{v}\\""' if isinstance(v, str) else str(v).lower()
                    for v in domain
                )
                rules.append(f"val-{name} ::= {allowed}")
                rules.append(f'map-{name} ::= "{{" ws "}}" | "{{" ws str ws ":" ws val-{name} (ws "," ws str ws ":" ws val-{name})* ws "}}"')
                r_fields.append(f'"\\"{name}\\"" ws ":" ws map-{name}')
            else:
                r_fields.append(f'"\\"{name}\\"" ws ":" ws kv-map')
    
        rules.append(f'rels-obj ::= "{{" ws {" ws \",\" ws ".join(r_fields) if r_fields else ""} ws "}}"')
        return "\n".join(rules)


def migrate_pullback(schema_mapping: Functor, target_instance: SetModel) -> SetModel:
    """
    Migration de données fonctorielle Delta_F : Mod(T, Set) -> Mod(S, Set).
    Étant donné un foncteur de schémas F : S -> T et une base I sur T,
    extrait la base migrée F*(I) sur S par composition.
    """
    if schema_mapping.cod is not target_instance.sketch:
        raise ValueError("Le codomaine du foncteur doit correspondre au schéma de l'instance.")

    source_sketch = schema_mapping.dom
    if not isinstance(source_sketch, Sketch):
        raise ValueError("Le domaine du foncteur doit être une Sketch.")

    migrated_sets = {
        o_s: target_instance.sets[schema_mapping.obj_map[o_s]]
        for o_s in source_sketch.objects
    }
    migrated_funcs = {
        a_s: dict(target_instance.funcs[schema_mapping.arr_map[a_s]])
        for a_s in source_sketch.arrows
    }
    return SetModel(source_sketch, migrated_sets, migrated_funcs)


def migrate_sigma(
    schema_mapping: Functor,
    source_instance: SetModel,
    fixed_types: dict[Object, Iterable[Any]] | None = None,
    max_steps: int = 30,
) -> SetModel:
    """
    Migration adjointe gauche Sigma_F : Mod(S, Set) -> Mod(T, Set) (Extension de Kan gauche).
    Pousse les données de S vers T le long de F : S -> T par colimite libre :
    - Injecte chaque élément x in I(A) dans J(F(A)) sous forme marquée (A.value, x).
    - Fusionne les images lorsque F(f)(x) = y dans I (quotient par congruence).
    - Préserve les domaines fixes des types d'attributs (fixed_types) si fournis.
    """
    from .free import FreeModelBuilder

    if schema_mapping.dom is not source_instance.sketch:
        raise ValueError("Le domaine du foncteur doit correspondre au schéma de l'instance source.")

    target_sketch = schema_mapping.cod
    if not isinstance(target_sketch, Sketch):
        raise ValueError("Le codomaine du foncteur doit être une Sketch.")

    seed_sets: dict[Object, list[Any]] = {o_t: [] for o_t in target_sketch.objects}
    relations: list[tuple[Object, Any, Any]] = []

    # 1. Injecter les domaines de types fixés (ex: Str, Int) tels quels
    fixed_map = {o: tuple(vals) for o, vals in (fixed_types or {}).items()}
    for o_t, domain_vals in fixed_map.items():
        seed_sets[o_t].extend(domain_vals)

    # 2. Injecter les enregistrements de l'instance source I dans F(A)
    for o_s in source_instance.sketch.objects:
        o_t = schema_mapping.obj_map[o_s]
        for x in source_instance.sets[o_s]:
            if o_t in fixed_map:
                # Si o_t est un type fixé, relier la valeur directe
                if x not in seed_sets[o_t]:
                    seed_sets[o_t].append(x)
            else:
                seed_sets[o_t].append((o_s.value, x))

    # 3. Imposer la fonctorialité : F(f)(inj_A(x)) == inj_B(I(f)(x))
    for a_s in source_instance.sketch.arrows:
        if str(a_s.value).startswith("id_"):
            continue
        a_t = schema_mapping.arr_map[a_s]
        if str(a_t.value).startswith("id_"):
            # Si F écrase la flèche sur une identité, fusionner x et I(f)(x) dans F(dom)
            o_t = schema_mapping.obj_map[a_s.dom]
            for x in source_instance.sets[a_s.dom]:
                fx = source_instance.funcs[a_s][x]
                lhs = x if o_t in fixed_map else (a_s.dom.value, x)
                rhs = fx if o_t in fixed_map else (a_s.cod.value, fx)
                relations.append((o_t, lhs, rhs))
        else:
            o_dom_t = schema_mapping.obj_map[a_s.dom]
            o_cod_t = schema_mapping.obj_map[a_s.cod]
            for x in source_instance.sets[a_s.dom]:
                fx = source_instance.funcs[a_s][x]
                arg = x if o_dom_t in fixed_map else (a_s.dom.value, x)
                img = fx if o_cod_t in fixed_map else (a_s.cod.value, fx)
                relations.append((o_cod_t, (a_t.value, arg), img))

    return FreeModelBuilder(
        sketch=target_sketch,
        seed_sets=seed_sets,
        relations=relations,
        max_steps=max_steps,
    ).build()


def migrate_pi(
    schema_mapping: Functor,
    source_instance: SetModel,
) -> SetModel:
    """
    Migration adjointe droite Pi_F : Mod(S, Set) -> Mod(T, Set) (Extension de Kan droite).
    Calcule les jointures relationnelles le long de F : S -> T par limite :
    Pour chaque objet B in T, Pi_F(I)(B) est l'ensemble des familles compatibles
    (x_{(A, u)} in I(A)) indexées par les objets (A, u : B -> F(A)) de la catégorie virgule (B | F),
    telles que I(f)(x_{(A, u)}) = x_{(A', u ; F(f))} pour toute flèche f : A -> A' dans S.
    """
    if schema_mapping.dom is not source_instance.sketch:
        raise ValueError("Le domaine du foncteur doit correspondre au schéma de l'instance source.")

    target_sketch = schema_mapping.cod
    if not isinstance(target_sketch, Sketch):
        raise ValueError("Le codomaine du foncteur doit être une Sketch.")

    source_sketch = schema_mapping.dom

    # 1. Construire les objets de la catégorie virgule (B | F) pour chaque B in T :
    #    comma_objs[B] = liste de paires (A in S, u : B -> F(A) in T)
    comma_objs: dict[Object, list[tuple[Object, Arrow]]] = {}
    for b in target_sketch.objects:
        objs_b = []
        for a in sorted(source_sketch.objects, key=lambda o: str(o.value)):
            fa = schema_mapping.obj_map[a]
            for u in sorted(target_sketch.arrows, key=lambda ar: str(ar.value)):
                if u.dom == b and u.cod == fa:
                    objs_b.append((a, u))
        comma_objs[b] = objs_b

    # 2. Résoudre les sections compatibles par backtracking élagué pour chaque B in T
    pi_sets: dict[Object, tuple[tuple[Any, ...], ...]] = {}
    comma_index: dict[Object, dict[tuple[Object, Arrow], int]] = {}

    for b in target_sketch.objects:
        c_list = comma_objs[b]
        idx_map = {pair: k for k, pair in enumerate(c_list)}
        comma_index[b] = idx_map

        # Pré-calculer les contraintes internes au diagramme (B | F) :
        # pour f : A -> A' dans S, si u' == u ; F(f), alors I(f)(sec[A, u]) == sec[A', u']
        constraints: list[tuple[int, int, dict[Any, Any]]] = []
        for k1, (a1, u1) in enumerate(c_list):
            for f in source_sketch.arrows:
                if f.dom == a1:
                    ff = schema_mapping.arr_map[f]
                    u2 = target_sketch.compose(u1, ff)
                    k2 = idx_map.get((f.cod, u2))
                    if k2 is not None:
                        constraints.append((k1, k2, source_instance.funcs[f]))

        valid_sections: list[tuple[Any, ...]] = []
        current = [None] * len(c_list)

        def backtrack(pos: int):
            if pos == len(c_list):
                valid_sections.append(tuple(current))
                return
            a_pos, _ = c_list[pos]
            for val in source_instance.sets[a_pos]:
                current[pos] = val
                ok = True
                for k1, k2, func_f in constraints:
                    if k1 <= pos and k2 <= pos:
                        if func_f[current[k1]] != current[k2]:
                            ok = False
                            break
                if ok:
                    backtrack(pos + 1)

        backtrack(0)
        pi_sets[b] = tuple(valid_sections)

    # 3. Construire les fonctions Pi_F(I)(g) : Pi_F(I)(B) -> Pi_F(I)(B') pour chaque g : B -> B' dans T
    #    Précomposition : (g*(sec))[(A', u')] = sec[(A', g ; u')]
    pi_funcs: dict[Arrow, dict[Any, Any]] = {}
    for g in target_sketch.arrows:
        b, b_prime = g.dom, g.cod
        c_prime = comma_objs[b_prime]
        idx_b = comma_index[b]

        pull_indices = [
            idx_b[(a_prime, target_sketch.compose(g, u_prime))]
            for (a_prime, u_prime) in c_prime
        ]
        pi_funcs[g] = {
            sec: tuple(sec[i] for i in pull_indices)
            for sec in pi_sets[b_prime]
        }

    return SetModel(target_sketch, pi_sets, pi_funcs)


def export_migration_report(
    schema_mapping: Functor,
    source_instance: SetModel,
    migrated_instance: SetModel,
    migration_kind: str = "Sigma_F",
    title: str = "Rapport de Migration Fonctorielle",
    output_path: str = "migration_report.html",
) -> str:
    """
    Génère une page HTML interactive comparant les tables d'une base source I
    et de la base migrée (Delta_F(I), Sigma_F(I) ou Pi_F(I)) le long de F : S -> T.
    """
    import html
    import json

    def render_instance_tables(inst: SetModel) -> str:
        blocks = []
        sk = inst.sketch
        for o in sorted(sk.objects, key=lambda x: str(x.value)):
            rows = inst.sets[o]
            out_arrows = sorted(
                [a for a in sk.arrows if a.dom == o and not str(a.value).startswith("id_") and ";" not in str(a.value)],
                key=lambda a: str(a.value),
            )
            headers = ["ID / Clé"] + [f"{a.value} (&rarr; {a.cod.value})" for a in out_arrows]
            th_html = "".join(f"<th>{h}</th>" for h in headers)
            tr_list = []
            for r in rows:
                vals = [f"<td><strong>{html.escape(str(r))}</strong></td>"]
                for a in out_arrows:
                    vals.append(f"<td>{html.escape(str(inst.funcs[a][r]))}</td>")
                tr_list.append(f"<tr>{''.join(vals)}</tr>")
            body = "".join(tr_list) if tr_list else f'<tr><td colspan="{len(headers)}"><em>(vide)</em></td></tr>'
            blocks.append(
                f"<h3>Table {html.escape(str(o.value))} ({len(rows)} lignes)</h3>"
                f'<table class="db"><thead><tr>{th_html}</tr></thead><tbody>{body}</tbody></table>'
            )
        return "".join(blocks)

    mapping_rows = "".join(
        f"<tr><td>{html.escape(str(k.value))}</td><td>&rarr;</td><td>{html.escape(str(v.value))}</td></tr>"
        for k, v in sorted(schema_mapping.obj_map.items(), key=lambda kv: str(kv[0].value))
    )

    viz_url = "https://" + "cdn.jsdelivr.net" + "/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"
    dot_src = json.dumps(source_instance.sketch.to_dot(include_identities=False))
    dot_tgt = json.dumps(migrated_instance.sketch.to_dot(include_identities=False))

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <script src="{viz_url}"></script>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 24px; background: #f8fafc; color: #1e293b; }}
    .banner {{ background: white; border: 1px solid #cbd5e1; border-radius: 10px; padding: 18px 22px; margin-bottom: 20px; }}
    .badge {{ display: inline-block; background: #e0e7ff; color: #3730a3; padding: 4px 10px; border-radius: 6px; font-weight: 600; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }}
    .card {{ background: white; border: 1px solid #cbd5e1; border-radius: 10px; padding: 18px; overflow-x: auto; }}
    table.db {{ border-collapse: collapse; width: 100%; margin-bottom: 16px; font-size: 13px; }}
    table.db th, table.db td {{ border: 1px solid #cbd5e1; padding: 6px 10px; text-align: left; }}
    table.db th {{ background: #f1f5f9; }}
  </style>
</head>
<body>
  <div class="banner">
    <h1 style="margin:0 0 8px 0;">{html.escape(title)}</h1>
    <span class="badge">Foncteur : {html.escape(migration_kind)}</span>
    <table class="db" style="width:auto; margin-top:12px;">
      <thead><tr><th>Schéma Source</th><th></th><th>Schéma Cible</th></tr></thead>
      <tbody>{mapping_rows}</tbody>
    </table>
  </div>
  <div class="grid">
    <div class="card">
      <h2>Instance Source (I)</h2>
      <div id="g-src" style="margin-bottom:14px;"></div>
      {render_instance_tables(source_instance)}
    </div>
    <div class="card">
      <h2>Instance Migrée ({html.escape(migration_kind)}(I))</h2>
      <div id="g-tgt" style="margin-bottom:14px;"></div>
      {render_instance_tables(migrated_instance)}
    </div>
  </div>
  <script>
    const dSrc = {dot_src};
    const dTgt = {dot_tgt};
    if (window.Viz) {{
      Viz.instance().then(viz => {{
        document.getElementById("g-src").appendChild(viz.renderSVGElement(dSrc));
        document.getElementById("g-tgt").appendChild(viz.renderSVGElement(dTgt));
      }});
    }}
  </script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(page)
    return output_path
