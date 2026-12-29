from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable

from .ai_discovery import TrameOpenWorldReasoner
from .code_architect import audit_python_package, build_patch_repair_prompt, simulate_patch_on_package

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
        base_prompt = (
            f"{arch.to_llm_context_prompt()}\n\n"
            f"Étape actuelle : {step_name} dans `{target_file}`.\n"
            f"Consigne précise (produis uniquement le code Python propre, sans texte autour) :\n{specification}"
        )
        prompt = base_prompt
        last_diag = ""

        for _ in range(max_retries + 1):
            raw = llm_fn(prompt).strip()
            if raw.startswith("```"):
                lines = [l for l in raw.splitlines() if not l.strip().startswith("```")]
                raw = "\n".join(lines).strip()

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
