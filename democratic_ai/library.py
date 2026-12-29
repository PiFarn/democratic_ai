# democratic_ai/library.py

from typing import Any

from .core import (
    Object, Arrow, Cone, SetModel, identity,
    CompositiveGraph, Sketch, Functor, GraphBuilder
)
from .lazy import (
    SetModelMorphism,
)

def find_isomorphism(m1: SetModel, m2: SetModel) -> SetModelMorphism | None:
    """
    Recherche un isomorphisme alpha : m1 => m2 dans Mod(S, Set).
    Propage automatiquement les bijections sur les sommets des cônes limites (produits)
    pour éviter toute explosion combinatoire (ex: G3 de taille 64).
    """
    if m1.sketch.objects != m2.sketch.objects or m1.sketch.arrows != m2.sketch.arrows:
        return None

    sketch = m1.sketch

    objs = tuple(sketch.objects)
    for o in objs:
        if len(m1.sets[o]) != len(m2.sets[o]):
            return None

    # Identifier les objets dérivés (sommets de cônes limites) et les objets atomiques (porteurs)
    cone_by_summit = {c.summit: c for c in sketch.cones}
    base_objs = [o for o in objs if o not in cone_by_summit]

    # Signatures d'endomorphismes sur les objets atomiques uniquement
    endo_by_obj: dict[Object, list[Arrow]] = {o: [] for o in base_objs}
    for a in sketch.arrows:
        if a.dom in endo_by_obj and a.dom == a.cod and not str(a.value).startswith("id_"):
            endo_by_obj[a.dom].append(a)

    def signature(model: SetModel, o: Object, x: Any) -> tuple[Any, ...]:
        sig = []
        for a in endo_by_obj[o]:
            f = model.funcs[a]
            seen = {}
            curr, step = x, 0
            while curr not in seen:
                seen[curr] = step
                curr = f[curr]
                step += 1
            sig.append((step, seen[curr]))
        return tuple(sig)

    candidates: dict[Object, dict[Any, list[Any]]] = {}
    for o in base_objs:
        sig_n: dict[tuple[Any, ...], list[Any]] = {}
        for y in m2.sets[o]:
            sig_n.setdefault(signature(m2, o, y), []).append(y)

        candidates[o] = {}
        for x in m1.sets[o]:
            cands = sig_n.get(signature(m1, o, x), [])
            if not cands:
                return None
            candidates[o][x] = cands

    # Backtracking UNIQUEMENT sur les objets atomiques (ex: 4 éléments de G)
    tasks = [(o, x) for o in base_objs for x in m1.sets[o]]
    mapping: dict[Object, dict[Any, Any]] = {o: {} for o in base_objs}
    used_cod: dict[Object, set[Any]] = {o: set() for o in base_objs}

    def expand_cones() -> dict[Object, dict[Any, Any]] | None:
        full_map = {o: dict(m) for o, m in mapping.items()}
        # Résoudre les sommets de cônes par point fixe
        unresolved = set(cone_by_summit.keys())
        while unresolved:
            progressed = False
            for summit in list(unresolved):
                cone = cone_by_summit[summit]
                idx_objs = tuple(cone.base.dom.objects)
                if not idx_objs:
                    # Objet terminal (1 élément)
                    full_map[summit] = {m1.sets[summit][0]: m2.sets[summit][0]}
                    unresolved.remove(summit)
                    progressed = True
                    continue

                if all(cone.base.obj_map[i] in full_map for i in idx_objs):
                    # Indexer les éléments de m2(summit) par leur tuple de projections
                    m2_by_tup = {
                        tuple(m2.funcs[cone.projections[i]][y] for i in idx_objs): y
                        for y in m2.sets[summit]
                    }
                    s_map = {}
                    for x in m1.sets[summit]:
                        target_tup = tuple(
                            full_map[cone.base.obj_map[i]][m1.funcs[cone.projections[i]][x]]
                            for i in idx_objs
                        )
                        if target_tup not in m2_by_tup:
                            return None
                        s_map[x] = m2_by_tup[target_tup]
                    full_map[summit] = s_map
                    unresolved.remove(summit)
                    progressed = True
            if not progressed:
                return None
        return full_map

    def backtrack(idx: int) -> dict[Object, dict[Any, Any]] | None:
        if idx == len(tasks):
            full_map = expand_cones()
            if full_map is None:
                return None
            # Vérification de naturalité globale sur les 73 flèches
            for f in sketch.arrows:
                md, mc = full_map[f.dom], full_map[f.cod]
                f1, f2 = m1.funcs[f], m2.funcs[f]
                if any(f2[md[x]] != mc[f1[x]] for x in m1.sets[f.dom]):
                    return None
            return full_map

        o, x = tasks[idx]
        for y in candidates[o][x]:
            if y not in used_cod[o]:
                mapping[o][x] = y
                used_cod[o].add(y)
                res = backtrack(idx + 1)
                if res is not None:
                    return res
                used_cod[o].remove(y)
                del mapping[o][x]
        return None

    final_mapping = backtrack(0)
    if final_mapping is not None:
        return SetModelMorphism(dom=m1, cod=m2, components=final_mapping)
    return None



