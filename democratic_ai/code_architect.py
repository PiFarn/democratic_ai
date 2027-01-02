from __future__ import annotations
import ast
from dataclasses import dataclass, field
from pathlib import Path
import re
import subprocess
import warnings

from .cql import RelationalSchema

SUPPORTED_EXTS = {
    ".py", ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hh",
    ".js", ".jsx", ".ts", ".tsx", ".rs", ".go", ".java",
}

@dataclass(frozen=True, slots=True)
class ArchitectureReport:
    is_valid: bool
    package_name: str
    modules: list[str]
    imports: list[tuple[str, str]]
    cycles: list[list[str]]
    layer_violations: list[str]
    public_api: dict[str, list[str]] = field(default_factory=dict)
    languages: list[str] = field(default_factory=list)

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
        deps_by_mod: dict[str, list[str]] = {m: [] for m in self.modules}
        for u, v in self.imports:
            if u in deps_by_mod:
                deps_by_mod[u].append(v)

        lang_str = ", ".join(self.languages) if self.languages else "Multi-langage"
        lines = [
            f"Tu es l'architecte du projet `{self.package_name}` ({len(self.modules)} modules — {lang_str}).",
            "Voici la carte exacte (esquisse) des modules, leurs dépendances autorisées et leurs API publiques :",
        ]
        for m in sorted(self.modules):
            targets = ", ".join(deps_by_mod[m]) if deps_by_mod[m] else "aucune dépendance interne"
            apis = ", ".join(self.public_api.get(m, [])[:8]) or "aucun symbole public"
            lines.append(f"- `{m}` (dépendances: [{targets}]) -> API: {apis}")
        lines.extend([
            "\nContraintes catégoriques obligatoires pour toute modification :",
            "1. ZÉRO cycle de dépendances (le graphe doit rester un DAG strict).",
            "2. Ne jamais importer d'interface (UI/CLI) depuis le noyau métier.",
            "3. Conserve la compatibilité des signatures existantes et fournis les tests associés.",
        ])
        return "\n".join(lines)

    def generate_test_scaffold(self) -> str:
        if self.languages == ["Python"]:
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
        lines = [f"// Squelette de vérification d'architecture pour {self.package_name} ({', '.join(self.languages)})"]
        for m in sorted(self.modules):
            apis = ", ".join(self.public_api.get(m, [])[:5])
            if apis:
                lines.append(f"// Module {m} : vérifier {apis}")
        return "\n".join(lines)

def _strip_comments(code: str) -> str:
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
    code = re.sub(r"//.*", "", code)
    return code

def _resolve_python_import_old(
    node: ast.Import | ast.ImportFrom,
    package_name: str,
    module_name: str,
    is_package: bool = False,
) -> list[str]:
    """Résout les imports Python internes vers leurs modules qualifiés."""

    resolved: list[str] = []

    if isinstance(node, ast.Import):
        for alias in node.names:
            if alias.name == package_name or alias.name.startswith(package_name + "."):
                resolved.append(alias.name)

    elif isinstance(node, ast.ImportFrom):
        if node.level:
            current_package = (
                module_name
                if is_package
                else module_name.rpartition(".")[0]
            )

            parts = current_package.split(".") if current_package else []
            ascend = node.level - 1

            if ascend > len(parts):
                return []

            base = ".".join(parts[:len(parts) - ascend]) if ascend else ".".join(parts)

            target = (
                f"{base}.{node.module}"
                if base and node.module
                else node.module or base
            )

        else:
            target = node.module or ""

        if target == package_name or target.startswith(package_name + "."):
            resolved.append(target)

    return sorted(set(resolved))
