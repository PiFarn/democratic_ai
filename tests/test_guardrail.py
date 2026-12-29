from isi_sketch import CategoricalGuardrail, RelationalSchema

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