class StandardSketches:
    """Fabrique d'esquisses algébriques classiques prêtes à l'emploi."""

    @staticmethod
    def group() -> tuple[Sketch, dict[str, Any]]:
        """Esquisse de Groupe (1, G, G2, G3) avec e, m, inv et axiomes complets."""
        O_1, O_G, O_G2, O_G3 = Object("1"), Object("G"), Object("G2"), Object("G3")
        id_1, id_G, id_G2, id_G3 = identity(O_1), identity(O_G), identity(O_G2), identity(O_G3)

        e = Arrow(O_1, "e", O_G)
        m = Arrow(O_G2, "m", O_G)
        inv = Arrow(O_G, "inv", O_G)
        t_G = Arrow(O_G, "!", O_1)

        p1, p2 = Arrow(O_G2, "p1", O_G), Arrow(O_G2, "p2", O_G)
        q1, q2, q3 = Arrow(O_G3, "q1", O_G), Arrow(O_G3, "q2", O_G), Arrow(O_G3, "q3", O_G)

        u_left = Arrow(O_G, "<e!, id>", O_G2)
        u_right = Arrow(O_G, "<id, e!>", O_G2)
        inv_r = Arrow(O_G, "<id, inv>", O_G2)
        inv_l = Arrow(O_G, "<inv, id>", O_G2)
        assoc_l = Arrow(O_G3, "<m x id>", O_G2)
        assoc_r = Arrow(O_G3, "<id x m>", O_G2)

        gens = {e, m, inv, t_G, p1, p2, q1, q2, q3, u_left, u_right, inv_r, inv_l, assoc_l, assoc_r}
        eqs = [
            ((u_left, p1), (t_G, e)), ((u_left, p2), (id_G,)), ((u_left, m), (id_G,)),
            ((u_right, p1), (id_G,)), ((u_right, p2), (t_G, e)), ((u_right, m), (id_G,)),
            ((inv_r, p1), (id_G,)), ((inv_r, p2), (inv,)), ((inv_r, m), (t_G, e)),
            ((inv_l, p1), (inv,)), ((inv_l, p2), (id_G,)), ((inv_l, m), (t_G, e)),
            ((assoc_l, m), (assoc_r, m)),
        ]

        objs, arrows, pairs, comp = GraphBuilder({O_1, O_G, O_G2, O_G3}, gens, eqs, max_depth=2).build()
        sketch = Sketch(objs, arrows, pairs, composition=comp)

        I1, I2, I3 = Object("i1"), Object("i2"), Object("i3")
        c_term = Cone(O_1, Functor(CompositiveGraph(), sketch, {}, {}), {})
        c_g2 = Cone(O_G2, Functor(CompositiveGraph({I1, I2}, {identity(I1), identity(I2)}), sketch, {I1: O_G, I2: O_G}, {identity(I1): id_G, identity(I2): id_G}), {I1: p1, I2: p2})
        c_g3 = Cone(O_G3, Functor(CompositiveGraph({I1, I2, I3}, {identity(I1), identity(I2), identity(I3)}), sketch, {I1: O_G, I2: O_G, I3: O_G}, {identity(I1): id_G, identity(I2): id_G, identity(I3): id_G}), {I1: q1, I2: q2, I3: q3})
        sketch.cones = (c_term, c_g2, c_g3)

        symbols = {"1": O_1, "G": O_G, "G2": O_G2, "G3": O_G3, "e": e, "m": m, "inv": inv, "assoc_l": assoc_l, "assoc_r": assoc_r}
        return sketch, symbols

    @staticmethod
    def category() -> tuple[Sketch, dict[str, Any]]:
        """Esquisse de petite Catégorie : Objets Ob, Flèches Ar, produit fibré Ar2 = Ar x_Ob Ar."""
        O_Ob, O_Ar, O_A2 = Object("Ob"), Object("Ar"), Object("Ar2")
        id_Ob, id_Ar, id_A2 = identity(O_Ob), identity(O_Ar), identity(O_A2)

        dom = Arrow(O_Ar, "dom", O_Ob)
        cod = Arrow(O_Ar, "cod", O_Ob)
        unit = Arrow(O_Ob, "id", O_Ar)
        comp = Arrow(O_A2, "comp", O_Ar)
        p1 = Arrow(O_A2, "p1", O_Ar)
        p2 = Arrow(O_A2, "p2", O_Ar)

        gens = {dom, cod, unit, comp, p1, p2}
        eqs = [
            ((unit, dom), (id_Ob,)),     # dom(id_X) = X
            ((unit, cod), (id_Ob,)),     # cod(id_X) = X
            ((p1, cod), (p2, dom)),      # Condition de produit fibré : cod(f) = dom(g)
            ((comp, dom), (p1, dom)),    # dom(g o f) = dom(f)
            ((comp, cod), (p2, cod)),    # cod(g o f) = cod(g)
        ]

        objs, arrows, pairs, auto_c = GraphBuilder({O_Ob, O_Ar, O_A2}, gens, eqs, max_depth=2).build()
        sketch = Sketch(objs, arrows, pairs, composition=auto_c)

        # Cône de produit fibré (Cospan : i1 -f1-> i0 <-f2- i2)
        I0, I1, I2 = Object("i0"), Object("i1"), Object("i2")
        id_I0, id_I1, id_I2 = identity(I0), identity(I1), identity(I2)
        f1 = Arrow(I1, "f1", I0)
        f2 = Arrow(I2, "f2", I0)

        cospan = CompositiveGraph(
            objects={I0, I1, I2},
            arrows={id_I0, id_I1, id_I2, f1, f2},
        )
        base_pb = Functor(
            dom=cospan,
            cod=sketch,
            obj_map={I0: O_Ob, I1: O_Ar, I2: O_Ar},
            arr_map={
                id_I0: id_Ob,
                id_I1: id_Ar,
                id_I2: id_Ar,
                f1: cod,
                f2: dom,
            },
        )
        p0 = sketch.compose(p1, cod)
        cone_pb = Cone(summit=O_A2, base=base_pb, projections={I0: p0, I1: p1, I2: p2})
        sketch.cones = (cone_pb,)

        symbols = {
            "Ob": O_Ob, "Ar": O_Ar, "Ar2": O_A2,
            "dom": dom, "cod": cod, "id": unit,
            "comp": comp, "p1": p1, "p2": p2,
        }
        return sketch, symbols


    @staticmethod
    def ring() -> tuple[Sketch, dict[str, Any]]:
        """Esquisse d'Anneau (1, R, R2) avec (0, +, neg) et (1, *, commutativité de +)."""
        O_1, O_R, O_R2 = Object("1"), Object("R"), Object("R2")
        id_1, id_R, id_R2 = identity(O_1), identity(O_R), identity(O_R2)

        zero = Arrow(O_1, "0", O_R)
        one = Arrow(O_1, "1", O_R)
        add = Arrow(O_R2, "+", O_R)
        mul = Arrow(O_R2, "*", O_R)
        neg = Arrow(O_R, "neg", O_R)
        t_R = Arrow(O_R, "!", O_1)
        p1, p2 = Arrow(O_R2, "p1", O_R), Arrow(O_R2, "p2", O_R)

        u0_l = Arrow(O_R, "<0!, id>", O_R2)
        u1_l = Arrow(O_R, "<1!, id>", O_R2)
        neg_r = Arrow(O_R, "<id, neg>", O_R2)
        swap = Arrow(O_R2, "<p2, p1>", O_R2)

        gens = {zero, one, add, mul, neg, t_R, p1, p2, u0_l, u1_l, neg_r, swap}
        eqs = [
            ((u0_l, p1), (t_R, zero)), ((u0_l, p2), (id_R,)), ((u0_l, add), (id_R,)),
            ((u1_l, p1), (t_R, one)), ((u1_l, p2), (id_R,)), ((u1_l, mul), (id_R,)),
            ((neg_r, p1), (id_R,)), ((neg_r, p2), (neg,)), ((neg_r, add), (t_R, zero)),
            ((swap, p1), (p2,)), ((swap, p2), (p1,)), ((swap, add), (add,)),
        ]

        objs, arrows, pairs, comp = GraphBuilder({O_1, O_R, O_R2}, gens, eqs, max_depth=2).build()
        sketch = Sketch(objs, arrows, pairs, composition=comp)

        I1, I2 = Object("i1"), Object("i2")
        c_term = Cone(O_1, Functor(CompositiveGraph(), sketch, {}, {}), {})
        c_r2 = Cone(
            O_R2,
            Functor(CompositiveGraph({I1, I2}, {identity(I1), identity(I2)}), sketch, {I1: O_R, I2: O_R}, {identity(I1): id_R, identity(I2): id_R}),
            {I1: p1, I2: p2},
        )
        sketch.cones = (c_term, c_r2)

        symbols = {"1": O_1, "R": O_R, "R2": O_R2, "zero": zero, "one": one, "add": add, "mul": mul, "neg": neg}
        return sketch, symbols