def _resolve_python_import(
    node: ast.Import | ast.ImportFrom,
    package_name: str,
    module_name: str,
    is_package: bool = False,
    known_modules: set[str] | None = None,
) -> list[str]:
    """Résout les imports Python vers les modules réellement présents."""

    resolved: set[str] = set()
    strict_resolution = known_modules is not None

    def add_if_internal(name: str) -> bool:
        name = name.strip(".")

        if not name:
            return False

        if not strict_resolution or name in known_modules:
            resolved.add(name)
            return True

        return False

    if isinstance(node, ast.Import):

        for alias in node.names:
            add_if_internal(alias.name)

    elif isinstance(node, ast.ImportFrom):

        if node.level:

            current_package = (
                module_name
                if is_package
                else module_name.rpartition(".")[0]
            )

            parts = current_package.split(".") if current_package else []
            ascend = node.level - 1

            if ascend > len(parts):
                return []

            base_parts = (
                parts[:len(parts) - ascend]
                if ascend
                else parts
            )

            base = ".".join(base_parts)

            target = (
                f"{base}.{node.module}"
                if base and node.module
                else node.module or base
            )

        else:
            target = node.module or ""

        if not target:
            return []

        # Ancienne interface : on conserve le comportement historique.
        if not strict_resolution:
            add_if_internal(target)
            return sorted(resolved)

        # Nouvelle interface : résolution réelle des sous-modules.
        found_submodule = False

        for alias in node.names:

            if alias.name == "*":
                continue

            candidate = f"{target}.{alias.name}"

            if add_if_internal(candidate):
                found_submodule = True

        # Si aucun sous-module n'existe, on conserve le module parent.
        if not found_submodule:
            add_if_internal(target)

    return sorted(resolved)



# Old signature
# def _extract_python_info(
#     rel_path: str,
#     content: str,
#     pkg_name: str,
#     mod_name: str
# ) -> tuple[list[str], list[str]]:
def _extract_python_info(
    rel_path: str,
    content: str,
    pkg_name: str,
    mod_name: str,
    known_modules: set[str] | None = None,
) -> tuple[list[str], list[str]]:

    apis: list[str] = []
    deps: list[str] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            tree = ast.parse(content, filename=rel_path)
        except SyntaxError:
            return apis, deps

    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            doc = (ast.get_docstring(node) or "").strip().splitlines()
            hint = f"  # {doc[0][:70]}" if doc and doc[0].strip() else ""
            apis.append(f"class {node.name}{hint}")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            fmt_args: list[str] = []
            for a in node.args.args:
                if a.arg == "self":
                    continue
                ann = f": {ast.unparse(a.annotation)}" if a.annotation else ""
                fmt_args.append(f"{a.arg}{ann}")
            ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
            doc = (ast.get_docstring(node) or "").strip().splitlines()
            hint = f"  # {doc[0][:70]}" if doc and doc[0].strip() else ""
            apis.append(f"{node.name}({', '.join(fmt_args)}){ret}{hint}")

    # Old section start
    # for node in ast.walk(tree):
    #     if isinstance(node, ast.ImportFrom) and node.level >= 1 and node.module:
    #         target = node.module.split(".")[0]
    #         if target != mod_name:
    #             deps.append(target)
    #     elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith(f"{pkg_name}."):
    #         target = node.module.split(".")[1]
    #         if target != mod_name:
    #             deps.append(target)
    # return apis, deps
    # Old section end
    # Old section start
    # module_name = f"{pkg_name}.{mod_name}"
    # is_package = rel_path.endswith("__init__.py")

    # for node in ast.walk(tree):
    #     if isinstance(node, (ast.Import, ast.ImportFrom)):
    #         deps.extend(
    #             _resolve_python_import(
    #                 node,
    #                 pkg_name,
    #                 module_name,
    #                 is_package=is_package,
    #             )
    #         )
    # return apis, deps
    # Old section end
    known_modules = known_modules or set()

    is_package = Path(rel_path).name == "__init__.py"

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            deps.extend(
                # Old code start
                # _resolve_python_import(
                #     node,
                #     mod_name,
                #     known_modules,
                #     is_package=is_package,
                # )
                # Old code end
                _resolve_python_import(
                    node,
                    pkg_name,
                    mod_name,
                    is_package=is_package,
                    known_modules=known_modules,
                )
            )

    return apis, sorted(set(deps))




