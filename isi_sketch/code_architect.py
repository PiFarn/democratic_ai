from __future__ import annotations
import ast
from dataclasses import dataclass
from pathlib import Path

from .cql import RelationalSchema

@dataclass(frozen=True, slots=True)
class ArchitectureReport:
    is_valid: bool
    package_name: str
    modules: list[str]
    imports: list[tuple[str, str]]
    cycles: list[list[str]]
    layer_violations: list[str]

    def to_dot(self) -> str:
        """Génère le graphe Graphviz DOT des dépendances (rouge = cycle/violation)."""
        bad_edges: set[tuple[str, str]] = set()
        for cyc in self.cycles:
            for i in range(len(cyc) - 1):
                bad_edges.add((cyc[i], cyc[i + 1]))

        lines = [
            "digraph Architecture {",
            "  rankdir=LR;",
            "  node [shape=box, style=\"rounded,filled\", fillcolor=\"#eff6ff\", color=\"#2563eb\", fontname=\"sans-serif\"];",
            "  edge [fontname=\"sans-serif\", fontsize=10];",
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
        """
        Génère un contexte architectural ultra-compact et exact à coller dans un LLM
        (Qwen, Claude, ChatGPT) pour lui imposer les invariants du projet.
        """
        deps_by_mod: dict[str, list[str]] = {m: [] for m in self.modules}
        for u, v in self.imports:
            if u in deps_by_mod:
                deps_by_mod[u].append(v)

        lines = [
            f"Tu travailles sur le package Python `{self.package_name}` ({len(self.modules)} modules).",
            "Respecte impérativement son architecture catégorique (esquisse des dépendances) :",
            "1. Modules existants et dépendances autorisées :",
        ]
        for m in sorted(self.modules):
            targets = ", ".join(deps_by_mod[m]) if deps_by_mod[m] else "aucun import interne (noyau autonome)"
            lines.append(f"   - `{m}.py` -> [{targets}]")
        lines.extend([
            "2. Règles d'intégrité strictes :",
            "   - ZÉRO cycle d'imports autorisé (le graphe des dépendances doit rester un DAG).",
            "   - Ne jamais importer d'interface (`web_ui`, `__main__`) depuis les modules métier/noyau.",
            "   - Toute nouvelle fonction publique doit être accompagnée d'un test unitaire dans `tests/`.",
        ])
        return "\n".join(lines)

def _analyze_ast_sources(
    pkg_name: str,
    sources: dict[str, str],
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    modules: list[str] = []
    edges: list[tuple[str, str]] = []

    for filename, content in sorted(sources.items()):
        p = Path(filename)
        if p.suffix != ".py" or p.name == "__init__.py":
            continue
        mod_name = p.stem
        if mod_name not in modules:
            modules.append(mod_name)
        try:
            tree = ast.parse(content, filename=filename)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module:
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
    )

def audit_python_package(
    package_dir: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    """Audite un dossier local sur disque."""
    pkg_path = Path(package_dir)
    if not pkg_path.exists() or not pkg_path.is_dir():
        raise FileNotFoundError(f"Dossier introuvable : {package_dir}")
    sources = {
        py_file.name: py_file.read_text(encoding="utf-8")
        for py_file in sorted(pkg_path.glob("*.py"))
    }
    return _analyze_ast_sources(pkg_path.name, sources, forbidden_deps=forbidden_deps)

def audit_uploaded_sources(
    pkg_name: str,
    files_dict: dict[str, str],
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    """Audite un dictionnaire {nom_fichier.py: contenu} issu du sélecteur de dossier navigateur."""
    return _analyze_ast_sources(pkg_name, files_dict, forbidden_deps=forbidden_deps)

def build_code_architecture_schema() -> RelationalSchema:
    """Esquisse de validation d'un plan de développement IA."""
    return RelationalSchema(
        entities=["Module", "Feature", "UnitTest"],
        types={},
        arrows=[
            ("feature_module", "Feature", "Module"),
            ("test_feature", "UnitTest", "Feature"),
            ("test_module", "UnitTest", "Module"),
        ],
        constraints=[
            (("test_feature", "feature_module"), ("test_module",)),
        ],
        max_depth=2,
    )
