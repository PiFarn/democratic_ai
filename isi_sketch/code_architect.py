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
