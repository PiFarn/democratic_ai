from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

from .ai_discovery import TrameOpenWorldReasoner, align_agents_via_patchwork, discover_sketch_from_data
from .apps import auditer_factures, fusionner_textes_csv, verifier_planning
from pathlib import Path
from .code_architect import audit_python_package, audit_uploaded_sources, build_code_architecture_schema
from .core import Arrow, CompositiveGraph, Object, identity
from .library import StandardSketches, build_finite_group_model, find_isomorphism
from .llm_agent import CertifiedKnowledgeExtractor, make_openai_compat_backend
from .logic import And, EqPath, ForAll, SurjectiveCover, UniqueKey, classify_theory, semantize_sketch, syntaxize_theory
from .tensor import tensor_cartesian, tensor_full, tensor_square

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>isi_sketch — Workbench</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 1040px; margin: 24px auto; padding: 0 18px; background: #f1f5f9; color: #1e293b; }
    header { background: linear-gradient(135deg, #0f172a, #1e40af); color: white; padding: 20px 26px; border-radius: 14px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    header h1 { margin: 0 0 4px 0; font-size: 22px; }
    header p { margin: 0; opacity: 0.9; font-size: 14px; }
    .mode-nav a { color: white; text-decoration: none; padding: 7px 13px; border-radius: 8px; font-size: 13px; font-weight: 600; background: rgba(255,255,255,0.15); margin-left: 6px; }
    .mode-nav a.active { background: #38bdf8; color: #0f172a; }
    .tabs { display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }
    .tab-btn { background: white; border: 1px solid #cbd5e1; color: #334155; padding: 11px 16px; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 14px; }
    .tab-btn.active { background: #2563eb; color: white; border-color: #2563eb; }
    .panel { display: none; background: white; border: 1px solid #cbd5e1; border-radius: 14px; padding: 24px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
    .panel.active { display: block; }
    .step { background: #f8fafc; border-left: 4px solid #3b82f6; padding: 14px 16px; border-radius: 8px; margin-bottom: 16px; }
    .step-title { font-weight: 700; color: #1e40af; margin-bottom: 6px; display: block; }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    input[type="text"], select, textarea, input[type="file"] { width: 100%; padding: 8px 10px; border: 1px solid #94a3b8; border-radius: 8px; font-size: 13px; box-sizing: border-box; background: white; }
    textarea { font-family: monospace; height: 110px; }
    .btn { background: #2563eb; color: white; border: none; padding: 11px 20px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; }
    .btn:hover { background: #1d4ed8; }
    .btn-sec { background: #e2e8f0; color: #1e293b; border: none; padding: 8px 14px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-green { background: #16a34a; color: white; border: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; text-decoration: none; display: inline-block; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; }
    th, td { border: 1px solid #cbd5e1; padding: 8px; text-align: left; }
    th { background: #f1f5f9; }
    .ok { background: #dcfce7; border: 1px solid #86efac; color: #166534; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }
    .err { background: #fee2e2; border: 1px solid #fca5a5; color: #991b1b; padding: 14px; border-radius: 10px; margin-top: 16px; font-weight: 600; }
  </style>
  <script src="__VIZ_CDN__"></script>
</head>
<body>
  <header>
    <div>
      <h1>isi_sketch — Plateforme Catégorique & Neuro-Symbolique</h1>
      <p>Espace de travail spécialisé : <strong>__MODE_LABEL__</strong></p>
    </div>
    <nav class="mode-nav">
      <a href="/?mode=ai" class="__ACT_AI__">IA Neuro-Symbolique</a>
      <a href="/?mode=math" class="__ACT_MATH__">Labo Mathématique</a>
      <a href="/?mode=apps" class="__ACT_APPS__">Outils Pratiques</a>
    </nav>
  </header>

  <div style="display:__DISP_AI__">
    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('ai-discover', this)">1. Découverte de Patterns</button>
      <button class="tab-btn" onclick="openTab('ai-llm', this)">2. Extracteur LLM Anti-Hallucination</button>
      <button class="tab-btn" onclick="openTab('ai-patchwork', this)">3. Patchwork & Monde Ouvert</button>
      <button class="tab-btn" onclick="openTab('ai-code', this)">4. Architecte Code & Audit AST</button>
    </div>

    <div id="ai-discover" class="panel active">
      <h2 style="margin-top:0;">Découverte automatique de Patterns à partir de données brutes</h2>
      <div class="step"><span class="step-title">Données brutes (JSON)</span>
        <textarea id="disc-json">[
  {"id": "cmd1", "ref": "R-100", "ville": "Paris", "pays": "France"},
  {"id": "cmd2", "ref": "R-101", "ville": "Lyon", "pays": "France"},
  {"id": "cmd3", "ref": "R-102", "ville": "Berlin", "pays": "Allemagne"}
]</textarea>
      </div>
      <button class="btn" onclick="runDiscovery()">Induire l'esquisse et les règles cachées</button>
      <div id="disc-out"></div>
    </div>

    <div id="ai-llm" class="panel">
      <h2 style="margin-top:0;">Extracteur LLM Certifié (Boucle Anti-Hallucination)</h2>
      <div class="step"><span class="step-title">Serveur LLM (llama-server Vulkan local ou Ollama)</span>
        <div class="grid2">
          <div><label><strong>URL API</strong></label><input type="text" id="ai-url" value="__LOCAL_V1__"></div>
          <div><label><strong>Modèle</strong></label><input type="text" id="ai-model" value="qwen2.5-coder-1.5b-instruct"></div>
        </div>
      </div>
      <div class="step"><span class="step-title">Texte brut à structurer</span>
        <textarea id="ai-text" style="font-family:inherit; height:85px;">Le contrat cadre c_2026 a été signé en EUR avec le client Acme. La facture inv_501 rattachée au contrat c_2026 vient d'être émise.</textarea>
      </div>
      <button class="btn" onclick="runAiExtract()">Extraire et certifier</button>
      <div id="ai-out"></div>
    </div>

    <div id="ai-patchwork" class="panel">
      <h2 style="margin-top:0;">Alignement Souple d'Agents (Patchworks) & Trames Monde Ouvert</h2>
      <div class="step"><span class="step-title">Configuration Agent 1 vs Agent 2</span>
        <textarea id="pw-json">{
  "entities": ["doc1", "doc2"],
  "agent1": {"doc1": "Facture_Client", "doc2": "Devis_Projet"},
  "agent2": {"doc1": "Invoice", "doc2": "Quote"},
  "synonyms": {"Facture_Client": "Invoice", "Devis_Projet": "Quote"}
}</textarea>
      </div>
      <button class="btn" onclick="runPatchworkAlign()">Vérifier la C-connexion par Patchwork</button>
      <div id="pw-out"></div>
    </div>

    <div id="ai-code" class="panel">
      <h2 style="margin-top:0;">Architecte Logiciel & Générateur de Contexte LLM</h2>
      <p style="color:#475569; font-size:14px;">Sélectionnez un dossier de code Python : <code>isi_sketch</code> cartographie ses dépendances, détecte les cycles d'imports et génère un <strong>Prompt Architectural prêt à copier</strong> pour guider votre IA codeuse.</p>

      <div class="step">
        <span class="step-title">1. Sélectionnez un dossier de projet Python</span>
        <div class="grid2">
          <div>
            <label><strong>Parcourir vos dossiers (explorateur système) :</strong></label>
            <input type="file" id="dir-picker" webkitdirectory directory multiple onchange="handleFolderSelect(this)">
          </div>
          <div>
            <label><strong>Ou choisir un dossier local détecté :</strong></label>
            <div style="display:flex; gap:8px;">
              <select id="local-pkg-select"><option value="isi_sketch">isi_sketch (projet courant)</option></select>
              <button class="btn" style="padding:8px 14px;" onclick="runLocalDirAudit()">Analyser</button>
            </div>
          </div>
        </div>
      </div>

      <div id="arch-out"></div>
      <div id="arch-prompt-box" style="display:none; margin-top:14px;" class="step">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span class="step-title" style="margin:0;">Prompt Architectural prêt à coller dans Qwen / Claude / ChatGPT :</span>
          <button class="btn-green" style="padding:6px 12px; font-size:12px;" onclick="copyArchPrompt()">Copier le prompt</button>
        </div>
        <textarea id="arch-llm-prompt" style="height:125px; font-size:12px;"></textarea>
      </div>
      <div id="arch-tests-box" style="display:none; margin-top:14px;" class="step">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span class="step-title" style="margin:0;">Squelette de tests unitaires (pytest) généré automatiquement :</span>
          <button class="btn-sec" style="padding:6px 12px; font-size:12px;" onclick="navigator.clipboard.writeText(document.getElementById('arch-test-code').value)">Copier les tests</button>
        </div>
        <textarea id="arch-test-code" style="height:110px; font-size:12px;"></textarea>
      </div>
      <div id="arch-svg-box" style="display:none; background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:14px; margin-top:14px; overflow:auto; text-align:center;"></div>
    </div>
  </div>

  <div style="display:__DISP_MATH__">
    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('math-viz', this)">1. Explorateur Graphique SVG</button>
      <button class="tab-btn" onclick="openTab('math-iso', this)">2. Isomorphismes de Groupes Finis</button>
      <button class="tab-btn" onclick="openTab('math-logic', this)">3. Compilateur Logique 1er Ordre & Tenseurs</button>
    </div>

    <div id="math-viz" class="panel active">
      <h2 style="margin-top:0;">Explorateur Graphique des Esquisses Standard</h2>
      <div class="step"><span class="step-title">Sélectionnez une esquisse</span>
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

    <div id="math-iso" class="panel">
      <h2 style="margin-top:0;">Détecteur d'Isomorphismes Algébriques</h2>
      <div class="step">
        <div class="grid2">
          <div><label><strong>Groupe 1</strong></label><select id="iso-g1"><option value="z4_add">(Z/4Z, +)</option><option value="z4_mul">((Z/5Z)*, x)</option><option value="v4">V4 (Klein)</option></select></div>

          <div><label><strong>Groupe 2</strong></label><select id="iso-g2"><option value="z4_mul">((Z/5Z)*, x)</option><option value="v4">V4 (Klein)</option><option value="z4_add">(Z/4Z, +)</option></select></div>
        </div>
        <button class="btn" style="margin-top:12px;" onclick="runGroupIso()">Tester l'isomorphisme</button>
      </div>
      <div id="iso-out"></div>
    </div>

    <div id="math-logic" class="panel">
      <h2 style="margin-top:0;">Compilateur Logique 1er Ordre & Produits Tensoriels de Lair</h2>
      <div class="step"><span class="step-title">Combinaison d'axiomes (Molinier)</span>
        <select id="logic-preset">
          <option value="eq">Théorie équationnelle pure (EqPath)</option>
          <option value="alg" selected>Théorie substantiellement algébrique (EqPath + UniqueKey)</option>
          <option value="geom">Théorie substantiellement géométrique (EqPath + UniqueKey + SurjectiveCover)</option>
        </select>
        <button class="btn" style="margin-top:12px;" onclick="runMathLogic()">Compiler & Calculer les Tenseurs</button>
      </div>
      <div id="logic-out"></div>
    </div>
  </div>

  <div style="display:__DISP_APPS__">
    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('apps-csv', this)">1. Fusionner deux fichiers CSV / Excel</button>
      <button class="tab-btn" onclick="openTab('apps-fact', this)">2. Vérifier mes Devis & Factures</button>
      <button class="tab-btn" onclick="openTab('apps-plan', this)">3. Vérifier mon Planning</button>
    </div>

    <div id="apps-csv" class="panel active">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h2 style="margin:0;">Fusionner et dédupliquer deux fichiers</h2>
        <button class="btn-sec" onclick="loadCsvDemo()">Charger un exemple prêt à tester</button>
      </div>
      <div class="step"><span class="step-title">Étape 1 : Choisissez vos deux fichiers (.csv)</span>
        <div class="grid2">
          <div><label><strong>Fichier A</strong></label><input type="file" accept=".csv,.txt" onchange="readCsvFile(this, 'a')"><div id="info-a" style="font-size:12px; color:#475569; margin-top:4px;">Aucun fichier</div></div>
          <div><label><strong>Fichier B</strong></label><input type="file" accept=".csv,.txt" onchange="readCsvFile(this, 'b')"><div id="info-b" style="font-size:12px; color:#475569; margin-top:4px;">Aucun fichier</div></div>
        </div>
      </div>
      <div class="step"><span class="step-title">Étape 2 : Colonne commune de déduplication</span>
        <select id="csv-key-col"><option value="email">email</option></select>
      </div>
      <button class="btn" onclick="runCsvMerge()">Étape 3 : Fusionner mes fichiers</button>
      <div id="csv-result"></div>
    </div>

    <div id="apps-fact" class="panel">
      <h2 style="margin-top:0;">Vérificateur de Devis & Factures</h2>
      <div class="step"><span class="step-title">Étape 1 : Vos Contrats</span>
        <table id="tbl-contrats"><thead><tr><th>ID</th><th>Numéro</th><th>Client</th><th>Devise</th><th></th></tr></thead>
          <tbody><tr><td><input type="text" value="c1"></td><td><input type="text" value="CTR-2026-01"></td><td><input type="text" value="Dupont SA"></td><td><select><option value="EUR" selected>EUR (€)</option><option value="USD">USD ($)</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td></tr></tbody>
        </table>
        <button class="btn-sec" style="margin-top:8px;" onclick="addContratRow()">+ Ajouter un contrat</button>
      </div>
      <div class="step"><span class="step-title">Étape 2 : Vos Factures</span>
        <table id="tbl-factures"><thead><tr><th>ID</th><th>Numéro</th><th>ID Contrat</th><th>Client facturé</th><th>Devise</th><th></th></tr></thead>
          <tbody><tr><td><input type="text" value="f1"></td><td><input type="text" value="FAC-2026-88"></td><td><input type="text" value="c1"></td><td><input type="text" value="Dupont SA"></td><td><select><option value="EUR" selected>EUR (€)</option><option value="USD">USD ($)</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td></tr></tbody>
        </table>
        <button class="btn-sec" style="margin-top:8px;" onclick="addFactureRow()">+ Ajouter une facture</button>
      </div>
      <button class="btn" onclick="runAuditForm()">Vérifier mon dossier</button>
      <div id="audit-out"></div>
    </div>

    <div id="apps-plan" class="panel">
      <h2 style="margin-top:0;">Vérificateur d'Étapes & Planning</h2>
      <div class="step"><span class="step-title">Vos étapes et dépendances</span>
        <table id="tbl-plan"><thead><tr><th>Nom de l'étape</th><th>À faire uniquement après...</th><th></th></tr></thead>
          <tbody>
            <tr><td><input type="text" value="1. Préparer"></td><td><input type="text" value=""></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td></tr>
            <tr><td><input type="text" value="2. Exécuter"></td><td><input type="text" value="1. Préparer"></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td></tr>
          </tbody>
        </table>
        <button class="btn-sec" style="margin-top:8px;" onclick="addPlanRow()">+ Ajouter une étape</button>
      </div>
      <button class="btn" onclick="runPlanForm()">Vérifier mon planning</button>
      <div id="plan-out"></div>
    </div>
  </div>

  <script>
    let csvContentA = "", csvContentB = "";

    function openTab(id, btn) {
      const tabsBar = btn.parentElement;
      const modeBox = tabsBar.parentElement;
      Array.from(tabsBar.querySelectorAll(".tab-btn")).forEach(b => b.classList.remove("active"));
      Array.from(modeBox.children).forEach(el => { if (el.classList && el.classList.contains("panel")) el.classList.remove("active"); });
      const target = document.getElementById(id);
      if (target) target.classList.add("active");
      btn.classList.add("active");
    }

    async function renderArchReport(data) {
      const box = document.getElementById("arch-out");
      const promptBox = document.getElementById("arch-prompt-box");
      const svgBox = document.getElementById("arch-svg-box");
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + data.error; return; }
      box.className = data.is_valid ? "ok" : "err";
      box.innerHTML = data.is_valid
        ? `✅ Architecture saine (<strong>${data.package_name}</strong>) : <strong>${data.modules.length} modules</strong>, <strong>${data.imports.length} dépendances</strong>, 0 cycle.`
        : `❌ Anomalies dans <strong>${data.package_name}</strong> : ${[...data.layer_violations, ...data.cycles.map(c => "Cycle: " + c.join(" -> "))].join(" | ")}`;

      promptBox.style.display = "block";
      document.getElementById("arch-llm-prompt").value = data.llm_prompt;
      document.getElementById("arch-tests-box").style.display = "block";
      document.getElementById("arch-test-code").value = data.test_scaffold || "";

      if (window.Viz && data.dot) {
        const viz = await Viz.instance();
        svgBox.style.display = "block";
        svgBox.innerHTML = "";
        svgBox.appendChild(viz.renderSVGElement(data.dot));
      }
    }

    async function runLocalDirAudit() {
      const pkg = document.getElementById("local-pkg-select").value;
      const res = await fetch("/api/code-audit", { method: "POST", body: JSON.stringify({ pkg }) });
      renderArchReport(await res.json());
    }

    async function handleFolderSelect(input) {
      const files = Array.from(input.files || []).filter(f => f.name.endsWith(".py") && !f.webkitRelativePath.includes(".venv"));
      if (files.length === 0) return;
      const pkgName = files[0].webkitRelativePath.split("/")[0] || "projet";
      const filesMap = {};
      for (const f of files) {
        const rel = f.webkitRelativePath;
        if (!rel.includes("/tests/") && !rel.includes("/build/") && !rel.includes("/__pycache__/")) {
          filesMap[rel] = await f.text();
        }
      }
      const res = await fetch("/api/code-audit-upload", { method: "POST", body: JSON.stringify({ pkg_name: pkgName, files: filesMap }) });
      renderArchReport(await res.json());
    }

    function copyArchPrompt() {
      const ta = document.getElementById("arch-llm-prompt");
      ta.select();
      navigator.clipboard.writeText(ta.value);
    }

    window.addEventListener("DOMContentLoaded", async () => {
      try {
        const res = await fetch("/api/list-dirs", { method: "POST", body: "{}" });
        const data = await res.json();
        if (data.dirs && data.dirs.length > 0) {
          document.getElementById("local-pkg-select").innerHTML = data.dirs.map(d => `<option value="${d}">${d}</option>`).join("");
        }
      } catch (e) {}
    });

    async function runDiscovery() {
      const box = document.getElementById("disc-out");
      const res = await fetch("/api/discover", { method: "POST", body: document.getElementById("disc-json").value });
      const data = await res.json();
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + data.error; return; }
      box.className = "ok";
      box.innerHTML = `✅ Esquisse induite (${data.theory_class}) !<ul><li><strong>Clés d'unicité :</strong> ${data.discovered_keys.join(", ") || "aucune"}</li><li><strong>Patterns :</strong> ${data.discovered_equations.join(" ; ") || "aucun"}</li><li><strong>Axiomes :</strong><pre style="font-size:12px;">${data.logical_axioms.join("\n")}</pre></li></ul>`;
    }

    async function runAiExtract() {
      const box = document.getElementById("ai-out");
      box.className = "step"; box.innerText = "⏳ Extraction en cours...";
      const res = await fetch("/api/ai-extract", { method: "POST", body: JSON.stringify({ url: document.getElementById("ai-url").value, model: document.getElementById("ai-model").value, text: document.getElementById("ai-text").value }) });
      const data = await res.json();
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + (data.error || data.error_message); return; }
      const rowsHtml = Object.entries(data.tables).map(([k, v]) => `<li><strong>${k}</strong> : ${v.join(", ") || "(aucun)"}</li>`).join("");
      box.className = "ok"; box.innerHTML = `✅ Extraction certifiée !<ul>${rowsHtml}</ul>`;
    }

    async function runPatchworkAlign() {
      const box = document.getElementById("pw-out");
      const res = await fetch("/api/patchwork-align", { method: "POST", body: document.getElementById("pw-json").value });
      const data = await res.json();
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + data.error; return; }
      box.className = "ok"; box.innerHTML = `✅ Alignement validé par C-connexion en zigzag !<br>Trame Monde Ouvert — Inconnus : <strong>${data.unknown.join(", ")}</strong>`;
    }

    async function loadSketchViz() {
      const preset = document.getElementById("viz-preset").value;
      const canvas = document.getElementById("viz-canvas");
      const res = await fetch("/api/sketch-dot", { method: "POST", body: JSON.stringify({ preset }) });
      const data = await res.json();
      document.getElementById("viz-meta").innerHTML = `<strong>Objets :</strong> ${data.objects.join(", ")} | <strong>Flèches :</strong> ${data.num_arrows} | <strong>Cônes :</strong> ${data.num_cones}`;
      if (window.Viz) { const viz = await Viz.instance(); canvas.innerHTML = ""; canvas.appendChild(viz.renderSVGElement(data.dot)); }
    }

    async function runGroupIso() {
      const box = document.getElementById("iso-out");
      const res = await fetch("/api/math-iso", { method: "POST", body: JSON.stringify({ g1: document.getElementById("iso-g1").value, g2: document.getElementById("iso-g2").value }) });
      const data = await res.json();
      box.className = data.isomorphic ? "ok" : "err";
      box.innerHTML = data.isomorphic ? `✅ Groupes ISOMORPHES ! Bijection : <code>${JSON.stringify(data.bijection)}</code>` : "❌ NON-ISOMORPHES.";
    }

    async function runMathLogic() {
      const box = document.getElementById("logic-out");
      const res = await fetch("/api/math-logic", { method: "POST", body: JSON.stringify({ kind: document.getElementById("logic-preset").value }) });
      const data = await res.json();
      box.className = "ok";
      box.innerHTML = `✅ Classification Molinier : <strong>${data.theory_class}</strong><br>Tenseurs Lair sur G2 : creux=${data.tensor_sq}, plein=${data.tensor_full}, cartésien=${data.tensor_cart} flèches.<pre style="font-size:12px;">${data.formulas.join("\n")}</pre>`;
    }

    function updateColumnDropdown() {
      const sel = document.getElementById("csv-key-col");
      const cols = new Set();
      [csvContentA, csvContentB].forEach(txt => {
        if (!txt.trim()) return;
        const firstLine = txt.trim().split(/\r?\n/)[0];
        const sep = (firstLine.split(";").length > firstLine.split(",").length) ? ";" : ",";
        firstLine.split(sep).forEach(c => { const clean = c.replace(/^"|"$/g, "").trim(); if (clean) cols.add(clean); });
      });
      if (cols.size > 0) sel.innerHTML = Array.from(cols).map(c => `<option value="${c}">${c}</option>`).join("");
    }

    function readCsvFile(input, which) {
      const file = input.files[0]; if (!file) return;
      const reader = new FileReader();
      reader.onload = e => {
        if (which === "a") { csvContentA = e.target.result; document.getElementById("info-a").innerText = "✅ " + file.name; }
        else { csvContentB = e.target.result; document.getElementById("info-b").innerText = "✅ " + file.name; }
        updateColumnDropdown();
      };
      reader.readAsText(file, "UTF-8");
    }

    function loadCsvDemo() {
      csvContentA = "email;nom;telephone\nalice@exemple.fr;Alice Martin;06 11 22 33 44\nbob@exemple.fr;Bob Durand;06 55 66 77 88";
      csvContentB = "email;ville;statut\nalice@exemple.fr;Paris;Client VIP\ncharlie@exemple.fr;Lyon;Nouveau";
      document.getElementById("info-a").innerText = "✅ Exemple Liste A chargé";
      document.getElementById("info-b").innerText = "✅ Exemple Liste B chargé";
      updateColumnDropdown();
    }

    async function runCsvMerge() {
      const box = document.getElementById("csv-result");
      const res = await fetch("/api/merge-csv", { method: "POST", body: JSON.stringify({ texte_a: csvContentA, texte_b: csvContentB, colonne_cle: document.getElementById("csv-key-col").value }) });
      const data = await res.json();
      if (!data.ok) { box.innerHTML = `<div class="err">❌ ${data.error}</div>`; return; }
      const ths = data.headers.map(h => `<th>${h}</th>`).join("");
      const trs = data.rows.map(r => `<tr>${data.headers.map(h => `<td>${r[h] || ""}</td>`).join("")}</tr>`).join("");
      const dlUrl = URL.createObjectURL(new Blob([data.csv_text], { type: "text/csv;charset=utf-8;" }));
      box.innerHTML = `<div class="ok">✅ ${data.lignes_unifiees} ligne(s) unifiées ! <a class="btn-green" href="${dlUrl}" download="fichier_unifie.csv">Télécharger (.csv)</a></div><table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
    }

    function addContratRow() {
      const n = document.querySelectorAll("#tbl-contrats tbody tr").length + 1;
      const tr = document.createElement("tr");
      tr.innerHTML = `<td><input type="text" value="c${n}"></td><td><input type="text" value="CTR-0${n}"></td><td><input type="text" value="Client ${n}"></td><td><select><option value="EUR">EUR</option><option value="USD">USD</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td>`;
      document.querySelector("#tbl-contrats tbody").appendChild(tr);
    }

    function addFactureRow() {
      const n = document.querySelectorAll("#tbl-factures tbody tr").length + 1;
      const tr = document.createElement("tr");
      tr.innerHTML = `<td><input type="text" value="f${n}"></td><td><input type="text" value="FAC-8${n}"></td><td><input type="text" value="c1"></td><td><input type="text" value="Dupont SA"></td><td><select><option value="EUR">EUR</option><option value="USD">USD</option></select></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td>`;
      document.querySelector("#tbl-factures tbody").appendChild(tr);
    }

    function addPlanRow() {
      const n = document.querySelectorAll("#tbl-plan tbody tr").length + 1;
      const tr = document.createElement("tr");
      tr.innerHTML = `<td><input type="text" value="${n}. Étape"></td><td><input type="text" value=""></td><td><button class="btn-sec" onclick="this.closest('tr').remove()">X</button></td>`;
      document.querySelector("#tbl-plan tbody").appendChild(tr);
    }

    async function runAuditForm() {
      const contrats = Array.from(document.querySelectorAll("#tbl-contrats tbody tr")).map(tr => { const i = tr.querySelectorAll("input, select"); return { id: i[0].value, num: i[1].value, client: i[2].value, devise: i[3].value }; });
      const factures = Array.from(document.querySelectorAll("#tbl-factures tbody tr")).map(tr => { const i = tr.querySelectorAll("input, select"); return { id: i[0].value, num: i[1].value, contrat_id: i[2].value, client: i[3].value, devise: i[4].value }; });
      const res = await fetch("/api/audit", { method: "POST", body: JSON.stringify({ contrats, factures }) });
      const data = await res.json();
      const box = document.getElementById("audit-out"); box.className = data.ok ? "ok" : "err";
      box.innerText = data.ok ? "✅ " + data.resume : "❌ " + data.erreurs.join(" | ");
    }

    async function runPlanForm() {
      const taches = Array.from(document.querySelectorAll("#tbl-plan tbody tr")).map(tr => { const i = tr.querySelectorAll("input"); return { id: i[0].value, apres: i[1].value }; });
      const res = await fetch("/api/plan", { method: "POST", body: JSON.stringify(taches) });
      const data = await res.json();
      const box = document.getElementById("plan-out"); box.className = data.ok ? "ok" : "err";
      box.innerText = data.ok ? "✅ " + data.resume : "❌ " + data.erreurs.join(" | ");
    }
  </script>
</body>
</html>"""


def _render_ui_html(mode: str = "ai") -> str:
    local_v1 = "http://" + "127.0.0.1" + ":" + "8080" + "/v1"
    viz_cdn = "https://" + "cdn.jsdelivr.net" + "/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"
    return (
        HTML_TEMPLATE
        .replace("__VIZ_CDN__", viz_cdn)
        .replace("__LOCAL_V1__", local_v1)
        .replace("__MODE_LABEL__", mode.upper())
        .replace("__ACT_AI__", "active" if mode == "ai" else "")
        .replace("__ACT_MATH__", "active" if mode == "math" else "")
        .replace("__ACT_APPS__", "active" if mode == "apps" else "")
        .replace("__DISP_AI__", "block" if mode == "ai" else "none")
        .replace("__DISP_MATH__", "block" if mode == "math" else "none")
        .replace("__DISP_APPS__", "block" if mode == "apps" else "none")
    )

def _build_preset_group(name: str):
    sk, sym = StandardSketches.group()
    if name == "z4_add":
        return sk, sym, build_finite_group_model(sk, sym, (0, 1, 2, 3), 0, lambda a, b: (a + b) % 4, lambda a: (-a) % 4)
    if name == "z4_mul":
        return sk, sym, build_finite_group_model(sk, sym, (1, 2, 3, 4), 1, lambda a, b: (a * b) % 5, lambda a: pow(a, -1, 5))
    return sk, sym, build_finite_group_model(
        sk, sym, ((0, 0), (0, 1), (1, 0), (1, 1)), (0, 0),
        lambda a, b: ((a[0] + b[0]) % 2, (a[1] + b[1]) % 2), lambda a: a,
    )

class _AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        mode = "math" if "mode=math" in self.path else ("apps" if "mode=apps" in self.path else "ai")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_render_ui_html(mode).encode("utf-8"))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            if self.path == "/api/list-dirs":
                cwd = Path.cwd()
                candidates = [p.name for p in sorted(cwd.iterdir()) if p.is_dir() and not p.name.startswith(".") and list(p.glob("*.py"))]
                if cwd.parent.exists():
                    for sub in sorted(cwd.parent.iterdir()):
                        if sub.is_dir() and not sub.name.startswith(".") and sub != cwd and list(sub.glob("*.py")):
                            candidates.append(str(sub))
                out = json.dumps({"ok": True, "dirs": candidates or ["isi_sketch"]}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit":
                rep = audit_python_package(body.get("pkg", "isi_sketch"), forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                out = json.dumps({"ok": True, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit-upload":
                rep = audit_uploaded_sources(body.get("pkg_name", "projet"), body.get("files", {}))
                out = json.dumps({"ok": True, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/discover":
                rep = discover_sketch_from_data("Record", body if isinstance(body, list) else [])
                out = json.dumps({"ok": True, "theory_class": rep.theory_class, "discovered_keys": rep.discovered_keys, "discovered_equations": rep.discovered_equations, "logical_axioms": rep.logical_axioms}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/patchwork-align":
                ok = align_agents_via_patchwork(tuple(body.get("entities", [])), body.get("agent1", {}), body.get("agent2", {}), body.get("synonyms", {}))
                reasoner = TrameOpenWorldReasoner(universe=("doc1", "doc2", "doc3_non_traite"), proven_true=("doc1",), proven_false=())
                out = json.dumps({"ok": ok, "unknown": list(reasoner.unknown_elements())}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/ai-extract":
                axioms = [ForAll("inv", "Invoice", And((EqPath(("invoice_contract", "contract_currency"), ("invoice_currency",)), UniqueKey("Invoice", ("invoice_currency",)))))]
                schema, ext_sk = syntaxize_theory(entities=["Contract", "Invoice"], types={"Currency": ("EUR", "USD")}, arrows=[("contract_currency", "Contract", "Currency"), ("invoice_contract", "Invoice", "Contract"), ("invoice_currency", "Invoice", "Currency")], axioms=axioms, max_depth=2)
                llm_fn = make_openai_compat_backend(base_url=body.get("url", "http://" + "127.0.0.1" + ":" + "8080" + "/v1"), model=body.get("model", "qwen2.5-coder-1.5b-instruct"))
                rep = CertifiedKnowledgeExtractor(schema, ext_sk).extract_from_text(body.get("text", ""), llm_fn, max_retries=3)
                if rep.is_valid and rep.model is not None:
                    out = json.dumps({"ok": True, "tables": {str(o.value): list(e) for o, e in rep.model.sets.items()}}, ensure_ascii=False).encode("utf-8")
                else:
                    out = json.dumps({"ok": False, "error_message": rep.error_message}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/sketch-dot":
                sk, _ = getattr(StandardSketches, body.get("preset", "group"))()
                out = json.dumps({"ok": True, "dot": sk.to_dot(include_identities=False), "objects": sorted(str(o.value) for o in sk.objects), "num_arrows": len(sk.arrows), "num_cones": len(sk.cones)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/math-iso":
                _, sym, m1 = _build_preset_group(body.get("g1", "z4_add"))
                _, _, m2 = _build_preset_group(body.get("g2", "z4_mul"))
                iso = find_isomorphism(m1, m2)
                bij = {str(x): str(iso.components[sym["G"]](x)) for x in m1.sets[sym["G"]]} if iso else None
                out = json.dumps({"ok": True, "isomorphic": iso is not None, "bijection": bij}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/math-logic":
                kind = body.get("kind", "alg")
                axs = [ForAll("e", "Emp", EqPath(("manager", "dept"), ("dept",)))]
                if kind in ("alg", "geom"):
                    axs.append(UniqueKey("Emp", ("email",)))
                if kind == "geom":
                    axs.append(SurjectiveCover("Dept", ("dept",)))
                _, ext = syntaxize_theory(["Emp", "Dept"], {"Str": ("a@x.fr",)}, [("email", "Emp", "Str"), ("dept", "Emp", "Dept"), ("manager", "Emp", "Emp")], axs, max_depth=2)
                A, B = Object("A"), Object("B")
                g2 = CompositiveGraph({A, B}, {identity(A), identity(B), Arrow(A, "f", B)})
                out = json.dumps({"ok": True, "theory_class": classify_theory(axs), "formulas": semantize_sketch(ext), "tensor_sq": len(tensor_square(g2, g2).arrows), "tensor_full": len(tensor_full(g2, g2).arrows), "tensor_cart": len(tensor_cartesian(g2, g2).arrows)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/merge-csv":
                out = json.dumps({"ok": True, **fusionner_textes_csv(body.get("texte_a", ""), body.get("texte_b", ""), body.get("colonne_cle", "email"))}, ensure_ascii=False).encode("utf-8")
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