def _extract_generic_info(ext: str, content: str, mod_name: str) -> tuple[str, list[str], list[str]]:
    clean = _strip_comments(content)
    apis: list[str] = []
    deps: list[str] = []

    if ext in {".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hh"}:
        lang = "C/C++"
        for inc in re.findall(r'^\s*#include\s+"([^"]+)"', clean, flags=re.MULTILINE):
            deps.append(Path(inc).stem)
        for cls in re.findall(r"\b(?:class|struct)\s+([A-Za-z_]\w*)\s*[:{]", clean):
            apis.append(f"struct/class {cls}")
        for fn in re.findall(r"^\s*(?:[\w:*&<>]+\s+)+([A-Za-z_]\w*)\s*\([^;{}]*\)\s*\{", clean, flags=re.MULTILINE):
            if fn not in {"if", "for", "while", "switch", "catch"}:
                apis.append(f"{fn}()")
    elif ext in {".js", ".jsx", ".ts", ".tsx"}:
        lang = "JS/TS"
        for imp in re.findall(r"""(?:from|require\()\s*['"](\.[^'"]+)['"]""", clean):
            deps.append(Path(imp).stem)
        for sym in re.findall(r"\bexport\s+(?:async\s+)?(?:function|class|const|interface|type)\s+([A-Za-z_]\w*)", clean):
            apis.append(sym)
    elif ext == ".rs":
        lang = "Rust"
        for use in re.findall(r"\b(?:use\s+crate::|mod\s+)([A-Za-z_]\w*)", clean):
            deps.append(use)
        for sym in re.findall(r"\bpub\s+(?:async\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z_]\w*)", clean):
            apis.append(sym)
    elif ext == ".go":
        lang = "Go"
        for imp in re.findall(r'"([^"]+)"', clean):
            deps.append(Path(imp).stem)
        for sym in re.findall(r"\b(?:func|type)\s+([A-Z]\w*)", clean):
            apis.append(sym)
    else:
        lang = "Java"
        for imp in re.findall(r"^\s*import\s+[\w.]+\.([A-Za-z_]\w*)\s*;", clean, flags=re.MULTILINE):
            deps.append(imp)
        for sym in re.findall(r"\bpublic\s+(?:class|interface|enum)\s+([A-Za-z_]\w*)", clean):
            apis.append(f"class {sym}")

    return lang, apis, [d for d in deps if d != mod_name]