def build_finite_group_model(sketch, sym, elements, neutral, op_func, inv_func) -> SetModel:
    """
    Construit un SetModel fini complet pour l'esquisse de groupe
    à partir de la loi de composition et de l'inversion.
    """
    O_1, O_G, O_G2, O_G3 = sym["1"], sym["G"], sym["G2"], sym["G3"]
    G = tuple(elements)
    G2 = tuple((a, b) for a in G for b in G)
    G3 = tuple((a, b, c) for a in G for b in G for c in G)

    sets = {O_1: ("*",), O_G: G, O_G2: G2, O_G3: G3}

    # Tables des flèches génératrices
    base_tables = {
        identity(O_1): {"*": "*"},
        identity(O_G): {x: x for x in G},
        identity(O_G2): {xy: xy for xy in G2},
        identity(O_G3): {xyz: xyz for xyz in G3},
        sym["e"]: {"*": neutral},
        sym["m"]: {xy: op_func(xy[0], xy[1]) for xy in G2},
        sym["inv"]: {x: inv_func(x) for x in G},
    }

    # Remplissage des flèches auxiliaires par leur nom
    for arr in sketch.arrows:
        if arr in base_tables:
            continue
        val = str(arr.value)
        if val == "!":
            base_tables[arr] = {x: "*" for x in G}
        elif val == "p1":
            base_tables[arr] = {xy: xy[0] for xy in G2}
        elif val == "p2":
            base_tables[arr] = {xy: xy[1] for xy in G2}
        elif val == "q1":
            base_tables[arr] = {xyz: xyz[0] for xyz in G3}
        elif val == "q2":
            base_tables[arr] = {xyz: xyz[1] for xyz in G3}
        elif val == "q3":
            base_tables[arr] = {xyz: xyz[2] for xyz in G3}
        elif val == "<e!, id>":
            base_tables[arr] = {x: (neutral, x) for x in G}
        elif val == "<id, e!>":
            base_tables[arr] = {x: (x, neutral) for x in G}
        elif val == "<id, inv>":
            base_tables[arr] = {x: (x, inv_func(x)) for x in G}
        elif val == "<inv, id>":
            base_tables[arr] = {x: (inv_func(x), x) for x in G}
        elif val == "<m x id>":
            base_tables[arr] = {xyz: (op_func(xyz[0], xyz[1]), xyz[2]) for xyz in G3}
        elif val == "<id x m>":
            base_tables[arr] = {xyz: (xyz[0], op_func(xyz[1], xyz[2])) for xyz in G3}

    # Saturation des flèches composées "f;g"
    by_val = {a.value: a for a in base_tables}
    full_tables = dict(base_tables)
    for arr in sketch.arrows:
        if arr not in full_tables:
            parts = str(arr.value).split(";")
            res = {}
            for x in sets[arr.dom]:
                curr = x
                for p in parts:
                    curr = base_tables[by_val[p]][curr]
                res[x] = curr
            full_tables[arr] = res

    return SetModel(sketch, sets, full_tables)


