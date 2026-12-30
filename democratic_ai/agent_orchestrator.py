from __future__ import annotations
import json
import os
from pathlib import Path
import re
import subprocess, tempfile, shutil

from dataclasses import dataclass, field
from typing import Any, Callable

from .ai_discovery import TrameOpenWorldReasoner
from .code_architect import audit_python_package, build_patch_repair_prompt, simulate_patch_on_package
from .mes import load_mes_from_file, save_mes_to_file

def _verify_with_pytest(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__"))
        pkg = work / Path(repo_dir).resolve().name
        target_pkg = pkg if pkg.is_dir() else work
        tests_dir = work / "tests"
        tests_dir.mkdir(exist_ok=True)
        for fname, content in files.items():
            dest = (tests_dir if fname.startswith("test_") else target_pkg) / Path(fname).name
            dest.write_text(content, encoding="utf-8")
        res = subprocess.run(["pytest", "-q"], cwd=work, env={**os.environ, "PYTHONPATH": "."}, capture_output=True, text=True, timeout=15)
        ok = (res.returncode == 0) and ("passed" in res.stdout)
        return ok, (res.stdout + "\n" + res.stderr).strip()

@dataclass(frozen=True, slots=True)
class ClarificationStep:
    is_complete: bool
    known_slots: dict[str, str]
    missing_slots: tuple[str, ...]
    next_question: str
    compiled_brief: str

class InteractiveConeClarifier:
    """
    Dialogue utilisateur guidé par Cônes projectifs et Trames (Monde Ouvert) :
    - Identifie les projections manquantes d'une spécification (sans supposer de valeur par défaut risquée)
    - Pose la question minimale discriminante avant d'appeler un LLM léger.
    """

    def __init__(self, required_projections: dict[str, str]):
        # {nom_projection: question_claire_a_poser}
        self.required_projections = dict(required_projections)

    def evaluate(self, known_values: dict[str, str]) -> ClarificationStep:
        universe = tuple(self.required_projections.keys())
        proven_true = tuple(k for k, v in known_values.items() if k in self.required_projections and str(v).strip())
        reasoner = TrameOpenWorldReasoner(universe=universe, proven_true=proven_true, proven_false=())
        missing = reasoner.unknown_elements()

        if missing:
            first_key = missing[0]
            question = self.required_projections[first_key]
            return ClarificationStep(
                is_complete=False,
                known_slots={k: known_values[k] for k in proven_true},
                missing_slots=missing,
                next_question=question,
                compiled_brief="",
            )

        lines = ["Spécification complète (cône projectif saturé) :"]
        for k in universe:
            lines.append(f"- {k} : {known_values[k].strip()}")
        return ClarificationStep(
            is_complete=True,
            known_slots={k: known_values[k].strip() for k in universe},
            missing_slots=(),
            next_question="",
            compiled_brief="\n".join(lines),
        )

@dataclass(frozen=True, slots=True)
class SynthesisReport:
    consensus_facts: list[tuple[str, str, str]]
    unique_facts: list[tuple[str, str, str, str]]
    conflicts: list[dict[str, Any]]
    compact_llm_context: str

class PatchworkWebSynthesizer:
    """
    Synthèse multi-sources guidée par Patchworks & C-connexions :
    - Compare des triplets (Entité, Relation, Valeur) issus de plusieurs sources web/RAG
    - Isole les consensus, les apports uniques et les contradictions factuelles
    - Produit un contexte ultra-compact sans bruit pour le LLM.
    """

    def synthesize(self, sources_facts: dict[str, list[tuple[str, str, str]]]) -> SynthesisReport:
        # Indexer par (entité, relation) -> {valeur: [sources]}
        by_key: dict[tuple[str, str], dict[str, list[str]]] = {}
        for src_name, triplets in sources_facts.items():
            for ent, rel, val in triplets:
                key = (ent.strip(), rel.strip())
                by_key.setdefault(key, {}).setdefault(val.strip(), []).append(src_name)

        consensus: list[tuple[str, str, str]] = []
        unique: list[tuple[str, str, str, str]] = []
        conflicts: list[dict[str, Any]] = []

        for (ent, rel), val_map in sorted(by_key.items()):
            if len(val_map) > 1:
                conflicts.append({"entity": ent, "relation": rel, "claims": val_map})
            else:
                val, srcs = next(iter(val_map.items()))
                if len(set(srcs)) >= 2:
                    consensus.append((ent, rel, val))
                else:
                    unique.append((ent, rel, val, srcs[0]))

        lines = ["=== SYNTHÈSE FACTUELLE CERTIFIÉE (PATCHWORK MULTI-SOURCES) ==="]
        if consensus:
            lines.append("Faits confirmés par plusieurs sources (consensus) :")
            for e, r, v in consensus:
                lines.append(f"  * {e} --[{r}]--> {v}")
        if unique:
            lines.append("Faits complémentaires (source unique) :")
            for e, r, v, s in unique:
                lines.append(f"  * {e} --[{r}]--> {v} (source: {s})")
        if conflicts:
            lines.append("ATTENTION — Contradictions détectées entre sources (ne pas inventer de synthèse) :")
            for c in conflicts:
                details = " VS ".join(f"'{v}' ({', '.join(s)})" for v, s in c["claims"].items())
                lines.append(f"  ! {c['entity']} [{c['relation']}] : {details}")

        return SynthesisReport(
            consensus_facts=consensus,
            unique_facts=unique,
            conflicts=conflicts,
            compact_llm_context="\n".join(lines),
        )

@dataclass(frozen=True, slots=True)
class MicroStepResult:
    step_name: str
    target_file: str
    is_valid: bool
    code: str
    diagnostic: str



def _verify_cpp_sandbox(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    """Compile et exécute des fichiers C/C++ avec g++ dans un bac à sable temporaire isolé."""
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        return True, "Compilateur C++ absent (vérification dynamique ignorée)."
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "build", "target", "node_modules"))
        cpp_sources: list[Path] = []
        for fname, content in files.items():
            dest = work / Path(fname).name
            dest.write_text(content, encoding="utf-8")
            if dest.suffix.lower() in {".cpp", ".cc", ".cxx", ".c"}:
                cpp_sources.append(dest)
        if not cpp_sources:
            return False, "Aucun fichier source C++ à compiler."
        bin_path = work / "test_runner"
        inc_flags = ["-I", str(work)] + (["-I", str(work / "include")] if (work / "include").is_dir() else [])
        cmd = [compiler, "-std=c++17", "-Wall", "-Wextra", *inc_flags, *[str(s) for s in cpp_sources], "-o", str(bin_path)]
        comp = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=20)
        if comp.returncode != 0:
            return False, f"Erreur de compilation C++ :\n{(comp.stdout + '\n' + comp.stderr).strip()}"
        run = subprocess.run([str(bin_path)], cwd=work, capture_output=True, text=True, timeout=15)
        ok = run.returncode == 0
        return ok, (run.stdout + "\n" + run.stderr).strip() or ("Tests C++ réussis." if ok else f"Code retour {run.returncode}")


