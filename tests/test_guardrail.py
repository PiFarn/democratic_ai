from democratic_ai import CategoricalGuardrail, RelationalSchema

def test_categorical_guardrail_self_refine():
    # Schéma métier : Contrat -> Devise, Facture -> Contrat, Facture -> Devise
    # Contrainte : la devise de la facture doit être identique à celle du contrat
    billing_schema = RelationalSchema(
        entities=["Contract", "Invoice"],
        types={"Currency": ("EUR", "USD")},
        arrows=[
            ("contract_currency", "Contract", "Currency"),
            ("invoice_contract", "Invoice", "Contract"),
            ("invoice_currency", "Invoice", "Currency"),
        ],
        constraints=[
            (("invoice_contract", "contract_currency"), ("invoice_currency",)),
        ],
        max_depth=2,
    )

    guardrail = CategoricalGuardrail(billing_schema)
    attempts = []

    def simulated_llm(feedback: str | None):
        attempts.append(feedback)
        if feedback is None:
            # Tentative 1 : Hallucination (facture inv_1 en USD rattachée au contrat c_1 en EUR)
            return {
                "tables": {"Contract": ["c_1"], "Invoice": ["inv_1"]},
                "relations": {
                    "contract_currency": {"c_1": "EUR"},
                    "invoice_contract": {"inv_1": "c_1"},
                    "invoice_currency": {"inv_1": "USD"},
                },
            }
        # Tentative 2 : Auto-correction après réception du diagnostic catégorique
        return {
            "tables": {"Contract": ["c_1"], "Invoice": ["inv_1"]},
            "relations": {
                "contract_currency": {"c_1": "EUR"},
                "invoice_contract": {"inv_1": "c_1"},
                "invoice_currency": {"inv_1": "EUR"},
            },
        }

    report = guardrail.refine_loop(simulated_llm, max_retries=3)
    assert report.is_valid is True
    assert len(attempts) == 2
    assert "HALLUCINATION DÉTECTÉE" in attempts[1]

def test_certified_knowledge_extractor_normalization_and_refine():
    from democratic_ai import And, CertifiedKnowledgeExtractor, EqPath, ForAll, UniqueKey, syntaxize_theory

    axioms = [
        ForAll(
            "inv", "Invoice",
            And((
                EqPath(("invoice_contract", "contract_currency"), ("invoice_currency",)),
                UniqueKey("Invoice", ("invoice_currency",)),
            )),
        )
    ]
    schema, ext_sketch = syntaxize_theory(
        entities=["Contract", "Invoice"],
        types={"Currency": ("EUR", "USD")},
        arrows=[
            ("contract_currency", "Contract", "Currency"),
            ("invoice_contract", "Invoice", "Contract"),
            ("invoice_currency", "Invoice", "Currency"),
        ],
        axioms=axioms,
        max_depth=2,
    )

    extractor = CertifiedKnowledgeExtractor(schema, ext_sketch)
    calls = []

    def mock_llm(prompt: str) -> str:
        calls.append(prompt)
        if "ATTENTION" not in prompt:
            # Passe 1 : format objet imbriqué + hallucination de devise (USD vs EUR)
            return """```json
{
  "tables": {"Contract": [{"id": "c_1"}], "Invoice": [{"id": "f_1"}]},
  "relations": {
    "contract_currency": {"c_1": "EUR"},
    "invoice_contract": {"f_1": "c_1"},
    "invoice_currency": {"f_1": "USD"}
  }
}
```"""
        # Passe 2 : auto-correction après feedback catégorique
        return """{"tables": {"Contract": ["c_1"], "Invoice": ["f_1"]}, "relations": {"contract_currency": {"c_1": "EUR"}, "invoice_contract": {"f_1": "c_1"}, "invoice_currency": {"f_1": "EUR"}}}"""

    report = extractor.extract_from_text("Contrat c_1 en EUR avec facture f_1.", mock_llm, max_retries=3)
    assert report.is_valid is True
    assert len(calls) == 2
    assert report.model is not None
    assert report.model.sets[schema.entities["Invoice"]] == ("f_1",)