def export_model_dashboard(
    model: SetModel,
    carrier_obj: Object,
    binary_op: Arrow,
    title: str = "Modèle d'Esquisse",
    output_path: str = "model_dashboard.html",
) -> str:
    """
    Génère une page HTML interactive affichant le graphe de l'esquisse
    et la table de Cayley colorée d'une opération binaire du modèle.
    """
    import html
    import json

    dot_src = model.sketch.to_dot(include_identities=False)
    viz_cdn = "https://" + "cdn.jsdelivr.net/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"

    elements = model.sets[carrier_obj]
    op_table = model.funcs[binary_op]

    # Palette de couleurs pastel distinctes par élément
    palette = ["#dbeafe", "#dcfce7", "#fef3c7", "#fce7f3", "#e0e7ff", "#ffedd5", "#f3e8ff", "#ccfbf1"]
    color_map = {el: palette[i % len(palette)] for i, el in enumerate(elements)}

    # Construction de la table de Cayley HTML
    header_cells = "".join(f"<th>{html.escape(str(b))}</th>" for b in elements)
    rows_html = []
    for a in elements:
        cells = []
        for b in elements:
            res = op_table[(a, b)]
            bg = color_map.get(res, "#ffffff")
            cells.append(f'<td style="background:{bg}">{html.escape(str(res))}</td>')
        rows_html.append(f"<tr><th>{html.escape(str(a))}</th>{''.join(cells)}</tr>")

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <script src="{viz_cdn}"></script>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 24px; background: #f8fafc; color: #1e293b; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; align-items: start; }}
    .card {{ background: white; border: 1px solid #cbd5e1; border-radius: 10px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
    table.cayley {{ border-collapse: collapse; margin-top: 12px; font-family: monospace; font-size: 14px; }}
    table.cayley th, table.cayley td {{ border: 1px solid #94a3b8; padding: 8px 14px; text-align: center; }}
    table.cayley th {{ background: #e2e8f0; font-weight: bold; }}
  </style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <div class="grid">
    <div class="card">
      <h2>Graphe de l'esquisse</h2>
      <div id="graph">Rendu vectoriel en cours...</div>
    </div>
    <div class="card">
      <h2>Table de Cayley ({html.escape(str(binary_op.value))})</h2>
      <p><strong>Porteur {html.escape(str(carrier_obj.value))} :</strong> {html.escape(str(elements))}</p>
      <table class="cayley">
        <thead><tr><th>{html.escape(str(binary_op.value))}</th>{header_cells}</tr></thead>
        <tbody>{''.join(rows_html)}</tbody>
      </table>
    </div>
  </div>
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
        f.write(page)
    return output_path


def export_isomorphism_comparison(
    m1: SetModel,
    m2: SetModel,
    carrier_obj: Object,
    binary_op: Arrow,
    name1: str = "Modèle 1",
    name2: str = "Modèle 2",
    output_path: str = "iso_comparison.html",
) -> str:
    """
    Compare visuellement deux modèles finis dans une page HTML autonome.
    S'ils sont isomorphes, réaligne les lignes/colonnes et les couleurs du second modèle
    selon la bijection trouvée pour montrer l'identité structurelle des tables de Cayley.
    """
    import html
    import json

    iso = find_isomorphism(m1, m2)
    is_iso = iso is not None

    elems1 = tuple(m1.sets[carrier_obj])
    if is_iso:
        alpha = iso.components[carrier_obj]
        bij_dict = {x: alpha(x) for x in elems1}
        elems2 = tuple(alpha(x) for x in elems1)
    else:
        bij_dict = {}
        elems2 = tuple(m2.sets[carrier_obj])

    palette = ["#dbeafe", "#dcfce7", "#fef3c7", "#fce7f3", "#e0e7ff", "#ffedd5", "#f3e8ff", "#ccfbf1"]
    color_m1 = {el: palette[i % len(palette)] for i, el in enumerate(elems1)}
    color_m2 = (
        {alpha(el): color_m1[el] for el in elems1}
        if is_iso
        else {el: palette[i % len(palette)] for i, el in enumerate(elems2)}
    )

    def render_cayley(model: SetModel, ordered_elems: tuple[Any, ...], cmap: dict[Any, str]) -> str:
        op_tab = model.funcs[binary_op]
        hdr = "".join(f"<th>{html.escape(str(b))}</th>" for b in ordered_elems)
        rows = []
        for a in ordered_elems:
            cells = []
            for b in ordered_elems:
                val = op_tab[(a, b)]
                bg = cmap.get(val, "#ffffff")
                cells.append(f'<td style="background:{bg}">{html.escape(str(val))}</td>')
            rows.append(f"<tr><th>{html.escape(str(a))}</th>{''.join(cells)}</tr>")
        return (
            f'<table class="cayley"><thead><tr><th>{html.escape(str(binary_op.value))}</th>{hdr}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )

    status_badge = (
        f'<span class="badge ok">ISOMORPHES — Bijection &alpha; : {html.escape(str(bij_dict))}</span>'
        if is_iso
        else '<span class="badge ko">NON-ISOMORPHES (aucune bijection naturelle)</span>'
    )

    viz_url = "https://" + "cdn.jsdelivr.net" + "/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"
    dot_src = m1.sketch.to_dot(include_identities=False)

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Comparaison d'isomorphisme : {html.escape(name1)} vs {html.escape(name2)}</title>
  <script src="{viz_url}"></script>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 24px; background: #f8fafc; color: #1e293b; }}
    .banner {{ padding: 14px 20px; border-radius: 8px; background: white; border: 1px solid #cbd5e1; margin-bottom: 20px; }}
    .badge {{ display: inline-block; padding: 6px 12px; border-radius: 6px; font-weight: 600; font-size: 14px; }}
    .badge.ok {{ background: #dcfce7; color: #166534; border: 1px solid #86efac; }}
    .badge.ko {{ background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }}
    .card {{ background: white; border: 1px solid #cbd5e1; border-radius: 10px; padding: 18px; }}
    table.cayley {{ border-collapse: collapse; margin-top: 10px; font-family: monospace; font-size: 14px; }}
    table.cayley th, table.cayley td {{ border: 1px solid #94a3b8; padding: 8px 14px; text-align: center; }}
    table.cayley th {{ background: #e2e8f0; }}
  </style>
</head>
<body>
  <div class="banner">
    <h1 style="margin:0 0 10px 0;">Comparateur de Modèles : {html.escape(name1)} vs {html.escape(name2)}</h1>
    {status_badge}
  </div>
  <div class="grid">
    <div class="card">
      <h2>{html.escape(name1)}</h2>
      {render_cayley(m1, elems1, color_m1)}
    </div>
    <div class="card">
      <h2>{html.escape(name2)} {"(réaligné par &alpha;)" if is_iso else ""}</h2>
      {render_cayley(m2, elems2, color_m2)}
    </div>
  </div>
  <div class="card">
    <h2>Graphe de l'esquisse partagée</h2>
    <div id="graph">Chargement du graphe...</div>
  </div>
  <script>
    const dot = {json.dumps(dot_src)};
    if (window.Viz) {{
      Viz.instance().then(viz => {{
        const container = document.getElementById("graph");
        container.innerHTML = "";
        container.appendChild(viz.renderSVGElement(dot));
      }});
    }} else {{
      document.getElementById("graph").textContent = "Impossible de charger Viz.js (vérifiez la connexion réseau).";
    }}
  </script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(page)
    return output_path


def build_category_model(sketch, sym, objects_list, arrows_dict, comp_table) -> SetModel:
    """
    Construit un SetModel pour StandardSketches.category() :
    - objects_list : liste des objets de la petite catégorie
    - arrows_dict : {nom_fleche: (dom, cod)}
    - comp_table : {(f, g): g_rond_f} pour toutes les paires composables
    """
    O_Ob, O_Ar, O_A2 = sym["Ob"], sym["Ar"], sym["Ar2"]
    Ob = tuple(objects_list)
    Ar = tuple(arrows_dict.keys())
    Ar2 = tuple(comp_table.keys())

    # Retrouver les flèches identités de la petite catégorie : id_X est l'unique flèche f telle que comp(f, f) == f et dom=cod=X
    id_of_obj = {}
    for x in Ob:
        for f, (d, c) in arrows_dict.items():
            if d == x and c == x and comp_table.get((f, f)) == f:
                id_of_obj[x] = f
                break
        if x not in id_of_obj:
            raise ValueError(f"Flèche identité manquante ou incomplète pour l'objet {x}")

    base_funcs = {
        identity(O_Ob): {x: x for x in Ob},
        identity(O_Ar): {f: f for f in Ar},
        identity(O_A2): {fg: fg for fg in Ar2},
        sym["dom"]: {f: arrows_dict[f][0] for f in Ar},
        sym["cod"]: {f: arrows_dict[f][1] for f in Ar},
        sym["id"]: id_of_obj,
        sym["comp"]: dict(comp_table),
        sym["p1"]: {fg: fg[0] for fg in Ar2},
        sym["p2"]: {fg: fg[1] for fg in Ar2},
    }

    # Saturation automatique des flèches composées (ex: p1;dom, id;cod, etc.)
    by_val = {a.value: a for a in base_funcs}
    sets = {O_Ob: Ob, O_Ar: Ar, O_A2: Ar2}
    full_funcs = dict(base_funcs)

    for arr in sketch.arrows:
        if arr not in full_funcs:
            parts = str(arr.value).split(";")
            res = {}
            for x in sets[arr.dom]:
                curr = x
                for p in parts:
                    curr = base_funcs[by_val[p]][curr]
                res[x] = curr
            full_funcs[arr] = res

    return SetModel(sketch, sets, full_funcs)



# if __name__ == "__main__":
#     cat_sketch, sym = StandardSketches.category()
#     print(f"Esquisse de Catégorie chargée : {len(cat_sketch.objects)} objets, {len(cat_sketch.arrows)} flèches.")

#     # Modèle 1 : La catégorie flèche (0 --f--> 1)
#     obs = ["0", "1"]
#     arrs = {
#         "id_0": ("0", "0"),
#         "id_1": ("1", "1"),
#         "f": ("0", "1"),
#     }
#     # Les 5 paires composables (cod(a) == dom(b))
#     comps = {
#         ("id_0", "id_0"): "id_0",
#         ("id_1", "id_1"): "id_1",
#         ("id_0", "f"): "f",
#         ("f", "id_1"): "f",
#     }

#     cat_2 = build_category_model(cat_sketch, sym, obs, arrs, comps)
#     print("Modèle valide : Petite catégorie (0 --f--> 1) vérifiée dans Set !")

#     # Modèle 2 : Test de rejet si le produit fibré Ar2 est incomplet (paire manquante)
#     try:
#         incomplete_comps = {k: v for k, v in comps.items() if k != ("f", "id_1")}
#         build_category_model(cat_sketch, sym, obs, arrs, incomplete_comps)
#     except ValueError as err:
#         print(f"Rejet réussi d'un produit fibré incomplet -> {err}")


if __name__ == "__main__":
    print("=== 1. CHARGEMENT DE L'ESQUISSE DE GROUPE ===")
    group_sketch, sym = StandardSketches.group()
    O_G = sym["G"]
    print(f"Esquisse prête : {len(group_sketch.objects)} objets, {len(group_sketch.arrows)} flèches, {len(group_sketch.cones)} cônes.")

    print("\n=== 2. CONSTRUCTION DE TROIS GROUPES D'ORDRE 4 ===")
    # A. (Z/4Z, +, 0)
    Z4_add = build_finite_group_model(
        group_sketch,
        sym,
        elements=(0, 1, 2, 3),
        neutral=0,
        op_func=lambda a, b: (a + b) % 4,
        inv_func=lambda a: (-a) % 4,
    )
    print("Modèle 1 : (Z/4Z, +, 0) validé.")

    # B. ((Z/5Z)*, x mod 5, 1) -> Groupe multiplicatif {1, 2, 3, 4}
    Z4_mul = build_finite_group_model(
        group_sketch,
        sym,
        elements=(1, 2, 3, 4),
        neutral=1,
        op_func=lambda a, b: (a * b) % 5,
        inv_func=lambda a: pow(a, -1, 5),
    )
    print("Modèle 2 : ((Z/5Z)*, x mod 5, 1) validé.")

    # C. Groupe de Klein V4 = (Z/2Z x Z/2Z, +, (0,0))
    V4_elems = ((0, 0), (0, 1), (1, 0), (1, 1))
    V4_klein = build_finite_group_model(
        group_sketch,
        sym,
        elements=V4_elems,
        neutral=(0, 0),
        op_func=lambda a, b: ((a[0] + b[0]) % 2, (a[1] + b[1]) % 2),
        inv_func=lambda a: a,
    )
    print("Modèle 3 : Groupe de Klein V4 validé.")

    print("\n=== 3. RECHERCHE D'ISOMORPHISMES (find_isomorphism) ===")
    iso_1 = find_isomorphism(Z4_add, Z4_mul)
    assert iso_1 is not None
    print("Test A : (Z/4Z, +)  ~=  ((Z/5Z)*, x)  -->  ISOMORPHES !")
    print("  Bijection trouvée sur G :", iso_1.components[O_G])

    iso_2 = find_isomorphism(Z4_add, V4_klein)
    assert iso_2 is None
    print("Test B : (Z/4Z, +)  ~=  V4 (Klein)     -->  NON-ISOMORPHES (None) !")

    export_model_dashboard(
        model=V4_klein,
        carrier_obj=sym["G"],
        binary_op=sym["m"],
        title="Groupe de Klein V4 (Z/2Z x Z/2Z)",
        output_path="klein_v4.html",
    )
    print("Tableau de bord généré dans : klein_v4.html")


    # Affichage lisible de la bijection et génération du comparateur HTML
    print("  Bijection trouvée sur G :", {x: iso_1.components[O_G](x) for x in Z4_add.sets[O_G]})

    export_isomorphism_comparison(
        m1=Z4_add,
        m2=Z4_mul,
        carrier_obj=sym["G"],
        binary_op=sym["m"],
        name1="(Z/4Z, +, 0)",
        name2="((Z/5Z)*, x mod 5, 1)",
        output_path="iso_z4.html",
    )
    print("Comparateur visuel généré dans : iso_z4.html")

def build_finite_ring_model(sketch, sym, elements, zero_val, one_val, add_func, mul_func, neg_func) -> SetModel:
    """Construit un SetModel fini complet pour StandardSketches.ring()."""
    O_1, O_R, O_R2 = sym["1"], sym["R"], sym["R2"]
    R = tuple(elements)
    R2 = tuple((a, b) for a in R for b in R)
    sets = {O_1: ("*",), O_R: R, O_R2: R2}

    base_tables = {
        identity(O_1): {"*": "*"},
        identity(O_R): {x: x for x in R},
        identity(O_R2): {xy: xy for xy in R2},
        sym["zero"]: {"*": zero_val},
        sym["one"]: {"*": one_val},
        sym["add"]: {xy: add_func(xy[0], xy[1]) for xy in R2},
        sym["mul"]: {xy: mul_func(xy[0], xy[1]) for xy in R2},
        sym["neg"]: {x: neg_func(x) for x in R},
    }

    for arr in sketch.arrows:
        if arr in base_tables:
            continue
        val = str(arr.value)
        if val == "!":
            base_tables[arr] = {x: "*" for x in R}
        elif val == "p1":
            base_tables[arr] = {xy: xy[0] for xy in R2}
        elif val == "p2":
            base_tables[arr] = {xy: xy[1] for xy in R2}
        elif val == "<0!, id>":
            base_tables[arr] = {x: (zero_val, x) for x in R}
        elif val == "<1!, id>":
            base_tables[arr] = {x: (one_val, x) for x in R}
        elif val == "<id, neg>":
            base_tables[arr] = {x: (x, neg_func(x)) for x in R}
        elif val == "<p2, p1>":
            base_tables[arr] = {xy: (xy[1], xy[0]) for xy in R2}

    by_val = {a.value: a for a in base_tables}
    full_tables = dict(base_tables)
    for arr in sketch.arrows:
        if arr not in full_tables:
            parts = str(arr.value).split(";")
            full_tables[arr] = {
                x: (lambda v: [v := base_tables[by_val[p]][v] for p in parts][-1])(x)
                for x in sets[arr.dom]
            }

    return SetModel(sketch, sets, full_tables)
