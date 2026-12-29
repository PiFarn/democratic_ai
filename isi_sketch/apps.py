from __future__ import annotations
import csv
import io
from dataclasses import dataclass
from typing import Any

from .core import Functor, identity
from .cql import RelationalSchema, migrate_sigma
from .logic import EqPath, ForAll, UniqueKey, syntaxize_theory

@dataclass(frozen=True, slots=True)
class AuditResult:
    ok: bool
    erreurs: list[str]
    resume: str

def _detect_delimiter(sample: str) -> str:
    return ";" if sample.count(";") > sample.count(",") else ","

def _parse_csv_text(text: str) -> tuple[list[str], list[dict[str, str]]]:
    clean = text.lstrip("\ufeff").strip()
    if not clean:
        return [], []
    delim = _detect_delimiter(clean.splitlines()[0])
    reader = csv.DictReader(io.StringIO(clean), delimiter=delim)
    headers = list(reader.fieldnames or [])
    rows = [dict(r) for r in reader]
    return headers, rows

def fusionner_textes_csv(
    texte_a: str,
    texte_b: str,
    colonne_cle: str = "email",
) -> dict[str, Any]:
    """Fusionne deux contenus CSV (virgule ou point-virgule Excel) en mémoire."""
    headers_a, rows_a = _parse_csv_text(texte_a)
    headers_b, rows_b = _parse_csv_text(texte_b)

    if not rows_a and not rows_b:
        raise ValueError("Les deux fichiers sont vides.")

    all_headers: list[str] = []
    for h in headers_a + headers_b:
        if h and h not in all_headers:
            all_headers.append(h)

    if colonne_cle not in all_headers:
        raise ValueError(f"La colonne '{colonne_cle}' est introuvable dans les fichiers ({', '.join(all_headers)}).")

    # Consolidation catégorique via Sigma_F
    s_src = RelationalSchema(entities=["SourceA", "SourceB"], types={}, arrows=[], max_depth=1)
    s_tgt = RelationalSchema(entities=["Unifie"], types={}, arrows=[], max_depth=1)
    F_merge = Functor(
        s_src.sketch,
        s_tgt.sketch,
        {s_src.entities["SourceA"]: s_tgt.entities["Unifie"], s_src.entities["SourceB"]: s_tgt.entities["Unifie"]},
        {
            identity(s_src.entities["SourceA"]): identity(s_tgt.entities["Unifie"]),
            identity(s_src.entities["SourceB"]): identity(s_tgt.entities["Unifie"]),
        },
    )

    keys_a = [r[colonne_cle].strip().lower() for r in rows_a if r.get(colonne_cle, "").strip()]
    keys_b = [r[colonne_cle].strip().lower() for r in rows_b if r.get(colonne_cle, "").strip()]
    inst = s_src.populate(tables={"SourceA": keys_a, "SourceB": keys_b}, columns={})
    migrated = migrate_sigma(F_merge, inst)

    merged_records: dict[str, dict[str, str]] = {}
    for row in rows_a + rows_b:
        key = (row.get(colonne_cle) or "").strip().lower()
        if not key:
            continue
        if key not in merged_records:
            merged_records[key] = {h: "" for h in all_headers}
        for h, val in row.items():
            if val and val.strip():
                merged_records[key][h] = val.strip()

    out_buf = io.StringIO()
    writer = csv.DictWriter(out_buf, fieldnames=all_headers, delimiter=";")
    writer.writeheader()
    rows_out = list(merged_records.values())
    for rec in rows_out:
        writer.writerow({h: rec.get(h, "") for h in all_headers})

    return {
        "headers": all_headers,
        "rows": rows_out,
        "csv_text": out_buf.getvalue(),
        "lignes_a": len(rows_a),
        "lignes_b": len(rows_b),
        "lignes_unifiees": len(rows_out),
        "noeuds_sigma_f": len(migrated.sets[s_tgt.entities["Unifie"]]),
    }

def fusionner_listes_csv(
    csv_source_a: str,
    csv_source_b: str,
    csv_sortie: str,
    colonne_cle: str = "email",
) -> dict[str, Any]:
    """Fusionne deux fichiers CSV sur disque et écrit le résultat unifié."""
    with open(csv_source_a, "r", encoding="utf-8-sig") as fa:
        txt_a = fa.read()
    with open(csv_source_b, "r", encoding="utf-8-sig") as fb:
        txt_b = fb.read()

    res = fusionner_textes_csv(txt_a, txt_b, colonne_cle=colonne_cle)
    with open(csv_sortie, "w", encoding="utf-8", newline="") as fout:
        fout.write(res["csv_text"])
    res["fichier_sortie"] = csv_sortie
    return res