def _analyze_ast_sources(
    pkg_name: str,
    sources: dict[str, str],
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    modules: list[str] = []
    edges: list[tuple[str, str]] = []
    public_api: dict[str, list[str]] = {}
    detected_langs: set[str] = set()

    # Old loop start
    # for rel_path, content in sorted(sources.items()):
    #     p = Path(rel_path)
    #     ext = p.suffix.lower()
    #     if ext not in SUPPORTED_EXTS or p.name in ("__init__.py", "setup.py") or p.name.startswith("test_"):
    #         continue
    #     mod_name = p.stem
    #     if mod_name not in modules:
    #         modules.append(mod_name)
    #     public_api.setdefault(mod_name, [])

    #     if ext == ".py":
    #         detected_langs.add("Python")
    #         apis, deps = _extract_python_info(rel_path, content, pkg_name, mod_name)
    #     else:
    #         lang, apis, deps = _extract_generic_info(ext, content, mod_name)
    #         detected_langs.add(lang)

    #     for a in apis:
    #         if a not in public_api[mod_name]:
    #             public_api[mod_name].append(a)
    #     # Old loop start
    #     # for d in deps:
    #     #     edges.append((mod_name, d))
    #     # Old loop end
    #     # Old loop start
    #     # for d in deps:
    #     #     if d == pkg_name:
    #     #         continue

    #     #     prefix = pkg_name + "."
    #     #     if d.startswith(prefix):
    #     #         d = d[len(prefix):]

    #     #     target = d.split(".")[0]

    #     #     if target != mod_name:
    #     #         edges.append((mod_name, target))
    #     # Old loop end
    #     for d in deps:
    #         prefix = pkg_name + "."

    #         if d.startswith(prefix):
    #             d = d[len(prefix):]

    #         target = d.replace(".", "/")

    #         candidates = {
    #             Path(path).with_suffix("").as_posix(): Path(path).stem
    #             for path in sources
    #             if Path(path).suffix.lower() == ".py"
    #         }

    #         resolved = candidates.get(target)

    #         if resolved and resolved != mod_name:
    #             edges.append((mod_name, resolved))
    # Old loop end
    # Index des fichiers du projet pour résoudre les dépendances.
    candidates = {}

    for path in sources:
        p = Path(path)

        if p.suffix.lower() not in SUPPORTED_EXTS:
            continue

        if p.name in ("__init__.py", "setup.py") or p.name.startswith("test_"):
            continue

        # candidates[p.with_suffix("").as_posix()] = p.stem
        module_id = p.with_suffix("").as_posix().replace("/", ".")
        candidates[p.with_suffix("").as_posix()] = module_id

    known_modules = set(candidates.values())

    # Analyse de chaque fichier.
    for rel_path, content in sorted(sources.items()):
        p = Path(rel_path)
        ext = p.suffix.lower()

        if ext not in SUPPORTED_EXTS:
            continue

        if p.name in ("__init__.py", "setup.py") or p.name.startswith("test_"):
            continue

        # Old code start
        mod_name = p.stem

        if mod_name not in modules:
            modules.append(mod_name)

        public_api.setdefault(mod_name, [])
        # Old code end
        module_id = p.with_suffix("").as_posix().replace("/", ".")

        if module_id not in modules:
            modules.append(module_id)

        public_api.setdefault(module_id, [])

        if ext == ".py":
            detected_langs.add("Python")

            # Old code start
            # module_path = p.with_suffix("").as_posix().replace("/", ".")

            # module_name = f"{pkg_name}.{module_path}"

            # apis, deps = _extract_python_info(
            #     rel_path,
            #     content,
            #     pkg_name,
            #     module_path,
            # )
            # Old code end
            apis, deps = _extract_python_info(
                rel_path,
                content,
                pkg_name,
                module_id,
                known_modules=known_modules,
            )

        else:
            # Old code start
            # lang, apis, deps = _extract_generic_info(
            #     ext,
            #     content,
            #     mod_name,
            # )
            # Old code end
            lang, apis, deps = _extract_generic_info(
                ext,
                content,
                p.stem,
            )

            detected_langs.add(lang)

        # Enregistrement de l'API publique.
        # Old loop start
        # for api in apis:
        #     if api not in public_api[mod_name]:
        #         public_api[mod_name].append(api)
        # Old loop end
        for api in apis:
            if api not in public_api[module_id]:
                public_api[module_id].append(api)

        # Résolution des dépendances.
        # Old loop start
        # for dep in deps:

        #     if ext == ".py":
        #         prefix = pkg_name + "."

        #         if not dep.startswith(prefix):
        #             continue

        #         target_path = dep[len(prefix):].replace(".", "/")

        #         resolved = candidates.get(target_path)

        #     else:
        #         resolved = candidates.get(dep.replace(".", "/"))

        #         if resolved is None:
        #             resolved = Path(dep).stem

        #     if resolved and resolved != mod_name:
        #         edges.append((mod_name, resolved))
        # Old loop end
        # Old loop start
        # # Résolution des dépendances.
        # for dep in deps:

        #     if ext == ".py":
        #         prefix = pkg_name + "."

        #         if dep.startswith(prefix):
        #             # Import absolu appartenant au package audité.
        #             target_path = dep[len(prefix):]
        #         else:
        #             # Import absolu local d'un projet externe.
        #             target_path = dep

        #         target_path = target_path.replace(".", "/")

        #         resolved = candidates.get(target_path)

        #     else:
        #         resolved = candidates.get(dep.replace(".", "/"))

        #         if resolved is None:
        #             resolved = Path(dep).stem

        #     if resolved and resolved != mod_name:
        #         edges.append((mod_name, resolved))
        # Old loop end
        # Résolution des dépendances.
        # Old loop start
        # for dep in deps:

        #     if ext == ".py":
        #         prefix = pkg_name + "."

        #         if dep.startswith(prefix):
        #             target_path = dep[len(prefix):]
        #         else:
        #             target_path = dep

        #         target_path = target_path.replace(".", "/")
        #         resolved = candidates.get(target_path)
        # Old loop end
        # Old loop start
        # for dep in deps:
        #     if dep != module_id and dep in known_modules:
        #         edges.append((module_id, dep))

        #     else:
        #         resolved = candidates.get(dep.replace(".", "/"))

        #         if resolved is None:
        #             resolved = Path(dep).stem

        #     if resolved and resolved != module_id:
        #         edges.append((module_id, resolved))
        # Old loop end
        for dep in deps:

            resolved = None

            if ext == ".py":
                prefix = pkg_name + "."

                if dep.startswith(prefix):
                    target_path = dep[len(prefix):]
                else:
                    target_path = dep

                target_path = target_path.replace(".", "/")

                resolved = candidates.get(target_path)

            else:
                resolved = candidates.get(dep.replace(".", "/"))

                if resolved is None:
                    resolved = Path(dep).stem

            if resolved and resolved != module_id:
                if resolved in known_modules or resolved in modules:
                    edges.append((module_id, resolved))

    mod_set = set(modules)
    unique_edges = sorted({(u, v) for (u, v) in edges if v in mod_set})

    violations: list[str] = []
    # Old loop start
    # for src_forb, dst_forb in (forbidden_deps or []):
    #     if (src_forb, dst_forb) in unique_edges:
    #         violations.append(f"Violation architecturale : '{src_forb}' dépend de '{dst_forb}' (interdit).")
    # Old loop end
    for src_forb, dst_forb in (forbidden_deps or []):
        matching_edges = {
            (u, v)
            for u, v in unique_edges
            if u.rsplit(".", 1)[-1] == src_forb
            and v.rsplit(".", 1)[-1] == dst_forb
        }

        if matching_edges:
            violations.append(
                f"Violation architecturale : "
                f"'{src_forb}' dépend de '{dst_forb}' (interdit)."
            )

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
        languages=sorted(detected_langs),
    )

