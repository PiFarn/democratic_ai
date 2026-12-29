"""
Démonstration exhaustive de l'ensemble des fonctionnalités de `democratic_ai`.
Exécutable directement via `python demo.py` ou le bouton Run de votre éditeur.
"""

from pathlib import Path
import tempfile

from democratic_ai import (
    And,
    CategoricalGuardrail,
    EqPath,
    ForAll,
    LogicTrames,
    Patchwork,
    PatchworkCone,
    PatchworkFigure,
    PatchworkMorphism,
    PatchworkTriangle,
    SurjectiveCover,
    Trame,
    TrameOpenWorldReasoner,
    TrameOpenWorldReasoner,
    TrameSystem,
    align_agents_via_patchwork,
    discover_sketch_from_data,
    align_agents_via_patchwork,
    discover_sketch_from_data,
    UniqueKey,
    functor_graph,
    semantize_sketch,
    syntaxize_theory,
    tensor_cartesian,
    tensor_full,
    tensor_full_functors,
    tensor_square,
    tensor_square_functors,
    Arrow,
    Cocone,
    CompositiveGraph,
    Cone,
    FreeModelBuilder,
    Functor,
    GraphBuilder,
    LazySetModel,
    Object,
    RelationalSchema,
    SetModel,
    SetModelMorphism,
    Sketch,
    StandardSketches,
    export_isomorphism_comparison,
    export_migration_report,
    export_model_dashboard,
    find_isomorphism,
    identity,
    load_functor_json,
    load_model_json,
    load_sketch_json,
    migrate_pi,
    migrate_pullback,
    migrate_sigma,
    save_functor_json,
    save_model_json,
    save_sketch_json,
)
from democratic_ai.__main__ import main as cli_main
from democratic_ai.library import build_category_model, build_finite_group_model, build_finite_ring_model