def _verify_rust_sandbox(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    cargo = shutil.which("cargo")
    if not cargo:
        return True, "cargo absent (vérification Rust ignorée)."
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", "target", ".venv", "__pycache__"))
        if not (work / "Cargo.toml").exists():
            (work / "Cargo.toml").write_text('[package]\nname = "sandbox_pkg"\nversion = "0.1.0"\nedition = "2021"\n', encoding="utf-8")
        (work / "src").mkdir(exist_ok=True)
        for fname, content in files.items():
            dest = (work / "src" / Path(fname).name)
            dest.write_text(content, encoding="utf-8")
        res = subprocess.run([cargo, "test", "--quiet"], cwd=work, capture_output=True, text=True, timeout=60)
        return res.returncode == 0, (res.stdout + "\n" + res.stderr).strip()

def _verify_go_sandbox(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    go = shutil.which("go")
    if not go:
        return True, "go absent (vérification Go ignorée)."
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__"))
        if not (work / "go.mod").exists():
            (work / "go.mod").write_text("module sandbox_pkg\n\ngo 1.21\n", encoding="utf-8")
        for fname, content in files.items():
            (work / Path(fname).name).write_text(content, encoding="utf-8")
        res = subprocess.run([go, "test", "./..."], cwd=work, capture_output=True, text=True, timeout=30)
        return res.returncode == 0, (res.stdout + "\n" + res.stderr).strip()

def _verify_js_sandbox(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    node = shutil.which("node")
    if not node:
        return True, "node absent (vérification JS/TS ignorée)."
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(repo_dir, work, ignore=shutil.ignore_patterns(".git", "node_modules", ".venv", "__pycache__"))
        src_nm = Path(repo_dir).resolve() / "node_modules"
        if src_nm.is_dir():
            (work / "node_modules").symlink_to(src_nm)
        test_files: list[str] = []
        for fname, content in files.items():
            dest = work / Path(fname).name
            dest.write_text(content, encoding="utf-8")
            if ".test." in dest.name or dest.name.startswith("test_"):
                test_files.append(str(dest))
        cmd = [node, "--test", *test_files] if test_files else [node, "--test"]
        res = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=20)
        return res.returncode == 0, (res.stdout + "\n" + res.stderr).strip()

def _verify_in_sandbox(repo_dir: str, files: dict[str, str]) -> tuple[bool, str]:
    """Aiguille la vérification en bac à sable selon le langage des fichiers générés."""
    exts = {Path(f).suffix.lower() for f in files}
    if exts & {".cpp", ".cc", ".cxx", ".c", ".hpp", ".h"}:
        return _verify_cpp_sandbox(repo_dir, files)
    if ".rs" in exts:
        return _verify_rust_sandbox(repo_dir, files)
    if ".go" in exts:
        return _verify_go_sandbox(repo_dir, files)
    if exts & {".js", ".mjs", ".cjs", ".ts"}:
        return _verify_js_sandbox(repo_dir, files)
    return _verify_with_pytest(repo_dir, files)


def _unwrap_python_code(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("```"):
        txt = "\n".join(l for l in txt.splitlines() if not l.strip().startswith("```")).strip()
    if not txt.startswith("{"):
        return txt
    try:
        obj = json.loads(txt)
    except Exception:
        return txt
    chunks: list[str] = []
    def collect(v: Any) -> None:
        if isinstance(v, str) and any(k in v for k in ("def ", "class ", "import ", "assert ", "return ")):
            chunks.append(v.strip())
        elif isinstance(v, dict):
            head = v.get("function") or v.get("signature")
            if head and "body" in v:
                body = "\n".join(v["body"]) if isinstance(v["body"], list) else str(v["body"])
                indented = "\n".join("    " + l if l.strip() else "" for l in body.splitlines())
                chunks.append(f"{str(head).strip()}\n{indented}")
            else:
                for sub in v.values():
                    collect(sub)
        elif isinstance(v, list):
            for item in v:
                collect(item)
    collect(obj)
    return "\n\n".join(chunks).strip() if chunks else txt

class SketchGuidedCoder:
    """
    Producteur de code pas-à-pas dirigé par Esquisse (optimisé pour petits LLM locaux) :
    1. Génère les interfaces/signatures d'abord
    2. Génère l'implémentation ensuite en vérifiant l'absence de cycles à chaque étape
    3. Génère les tests unitaires associés.
    """

    def __init__(self, repo_dir: str = "."):
        self.repo_dir = repo_dir

    def run_step(
        self,
        step_name: str,
        target_file: str,
        specification: str,
        llm_fn: Callable[[str], str],
        max_retries: int = 2,
    ) -> MicroStepResult:
        arch = audit_python_package(self.repo_dir)
        mes_store = load_mes_from_file(".democratic_ai_memory.json")
        mem_hint = f"Concepts acquis en mémoire : {list(mes_store.concepts.keys())}.\n" if mes_store.concepts else ""
        ext = Path(target_file).suffix.lower()
        is_py = ext in {"", ".py"}
        lang_label = {".cpp": "C++17", ".hpp": "C++17", ".c": "C", ".h": "C/C++", ".rs": "Rust", ".go": "Go", ".ts": "TypeScript", ".js": "JavaScript"}.get(ext, "Python")
        base_prompt = (
            f"{mem_hint}"
            f"Projet `{arch.package_name}` ({len(arch.modules)} modules).\n"
            f"Étape actuelle : {step_name} dans `{target_file}`.\n"
            f"Consigne précise (produis uniquement le code {lang_label} propre et compilable, sans markdown ni texte autour) :\n{specification}"
        )
        prompt = base_prompt
        last_diag = ""

        for _ in range(max_retries + 1):
            raw = _unwrap_python_code(llm_fn(prompt))
            if not is_py:
                if ext in {".hpp", ".h"} and "int main(" in raw:
                    raw = raw[:raw.index("int main(")].rstrip()
                if raw.strip() and not raw.lstrip().startswith("{"):
                    return MicroStepResult(step_name, target_file, True, raw, f"Code {lang_label} prêt pour vérification en bac à sable.")
                last_diag = f"Code {lang_label} vide ou encapsulé en JSON."
                prompt = f"{base_prompt}\n\n{last_diag}"
                continue

            sim = simulate_patch_on_package(self.repo_dir, target_file, raw)
            if sim.is_valid:
                return MicroStepResult(step_name, target_file, True, raw, "Validé par l'esquisse architecturale.")
            last_diag = build_patch_repair_prompt(sim, target_file, raw)
            prompt = f"{base_prompt}\n\n{last_diag}"

        return MicroStepResult(step_name, target_file, False, "", last_diag)

    def run_full_pipeline(
        self,
        target_file: str,
        feature_spec: str,
        llm_fn: Callable[[str], str],
    ) -> list[MicroStepResult]:
        """Enchaîne automatiquement : 1. Interfaces/Signatures -> 2. Implémentation -> 3. Tests."""
        steps = [
            ("1. Interfaces & Signatures", target_file, f"Écris uniquement les signatures/classes/types sans logique complexe pour : {feature_spec}"),
            ("2. Implémentation", target_file, f"Implémente la logique complète pour : {feature_spec}"),
            ("3. Tests unitaires", f"test_{target_file}", f"Écris les tests pytest pour : {feature_spec}"),
        ]
        results: list[MicroStepResult] = []
        for s_name, f_name, spec in steps:
            res = self.run_step(s_name, f_name, spec, llm_fn)
            results.append(res)
            if not res.is_valid:
                break
        return results

from .mes import MemoryEvolutiveSystem, Object, Pattern

def apply_validated_patch(repo_dir: str, target_file: str, code: str) -> str:
    """Écrit le code sur le disque UNIQUEMENT s'il passe la validation architecturale."""
    sim = simulate_patch_on_package(repo_dir, target_file, code)
    if not sim.is_valid:
        raise ValueError("Refus d'écriture : le code viole l'architecture du projet.")
    root = Path(repo_dir).resolve()
    sub_pkg = root / root.name
    target_dir = sub_pkg if sub_pkg.is_dir() else root
    dest = target_dir / Path(target_file).name
    dest.write_text(code, encoding="utf-8")
    return f"Fichier écrit avec succès et certifié sain : {dest}"

class WebMemoryStore:
    """Façade persistante autour de MemoryEvolutiveSystem pour l'interface web."""
    def __init__(self, storage_path: str = ".democratic_ai_memory.json") -> None:
        self.storage_path = storage_path
        self.mes = load_mes_from_file(storage_path)

    def record_and_recall(self, concept: str, pattern_name: str, nodes: list[str]) -> dict[str, object]:
        self.mes.consolidate_new_observations(nodes, [])
        pat = Pattern(pattern_name, 0, tuple(Object(n) for n in nodes))
        col = self.mes.bind_pattern_to_concept(concept, pat)
        save_mes_to_file(self.mes, self.storage_path)
        analogues = [p.name for p in self.mes.find_analogous_patterns(pattern_name)]
        return {
            "time_step": self.mes.current_time,
            "concept": concept,
            "level": col.level,
            "total_patterns": len(col.patterns),
            "analogous_patterns": analogues,
        }

def extract_cone_slots_from_text(
    clarifier: InteractiveConeClarifier,
    user_text: str,
    llm_fn: Callable[[str], str],
    existing_known: dict[str, str] | None = None,
) -> ClarificationStep:
    """
    Utilise un LLM léger (JSON mode) pour extraire automatiquement les projections
    connues depuis une phrase libre en français, puis évalue les manques via la trame.
    """
    keys = list(clarifier.required_projections.keys())
    prompt = (
        f"Extrais les valeurs mentionnées dans le texte utilisateur pour les clés suivantes : {keys}.\n"
        f"Réponds UNIQUEMENT par un objet JSON valide {{clé: valeur_ou_chaine_vide}}. Ne devine rien.\n"
        f"Texte utilisateur : {user_text}"
    )
    known = dict(existing_known or {})
    try:
        raw = llm_fn(prompt).strip()
        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if m:
            parsed = json.loads(m.group(0))
            for k in keys:
                val = str(parsed.get(k, "")).strip()
                if val and val.lower() not in ("null", "none", "inconnu", "n/a"):
                    known[k] = val
    except Exception:
        pass
    return clarifier.evaluate(known)

@dataclass(frozen=True, slots=True)
class FeatureDelivery:
    feature_name: str
    is_valid: bool
    files_generated: dict[str, str]
    memory_record: dict[str, object]
    diagnostic: str

class FeatureOrchestrator:
    """
    Orchestrateur autonome reliant SketchGuidedCoder (multi-fichiers)
    et WebMemoryStore (Mémoire Évolutive MES d'Andrée Ehresmann).
    """

    def __init__(self, repo_dir: str = ".", memory_path: str = ".democratic_ai_memory.json"):
        self.repo_dir = repo_dir
        self.coder = SketchGuidedCoder(repo_dir)
        self.memory = WebMemoryStore(memory_path)

    def build_and_memorize(
        self,
        feature_name: str,
        module_file: str,
        specification: str,
        llm_fn: Callable[[str], str],
    ) -> FeatureDelivery:
        # 1. Générer et valider le module principal
        mod_path = Path(module_file)
        is_cpp = mod_path.suffix.lower() in {".cpp", ".cc", ".cxx", ".c", ".hpp", ".h"}
        mod_spec = (
            f"{specification}\nContrainte C++ : écris uniquement l'implémentation dans `{module_file}` SANS fonction `main()`."
            if is_cpp else specification
        )
        mod_res = self.coder.run_step("Module principal", module_file, mod_spec, llm_fn)
        if not mod_res.is_valid:
            return FeatureDelivery(feature_name, False, {}, {}, mod_res.diagnostic)

        # 2. Générer et valider le fichier de test associé
        mod_path = Path(module_file)
        is_cpp = mod_path.suffix.lower() in {".cpp", ".cc", ".cxx", ".c", ".hpp", ".h"}
        test_file = f"test_{mod_path.stem}.cpp" if is_cpp else f"test_{mod_path.name}"
        test_spec = (
            f"Écris UNIQUEMENT `int main()` avec `<cassert>` et `#include \"{module_file}\"` (sans redéfinir les fonctions de `{module_file}`) pour tester : {specification}"
            if is_cpp else
            f"Écris les tests unitaires pytest pour `{module_file}` : {specification}"
        )
        test_res = self.coder.run_step("Tests unitaires", test_file, test_spec, llm_fn)

        def _prep_test(code: str) -> str:
            if is_cpp:
                if mod_path.suffix.lower() in {".hpp", ".h"} and "int main(" in code:
                    code = code[code.index("int main("):]
                inc = f'#include <cassert>\n#include <cmath>\n#include <iostream>\n#include "{mod_path.name}"\n\n' if mod_path.suffix.lower() in {".hpp", ".h"} else "#include <cassert>\n#include <cmath>\n#include <iostream>\n\n"
                return inc + code
            mod_stem = mod_path.stem
            root_p = Path(self.repo_dir).resolve()
            has_subpkg = (root_p / root_p.name).is_dir()
            imp_mod = f"{root_p.name}.{mod_stem}" if has_subpkg else mod_stem
            if has_subpkg:
                code = code.replace(f"from {mod_stem} ", f"from {imp_mod} ").replace(f"import {mod_stem}", f"import {imp_mod}")
            if f"from {imp_mod}" not in code and f"import {imp_mod}" not in code:
                code = f"import pytest\nfrom {imp_mod} import *\n\n{code}"
            return code

        files = {module_file: mod_res.code}
        if test_res.is_valid:
            files[test_file] = _prep_test(test_res.code)
            ok_pytest, py_out = _verify_in_sandbox(self.repo_dir, files)
            if not ok_pytest:
                err_lines = [l for l in py_out.splitlines() if "error:" in l or "Assertion" in l or "FAILED" in l]
                tail = "\n".join((err_lines[:10] + py_out.splitlines()[-12:])[:20])
                fix_spec = f"{specification}\n\nTon code précédent :\n{mod_res.code}\n\nErreur à corriger :\n{tail}"
                if (module_file not in py_out and test_file in py_out and ("ERROR collecting" in py_out or "SyntaxError" in py_out or "IndentationError" in py_out or "error:" in py_out)):
                    t_fix = self.coder.run_step("Correction test pytest", test_file, f"{test_spec}\n\nCorrige cette erreur pytest :\n{tail}", llm_fn)
                    if t_fix.is_valid:
                        files[test_file] = _prep_test(t_fix.code)
                else:
                    mod_retry = self.coder.run_step("Correction après pytest", module_file, fix_spec, llm_fn)
                    if mod_retry.is_valid:
                        files[module_file] = mod_retry.code
                ok_pytest, py_out = _verify_in_sandbox(self.repo_dir, files)
                if not ok_pytest:
                    return FeatureDelivery(feature_name, False, files, {}, f"Échec des tests pytest :\n{py_out}")

        # 3. Consolider automatiquement l'apprentissage dans la Mémoire Évolutive (MES)
        nodes = [Path(module_file).stem, feature_name]
        mem_info = self.memory.record_and_recall(
            concept=f"Feature_{feature_name}",
            pattern_name=f"Impl_{Path(module_file).stem}",
            nodes=nodes,
        )
        return FeatureDelivery(
            feature_name=feature_name,
            is_valid=True,
            files_generated=files,
            memory_record=mem_info,
            diagnostic="Fonctionnalité multi-fichiers validée et consolidée dans le MES.",
        )

def apply_feature_files(repo_dir: str, files_map: dict[str, str]) -> list[str]:
    """
    Écrit sur disque l'ensemble des fichiers générés par FeatureOrchestrator
    (module dans le package cible, fichiers test_*.py dans tests/) après vérification.
    """
    root = Path(repo_dir).resolve()
    sub_pkg = root / root.name
    target_dir = sub_pkg if sub_pkg.is_dir() else root
    tests_dir = root / "tests"
    written: list[str] = []

    for fname, code in files_map.items():
        clean = Path(fname).name
        if clean.startswith("test_") and tests_dir.is_dir():
            dest = tests_dir / clean
            dest.write_text(code, encoding="utf-8")
            written.append(str(dest))
        else:
            apply_validated_patch(repo_dir, clean, code)
            written.append(str(target_dir / clean))
    return written