def audit_python_package(
    package_dir: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    """Audite un dépôt ou dossier de code (Python, C/C++, JS/TS, Rust, Go, Java)."""
    pkg_path = Path(package_dir)
    if not pkg_path.exists() or not pkg_path.is_dir():
        raise FileNotFoundError(f"Dossier introuvable : {package_dir}")
    sub_pkg = pkg_path / pkg_path.name
    target_dir = sub_pkg if sub_pkg.is_dir() else pkg_path

    ignore_dirs = {".venv", "venv", "node_modules", "build", "dist", "target", ".git", "__pycache__", "tests", "test"}
    sources: dict[str, str] = {}
    for f in sorted(target_dir.rglob("*")):
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS and not (set(f.parts) & ignore_dirs):
            try:
                sources[str(f.relative_to(target_dir))] = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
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

def simulate_patch_on_package(
    repo_dir: str,
    target_filename: str,
    proposed_code: str,
    forbidden_deps: list[tuple[str, str]] | None = None,
) -> ArchitectureReport:
    root = Path(repo_dir).resolve()
    sub_pkg = root / root.name
    target_dir = sub_pkg if sub_pkg.is_dir() else root
    ignore_dirs = {".venv", "venv", "node_modules", "build", "dist", "target", ".git", "__pycache__", "tests", "test"}

    sources = {
        str(f.relative_to(target_dir)): f.read_text(encoding="utf-8", errors="ignore")
        for f in sorted(target_dir.rglob("*"))
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS and not (set(f.parts) & ignore_dirs)
    }
    sources[Path(target_filename).name] = proposed_code
    return _analyze_ast_sources(target_dir.name, sources, forbidden_deps=forbidden_deps)

def build_patch_repair_prompt(
    report: ArchitectureReport,
    target_filename: str,
    proposed_code: str,
) -> str:
    if report.is_valid:
        return ""
    mod_stem = Path(target_filename).stem
    added_symbols = report.public_api.get(mod_stem, [])
    lines = [
        f"Le code proposé pour `{target_filename}` a été rejeté par le garde-fou `{report.package_name}`.",
        "",
        "Problèmes détectés :",
    ]
    for viol in report.layer_violations:
        lines.append(f"  - {viol}")
    unique_cycles = sorted({tuple(c) for c in report.cycles}, key=len)
    for cyc in unique_cycles[:4]:
        lines.append(f"  - Cycle de dépendances créé : {' -> '.join(cyc)}")
    bad_targets = [v for (u, v) in report.imports if u == mod_stem and any(v in cyc for cyc in report.cycles)]
    for viol in report.layer_violations:
        if "dépend de '" in viol:
            bad_targets.append(viol.split("dépend de '")[1].split("'")[0])
    unique_bad = sorted(set(bad_targets))
    lines.append("\nSolutions recommandées :")
    if unique_bad:
        lines.append(f"  1. DÉPLACER LE CODE : Déplace ({', '.join(added_symbols) or 'les fonctions'}) hors de `{target_filename}` vers `{unique_bad[0]}`.")
    lines.append(f"  2. INVERSION DE DÉPENDANCE : Supprime la dépendance vers {', '.join(unique_bad) or 'haut niveau'} dans `{target_filename}`.")
    return "\n".join(lines)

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
    root = Path(repo_dir).resolve()
    check = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True, text=True)
    if check.returncode != 0:
        return GitArchitectureDiff(False, "", [], {}, {}, [], [], False, "")

    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    status_lines = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout.splitlines()
    modified = [line[3:].strip() for line in status_lines if line.strip()]

    current_rep = audit_python_package(str(root), forbidden_deps=forbidden_deps)
    pkg_name = current_rep.package_name
    sub_pkg = root / pkg_name
    target_prefix = f"{pkg_name}/" if sub_pkg.is_dir() else ""

    head_files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=root, capture_output=True, text=True).stdout.splitlines()
    head_sources: dict[str, str] = {}
    for hf in head_files:
        p = Path(hf)
        if p.suffix.lower() in SUPPORTED_EXTS and hf.startswith(target_prefix) and "/tests/" not in f"/{hf}" and not p.name.startswith("test_"):
            show = subprocess.run(["git", "show", f"HEAD:{hf}"], cwd=root, capture_output=True, text=True)
            if show.returncode == 0:
                rel = hf[len(target_prefix):] if target_prefix else hf
                head_sources[rel] = show.stdout

    head_rep = _analyze_ast_sources(pkg_name, head_sources, forbidden_deps=forbidden_deps)
    added_apis = {m: sorted(set(current_rep.public_api.get(m, [])) - set(head_rep.public_api.get(m, []))) for m in current_rep.modules if set(current_rep.public_api.get(m, [])) - set(head_rep.public_api.get(m, []))}
    removed_apis = {m: sorted(set(head_rep.public_api.get(m, [])) - set(current_rep.public_api.get(m, []))) for m in head_rep.modules if set(head_rep.public_api.get(m, [])) - set(current_rep.public_api.get(m, []))}
    old_cycles = {tuple(c) for c in head_rep.cycles}
    new_cycles = [c for c in current_rep.cycles if tuple(c) not in old_cycles]
    new_violations = [v for v in current_rep.layer_violations if v not in set(head_rep.layer_violations)]
    is_safe = current_rep.is_valid and not new_cycles and not new_violations
    repair_prompt = build_patch_repair_prompt(current_rep, pkg_name, "") if not is_safe else ""
    return GitArchitectureDiff(True, branch, modified, added_apis, removed_apis, new_cycles, new_violations, is_safe, repair_prompt)

