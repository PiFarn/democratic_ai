from __future__ import annotations
import ast
from dataclasses import dataclass, field
from pathlib import Path
import warnings

from .cql import RelationalSchema

@dataclass(frozen=True, slots=True)
class ArchitectureReport:
    is_valid: bool
    package_name: str
    modules: list[str]
    imports: list[tuple[str, str]]
    cycles: list[list[str]]
    layer_violations: list[str]
    public_api: dict[str, list[str]] = field(default_factory=dict)

    def to_dot(self) -> str:
        bad_edges: set[tuple[str, str]] = set()
        for cyc in self.cycles:
            for i in range(len(cyc) - 1):
                bad_edges.add((cyc[i], cyc[i + 1]))

        lines = [
            "digraph Architecture {",
            "  rankdir=LR;",
            '  node [shape=box, style="rounded,filled", fillcolor="#eff6ff", color="#2563eb", fontname="sans-serif"];',
            '  edge [fontname="sans-serif", fontsize=10];',
        ]
        for mod in sorted(self.modules):
            lines.append(f'  "{mod}";')
        for u, v in self.imports:
            if (u, v) in bad_edges:
                lines.append(f'  "{u}" -> "{v}" [color="#dc2626", penwidth=2.5, label="CYCLE"];')
            else:
                lines.append(f'  "{u}" -> "{v}" [color="#64748b"];')
        lines.append("}")
        return "\n".join(lines)

    def to_llm_context_prompt(self) -> str:
        """Génère un contrat architectural complet (modules, dépendances et signatures publiques) pour un LLM."""
        deps_by_mod: dict[str, list[str]] = {m: [] for m in self.modules}
        for u, v in self.imports:
            if u in deps_by_mod:
                deps_by_mod[u].append(v)

        lines = [
            f"Tu es l'architecte du projet Python `{self.package_name}` ({len(self.modules)} modules).",
            "Voici la carte exacte (esquisse) des modules, leurs imports autorisés et leurs API publiques :",
        ]
        for m in sorted(self.modules):
            targets = ", ".join(deps_by_mod[m]) if deps_by_mod[m] else "aucun import interne"
            apis = ", ".join(self.public_api.get(m, [])[:8]) or "aucun symbole public"
            lines.append(f"- `{m}.py` (imports: [{targets}]) -> API: {apis}")
        lines.extend([
            "\nContraintes catégoriques obligatoires pour toute modification :",
            "1. ZÉRO cycle d'imports (le graphe doit rester un DAG).",
            "2. Ne jamais importer d'UI/CLI (`web_ui`, `__main__`) depuis le noyau métier.",
            "3. Conserve la compatibilité des signatures existantes et fournis les tests unitaires associés.",
        ])
        return "\n".join(lines)

    def generate_test_scaffold(self) -> str:
        """Génère automatiquement un squelette pytest prêt à coller pour toutes les fonctions/classes publiques."""
        lines = ["import pytest", f"import {self.package_name}", ""]
        for m in sorted(self.modules):
            symbols = [s.split("(")[0].replace("class ", "") for s in self.public_api.get(m, [])]
            if not symbols:
                continue
            lines.append(f"def test_{m}_public_api():")
            lines.append(f"    from {self.package_name} import {m}")
            for sym in symbols[:5]:
                lines.append(f"    assert hasattr({m}, '{sym}')")
            lines.append("")
        return "\n".join(lines)