def auditer_factures(
    contrats: list[dict[str, str]],
    factures: list[dict[str, str]],
) -> AuditResult:
    """Vérifie contrats et factures (unicité des numéros, cohérence client et devise)."""
    erreurs: list[str] = []
    if not contrats and not factures:
        return AuditResult(True, [], "Aucune donnée à vérifier.")

    clients = {c["client"] for c in contrats} | {f["client"] for f in factures}
    devises = {c["devise"] for c in contrats} | {f["devise"] for f in factures}

    axioms = [
        ForAll("c", "Contrat", UniqueKey("Contrat", ("num_contrat",))),
        ForAll("f", "Facture", UniqueKey("Facture", ("num_facture",))),
        ForAll("f", "Facture", EqPath(("contrat_lie", "contrat_client"), ("facture_client",))),
        ForAll("f", "Facture", EqPath(("contrat_lie", "contrat_devise"), ("facture_devise",))),
    ]

    try:
        schema, ext_sk = syntaxize_theory(
            entities=["Contrat", "Facture"],
            types={
                "Client": tuple(clients) or ("_",),
                "Devise": tuple(devises) or ("EUR",),
                "NumC": tuple(c["num"] for c in contrats) or ("_",),
                "NumF": tuple(f["num"] for f in factures) or ("_",),
            },
            arrows=[
                ("num_contrat", "Contrat", "NumC"),
                ("contrat_client", "Contrat", "Client"),
                ("contrat_devise", "Contrat", "Devise"),
                ("num_facture", "Facture", "NumF"),
                ("contrat_lie", "Facture", "Contrat"),
                ("facture_client", "Facture", "Client"),
                ("facture_devise", "Facture", "Devise"),
            ],
            axioms=axioms,
            max_depth=2,
        )

        db = schema.populate(
            tables={
                "Contrat": [c["id"] for c in contrats],
                "Facture": [f["id"] for f in factures],
            },
            columns={
                "num_contrat": {c["id"]: c["num"] for c in contrats},
                "contrat_client": {c["id"]: c["client"] for c in contrats},
                "contrat_devise": {c["id"]: c["devise"] for c in contrats},
                "num_facture": {f["id"]: f["num"] for f in factures},
                "contrat_lie": {f["id"]: f["contrat_id"] for f in factures},
                "facture_client": {f["id"]: f["client"] for f in factures},
                "facture_devise": {f["id"]: f["devise"] for f in factures},
            },
        )
        ext_sk.validate_model(db)
        return AuditResult(
            True,
            [],
            f"Dossier conforme : {len(contrats)} contrat(s) et {len(factures)} facture(s) vérifiés sans aucune erreur.",
        )
    except ValueError as exc:
        msg = str(exc)
        if "Famille monomorphe violée" in msg:
            erreurs.append("Doublon détecté : deux documents portent exactement le même numéro.")
        elif "Composition non respectée" in msg:
            erreurs.append("Incohérence : une facture indique un client ou une devise différente de son contrat !")
        else:
            erreurs.append("Référence invalide : une facture est rattachée à un contrat qui n'existe pas.")
        return AuditResult(False, erreurs, "Anomalie détectée dans le dossier.")

def verifier_planning(taches: list[dict[str, str]]) -> AuditResult:
    """Vérifie qu'un planning d'étapes n'a ni dépendance manquante ni boucle impossible."""
    ids = {t["id"] for t in taches if t.get("id", "").strip()}
    erreurs: list[str] = []

    for t in taches:
        tid = t.get("id", "").strip()
        pred = t.get("apres", "").strip()
        if tid and pred and pred not in ids:
            erreurs.append(f"L'étape « {tid} » doit attendre « {pred} », mais cette étape n'existe pas.")

    if erreurs:
        return AuditResult(False, erreurs, "Étape manquante détectée.")

    deps = {t["id"].strip(): t.get("apres", "").strip() for t in taches if t.get("id", "").strip() and t.get("apres", "").strip()}
    for start in ids:
        visited = set()
        curr = start
        while curr in deps:
            if curr in visited:
                erreurs.append(f"Blocage circulaire impossible autour de l'étape « {curr} ».")
                break
            visited.add(curr)
            curr = deps[curr]
        if erreurs:
            break

    if erreurs:
        return AuditResult(False, erreurs, "Blocage détecté dans le planning.")
    return AuditResult(True, [], f"Planning parfait : {len(ids)} étape(s) ordonnées sans boucle ni impasse.")