def git_rollback_working_tree(repo_dir: str = ".") -> str:
    root = Path(repo_dir).resolve()
    subprocess.run(["git", "checkout", "--", "."], cwd=root, check=True, capture_output=True, text=True)
    return "Modifications annulées : le code est revenu à l'état sain de HEAD."

def git_commit_push(repo_dir: str, message: str) -> str:
    root = Path(repo_dir).resolve()
    subprocess.run(["git", "add", "."], cwd=root, check=True, capture_output=True, text=True)
    commit_res = subprocess.run(["git", "commit", "-m", message], cwd=root, capture_output=True, text=True)
    if commit_res.returncode != 0 and "nothing to commit" not in commit_res.stdout:
        raise RuntimeError(commit_res.stderr or commit_res.stdout)
    push_res = subprocess.run(["git", "push"], cwd=root, capture_output=True, text=True)
    if push_res.returncode != 0:
        raise RuntimeError(push_res.stderr or push_res.stdout)
    return f"Commit et push réussis sur origin ({message})."

def install_git_pre_push_hook(repo_dir: str = ".") -> str:
    root = Path(repo_dir).resolve()
    hooks_dir = root / ".git" / "hooks"
    if not hooks_dir.exists():
        raise FileNotFoundError(f"Dépôt Git introuvable dans {root}")
    hook_file = hooks_dir / "pre-push"
    hook_file.write_text("#!/usr/bin/env sh\npython -m democratic_ai guard\n", encoding="utf-8")
    hook_file.chmod(0o755)
    return f"Hook Git pre-push installé dans {hook_file}"