def section(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def run_demo() -> None:
    out_dir = Path("demo_outputs")
    out_dir.mkdir(exist_ok=True)

    # =========================================================================
    section("CHAPITRE 1 : SATURATION DE GRAPHES, CÔNES LIMITES & COCÔNES COLIMITES")
    # =========================================================================
    A, B, S_sum, P_prod = Object("A"), Object("B"), Object("A+B"), Object("AxB")
    inl, inr = Arrow(A, "inl", S_sum), Arrow(B, "inr", S_sum)
    p1, p2 = Arrow(P_prod, "p1", A), Arrow(P_prod, "p2", B)
    diag_A = Arrow(A, "diag", P_prod)

    objs, arrows, pairs, comp = GraphBuilder(
        objects={A, B, S_sum, P_prod},
        generators={inl, inr, p1, p2, diag_A},
        equations=[((diag_A, p1), (identity(A),))],
        max_depth=2,
    ).build()
    mixed_sketch = Sketch(objs, arrows, pairs, composition=comp)

    # Ajout d'un cône produit (A x B) et d'un cocône somme disjointe (A + B)
    I1, I2 = Object("i1"), Object("i2")
    disc = CompositiveGraph({I1, I2}, {identity(I1), identity(I2)})
    base_f = Functor(disc, mixed_sketch, {I1: A, I2: B}, {identity(I1): identity(A), identity(I2): identity(B)})

    mixed_sketch.cones = (Cone(P_prod, base_f, {I1: p1, I2: p2}),)
    mixed_sketch.cocones = (Cocone(S_sum, base_f, {I1: inl, I2: inr}),)

    # Modèle valide dans FinSet : |A|=2, |B|=2 => |AxB|=4 et |A+B|=4
    el_A, el_B = ("a1", "a2"), ("b1", "b2")
    el_prod = tuple((x, y) for x in el_A for y in el_B)
    el_sum = (("L", "a1"), ("L", "a2"), ("R", "b1"), ("R", "b2"))

    mixed_sets = {A: el_A, B: el_B, P_prod: el_prod, S_sum: el_sum}
    base_mixed_funcs = {
        identity(A): {x: x for x in el_A},
        identity(B): {y: y for y in el_B},
        identity(P_prod): {xy: xy for xy in el_prod},
        identity(S_sum): {s: s for s in el_sum},
        p1: {xy: xy[0] for xy in el_prod},
        p2: {xy: xy[1] for xy in el_prod},
        inl: {x: ("L", x) for x in el_A},
        inr: {y: ("R", y) for y in el_B},
        diag_A: {"a1": ("a1", "b1"), "a2": ("a2", "b2")},
    }
    by_val_m = {a.value: a for a in base_mixed_funcs}
    full_mixed_funcs = dict(base_mixed_funcs)
    for arr in mixed_sketch.arrows:
        if arr not in full_mixed_funcs:
            parts = str(arr.value).split(";")
            full_mixed_funcs[arr] = {
                x: (lambda v: [v := base_mixed_funcs[by_val_m[p]][v] for p in parts][-1])(x)
                for x in mixed_sets[arr.dom]
            }
    m_mixed = SetModel(mixed_sketch, sets=mixed_sets, funcs=full_mixed_funcs)
    print(f"Esquisse mixte validée : |AxB|={len(m_mixed.sets[P_prod])}, |A+B|={len(m_mixed.sets[S_sum])}")

    # =========================================================================
    section("CHAPITRE 2 : BIBLIOTHÈQUE STANDARD (GROUPE, CATÉGORIE, ANNEAU) & ISOMORPHISMES")
    # =========================================================================
    # 2A. Groupes d'ordre 4 : (Z/4Z, +) vs ((Z/5Z)*, x) vs Klein V4
    group_sk, g_sym = StandardSketches.group()
    O_G = g_sym["G"]

    z4_add = build_finite_group_model(group_sk, g_sym, (0, 1, 2, 3), 0, lambda a, b: (a + b) % 4, lambda a: (-a) % 4)
    z4_mul = build_finite_group_model(group_sk, g_sym, (1, 2, 3, 4), 1, lambda a, b: (a * b) % 5, lambda a: pow(a, -1, 5))
    v4 = build_finite_group_model(
        group_sk, g_sym, ((0, 0), (0, 1), (1, 0), (1, 1)), (0, 0),
        lambda a, b: ((a[0] + b[0]) % 2, (a[1] + b[1]) % 2), lambda a: a,
    )

    iso = find_isomorphism(z4_add, z4_mul)
    assert iso is not None and find_isomorphism(z4_add, v4) is None
    print("Isomorphisme (Z/4Z, +) ~= ((Z/5Z)*, x) :", {x: iso.components[O_G](x) for x in z4_add.sets[O_G]})
    print("Distinction topologique/algébrique : (Z/4Z, +) != V4 (Klein) confirmée.")

    group_sk.save_html(str(out_dir / "group_sketch.html"))
    export_model_dashboard(v4, O_G, g_sym["m"], title="Groupe de Klein V4", output_path=str(out_dir / "klein_v4.html"))
    export_isomorphism_comparison(
        z4_add, z4_mul, O_G, g_sym["m"], name1="(Z/4Z, +)", name2="((Z/5Z)*, x)",
        output_path=str(out_dir / "iso_z4.html"),
    )

    # 2B. Esquisse de Catégorie : petite catégorie (0 --f--> 1) et produit fibré Ar x_Ob Ar
    cat_sk, c_sym = StandardSketches.category()
    cat_model = build_category_model(
        cat_sk, c_sym,
        objects_list=["0", "1"],
        arrows_dict={"id_0": ("0", "0"), "id_1": ("1", "1"), "f": ("0", "1")},
        comp_table={("id_0", "id_0"): "id_0", ("id_1", "id_1"): "id_1", ("id_0", "f"): "f", ("f", "id_1"): "f"},
    )
    print(f"Petite catégorie (0 -f-> 1) validée : {len(cat_model.sets[c_sym['Ar2']])} paires composables dans le pullback.")
    cat_sk.save_html(str(out_dir / "category_sketch.html"))

    # 2C. Esquisse d'Anneau : instanciation complète de l'anneau (Z/3Z, +, x)
    ring_sk, r_sym = StandardSketches.ring()
    z3_ring = build_finite_ring_model(
        ring_sk, r_sym,
        elements=(0, 1, 2),
        zero_val=0,
        one_val=1,
        add_func=lambda a, b: (a + b) % 3,
        mul_func=lambda a, b: (a * b) % 3,
        neg_func=lambda a: (-a) % 3,
    )
    print(f"Anneau fini (Z/3Z, +, x) validé ({len(ring_sk.arrows)} flèches, commutativité et unités vérifiées).")
    ring_sk.save_html(str(out_dir / "ring_sketch.html"))
    export_model_dashboard(z3_ring, r_sym["R"], r_sym["mul"], title="Table de multiplication de l'anneau Z/3Z", output_path=str(out_dir / "ring_z3_mul.html"))

    # =========================================================================
    section("CHAPITRE 3 : MODÈLES INFINIS (LazySetModel) & MORPHISMES DANS Mod(S, Set)")
    # =========================================================================
    def inf_integers(step: int):
        yield 0
        k = 1
        while True:
            yield k * step
            yield -k * step
            k += 1

    def make_lazy_z(step: int) -> LazySetModel:
        return LazySetModel.from_generators(
            sketch=group_sk,
            base_sets={O_G: lambda: inf_integers(step)},
            base_funcs={
                g_sym["e"]: lambda _: 0,
                g_sym["m"]: lambda xy: xy[0] + xy[1],
                g_sym["inv"]: lambda x: -x,
                g_sym["assoc_l"]: lambda xyz: (xyz[0] + xyz[1], xyz[2]),
                g_sym["assoc_r"]: lambda xyz: (xyz[0], xyz[1] + xyz[2]),
            },
            sample_size=15,
        )

    Z1, Z2, Z4 = make_lazy_z(1), make_lazy_z(2), make_lazy_z(4)
    scale2 = {
        g_sym["1"]: lambda x: x,
        O_G: lambda x: 2 * x,
        g_sym["G2"]: lambda xy: (2 * xy[0], 2 * xy[1]),
        g_sym["G3"]: lambda xyz: (2 * xyz[0], 2 * xyz[1], 2 * xyz[2]),
    }
    f_2 = SetModelMorphism(Z1, Z2, scale2)
    g_2 = SetModelMorphism(Z2, Z4, scale2)
    h_4 = g_2 @ f_2
    assert (h_4 @ SetModelMorphism.identity(Z1)).components[O_G](-5) == -20
    print("Endomorphisme infini (Z, +) -> (4Z, +) validé via (g @ f)(-5) =", h_4.components[O_G](-5))

    # =========================================================================
    section("CHAPITRE 4 : MODÈLE LIBRE PAR GÉNÉRATEURS ET RELATIONS (Z/3Z = <g | g^3=e>)")
    # =========================================================================
    g_sq = ("m", ("g", "g"))
    free_z3 = FreeModelBuilder(
        sketch=group_sk,
        seed_sets={O_G: ["g"]},
        relations=[
            (O_G, ("m", (g_sq, "g")), ("e",)),
            (O_G, ("m", (g_sq, g_sq)), "g"),
            (O_G, ("inv", ("e",)), ("e",)),
            (O_G, ("inv", "g"), g_sq),
            (O_G, ("inv", g_sq), "g"),
        ],
    ).build()
    z3_ref = build_finite_group_model(group_sk, g_sym, (0, 1, 2), 0, lambda a, b: (a + b) % 3, lambda a: (-a) % 3)
    assert find_isomorphism(free_z3, z3_ref) is not None
    print(f"Groupe libre quotienté construit ({len(free_z3.sets[O_G])} éléments) et isomorphe à (Z/3Z, +) !")

    # =========================================================================
    section("CHAPITRE 5 : BASES DE DONNÉES CATÉGORIQUES & ADJOINTS (Sigma_F -| Delta_F -| Pi_F)")
    # =========================================================================
    # 5A. Contrainte d'intégrité référentielle : le manager est dans le même département
    hr_schema = RelationalSchema(
        entities=["Emp", "Dept"],
        types={"Str": ("Alice", "Bob", "Charlie", "R&D", "Ventes")},
        arrows=[
            ("emp_name", "Emp", "Str"),
            ("dept_name", "Dept", "Str"),
            ("dept", "Emp", "Dept"),
            ("manager", "Emp", "Emp"),
        ],
        constraints=[(("manager", "dept"), ("dept",))],
        max_depth=2,
    )
    hr_db = hr_schema.populate(
        tables={"Emp": ["e1", "e2", "e3"], "Dept": ["d1", "d2"]},
        columns={
            "emp_name": {"e1": "Alice", "e2": "Bob", "e3": "Charlie"},
            "dept_name": {"d1": "R&D", "d2": "Ventes"},
            "dept": {"e1": "d1", "e2": "d1", "e3": "d2"},
            "manager": {"e1": "e1", "e2": "e1", "e3": "e3"},
        },
    )
    print("Base RH validée (contrainte manager;dept == dept respectée).")

    try:
        hr_schema.populate(
            tables={"Emp": ["e1", "e3"], "Dept": ["d1", "d2"]},
            columns={
                "emp_name": {"e1": "Alice", "e3": "Charlie"},
                "dept_name": {"d1": "R&D", "d2": "Ventes"},
                "dept": {"e1": "d1", "e3": "d2"},
                "manager": {"e1": "e1", "e3": "e1"},  # Violation !
            },
        )
    except ValueError:
        print("Rejet automatique d'une violation d'intégrité métier (manager hors département).")

    # 5B. Delta_F (Pullback) : extraction d'une vue Annuaire
    dir_schema = RelationalSchema(
        entities=["Person"],
        types={"Label": ("Alice", "Bob", "Charlie", "R&D", "Ventes")},
        arrows=[("full_name", "Person", "Label")],
        max_depth=1,
    )
    F_view = Functor(
        dom=dir_schema.sketch,
        cod=hr_schema.sketch,
        obj_map={dir_schema.entities["Person"]: hr_schema.entities["Emp"], dir_schema.types["Label"]: hr_schema.types["Str"]},
        arr_map={
            identity(dir_schema.entities["Person"]): identity(hr_schema.entities["Emp"]),
            identity(dir_schema.types["Label"]): identity(hr_schema.types["Str"]),
            dir_schema.arrow_map["full_name"]: hr_schema.arrow_map["emp_name"],
        },
    )
    dir_db = migrate_pullback(F_view, hr_db)
    print("Migration Delta_F (Vue Annuaire) :", dir_db.funcs[dir_schema.arrow_map["full_name"]])

    # 5C. Sigma_F (Colimite) : fusion de deux tables Emp et Intern vers Staff
    s_merge = RelationalSchema(entities=["Emp", "Intern"], types={}, arrows=[], max_depth=1)
    t_merge = RelationalSchema(entities=["Staff"], types={}, arrows=[], max_depth=1)
    F_merge = Functor(
        s_merge.sketch, t_merge.sketch,
        {s_merge.entities["Emp"]: t_merge.entities["Staff"], s_merge.entities["Intern"]: t_merge.entities["Staff"]},
        {identity(s_merge.entities["Emp"]): identity(t_merge.entities["Staff"]), identity(s_merge.entities["Intern"]): identity(t_merge.entities["Staff"])},
    )
    db_staff_in = s_merge.populate(tables={"Emp": ["Alice", "Bob"], "Intern": ["Charlie"]}, columns={})
    db_staff_out = migrate_sigma(F_merge, db_staff_in)
    print("Migration Sigma_F (Fusion Staff) :", db_staff_out.sets[t_merge.entities["Staff"]])
    export_migration_report(F_merge, db_staff_in, db_staff_out, "Sigma_F", output_path=str(out_dir / "migration_sigma.html"))

    # 5D. Pi_F (Limite) : jointure relationnelle Orders |><| Depts sur Users
    join_src = RelationalSchema(
        entities=["Orders", "Users", "Depts"], types={},
        arrows=[("order_user", "Orders", "Users"), ("dept_lead", "Depts", "Users")], max_depth=1,
    )
    join_tgt = RelationalSchema(entities=["Summary"], types={}, arrows=[], max_depth=1)
    O_sum = join_tgt.entities["Summary"]
    F_join = Functor(
        join_src.sketch, join_tgt.sketch,
        {join_src.entities["Orders"]: O_sum, join_src.entities["Users"]: O_sum, join_src.entities["Depts"]: O_sum},
        {
            identity(join_src.entities["Orders"]): identity(O_sum),
            identity(join_src.entities["Users"]): identity(O_sum),
            identity(join_src.entities["Depts"]): identity(O_sum),
            join_src.arrow_map["order_user"]: identity(O_sum),
            join_src.arrow_map["dept_lead"]: identity(O_sum),
        },
    )
    db_orders = join_src.populate(
        tables={"Orders": ["o1", "o2", "o3"], "Users": ["u_alice", "u_bob"], "Depts": ["d_tech", "d_hr"]},
        columns={"order_user": {"o1": "u_alice", "o2": "u_alice", "o3": "u_bob"}, "dept_lead": {"d_tech": "u_alice", "d_hr": "u_bob"}},
    )
    db_joined = migrate_pi(F_join, db_orders)
    print(f"Migration Pi_F (Jointure naturelle) : {len(db_joined.sets[O_sum])} enregistrements joints.")

    # =========================================================================
    section("CHAPITRE 6 & 7 : SÉRIALISATION JSON & EXÉCUTION CLI")
    # =========================================================================
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        save_sketch_json(cat_sk, str(tmp_path / "cat.json"))
        assert load_sketch_json(str(tmp_path / "cat.json")).objects == cat_sk.objects

        save_model_json(z4_add, str(tmp_path / "z4_a.json"))
        save_model_json(z4_mul, str(tmp_path / "z4_m.json"))
        assert find_isomorphism(load_model_json(str(tmp_path / "z4_a.json")), z4_mul) is not None

        save_model_json(db_staff_in, str(tmp_path / "staff_in.json"))
        save_functor_json(F_merge, str(tmp_path / "f_merge.json"))
        assert load_functor_json(str(tmp_path / "f_merge.json")).obj_map == F_merge.obj_map

        assert cli_main(["info", "--preset", "ring"]) == 0
        assert cli_main(["validate", "--model", str(tmp_path / "z4_a.json")]) == 0
        assert cli_main([
            "migrate", "--kind", "sigma",
            "--instance", str(tmp_path / "staff_in.json"),
            "--mapping", str(tmp_path / "f_merge.json"),
            "--output-model", str(tmp_path / "staff_out.json"),
        ]) == 0

    # =========================================================================
    section("CHAPITRE 8 : IA NEURO-SYMBOLIQUE (GUARDRAIL ANTI-HALLUCINATION & GRAPHRAG)")
    # =========================================================================
    # 8A. Vérificateur anti-hallucination avec boucle d'auto-correction (Self-Refine)
    contract_schema = RelationalSchema(
        entities=["Contract", "Invoice"],
        types={"Currency": ("EUR", "USD")},
        arrows=[
            ("contract_currency", "Contract", "Currency"),
            ("invoice_contract", "Invoice", "Contract"),
            ("invoice_currency", "Invoice", "Currency"),
        ],
        constraints=[(("invoice_contract", "contract_currency"), ("invoice_currency",))],
        max_depth=2,
    )
    guardrail = CategoricalGuardrail(contract_schema)

    def mock_llm_agent(feedback: str | None):
        if feedback is None:
            # 1re passe : le LLM hallucine une facture en USD sur un contrat en EUR
            return {
                "tables": {"Contract": ["c_42"], "Invoice": ["f_99"]},
                "relations": {
                    "contract_currency": {"c_42": "EUR"},
                    "invoice_contract": {"f_99": "c_42"},
                    "invoice_currency": {"f_99": "USD"},
                },
            }
        # 2e passe : le LLM corrige sa sortie grâce au diagnostic de l'esquisse
        return {
            "tables": {"Contract": ["c_42"], "Invoice": ["f_99"]},
            "relations": {
                "contract_currency": {"c_42": "EUR"},
                "invoice_contract": {"f_99": "c_42"},
                "invoice_currency": {"f_99": "EUR"},
            },
        }

    final_report = guardrail.refine_loop(mock_llm_agent, max_retries=3)
    assert final_report.is_valid
    print("Boucle anti-hallucination LLM réussie : anomalie détectée puis auto-corrigée !")

    # 8B. Consolidation GraphRAG (Sigma_F) : fusion de deux graphes extraits de 2 documents
    doc_kg_schema = RelationalSchema(entities=["Doc1_Entity", "Doc2_Entity"], types={}, arrows=[], max_depth=1)
    global_kg_schema = RelationalSchema(entities=["KnowledgeNode"], types={}, arrows=[], max_depth=1)
    F_rag = Functor(
        doc_kg_schema.sketch, global_kg_schema.sketch,
        {
            doc_kg_schema.entities["Doc1_Entity"]: global_kg_schema.entities["KnowledgeNode"],
            doc_kg_schema.entities["Doc2_Entity"]: global_kg_schema.entities["KnowledgeNode"],
        },
        {
            identity(doc_kg_schema.entities["Doc1_Entity"]): identity(global_kg_schema.entities["KnowledgeNode"]),
            identity(doc_kg_schema.entities["Doc2_Entity"]): identity(global_kg_schema.entities["KnowledgeNode"]),
        },
    )
    extracted_subgraphs = doc_kg_schema.populate(
        tables={"Doc1_Entity": ["Alan_Turing", "Enigma"], "Doc2_Entity": ["Bletchley_Park"]},
        columns={},
    )
    consolidated_kg = migrate_sigma(F_rag, extracted_subgraphs)
    print("Graphe de connaissances unifié (GraphRAG Sigma_F) :", consolidated_kg.sets[global_kg_schema.entities["KnowledgeNode"]])
    export_migration_report(F_rag, extracted_subgraphs, consolidated_kg, "Sigma_F (GraphRAG)", output_path=str(out_dir / "graphrag_fusion.html"))

    # =========================================================================
    section("CHAPITRE 9 : THÉORIE AVANCÉE (LAIR & MOLINIER) : LOGIQUE 1ER ORDRE, TENSEURS & TRAMES")
    # =========================================================================
    # 9A. Compilateur Logique du 1er Ordre <-> Esquisse & Purification (Molinier, Chap. 3, 5, 6)
    axioms = [
        ForAll(
            "e", "Emp",
            And((
                EqPath(("manager", "dept"), ("dept",)),
                UniqueKey("Emp", ("email",)),
                SurjectiveCover("Dept", ("dept",)),
            )),
        )
    ]
    logic_schema, ext_sketch = syntaxize_theory(
        entities=["Emp", "Dept"],
        types={"Str": ("alice@co.fr", "bob@co.fr")},
        arrows=[("email", "Emp", "Str"), ("dept", "Emp", "Dept"), ("manager", "Emp", "Emp")],
        axioms=axioms,
        max_depth=2,
    )
    th_formulas = semantize_sketch(ext_sketch)
    pure_sketch = ext_sketch.purify()
    polar_sketch = ext_sketch.polarize()
    print(f"Syntaxisation logique : {len(th_formulas)} axiomes | Purification -> {len(pure_sketch.cones)} cône(s) & {len(pure_sketch.cocones)} cocône(s) | Polarisation -> {len(polar_sketch.epi_families)} famille(s) épi.")

    # 9B. Dualité (G^op, f^op), Produits & Foncteurs tensoriels (f [] f', f [x] f') (C. Lair, Diagrammes 45-48)
    U, V = Object("U"), Object("V")
    arr_uv = Arrow(U, "u", V)
    g_edge = CompositiveGraph({U, V}, {identity(U), identity(V), arr_uv})
    g_dual = g_edge.dual()
    t_sq = tensor_square(g_edge, g_edge)
    t_full = tensor_full(g_edge, g_edge)
    t_cart = tensor_cartesian(g_edge, g_edge)
    F_id = Functor(g_edge, g_edge, {U: U, V: V}, {a: a for a in g_edge.arrows})
    f_sq_fn = tensor_square_functors(F_id, F_id)
    f_full_fn = tensor_full_functors(F_id, F_id)
    f_graph = functor_graph([F_id], [(F_id, F_id, "id_F", {U: identity(U), V: identity(V)})], g_edge)
    print(f"Dualité & Tenseurs de Lair : |G^op|={len(g_dual.arrows)}, creux={len(t_sq.arrows)}, plein={len(t_full.arrows)}, cartésien={len(t_cart.arrows)} | Fonc(G,G)={len(f_graph.objects)}.")

    # 9C. Atlas complet des Trames récursives d'ordre n & Clôture héréditaire [Sigma] (C. Lair, Diagrammes 18)
    atlas = [
        LogicTrames.conjunction_trame(),
        LogicTrames.disjunction_trame(),
        LogicTrames.existential_trame(),
        LogicTrames.universal_trame(),
        LogicTrames.negation_trame(),
        LogicTrames.image_trame(),
        LogicTrames.nat_trame(),
        LogicTrames.bool_trame(),
        LogicTrames.list_trame(),
    ]
    t_sys = TrameSystem(sigma_minus=frozenset({atlas[4].h_minus[0].h})).hereditary_closure()
    print(f"Atlas des trames de Lair ({len(atlas)} constructeurs d'ordre {atlas[0].order} sans topos) & clôture héréditaire [Sigma] validés.")

    # 9D. Patchworks de degré n & C-connexions en zigzag (C. Lair, Diagrammes 29)
    S_pw = Object("S")
    sk_S = Sketch({S_pw}, {identity(S_pw)}, [(identity(S_pw), identity(S_pw))], composition=lambda a, b: a)
    pw_0 = Patchwork(support=sk_S)
    id_S_fn = Functor(sk_S, sk_S, {S_pw: S_pw}, {identity(S_pw): identity(S_pw)})
    tri_pw = PatchworkTriangle(pw_0, id_S_fn, id_S_fn, id_S_fn, pw_0)

    I1_p, I2_p = Object("i1"), Object("i2")
    u_idx = Arrow(I1_p, "u", I2_p)
    idx_pw = CompositiveGraph({I1_p, I2_p}, {identity(I1_p), identity(I2_p), u_idx})

    f1_p, f2_p = Arrow(S_pw, "f1", S_pw), Arrow(S_pw, "f2", S_pw)
    o1, a1, p1, c1 = GraphBuilder({S_pw}, {f1_p}, equations=[((f1_p, f1_p), (f1_p,))], max_depth=1).build()
    o2, a2, p2, c2 = GraphBuilder({S_pw}, {f2_p}, equations=[((f2_p, f2_p), (f2_p,))], max_depth=1).build()
    sk_opp1, sk_opp2 = Sketch(o1, a1, p1, composition=c1), Sketch(o2, a2, p2, composition=c2)
    pw_opp1, pw_opp2 = Patchwork(support=sk_opp1), Patchwork(support=sk_opp2)

    pi1_p = Functor(sk_S, sk_opp1, {S_pw: S_pw}, {identity(S_pw): identity(S_pw)})
    pi2_p = Functor(sk_S, sk_opp2, {S_pw: S_pw}, {identity(S_pw): identity(S_pw)})
    tau_u = Functor(sk_opp1, sk_opp2, {S_pw: S_pw}, {identity(S_pw): identity(S_pw), f1_p: f2_p})

    cone_pw = PatchworkCone(idx_pw, pw_0, {I1_p: pi1_p, I2_p: pi2_p}, {I1_p: pw_opp1, I2_p: pw_opp2}, {u_idx: tau_u})
    pw_1 = Patchwork(support=sk_S, figures=(PatchworkFigure(tri_pw, id_S_fn, cone_pw),))

    m_S = SetModel(sk_S, {S_pw: (0, 1)}, {identity(S_pw): {0: 0, 1: 1}})
    m_opp1 = SetModel(sk_opp1, {S_pw: (0, 1)}, {identity(S_pw): {0: 0, 1: 1}, f1_p: {0: 0, 1: 0}})
    m_opp2 = SetModel(sk_opp2, {S_pw: (0, 1)}, {identity(S_pw): {0: 0, 1: 1}, f2_p: {0: 0, 1: 0}})
    h_pw = PatchworkMorphism(pw_1, id_S_fn, pw_1)
    assert h_pw.compose(h_pw).dom is pw_1
    assert pw_1.validate_model(m_S, opponent_models={I1_p: [m_opp1], I2_p: [m_opp2]}) is True
    print(f"Patchwork de degré {pw_1.degree}, homomorphisme PatchworkMorphism et C-connexion en zigzag validés !")

    # =========================================================================
    section("CHAPITRE 10 : DÉCOUVERTE DE PATTERNS, ALIGNEMENT PATCHWORK & TRAMES IA")
    # =========================================================================
    raw_orders = [
        {"id": "c1", "ref": "R-01", "ville": "Paris", "pays": "France"},
        {"id": "c2", "ref": "R-02", "ville": "Lyon", "pays": "France"},
        {"id": "c3", "ref": "R-03", "ville": "Munich", "pays": "Allemagne"},
    ]
    disc_rep = discover_sketch_from_data("Commande", raw_orders)
    print(f"Induction d'esquisse ({disc_rep.theory_class}) : clés={disc_rep.discovered_keys}, équations={disc_rep.discovered_equations}")

    aligned = align_agents_via_patchwork(
        shared_entities=("doc1", "doc2"),
        agent1_mapping={"doc1": "Facture", "doc2": "Devis"},
        agent2_mapping={"doc1": "Invoice", "doc2": "Quote"},
        bridge_synonym_map={"Facture": "Invoice", "Devis": "Quote"},
    )
    assert aligned is True

    ow_reasoner = TrameOpenWorldReasoner(universe=("e1", "e2", "e3"), proven_true=("e1",), proven_false=("e2",))
    print(f"Alignement Patchwork validé | Trame Monde Ouvert -> inconnu sans tiers exclu : {ow_reasoner.unknown_elements()}")

    # =========================================================================
    section("CHAPITRE 10 : DÉCOUVERTE DE PATTERNS, ALIGNEMENT PATCHWORK & TRAMES MONDE OUVERT")
    # =========================================================================
    raw_records = [
        {"id": "cmd1", "ref": "R-01", "ville": "Paris", "pays": "France"},
        {"id": "cmd2", "ref": "R-02", "ville": "Lyon", "pays": "France"},
        {"id": "cmd3", "ref": "R-03", "ville": "Munich", "pays": "Allemagne"},
    ]
    disc_rep = discover_sketch_from_data("Commande", raw_records)
    print(f"Induction d'esquisse ({disc_rep.theory_class}) : clés={disc_rep.discovered_keys}, patterns={disc_rep.discovered_equations}")

    aligned = align_agents_via_patchwork(
        shared_entities=("doc1", "doc2"),
        agent1_mapping={"doc1": "Facture", "doc2": "Devis"},
        agent2_mapping={"doc1": "Invoice", "doc2": "Quote"},
        bridge_synonym_map={"Facture": "Invoice", "Devis": "Quote"},
    )
    assert aligned is True

    reasoner = TrameOpenWorldReasoner(
        universe=("doc1", "doc2", "doc3_en_attente"),
        proven_true=("doc1",),
        proven_false=("doc2",),
    )
    print(f"Alignement Patchwork validé | Trame Monde Ouvert -> éléments inconnus : {reasoner.unknown_elements()}")

    print("\nTous les chapitres ont réussi ! Rapports HTML générés dans ./demo_outputs/")


if __name__ == "__main__":
    run_demo()