def _analyze_ast_sources(
    pkg_name: str,
    sources: dict[str, str],
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    modules: list[str] = []
    edges: list[tuple[str, str]] = []
    public_api: dict[str, list[str]] = {}

    for rel_path, content in sorted(sources.items()):
        p = Path(rel_path)
        if p.suffix != ".py" or p.name in ("__init__.py", "setup.py") or p.name.startswith("test_"):
            continue
        mod_name = p.stem
        if mod_name not in modules:
            modules.append(mod_name)
        public_api.setdefault(mod_name, [])

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            try:
                tree = ast.parse(content, filename=rel_path)
            except SyntaxError:
                continue

        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                public_api[mod_name].append(f"class {node.name}")
            elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                args = [a.arg for a in node.args.args if a.arg != "self"]
                public_api[mod_name].append(f"{node.name}({', '.join(args)})")

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level >= 1 and node.module:
                target = node.module.split(".")[0]
                if target != mod_name:
                    edges.append((mod_name, target))
            elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith(f"{pkg_name}."):
                target = node.module.split(".")[1]
                if target != mod_name:
                    edges.append((mod_name, target))

    mod_set = set(modules)
    unique_edges = sorted({(u, v) for (u, v) in edges if v in mod_set})

    violations: list[str] = []
    for src_forb, dst_forb in (forbidden_deps or []):
        if (src_forb, dst_forb) in unique_edges:
            violations.append(f"Violation architecturale : '{src_forb}' importe '{dst_forb}' (interdit).")

    adj: dict[str, list[str]] = {m: [] for m in modules}
    for u, v in unique_edges:
        adj[u].append(v)

    cycles: list[list[str]] = []
    visited: set[str] = set()
    stack: list[str] = []

    def dfs(node: str) -> None:
        visited.add(node)
        stack.append(node)
        for nxt in adj.get(node, []):
            if nxt in stack:
                idx = stack.index(nxt)
                cycles.append(stack[idx:] + [nxt])
            elif nxt not in visited:
                dfs(nxt)
        stack.pop()

    for m in modules:
        if m not in visited:
            dfs(m)

    is_ok = (len(violations) == 0) and (len(cycles) == 0)
    return ArchitectureReport(
        is_valid=is_ok,
        package_name=pkg_name,
        modules=modules,
        imports=unique_edges,
        cycles=cycles,
        layer_violations=violations,
        public_api=public_api,
    )

def audit_python_package(
    package_dir: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    pkg_path = Path(package_dir)
    if not pkg_path.exists() or not pkg_path.is_dir():
        raise FileNotFoundError(f"Dossier introuvable : {package_dir}")
    # Si on pointe sur la racine d'un repo contenant un sous-dossier package du même nom, descendre dedans
    sub_pkg = pkg_path / pkg_path.name
    target_dir = sub_pkg if sub_pkg.is_dir() else pkg_path

    sources = {
        str(py_file.relative_to(target_dir)): py_file.read_text(encoding="utf-8")
        for py_file in sorted(target_dir.rglob("*.py"))
        if ".venv" not in py_file.parts and "tests" not in py_file.parts
    }
    return _analyze_ast_sources(target_dir.name, sources, forbidden_deps=forbidden_deps)

def audit_uploaded_sources(
    pkg_name: str,
    files_dict: dict[str, str],
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    return _analyze_ast_sources(pkg_name, files_dict, forbidden_deps=forbidden_deps)

def build_code_architecture_schema() -> RelationalSchema:
    return RelationalSchema(
        entities=["Module", "Feature", "UnitTest"],
        types={},
        arrows=[
            ("feature_module", "Feature", "Module"),
            ("test_feature", "UnitTest", "Feature"),
            ("test_module", "UnitTest", "Module"),
        ],
        constraints=[(("test_feature", "feature_module"), ("test_module",))],
        max_depth=2,
    )

import subprocess

@dataclass(frozen=True, slots=True)
class GitArchitectureDiff:
    is_git_repo: bool
    branch: str
    modified_files: list[str]
    added_apis: dict[str, list[str]]
    removed_apis: dict[str, list[str]]
    new_cycles: list[list[str]]
    new_violations: list[str]
    is_safe_to_push: bool
    repair_prompt: str

def compare_with_git_head(
    repo_dir: str = ".",
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> GitArchitectureDiff:
    """
    Compare l'architecture actuelle du répertoire de travail avec le dernier commit Git (HEAD) :
    - Liste les apports (nouvelles fonctions/classes ajoutées)
    - Détecte les régressions (API supprimées, nouveaux cycles, violations de couches)
    - Génère un prompt de réparation pour le LLM si l'architecture est cassée.
    """
    root = Path(repo_dir).resolve()
    check = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True, text=True)
    if check.returncode != 0:
        return GitArchitectureDiff(False, "", [], {}, {}, [], [], False, "")

    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    status_lines = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout.splitlines()
    modified = [line[3:].strip() for line in status_lines if line.strip()]

    # 1. Audit de l'état actuel sur disque
    current_rep = audit_python_package(str(root), forbidden_deps=forbidden_deps)

    # 2. Audit de l'état HEAD (reconstruit depuis git show HEAD:...)
    pkg_name = current_rep.package_name
    sub_pkg = root / pkg_name
    target_prefix = f"{pkg_name}/" if sub_pkg.is_dir() else ""

    head_files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=root, capture_output=True, text=True).stdout.splitlines()
    head_sources: dict[str, str] = {}
    for hf in head_files:
        if hf.endswith(".py") and hf.startswith(target_prefix) and "/tests/" not in f"/{hf}" and not Path(hf).name.startswith("test_"):
            show = subprocess.run(["git", "show", f"HEAD:{hf}"], cwd=root, capture_output=True, text=True)
            if show.returncode == 0:
                rel = hf[len(target_prefix):] if target_prefix else hf
                head_sources[rel] = show.stdout

    head_rep = _analyze_ast_sources(pkg_name, head_sources, forbidden_deps=forbidden_deps)

    # 3. Calcul des apports et régressions d'API publique
    added_apis: dict[str, list[str]] = {}
    removed_apis: dict[str, list[str]] = {}
    all_mods = sorted(set(head_rep.modules) | set(current_rep.modules))
    for m in all_mods:
        old_s = set(head_rep.public_api.get(m, []))
        new_s = set(current_rep.public_api.get(m, []))
        if new_s - old_s:
            added_apis[m] = sorted(new_s - old_s)
        if old_s - new_s:
            removed_apis[m] = sorted(old_s - new_s)

    old_cycles = {tuple(c) for c in head_rep.cycles}
    new_cycles = [c for c in current_rep.cycles if tuple(c) not in old_cycles]
    new_violations = [v for v in current_rep.layer_violations if v not in set(head_rep.layer_violations)]

    is_safe = current_rep.is_valid and (len(new_cycles) == 0) and (len(new_violations) == 0)

    # 4. Génération du prompt de réparation si l'architecture est cassée
    repair_lines: list[str] = []
    if not is_safe:
        repair_lines.append("Les dernières modifications apportent des améliorations utiles mais cassent l'architecture du projet.")
        if added_apis:
            repair_lines.append("CONSERVE IMPÉRATIVEMENT ces nouveaux apports fonctionnels :")
            for m, syms in added_apis.items():
                repair_lines.append(f"  - Dans `{m}.py` : {', '.join(syms)}")
        repair_lines.append("CORRIGE UNIQUEMENT ces ruptures d'architecture :")
        for cyc in current_rep.cycles:
            repair_lines.append(f"  - Supprime le cycle d'imports : {' -> '.join(cyc)} (extrais l'interface commune ou inverse la dépendance).")
        for viol in current_rep.layer_violations:
            repair_lines.append(f"  - {viol}")

    return GitArchitectureDiff(
        is_git_repo=True,
        branch=branch,
        modified_files=modified,
        added_apis=added_apis,
        removed_apis=removed_apis,
        new_cycles=new_cycles,
        new_violations=new_violations,
        is_safe_to_push=is_safe,
        repair_prompt="\n".join(repair_lines),
    )

def git_rollback_working_tree(repo_dir: str = ".") -> str:
    """Restaure l'état propre du dernier commit HEAD (annule les modifications cassantes)."""
    root = Path(repo_dir).resolve()
    subprocess.run(["git", "checkout", "--", "."], cwd=root, check=True, capture_output=True, text=True)
    return "Modifications annulées : le code est revenu à l'état sain de HEAD."

def git_commit_push(repo_dir: str, message: str) -> str:
    """Ajoute, committe et pousse les modifications validées sur le dépôt distant."""
    root = Path(repo_dir).resolve()
    subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)
    commit_res = subprocess.run(["git", "commit", "-m", message], cwd=root, capture_output=True, text=True)
    if commit_res.returncode != 0 and "nothing to commit" not in commit_res.stdout:
        raise RuntimeError(commit_res.stderr or commit_res.stdout)
    push_res = subprocess.run(["git", "push"], cwd=root, capture_output=True, text=True)
    if push_res.returncode != 0:
        raise RuntimeError(push_res.stderr or push_res.stdout)
    return f"Commit et push réussis sur origin ({message})."

def simulate_patch_on_package(
    repo_dir: str,
    target_filename: str,
    proposed_code: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    """
    Simule l'ajout ou le remplacement d'un fichier `.py` proposé par un LLM externe
    AVANT même de l'écrire sur disque, et vérifie l'esquisse architecturale résultante.
    """
    root = Path(repo_dir).resolve()
    sub_pkg = root / root.name
    target_dir = sub_pkg if sub_pkg.is_dir() else root

    sources = {
        str(py_file.relative_to(target_dir)): py_file.read_text(encoding="utf-8")
        for py_file in sorted(target_dir.rglob("*.py"))
        if ".venv" not in py_file.parts and "tests" not in py_file.parts
    }
    clean_name = Path(target_filename).name
    sources[clean_name] = proposed_code
    return _analyze_ast_sources(target_dir.name, sources, forbidden_deps=forbidden_deps)

def install_git_pre_push_hook(repo_dir: str = ".") -> str:
    """Installe un hook Git pre-push automatique qui bloque tout push cassant l'architecture."""
    root = Path(repo_dir).resolve()
    hooks_dir = root / ".git" / "hooks"
    if not hooks_dir.exists():
        raise FileNotFoundError(f"Dépôt Git introuvable dans {root}")
    hook_file = hooks_dir / "pre-push"
    hook_script = (
        "#!/usr/bin/env sh\n"
        "echo '[isi_sketch] Vérification catégorique de l architecture avant push...'\n"
        "python -m isi_sketch guard\n"
    )
    hook_file.write_text(hook_script, encoding="utf-8")
    hook_file.chmod(0o755)
    return f"Hook Git pre-push installé dans {hook_file}"

def build_patch_repair_prompt(
    report: ArchitectureReport,
    target_filename: str,
    proposed_code: str,
) -> str:
    """
    Génère des propositions concrètes de refactoring et un prompt prêt à copier
    pour aiguiller un LLM externe lorsqu'un patch proposé est rejeté.
    """
    if report.is_valid:
        return ""

    # Extraire les fonctions/classes proposées dans le patch pour ne pas les perdre
    added_symbols: list[str] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            tree = ast.parse(proposed_code, filename=target_filename)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                    added_symbols.append(node.name)
        except SyntaxError:
            pass

    mod_stem = Path(target_filename).stem
    lines = [
        f"Le code proposé pour `{target_filename}` a été rejeté par le garde-fou architectural `{report.package_name}`.",
        "",
        "Problèmes détectés :",
    ]
    for viol in report.layer_violations:
        lines.append(f"  - {viol}")
    # Garder les cycles uniques les plus courts (max 4) pour un prompt LLM ultra-clair
    unique_cycles = sorted({tuple(c) for c in report.cycles}, key=len)
    for cyc in unique_cycles[:4]:
        lines.append(f"  - Cycle d'imports créé : {' -> '.join(cyc)}")
    if len(unique_cycles) > 4:
        lines.append(f"  - ... et {len(unique_cycles) - 4} autre(s) cycle(s) induit(s) par le même import.")

    lines.append("\nSolutions recommandées (choisis l'une des deux approches) :")
    # Identifier les modules cibles fautifs
    bad_targets: list[str] = []
    for u, v in report.imports:
        if u == mod_stem and any(v in cyc for cyc in report.cycles):
            bad_targets.append(v)
    for viol in report.layer_violations:
        if "importe '" in viol:
            bad_targets.append(viol.split("importe '")[1].split("'")[0])

    unique_bad = sorted(set(bad_targets))
    if unique_bad:
        lines.append(f"  1. DÉPLACER LE CODE : Déplace les fonctions ({', '.join(added_symbols) or 'nouvelles fonctions'}) hors de `{target_filename}` vers `{unique_bad[0]}.py` (qui a déjà le droit d'importer `{mod_stem}`).")
    lines.append(f"  2. INVERSION DE DÉPENDANCE : Supprime tout import de {', '.join(unique_bad) or 'haut niveau'} dans `{target_filename}`, et passe plutôt une fonction callback en paramètre.")
    if added_symbols:
        lines.append(f"\nImpératif : Conserve exactement les fonctionnalités suivantes : {', '.join(added_symbols)}.")
    return "\n".join(lines)
