from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable

from .core import SetModel
from .cql import RelationalSchema

@dataclass(frozen=True, slots=True)
class ValidationReport:
    is_valid: bool
    model: SetModel | None = None
    error_message: str | None = None

class CategoricalGuardrail:
    """
    Vérificateur anti-hallucination (neuro-symbolique) basé sur une esquisse relationnelle.
    Valide l'intégrité référentielle et la commutativité des relations extraites par un LLM.
    """

    def __init__(self, schema: RelationalSchema):
        self.schema = schema

    def verify(self, llm_payload: dict[str, Any]) -> ValidationReport:
        """
        Valide un dictionnaire structuré au format :
        {"tables": {"Entite": [...]}, "relations": {"fleche": {"id_dom": "id_cod"}}}
        """
        try:
            model = self.schema.populate(
                tables=llm_payload.get("tables", {}),
                columns=llm_payload.get("relations", {}),
            )
            return ValidationReport(is_valid=True, model=model)
        except KeyError as exc:
            feedback = (
                f"HALLUCINATION DÉTECTÉE (Clé manquante {exc}) : "
                f"chaque élément déclaré dans tables doit avoir une entrée correspondante dans chaque relation. "
                f"Vérifiez que tous les identifiants sont présents dans relations."
            )
            return ValidationReport(is_valid=False, error_message=feedback)
        except ValueError as exc:
            feedback = (
                f"HALLUCINATION DÉTECTÉE (Violation d'esquisse) : {exc}. "
                "Corrigez les identifiants inventés ou les relations contradictoires."
            )
            return ValidationReport(is_valid=False, error_message=feedback)

    def refine_loop(
        self,
        llm_generate_fn: Callable[[str | None], dict[str, Any]],
        max_retries: int = 3,
    ) -> ValidationReport:
        """
        Exécute une boucle d'auto-correction (Self-Refine) :
        renvoie le diagnostic catégorique exact au LLM tant que l'esquisse est violée.
        """
        feedback: str | None = None
        last_report = ValidationReport(is_valid=False, error_message="Aucune tentative effectuée.")
        for _ in range(max_retries):
            candidate = llm_generate_fn(feedback)
            last_report = self.verify(candidate)
            if last_report.is_valid:
                return last_report
            feedback = last_report.error_message
        return last_report
