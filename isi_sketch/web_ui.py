from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

from .apps import auditer_factures, fusionner_textes_csv, verifier_planning
from .library import StandardSketches
from .llm_agent import CertifiedKnowledgeExtractor, make_openai_compat_backend
from .logic import And, EqPath, ForAll, UniqueKey, syntaxize_theory

HTML_PAGE = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>isi_sketch — Assistants Pratiques Guidés</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 980px; margin: 24px auto; padding: 0 18px; background: #f1f5f9; color: #1e293b; }
    header { background: linear-gradient(135deg, #1e3a8a, #2563eb); color: white; padding: 22px 26px; border-radius: 14px; margin-bottom: 20px; }
    header h1 { margin: 0 0 6px 0; font-size: 24px; }
    header p { margin: 0; opacity: 0.92; font-size: 15px; }
    .tabs { display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }
    .tab-btn { background: white; border: 1px solid #cbd5e1; color: #334155; padding: 12px 18px; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 14px; }
    .tab-btn.active { background: #2563eb; color: white; border-color: #2563eb; }
    .panel { display: none; background: white; border: 1px solid #cbd5e1; border-radius: 14px; padding: 24px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
    .panel.active { display: block; }
    .step { background: #f8fafc; border-left: 4px solid #3b82f6; padding: 14px 16px; border-radius: 8px; margin-bottom: 16px; }
    .step-title { font-weight: 700; color: #1e40af; margin-bottom: 6px; display: block; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    input[type="text"], select, input[type="file"] { width: 100%; padding: 8px 10px; border: 1px solid #94a3b8; border-radius: 8px; font-size: 14px; box-sizing: border-box; background: white; }
    .btn { background: #2563eb; color: white; border: none; padding: 11px 20px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; }
    .btn:hover { background: #1d4ed8; }
    .btn-sec { background: #e2e8f0; color: #1e293b; border: none; padding: 8px 14px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-sec:hover { background: #cbd5e1; }
    .btn-green { background: #16a34a; color: white; border: none; padding: 11px 20px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; text-decoration: none; display: inline-block; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; }
    th, td { border: 1px solid #cbd5e1; padding: 8px; text-align: left; }
    th { background: #f1f5f9; }
    .ok { background: #dcfce7; border: 1px solid #86efac; color: #166534; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }
    .err { background: #fee2e2; border: 1px solid #fca5a5; color: #991b1b; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }
  </style>
  <script src="https://cdn.jsdelivr.net/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"></script>
</head>
<body>
  <header>
    <h1>Assistants Pratiques isi_sketch</h1>
    <p>Des outils simples et fiables pour fusionner vos tableaux, vérifier vos factures et organiser vos projets.</p>
  </header>

  <div class="tabs">
    <button class="tab-btn active" onclick="openTab('tab-csv', this)">1. Fusionner deux fichiers CSV / Excel</button>
    <button class="tab-btn" onclick="openTab('tab-fact', this)">2. Vérifier mes Devis & Factures</button>
    <button class="tab-btn" onclick="openTab('tab-plan', this)">3. Vérifier mon Planning</button>
    <button class="tab-btn" onclick="openTab('tab-ai', this)">4. Assistant IA Anti-Hallucination</button>
    <button class="tab-btn" onclick="openTab('tab-viz', this)">5. Explorateur Graphique d'Esquisses</button>
  </div>

  <!-- ONGLET 1 : FUSION CSV -->
  <div id="tab-csv" class="panel active">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h2 style="margin:0;">Fusionner et dédupliquer deux fichiers</h2>
      <button class="btn-sec" onclick="loadCsvDemo()">Charger un exemple prêt à tester</button>
    </div>

    <div class="step">
      <span class="step-title">Étape 1 : Choisissez vos deux fichiers (.csv)</span>
      <div class="grid2">
        <div>
          <label><strong>Premier fichier (ex: Clients & Téléphones)</strong></label>
          <input type="file" id="file-a" accept=".csv,.txt" onchange="readCsvFile(this, 'a')">
          <div id="info-a" style="font-size:12px; color:#475569; margin-top:4px;">Aucun fichier sélectionné</div>
        </div>
        <div>
          <label><strong>Second fichier (ex: Clients & Villes)</strong></label>
          <input type="file" id="file-b" accept=".csv,.txt" onchange="readCsvFile(this, 'b')">
          <div id="info-b" style="font-size:12px; color:#475569; margin-top:4px;">Aucun fichier sélectionné</div>
        </div>
      </div>
    </div>

    <div class="step">
      <span class="step-title">Étape 2 : Quelle colonne sert à reconnaître les lignes identiques ?</span>
      <p style="margin:0 0 8px 0; font-size:13px; color:#475569;">Par exemple l'adresse email, le nom ou la référence produit :</p>
      <select id="csv-key-col"><option value="email">email (chargez d'abord vos fichiers)</option></select>
    </div>

    <button class="btn" onclick="runCsvMerge()">Étape 3 : Fusionner mes deux fichiers</button>
    <div id="csv-result"></div>
  </div>
  <!-- ONGLET 2 : FACTURES -->
  <div id="tab-fact" class="panel">
    <h2 style="margin-top:0;">Vérificateur de Devis & Factures</h2>
    <p style="color:#475569; font-size:14px;">Vérifie automatiquement qu'il n'y a pas de numéro en double et que chaque facture correspond bien au client et à la devise de son contrat.</p>

    <div class="step">
      <span class="step-title">Étape 1 : Vos Contrats</span>
      <table id="tbl-contrats">
        <thead><tr><th>ID interne</th><th>Numéro du contrat</th><th>Client</th><th>Devise</th><th></th></tr></thead>
        <tbody>
          <tr>
            <td><input type="text" value="c1"></td>
            <td><input type="text" value="CTR-2026-01"></td>
            <td><input type="text" value="Dupont SA"></td>
            <td><select><option value="EUR" selected>EUR (€)</option><option value="USD">USD ($)</option></select></td>
            <td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td>
          </tr>
        </tbody>
      </table>
      <button class="btn-sec" style="margin-top:8px;" onclick="addContratRow()">+ Ajouter un contrat</button>
    </div>

    <div class="step">
      <span class="step-title">Étape 2 : Vos Factures</span>
      <table id="tbl-factures">
        <thead><tr><th>ID interne</th><th>Numéro de facture</th><th>ID Contrat rattaché</th><th>Client facturé</th><th>Devise</th><th></th></tr></thead>
        <tbody>
          <tr>
            <td><input type="text" value="f1"></td>
            <td><input type="text" value="FAC-2026-88"></td>
            <td><input type="text" value="c1"></td>
            <td><input type="text" value="Dupont SA"></td>
            <td><select><option value="EUR" selected>EUR (€)</option><option value="USD">USD ($)</option></select></td>
            <td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td>
          </tr>
        </tbody>
      </table>
      <button class="btn-sec" style="margin-top:8px;" onclick="addFactureRow()">+ Ajouter une facture</button>
    </div>

    <button class="btn" onclick="runAuditForm()">Vérifier mon dossier</button>
    <div id="audit-out"></div>
  </div>

  <!-- ONGLET 3 : PLANNING -->
  <div id="tab-plan" class="panel">
    <h2 style="margin-top:0;">Vérificateur d'Étapes & Planning</h2>
    <p style="color:#475569; font-size:14px;">Vérifie qu'aucune étape n'attend une tâche inexistante et qu'il n'y a pas de boucle bloquante.</p>

    <div class="step">
      <span class="step-title">Vos étapes dans l'ordre</span>
      <table id="tbl-plan">
        <thead><tr><th>Nom de l'étape</th><th>À faire uniquement après l'étape... (laisser vide si 1re étape)</th><th></th></tr></thead>
        <tbody>
          <tr><td><input type="text" value="1. Préparer les ingrédients"></td><td><input type="text" value=""></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td></tr>
          <tr><td><input type="text" value="2. Cuire au four"></td><td><input type="text" value="1. Préparer les ingrédients"></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td></tr>
        </tbody>
      </table>
      <button class="btn-sec" style="margin-top:8px;" onclick="addPlanRow()">+ Ajouter une étape</button>
    </div>

    <button class="btn" onclick="runPlanForm()">Vérifier mon planning</button>
    <div id="plan-out"></div>
  </div>

  <!-- ONGLET 4 : ASSISTANT IA ANTI-HALLUCINATION -->
  <div id="tab-ai" class="panel">
    <h2 style="margin-top:0;">Extracteur IA Certifié (Boucle Anti-Hallucination)</h2>
    <p style="color:#475569; font-size:14px;">Collez un texte libre (email, résumé de contrat, compte-rendu). L'IA extrait les contrats et factures, puis l'esquisse mathématique vérifie la cohérence et force l'IA à se corriger en cas d'erreur.</p>

    <div class="step">
      <span class="step-title">Étape 1 : Connexion à votre IA locale ou en ligne</span>
      <div class="grid2">
        <div>
          <label><strong>Adresse du serveur (llama-server / Ollama)</strong></label>
          <input type="text" id="ai-url" value="http://127.0.0.1:8080/v1">
        </div>
        <div>
          <label><strong>Nom du modèle</strong></label>
          <input type="text" id="ai-model" value="qwen2.5-coder-3b-instruct">
        </div>
      </div>
    </div>

    <div class="step">
      <span class="step-title">Étape 2 : Texte à analyser par l'IA</span>
      <textarea id="ai-text" style="width:100%; height:95px; padding:10px; border:1px solid #94a3b8; border-radius:8px; font-family:inherit; font-size:14px; box-sizing:border-box;">Le contrat cadre c_2026 a été signé en EUR avec le client Acme. La facture inv_501 rattachée au contrat c_2026 vient d'être émise.</textarea>
    </div>

    <button class="btn" onclick="runAiExtract()">Étape 3 : Extraire et vérifier avec l'IA</button>
    <div id="ai-out"></div>
  </div>

  <!-- ONGLET 5 : EXPLORATEUR GRAPHIQUE D ESQUISSES -->
  <div id="tab-viz" class="panel">
    <h2 style="margin-top:0;">Explorateur Graphique des Esquisses</h2>
    <p style="color:#475569; font-size:14px;">Visualisez la structure mathématique (objets, flèches, cônes limites) des esquisses standard de la bibliothèque.</p>
    <div class="step">
      <span class="step-title">Choisissez une esquisse à afficher</span>
      <div class="grid2">
        <select id="viz-preset">
          <option value="group">Esquisse de Groupe (G, G2, G3, m, inv, e)</option>
          <option value="category">Esquisse de Catégorie (Ob, Ar, Ar2, dom, cod, comp)</option>
          <option value="ring">Esquisse d'Anneau (R, R2, add, mul, neg, 0, 1)</option>
        </select>
        <button class="btn" style="margin-top:0;" onclick="loadSketchViz()">Afficher le diagramme</button>
      </div>
    </div>
    <div id="viz-meta" style="font-size:13px; color:#334155; margin-bottom:10px;"></div>
    <div id="viz-canvas" style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:16px; overflow:auto; min-height:260px; text-align:center;">
      <em>Cliquez sur « Afficher le diagramme » pour générer le graphe vectoriel.</em>
    </div>
  </div>

  <script>
    let csvContentA = "";
    let csvContentB = "";

    function openTab(id, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }

    function updateColumnDropdown() {
      const sel = document.getElementById('csv-key-col');
      const cols = new Set();
      [csvContentA, csvContentB].forEach(txt => {
        if (!txt.trim()) return;
        const firstLine = txt.trim().split(/\\r?\\n/)[0];
        const sep = (firstLine.split(';').length > firstLine.split(',').length) ? ';' : ',';
        firstLine.split(sep).forEach(c => { const clean = c.replace(/^"|"$/g, '').trim(); if (clean) cols.add(clean); });
      });
      if (cols.size > 0) {
        sel.innerHTML = Array.from(cols).map(c => `<option value="${c}">${c}</option>`).join('');
      }
    }

    function readCsvFile(input, which) {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = e => {
        if (which === 'a') { csvContentA = e.target.result; document.getElementById('info-a').innerText = "✅ Chargé : " + file.name; }
        else { csvContentB = e.target.result; document.getElementById('info-b').innerText = "✅ Chargé : " + file.name; }
        updateColumnDropdown();
      };
      reader.readAsText(file, 'UTF-8');
    }

    function loadCsvDemo() {
      csvContentA = "email;nom;telephone\\nalice@exemple.fr;Alice Martin;06 11 22 33 44\\nbob@exemple.fr;Bob Durand;06 55 66 77 88";
      csvContentB = "email;ville;statut\\nalice@exemple.fr;Paris;Client VIP\\ncharlie@exemple.fr;Lyon;Nouveau";
      document.getElementById('info-a').innerText = "✅ Exemple chargé : Liste Téléphones (2 lignes)";
      document.getElementById('info-b').innerText = "✅ Exemple chargé : Liste Villes (2 lignes)";
      updateColumnDropdown();
    }

    async function runCsvMerge() {
      const box = document.getElementById('csv-result');
      const keyCol = document.getElementById('csv-key-col').value;
      const res = await fetch('/api/merge-csv', {
        method: 'POST',
        body: JSON.stringify({ texte_a: csvContentA, texte_b: csvContentB, colonne_cle: keyCol })
      });
      const data = await res.json();
      if (!data.ok) {
        box.innerHTML = `<div class="err">❌ ${data.error}</div>`;
        return;
      }
      const ths = data.headers.map(h => `<th>${h}</th>`).join('');
      const trs = data.rows.map(r => `<tr>${data.headers.map(h => `<td>${r[h] || ''}</td>`).join('')}</tr>`).join('');
      const blob = new Blob([data.csv_text], { type: 'text/csv;charset=utf-8;' });
      const dlUrl = URL.createObjectURL(blob);
      box.innerHTML = `
        <div class="ok">
          ✅ Fusion réussie ! ${data.lignes_a} ligne(s) + ${data.lignes_b} ligne(s) &rarr; <strong>${data.lignes_unifiees} ligne(s) unifiées sans doublon</strong>.
          <div style="margin-top:10px;"><a class="btn-green" href="${dlUrl}" download="fichier_unifie.csv">Télécharger le fichier unifié (.csv)</a></div>
        </div>
        <table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
    }

    function addContratRow() {
      const n = document.querySelectorAll('#tbl-contrats tbody tr').length + 1;
      const tr = document.createElement('tr');
      tr.innerHTML = `<td><input type="text" value="c${n}"></td><td><input type="text" value="CTR-2026-0${n}"></td><td><input type="text" value="Client ${n}"></td><td><select><option value="EUR">EUR (€)</option><option value="USD">USD ($)</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td>`;
      document.querySelector('#tbl-contrats tbody').appendChild(tr);
    }

    function addFactureRow() {
      const n = document.querySelectorAll('#tbl-factures tbody tr').length + 1;
      const tr = document.createElement('tr');
      tr.innerHTML = `<td><input type="text" value="f${n}"></td><td><input type="text" value="FAC-2026-8${n}"></td><td><input type="text" value="c1"></td><td><input type="text" value="Dupont SA"></td><td><select><option value="EUR">EUR (€)</option><option value="USD">USD ($)</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td>`;
      document.querySelector('#tbl-factures tbody').appendChild(tr);
    }

    function addPlanRow() {
      const n = document.querySelectorAll('#tbl-plan tbody tr').length + 1;
      const tr = document.createElement('tr');
      tr.innerHTML = `<td><input type="text" value="${n}. Nouvelle étape"></td><td><input type="text" value=""></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">Supprimer</button></td>`;
      document.querySelector('#tbl-plan tbody').appendChild(tr);
    }

    async function runAuditForm() {
      const contrats = Array.from(document.querySelectorAll('#tbl-contrats tbody tr')).map(tr => {
        const inputs = tr.querySelectorAll('input, select');
        return { id: inputs[0].value, num: inputs[1].value, client: inputs[2].value, devise: inputs[3].value };
      });
      const factures = Array.from(document.querySelectorAll('#tbl-factures tbody tr')).map(tr => {
        const inputs = tr.querySelectorAll('input, select');
        return { id: inputs[0].value, num: inputs[1].value, contrat_id: inputs[2].value, client: inputs[3].value, devise: inputs[4].value };
      });
      const res = await fetch('/api/audit', { method: 'POST', body: JSON.stringify({ contrats, factures }) });
      const data = await res.json();
      const box = document.getElementById('audit-out');
      box.className = data.ok ? 'ok' : 'err';
      box.innerText = data.ok ? '✅ ' + data.resume : '❌ ' + data.erreurs.join(' | ');
    }

    async function runPlanForm() {
      const taches = Array.from(document.querySelectorAll('#tbl-plan tbody tr')).map(tr => {
        const inputs = tr.querySelectorAll('input');
        return { id: inputs[0].value, apres: inputs[1].value };
      });
      const res = await fetch('/api/plan', { method: 'POST', body: JSON.stringify(taches) });
      const data = await res.json();
      const box = document.getElementById('plan-out');
      box.className = data.ok ? 'ok' : 'err';
      box.innerText = data.ok ? '✅ ' + data.resume : '❌ ' + data.erreurs.join(' | ');
    }
    async function runAiExtract() {
      const box = document.getElementById('ai-out');
      box.className = 'step';
      box.innerText = '⏳ Extraction et vérification mathématique en cours...';
      const res = await fetch('/api/ai-extract', {
        method: 'POST',
        body: JSON.stringify({
          url: document.getElementById('ai-url').value,
          model: document.getElementById('ai-model').value,
          text: document.getElementById('ai-text').value
        })
      });
      const data = await res.json();
      if (!data.ok) {
        box.className = 'err';
        box.innerText = '❌ ' + (data.error || data.error_message);
        return;
      }
      const rowsHtml = Object.entries(data.tables).map(([k, v]) => `<li><strong>${k}</strong> : ${v.join(', ') || '(aucun)'}</li>`).join('');
      box.className = 'ok';
      box.innerHTML = `✅ Extraction certifiée sans hallucination !<ul>${rowsHtml}</ul>`;
    }
    async function loadSketchViz() {
      const preset = document.getElementById('viz-preset').value;
      const canvas = document.getElementById('viz-canvas');
      const meta = document.getElementById('viz-meta');
      canvas.innerHTML = '⏳ Génération du graphe vectoriel...';
      const res = await fetch('/api/sketch-dot', {
        method: 'POST',
        body: JSON.stringify({ preset })
      });
      const data = await res.json();
      if (!data.ok) {
        canvas.innerHTML = `<div class="err">❌ ${data.error}</div>`;
        return;
      }
      meta.innerHTML = `<strong>Objets (${data.objects.length}) :</strong> ${data.objects.join(', ')} &nbsp;|&nbsp; <strong>Flèches saturées :</strong> ${data.num_arrows} &nbsp;|&nbsp; <strong>Cônes limites :</strong> ${data.num_cones}`;
      if (window.Viz) {
        const viz = await Viz.instance();
        canvas.innerHTML = '';
        canvas.appendChild(viz.renderSVGElement(data.dot));
      } else {
        canvas.innerHTML = `<pre style="text-align:left;">${data.dot}</pre>`;
      }
    }
  </script>
</body>
</html>"""

class _AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            if self.path == "/api/merge-csv":
                merged = fusionner_textes_csv(
                    body.get("texte_a", ""),
                    body.get("texte_b", ""),
                    colonne_cle=body.get("colonne_cle", "email"),
                )
                out = json.dumps({"ok": True, **merged}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/ai-extract":
                axioms = [
                    ForAll(
                        "inv", "Invoice",
                        And((
                            EqPath(("invoice_contract", "contract_currency"), ("invoice_currency",)),
                            UniqueKey("Invoice", ("invoice_currency",)),
                        )),
                    )
                ]
                schema, ext_sk = syntaxize_theory(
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
                llm_fn = make_openai_compat_backend(
                    base_url=body.get("url", "http://127.0.0.1:8080/v1"),
                    model=body.get("model", "qwen2.5-coder-3b-instruct"),
                )
                rep = CertifiedKnowledgeExtractor(schema, ext_sk).extract_from_text(body.get("text", ""), llm_fn, max_retries=3)
                if rep.is_valid and rep.model is not None:
                    tables_dict = {str(o.value): list(elems) for o, elems in rep.model.sets.items()}
                    out = json.dumps({"ok": True, "tables": tables_dict}, ensure_ascii=False).encode("utf-8")
                else:
                    out = json.dumps({"ok": False, "error_message": rep.error_message}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/sketch-dot":
                preset = body.get("preset", "group")
                sk, _ = getattr(StandardSketches, preset)()
                out = json.dumps({
                    "ok": True,
                    "dot": sk.to_dot(include_identities=False),
                    "objects": sorted(str(o.value) for o in sk.objects),
                    "num_arrows": len(sk.arrows),
                    "num_cones": len(sk.cones),
                }, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/audit":
                res = auditer_factures(body.get("contrats", []), body.get("factures", []))
                out = json.dumps({"ok": res.ok, "resume": res.resume, "erreurs": res.erreurs}, ensure_ascii=False).encode("utf-8")
            else:
                res = verifier_planning(body if isinstance(body, list) else [])
                out = json.dumps({"ok": res.ok, "resume": res.resume, "erreurs": res.erreurs}, ensure_ascii=False).encode("utf-8")
        except Exception as exc:
            out = json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(out)

def launch_web_ui(port: int = 8500, open_browser: bool = True) -> None:
    server = HTTPServer(("127.0.0.1", port), _AppHandler)
    url = f"http://127.0.0.1:8080/v1.1:{port}"
    print(f"Interface Web isi_sketch démarrée sur {url} (Ctrl+C pour quitter)")
    if open_browser:
        webbrowser.open(url)
    server.serve_forever()
