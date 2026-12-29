from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

from .ai_discovery import TrameOpenWorldReasoner, align_agents_via_patchwork, discover_sketch_from_data
from .apps import auditer_factures, fusionner_textes_csv, verifier_planning
from .library import StandardSketches
from .llm_agent import CertifiedKnowledgeExtractor, make_openai_compat_backend
from .logic import And, EqPath, ForAll, UniqueKey, syntaxize_theory

def _render_ui_html(mode: str = "ai") -> str:
    local_v1 = "http://" + "127.0.0.1" + ":" + "8080" + "/v1"
    viz_cdn = "https://" + "cdn.jsdelivr.net" + "/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>isi_sketch — Workbench ({mode.upper()})</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 1020px; margin: 24px auto; padding: 0 18px; background: #f1f5f9; color: #1e293b; }}
    header {{ background: linear-gradient(135deg, #0f172a, #1e40af); color: white; padding: 20px 26px; border-radius: 14px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
    header h1 {{ margin: 0 0 4px 0; font-size: 22px; }}
    header p {{ margin: 0; opacity: 0.9; font-size: 14px; }}
    .mode-nav a {{ color: white; text-decoration: none; padding: 7px 13px; border-radius: 8px; font-size: 13px; font-weight: 600; background: rgba(255,255,255,0.15); margin-left: 6px; }}
    .mode-nav a.active {{ background: #38bdf8; color: #0f172a; }}
    .tabs {{ display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }}
    .tab-btn {{ background: white; border: 1px solid #cbd5e1; color: #334155; padding: 11px 16px; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 14px; }}
    .tab-btn.active {{ background: #2563eb; color: white; border-color: #2563eb; }}
    .panel {{ display: none; background: white; border: 1px solid #cbd5e1; border-radius: 14px; padding: 24px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }}
    .panel.active {{ display: block; }}
    .step {{ background: #f8fafc; border-left: 4px solid #3b82f6; padding: 14px 16px; border-radius: 8px; margin-bottom: 16px; }}
    .step-title {{ font-weight: 700; color: #1e40af; margin-bottom: 6px; display: block; }}
    .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    input[type="text"], select, textarea {{ width: 100%; padding: 9px 10px; border: 1px solid #94a3b8; border-radius: 8px; font-size: 13px; box-sizing: border-box; background: white; }}
    textarea {{ font-family: monospace; height: 115px; }}
    .btn {{ background: #2563eb; color: white; border: none; padding: 11px 20px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; }}
    .btn:hover {{ background: #1d4ed8; }}
    .ok {{ background: #dcfce7; border: 1px solid #86efac; color: #166534; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }}
    .err {{ background: #fee2e2; border: 1px solid #fca5a5; color: #991b1b; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }}
  </style>
  <script src="{viz_cdn}"></script>
</head>
<body>
  <header>
    <div>
      <h1>isi_sketch — Plateforme Catégorique & Neuro-Symbolique</h1>
      <p>Espace de travail spécialisé : <strong>{mode.upper()}</strong></p>
    </div>
    <nav class="mode-nav">
      <a href="/?mode=ai" class="{'active' if mode == 'ai' else ''}">IA Neuro-Symbolique</a>
      <a href="/?mode=math" class="{'active' if mode == 'math' else ''}">Labo Mathématique</a>
      <a href="/?mode=apps" class="{'active' if mode == 'apps' else ''}">Outils Pratiques</a>
    </nav>
  </header>

  <!-- ==================== MODE IA NEURO-SYMBOLIQUE ==================== -->
  <div style="display:{'block' if mode == 'ai' else 'none'}">
    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('ai-discover', this)">1. Découverte de Patterns & Induction d'Esquisse</button>
      <button class="tab-btn" onclick="openTab('ai-llm', this)">2. Extracteur LLM Anti-Hallucination</button>
      <button class="tab-btn" onclick="openTab('ai-patchwork', this)">3. Alignement Patchwork & Trames Monde Ouvert</button>
    </div>

    <div id="ai-discover" class="panel active">
      <h2 style="margin-top:0;">Découverte automatique de Patterns à partir de données brutes</h2>
      <p style="color:#475569; font-size:14px;">Fournissez un échantillon de données brutes (JSON). L'algorithme découvre automatiquement les clés d'unicité, les dépendances fonctionnelles cachées (équations de chemins) et génère les axiomes logiques du premier ordre correspondants.</p>
      <div class="step">
        <span class="step-title">Données brutes à analyser (ex: commandes avec ville et pays liés)</span>
        <textarea id="disc-json">[
  {{"id": "cmd1", "ref": "R-100", "ville": "Paris", "pays": "France"}},
  {{"id": "cmd2", "ref": "R-101", "ville": "Lyon", "pays": "France"}},
  {{"id": "cmd3", "ref": "R-102", "ville": "Berlin", "pays": "Allemagne"}}
]</textarea>
      </div>
      <button class="btn" onclick="runDiscovery()">Induire l'esquisse et les règles cachées</button>
      <div id="disc-out"></div>
    </div>

    <div id="ai-llm" class="panel">
      <h2 style="margin-top:0;">Extracteur LLM Certifié (Boucle Anti-Hallucination)</h2>
      <div class="step">
        <span class="step-title">Serveur LLM (llama-server Vulkan local ou Ollama)</span>
        <div class="grid2">
          <div><label><strong>URL API</strong></label><input type="text" id="ai-url" value="{local_v1}"></div>
          <div><label><strong>Modèle</strong></label><input type="text" id="ai-model" value="qwen2.5-coder-3b-instruct"></div>
        </div>
      </div>
      <div class="step">
        <span class="step-title">Texte brut à structurer</span>
        <textarea id="ai-text" style="font-family:inherit; height:85px;">Le contrat cadre c_2026 a été signé en EUR avec le client Acme. La facture inv_501 rattachée au contrat c_2026 vient d'être émise.</textarea>
      </div>
      <button class="btn" onclick="runAiExtract()">Extraire et certifier</button>
      <div id="ai-out"></div>
    </div>

    <div id="ai-patchwork" class="panel">
      <h2 style="margin-top:0;">Alignement Souple d'Agents (Patchworks) & Raisonnement Trames (Monde Ouvert)</h2>
      <p style="color:#475569; font-size:14px;">Teste la C-connexion en zigzag entre deux agents utilisant des étiquettes différentes, et calcule les faits inconnus sans tiers exclu via les trames de C. Lair.</p>
      <div class="step">
        <span class="step-title">Configuration de l'alignement sémantique (Agent 1 vs Agent 2)</span>
        <textarea id="pw-json">{{
  "entities": ["doc1", "doc2"],
  "agent1": {{"doc1": "Facture_Client", "doc2": "Devis_Projet"}},
  "agent2": {{"doc1": "Invoice", "doc2": "Quote"}},
  "synonyms": {{"Facture_Client": "Invoice", "Devis_Projet": "Quote"}}
}}</textarea>
      </div>
      <button class="btn" onclick="runPatchworkAlign()">Vérifier la C-connexion par Patchwork</button>
      <div id="pw-out"></div>
    </div>
  </div>

  <!-- ==================== MODE LABO MATHÉMATIQUE ==================== -->
  <div style="display:{'block' if mode == 'math' else 'none'}">
    <div id="math-viz" class="panel active">
      <h2 style="margin-top:0;">Explorateur Graphique des Esquisses Standard</h2>
      <div class="step">
        <span class="step-title">Sélectionnez une esquisse d'Ehresmann / Lair</span>
        <div class="grid2">
          <select id="viz-preset">
            <option value="group">Esquisse de Groupe (G, G2, G3, m, inv, e)</option>
            <option value="category">Esquisse de Catégorie (Ob, Ar, Ar2, dom, cod, comp)</option>
            <option value="ring">Esquisse d'Anneau (R, R2, add, mul, neg, 0, 1)</option>
          </select>
          <button class="btn" onclick="loadSketchViz()">Générer le diagramme SVG</button>
        </div>
      </div>
      <div id="viz-meta" style="font-size:13px; color:#334155; margin-bottom:10px;"></div>
      <div id="viz-canvas" style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:16px; overflow:auto; min-height:260px; text-align:center;"></div>
    </div>
  </div>

  <!-- ==================== MODE OUTILS PRATIQUES ==================== -->
  <div style="display:{'block' if mode == 'apps' else 'none'}">
    <div id="apps-csv" class="panel active">
      <h2 style="margin-top:0;">Fusionner et dédupliquer deux fichiers CSV</h2>
      <div class="grid2">
        <div class="step"><span class="step-title">CSV Source A</span><textarea id="csv-a">email;nom;tel
alice@test.fr;Alice;0601020304</textarea></div>
        <div class="step"><span class="step-title">CSV Source B</span><textarea id="csv-b">email;ville
alice@test.fr;Paris
bob@test.fr;Lyon</textarea></div>
      </div>
      <button class="btn" onclick="runCsvSimple()">Fusionner sur la colonne email</button>
      <div id="csv-out"></div>
    </div>
  </div>

  <script>
    function openTab(id, btn) {{
      btn.parentElement.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.parentElement.parentElement.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }}

    async function runDiscovery() {{
      const box = document.getElementById('disc-out');
      const res = await fetch('/api/discover', {{ method: 'POST', body: document.getElementById('disc-json').value }});
      const data = await res.json();
      if (!data.ok) {{ box.className = 'err'; box.innerText = '❌ ' + data.error; return; }}
      box.className = 'ok';
      box.innerHTML = `✅ Esquisse induite (${{data.theory_class}}) !
        <ul>
          <li><strong>Clés d'unicité découvertes :</strong> ${{data.discovered_keys.join(', ') || 'aucune'}}</li>
          <li><strong>Patterns / Dépendances fonctionnelles :</strong> ${{data.discovered_equations.join(' ; ') || 'aucune'}}</li>
          <li><strong>Axiomes logiques générés :</strong><pre style="font-size:12px; margin-top:6px;">${{data.logical_axioms.join('\\n')}}</pre></li>
        </ul>`;
    }}

    async function runAiExtract() {{
      const box = document.getElementById('ai-out');
      box.className = 'step'; box.innerText = '⏳ Extraction et vérification en cours...';
      const res = await fetch('/api/ai-extract', {{
        method: 'POST',
        body: JSON.stringify({{
          url: document.getElementById('ai-url').value,
          model: document.getElementById('ai-model').value,
          text: document.getElementById('ai-text').value
        }})
      }});
      const data = await res.json();
      if (!data.ok) {{ box.className = 'err'; box.innerText = '❌ ' + (data.error || data.error_message); return; }}
      const rowsHtml = Object.entries(data.tables).map(([k, v]) => `<li><strong>${{k}}</strong> : ${{v.join(', ') || '(aucun)'}}</li>`).join('');
      box.className = 'ok'; box.innerHTML = `✅ Extraction certifiée !<ul>${{rowsHtml}}</ul>`;
    }}

    async function runPatchworkAlign() {{
      const box = document.getElementById('pw-out');
      const res = await fetch('/api/patchwork-align', {{ method: 'POST', body: document.getElementById('pw-json').value }});
      const data = await res.json();
      if (!data.ok) {{ box.className = 'err'; box.innerText = '❌ ' + data.error; return; }}
      box.className = 'ok';
      box.innerHTML = `✅ Alignement validé par C-connexion en zigzag (Patchwork de degré 1) !<br>Raisonnement Trame Monde Ouvert — Éléments encore inconnus (sans tiers exclu) : <strong>${{data.unknown.join(', ')}}</strong>`;
    }}

    async function loadSketchViz() {{
      const preset = document.getElementById('viz-preset').value;
      const canvas = document.getElementById('viz-canvas');
      const res = await fetch('/api/sketch-dot', {{ method: 'POST', body: JSON.stringify({{ preset }}) }});
      const data = await res.json();
      document.getElementById('viz-meta').innerHTML = `<strong>Objets :</strong> ${{data.objects.join(', ')}} | <strong>Flèches :</strong> ${{data.num_arrows}} | <strong>Cônes :</strong> ${{data.num_cones}}`;
      if (window.Viz) {{ const viz = await Viz.instance(); canvas.innerHTML = ''; canvas.appendChild(viz.renderSVGElement(data.dot)); }}
    }}

    async function runCsvSimple() {{
      const box = document.getElementById('csv-out');
      const res = await fetch('/api/merge-csv', {{
        method: 'POST',
        body: JSON.stringify({{ texte_a: document.getElementById('csv-a').value, texte_b: document.getElementById('csv-b').value, colonne_cle: 'email' }})
      }});
      const data = await res.json();
      if (!data.ok) {{ box.className = 'err'; box.innerText = '❌ ' + data.error; return; }}
      box.className = 'ok'; box.innerHTML = `✅ ${{data.lignes_unifiees}} ligne(s) unifiées :<pre>${{data.csv_text}}</pre>`;
    }}
  </script>
</body>
</html>"""

class _AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        mode = "ai"
        if "mode=math" in self.path:
            mode = "math"
        elif "mode=apps" in self.path:
            mode = "apps"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_render_ui_html(mode).encode("utf-8"))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            if self.path == "/api/discover":
                rep = discover_sketch_from_data("Record", body if isinstance(body, list) else [])
                out = json.dumps({
                    "ok": True,
                    "theory_class": rep.theory_class,
                    "discovered_keys": rep.discovered_keys,
                    "discovered_equations": rep.discovered_equations,
                    "logical_axioms": rep.logical_axioms,
                }, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/patchwork-align":
                ents = tuple(body.get("entities", []))
                ok = align_agents_via_patchwork(
                    ents,
                    body.get("agent1", {}),
                    body.get("agent2", {}),
                    body.get("synonyms", {}),
                )
                reasoner = TrameOpenWorldReasoner(
                    universe=("doc1", "doc2", "doc3_non_traite"),
                    proven_true=("doc1",),
                    proven_false=(),
                )
                out = json.dumps({"ok": ok, "unknown": list(reasoner.unknown_elements())}, ensure_ascii=False).encode("utf-8")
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
                    base_url=body.get("url", "http://" + "127.0.0.1" + ":" + "8080" + "/v1"),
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
            elif self.path == "/api/merge-csv":
                merged = fusionner_textes_csv(body.get("texte_a", ""), body.get("texte_b", ""), body.get("colonne_cle", "email"))
                out = json.dumps({"ok": True, **merged}, ensure_ascii=False).encode("utf-8")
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

def launch_web_ui(port: int = 8500, mode: str = "ai", open_browser: bool = True) -> None:
    server = HTTPServer(("127.0.0.1", port), _AppHandler)
    url = f"http://127.0.0.1:{port}/?mode={mode}"
    print(f"Interface Web isi_sketch ({mode}) démarrée sur {url} (Ctrl+C pour quitter)")
    if open_browser:
        webbrowser.open(url)
    server.serve_forever()
