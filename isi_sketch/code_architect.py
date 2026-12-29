from __future__ import annotations
import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .core import Arrow, CompositiveGraph, Object, SetModel, Sketch, identity
from .cql import RelationalSchema

@dataclass(frozen=True, slots=True)
class ArchitectureReport:
    is_valid: bool
    modules: list[str]
    imports: list[tuple[str, str]]
    cycles: list[list[str]]
    layer_violations: list[str]

def audit_python_package(
    package_dir: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    """
    Auditeur d'architecture logicielle basé sur les graphes à composition :
    1. Extrait via AST les modules et les flèches d'import interne.
    2. Vérifie l'absence de cycles d'imports (DAG strict).
    3. Vérifie les règles d'architecture en couches (ex: ('core', 'web_ui') interdit).
    """
    pkg_path = Path(package_dir)
    pkg_name = pkg_path.name
    modules: list[str] = []
    edges: list[tuple[str, str]] = []

    for py_file in sorted(pkg_path.glob("*.py")):
        if py_file.name == "__init__.py":
            continue
        mod_name = py_file.stem
        modules.append(mod_name)
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module:
                target = node.module.split(".")[0]
                if target != mod_name:
                    edges.append((mod_name, target))
            elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith(f"{pkg_name}."):
                target = node.module.split(".")[1]
                if target != mod_name:
                    edges.append((mod_name, target))

    unique_edges = sorted(set(edges))

    # 1. Vérifier les violations de couches interdites
    violations: list[str] = []
    for src_forb, dst_forb in (forbidden_deps or []):
        if (src_forb, dst_forb) in unique_edges:
            violations.append(f"Violation architecturale : '{src_forb}' importe '{dst_forb}' (interdit).")

    # 2. Détecter les cycles d'imports
    adj: dict[str, list[str]] = {m: [] for m in modules}
    for u, v in unique_edges:
        if u in adj and v in adj:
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
        modules=modules,
        imports=unique_edges,
        cycles=cycles,
        layer_violations=violations,
    )

def build_code_architecture_schema() -> RelationalSchema:
    """
    Esquisse métier pour valider un plan de développement généré par un LLM codeur :
    - Chaque Endpoint/Feature doit avoir un Module d'implémentation et un Test associé.
    - Contrainte : le module testé par le Test doit être le même que le module de la Feature.
    """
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
