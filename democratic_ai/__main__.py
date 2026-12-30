from __future__ import annotations
import argparse
import sys

from .core import Object
from .code_architect import compare_with_git_head, install_git_pre_push_hook
from .llm_setup import download_recommended_gguf, inspect_hardware_and_llm
from .mcp_server import serve_mcp_stdio
from .web_ui import launch_web_ui
from .cql import export_migration_report, migrate_pi, migrate_pullback, migrate_sigma
from .io import load_functor_json, load_model_json, load_sketch_json, save_model_json, save_sketch_json
from .library import StandardSketches, export_isomorphism_comparison, find_isomorphism


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m democratic_ai",
        description="Outil en ligne de commande pour manipuler, valider et visualiser des esquisses catégoriques.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. info
    p_info = sub.add_parser("info", help="Affiche la structure d'une esquisse standard ou JSON.")
    p_info.add_argument("--preset", choices=["group", "category", "ring"], help="Esquisse prédéfinie.")
    p_info.add_argument("--file", help="Chemin vers un fichier sketch.json.")

    # 2. export-html
    p_html = sub.add_parser("export-html", help="Exporte le diagramme d'une esquisse en HTML interactif.")
    p_html.add_argument("--preset", choices=["group", "category", "ring"], help="Esquisse prédéfinie.")
    p_html.add_argument("--file", help="Chemin vers un fichier sketch.json.")
    p_html.add_argument("-o", "--output", default="sketch.html", help="Fichier HTML de sortie.")

    # 3. save-preset
    p_save = sub.add_parser("save-preset", help="Sauvegarde une esquisse prédéfinie au format JSON.")
    p_save.add_argument("preset", choices=["group", "category", "ring"])
    p_save.add_argument("-o", "--output", required=True, help="Fichier JSON de sortie.")

    # 4. validate
    p_val = sub.add_parser("validate", help="Valide un fichier modèle JSON contre son esquisse.")
    p_val.add_argument("--model", required=True, help="Chemin vers le fichier model.json.")

    # 5. compare
    p_cmp = sub.add_parser("compare", help="Teste l'isomorphisme entre deux modèles JSON et génère un rapport HTML.")
    p_cmp.add_argument("--model1", required=True)
    p_cmp.add_argument("--model2", required=True)
    p_cmp.add_argument("--carrier", required=True, help="Nom de l'objet porteur (ex: G).")
    p_cmp.add_argument("--op", required=True, help="Nom de l'opération binaire (ex: m).")
    p_cmp.add_argument("-o", "--output", default="comparison.html")

    # 0b. guard & install-hook
    p_guard = sub.add_parser("guard", help="Vérifie l'architecture AST vs Git HEAD (idéal en CI ou hook pre-push).")
    p_guard.add_argument("--repo", default=".")
    p_hook = sub.add_parser("install-hook", help="Installe le garde-fou automatique .git/hooks/pre-push.")
    p_hook.add_argument("--repo", default=".")

    # 0c. setup-llm
    p_llm = sub.add_parser("setup-llm", help="Diagnostique le matériel (RAM/CPU/GPU) et aide à installer un LLM local léger.")
    p_llm.add_argument("--download", action="store_true", help="Télécharge le modèle GGUF recommandé.")
    p_llm.add_argument("--dir", default="models")

    # 0d. mcp
    sub.add_parser("mcp", help="Démarre le serveur MCP (Model Context Protocol) sur stdio pour VS Code / Cline / Claude.")

    # 0. ui
    p_ui = sub.add_parser("ui", help="Lance l'interface web locale des assistants pratiques.")
    p_ui.add_argument("--port", type=int, default=8500)
    p_ui.add_argument("--mode", choices=["architect", "math", "apps"], default="architect")

    # 6. migrate
    p_mig = sub.add_parser("migrate", help="Exécute une migration de données fonctorielle (delta, sigma, pi).")
    p_mig.add_argument("--kind", choices=["delta", "sigma", "pi"], required=True, help="Type de migration.")
    p_mig.add_argument("--instance", required=True, help="Fichier JSON de l'instance source.")
    p_mig.add_argument("--mapping", required=True, help="Fichier JSON du foncteur F : S -> T.")
    p_mig.add_argument("--output-model", help="Chemin JSON pour sauvegarder l'instance migrée.")
    p_mig.add_argument("--report-html", help="Chemin HTML pour générer le rapport visuel de migration.")

    args = parser.parse_args(argv)

    def get_sketch(preset: str | None, filepath: str | None):
        if preset:
            sk, _ = getattr(StandardSketches, preset)()
            return sk
        if filepath:
            return load_sketch_json(filepath)
        raise ValueError("Spécifiez --preset ou --file.")

    try:
        if args.command == "guard":
            diff = compare_with_git_head(args.repo, forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
            if not diff.is_safe_to_push:
                print("[democratic_ai GUARD] RUPTURE ARCHITECTURALE DÉTECTÉE :")
                print(diff.repair_prompt)
                return 1
            print(f"[democratic_ai GUARD] Architecture saine sur {diff.branch} ({len(diff.modified_files)} fichier(s) modifié(s)).")
            return 0
        elif args.command == "install-hook":
            print(install_git_pre_push_hook(args.repo))
            return 0
        elif args.command == "setup-llm":
            prof = inspect_hardware_and_llm()
            print("=== Diagnostic Matériel & LLM Local ===")
            print(f"OS / CPU   : {prof.os_name} ({prof.cpu_cores} threads, {prof.recommended_threads} recommandés)")
            print(f"RAM / GPU  : {prof.ram_gb} Go | {prof.gpu_backend} ({prof.gpu_name})")
            print(f"Profil     : {prof.tier}")
            print(f"Modèle rec.: {prof.recommended_model_name}")
            if prof.active_server_url:
                print(f"Serveur    : ACTIF sur {prof.active_server_url} (modèles: {', '.join(prof.loaded_models)})")
            if prof.local_gguf_files:
                print(f"GGUF trouvés ({len(prof.local_gguf_files)}) : {prof.local_gguf_files[0]} ...")
            if args.download:
                dest = download_recommended_gguf(target_dir=args.dir)
                print(f"Modèle téléchargé dans : {dest}")
            else:
                print("\nCommandes recommandées :")
                print("\n".join(prof.install_commands))
            return 0

        elif args.command == "mcp":
            serve_mcp_stdio()
            return 0

        elif args.command == "ui":
            launch_web_ui(port=args.port, mode=args.mode)
        elif args.command == "info":
            sk = get_sketch(args.preset, args.file)
            print(f"Objets ({len(sk.objects)}) : {sorted(o.value for o in sk.objects)}")
            print(f"Flèches ({len(sk.arrows)}) : {len(sk.arrows)} flèches saturées")
            print(f"Cônes ({len(sk.cones)}) / Cocônes ({len(sk.cocones)})")

        elif args.command == "export-html":
            sk = get_sketch(args.preset, args.file)
            out = sk.save_html(args.output)
            print(f"Diagramme exporté vers : {out}")

        elif args.command == "save-preset":
            sk, _ = getattr(StandardSketches, args.preset)()
            out = save_sketch_json(sk, args.output)
            print(f"Esquisse '{args.preset}' sauvegardée dans : {out}")

        elif args.command == "validate":
            model = load_model_json(args.model)
            print(f"Modèle valide ({len(model.sets)} ensembles vérifiés).")

        elif args.command == "compare":
            m1 = load_model_json(args.model1)
            m2 = load_model_json(args.model2)
            carrier = Object(args.carrier)
            op_arr = next(a for a in m1.sketch.arrows if str(a.value) == args.op)
            iso = find_isomorphism(m1, m2)
            print("Résultat :", "ISOMORPHES" if iso is not None else "NON-ISOMORPHES")
            out = export_isomorphism_comparison(m1, m2, carrier, op_arr, output_path=args.output)
            print(f"Rapport visuel généré : {out}")

        elif args.command == "migrate":
            inst = load_model_json(args.instance)
            functor = load_functor_json(args.mapping)
            # Réaligner l'instance sur la référence exacte du schéma du foncteur
            if args.kind == "delta":
                inst.sketch = functor.cod
                migrated = migrate_pullback(functor, inst)
                label = "Delta_F"
            elif args.kind == "sigma":
                inst.sketch = functor.dom
                migrated = migrate_sigma(functor, inst)
                label = "Sigma_F"
            else:
                inst.sketch = functor.dom
                migrated = migrate_pi(functor, inst)
                label = "Pi_F"

            print(f"Migration {label} réussie ({len(migrated.sets)} tables résultantes).")
            if args.output_model:
                save_model_json(migrated, args.output_model)
                print(f"Modèle migré sauvegardé dans : {args.output_model}")
            if args.report_html:
                export_migration_report(functor, inst, migrated, migration_kind=label, output_path=args.report_html)
                print(f"Rapport visuel généré dans : {args.report_html}")

        return 0
    except Exception as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
