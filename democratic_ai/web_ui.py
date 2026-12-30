from __future__ import annotations
from dataclasses import asdict
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import webbrowser

from .agent_orchestrator import FeatureOrchestrator, apply_feature_files, InteractiveConeClarifier, PatchworkWebSynthesizer, SketchGuidedCoder, WebMemoryStore, apply_validated_patch, extract_cone_slots_from_text
from .web_researcher import search_and_synthesize_web
from .ai_discovery import TrameOpenWorldReasoner, align_agents_via_patchwork, discover_sketch_from_data
from .apps import auditer_factures, fusionner_textes_csv, verifier_planning
from .code_architect import (
    audit_python_package,
    audit_uploaded_sources,
    build_patch_repair_prompt,
    compare_with_git_head,
    git_commit_push,
    git_rollback_working_tree,
    simulate_patch_on_package,
)
from .library import StandardSketches
from .llm_agent import make_openai_compat_backend
from .llm_setup import download_recommended_gguf, inspect_hardware_and_llm

HTML_ARCHITECT = r"""<!DOCTYPE html>
<html lang="fr" data-theme="auto">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>democratic_ai — Workbench</title>
  <style>
    :root {
      --bg: #f8fafc; --surface: #ffffff; --surface-2: #f1f5f9;
      --text: #0f172a; --muted: #475569; --border: #cbd5e1;
      --primary: #2563eb; --primary-hover: #1d4ed8;
      --ok-bg: #dcfce7; --ok-fg: #166534; --ok-bd: #86efac;
      --err-bg: #fee2e2; --err-fg: #991b1b; --err-bd: #fca5a5;
    }
    @media (prefers-color-scheme: dark) {
      html[data-theme="auto"] {
        --bg: #0b1120; --surface: #1e293b; --surface-2: #0f172a;
        --text: #f1f5f9; --muted: #94a3b8; --border: #334155;
        --primary: #3b82f6; --primary-hover: #60a5fa;
        --ok-bg: #052e16; --ok-fg: #86efac; --ok-bd: #166534;
        --err-bg: #450a0a; --err-fg: #fca5a5; --err-bd: #991b1b;
      }
    }
    html[data-theme="dark"] {
      --bg: #0b1120; --surface: #1e293b; --surface-2: #0f172a;
      --text: #f1f5f9; --muted: #94a3b8; --border: #334155;
      --primary: #3b82f6; --primary-hover: #60a5fa;
      --ok-bg: #052e16; --ok-fg: #86efac; --ok-bd: #166534;
      --err-bg: #450a0a; --err-fg: #fca5a5; --err-bd: #991b1b;
    }
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 1120px; margin: 18px auto; padding: 0 16px; background: var(--bg); color: var(--text); transition: background 0.2s, color 0.2s; }
    header { background: linear-gradient(135deg, #0f172a, #1e40af); color: white; padding: 16px 22px; border-radius: 14px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    header h1 { margin: 0; font-size: 20px; }
    header p { margin: 3px 0 0 0; opacity: 0.85; font-size: 12px; }
    .top-controls { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .top-controls a, .theme-sel { color: white; text-decoration: none; padding: 6px 11px; border-radius: 8px; font-size: 12px; font-weight: 600; background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.25); }
    .theme-sel option { background: #1e293b; color: white; }
    .tabs { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
    .tab-btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 10px 16px; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .tab-btn.active { background: var(--primary); color: white; border-color: var(--primary); }
    .panel { display: none; }
    .panel.active { display: block; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 18px; margin-bottom: 16px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 780px) { .grid2 { grid-template-columns: 1fr; } }
    .step { background: var(--surface-2); border-left: 4px solid var(--primary); padding: 12px 14px; border-radius: 8px; margin-bottom: 12px; }
    .step-title { font-weight: 700; color: var(--primary); margin-bottom: 6px; display: block; font-size: 13px; }
    input[type="text"], select, textarea, input[type="file"] { width: 100%; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; box-sizing: border-box; background: var(--surface); color: var(--text); }
    textarea { font-family: ui-monospace, monospace; }
    .btn { background: var(--primary); color: white; border: none; padding: 9px 15px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn:hover { background: var(--primary-hover); }
    .btn-green { background: #16a34a; color: white; border: none; padding: 9px 15px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-green:disabled { opacity: 0.45; cursor: not-allowed; }
    .btn-red { background: #dc2626; color: white; border: none; padding: 9px 15px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-sec { background: var(--surface-2); color: var(--text); border: 1px solid var(--border); padding: 6px 11px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 12px; }
    .ok { background: var(--ok-bg); border: 1px solid var(--ok-bd); color: var(--ok-fg); padding: 12px; border-radius: 10px; font-weight: 600; margin-top: 10px; font-size: 13px; }
    .err { background: var(--err-bg); border: 1px solid var(--err-bd); color: var(--err-fg); padding: 12px; border-radius: 10px; font-weight: 600; margin-top: 10px; font-size: 13px; }
    .badge { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 600; background: var(--surface-2); border: 1px solid var(--border); margin: 2px; }
  </style>
  <script src="__VIZ_CDN__"></script>
</head>
<body>
  <header>
    <div>
      <h1>democratic_ai — Workbench</h1>
      <p>Architecte Multi-Langage • Garde-fou Git • Orchestrateur Cognitif</p>
    </div>
    <div class="top-controls">
      <span id="header-model-badge" style="background:rgba(255,255,255,0.2);padding:5px 10px;border-radius:8px;font-size:12px;font-weight:600;">LLM : auto</span>
      <select id="theme-select" class="theme-sel" onchange="setTheme(this.value)" title="Thème d'affichage">
        <option value="auto">Thème : Système</option>
        <option value="light">Thème : Clair</option>
        <option value="dark">Thème : Sombre</option>
      </select>
      <a href="/?mode=math">Esquisses SVG</a>
      <a href="/?mode=apps">Outils CSV</a>
    </div>
  </header>

  <div class="card" style="padding:14px 18px;">
    <div class="grid2">
      <div>
        <label style="font-size:12px; font-weight:700;">Projet actif sur disque (Git & Écriture) :</label>
        <div style="display:flex; gap:8px; margin-top:4px;">
          <select id="repo-select" onchange="refreshAll()"></select>
          <button class="btn" onclick="refreshAll()">Actualiser</button>
        </div>
      </div>
      <div>
        <label style="font-size:12px; font-weight:700;">Ou importer un dossier hors espace (audit seul) :</label>
        <input type="file" id="dir-picker" style="margin-top:4px;" webkitdirectory directory multiple onchange="handleFolderUpload(this)">
      </div>
    </div>
    <div id="arch-banner"></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('tab-git', this)">1. Architecture & Garde-fou Git</button>
    <button class="tab-btn" onclick="switchTab('tab-code', this)">2. Studio de Code IA</button>
    <button class="tab-btn" onclick="switchTab('tab-cog', this)">3. Assistants Cognitifs</button>
    <button class="tab-btn" onclick="switchTab('tab-llm', this)">4. Système & LLM Local</button>
  </div>

  <!-- ONGLET 1 : ARCHITECTURE & GARDE-FOU GIT -->
  <div id="tab-git" class="panel active">
    <div class="card" id="git-card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <h3 style="margin:0; font-size:16px;">État Git (<span id="git-branch">main</span>) — Apports vs HEAD</h3>
        <div style="display:flex; gap:8px;">
          <button class="btn-red" onclick="doGitRollback()">Rollback HEAD</button>
          <button class="btn-green" id="btn-push" onclick="doGitPush()">Committer & Pousser</button>
        </div>
      </div>
      <div class="grid2" style="margin-top:12px;">
        <div class="step" style="margin:0;"><span class="step-title">Apports fonctionnels détectés</span><div id="git-apports" style="font-size:12px;"></div></div>
        <div class="step" style="margin:0;"><span class="step-title">Fichiers modifiés</span><div id="git-files" style="font-size:12px;"></div></div>
      </div>
      <input type="text" id="git-msg" style="margin-top:10px;" placeholder="Message de commit (ex: feat: add verified module)">
      <div id="git-action-msg"></div>
      <div id="repair-box" style="display:none; margin-top:10px;" class="err">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span>Prompt de réparation (conserve vos apports) :</span>
          <button class="btn-sec" onclick="copyText('repair-prompt')">Copier</button>
        </div>
        <textarea id="repair-prompt" style="height:95px; font-size:12px;"></textarea>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <h3 style="margin:0; font-size:15px;">Contrat Architectural (à copier dans votre IA)</h3>
          <button class="btn-green" style="padding:5px 10px; font-size:12px;" onclick="copyText('llm-contract')">Copier</button>
        </div>
        <textarea id="llm-contract" style="height:150px; font-size:12px;"></textarea>
      </div>
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <h3 style="margin:0; font-size:15px;">Squelette de Tests (pytest)</h3>
          <button class="btn-sec" onclick="copyText('test-scaffold')">Copier</button>
        </div>
        <textarea id="test-scaffold" style="height:150px; font-size:12px;"></textarea>
      </div>
    </div>

    <div class="card">
      <h3 style="margin-top:0; font-size:15px;">Carte Graphique des Dépendances (SVG)</h3>
      <div id="arch-svg" style="background:var(--surface-2); border:1px solid var(--border); border-radius:10px; padding:12px; overflow:auto; text-align:center;"></div>
    </div>
  </div>

  <!-- ONGLET 2 : STUDIO DE CODE IA -->
  <div id="tab-code" class="panel">
    <div class="card">
      <h3 style="margin-top:0; font-size:16px;">1. Producteur de Code Pas-à-Pas (SketchGuidedCoder)</h3>
      <div class="grid2" style="margin-bottom:8px;">
        <input type="text" id="cog-code-file" value="" oninput="this.dataset.edited='1'" placeholder="Fichier cible (ex: core.py, tet_volume.hpp, lib.rs, math.go, utils.js)">
        <input type="text" id="cog-code-spec" value="Ajouter une fonction pure count_objects(graph) -> int" placeholder="Décrivez la fonctionnalité">
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="btn" onclick="runGuidedStep(false, false)">Générer micro-prompt (LLM externe)</button>
        <button class="btn-green" onclick="runGuidedStep(true, false)">Générer 1 étape (LLM local)</button>
        <button class="btn-sec" onclick="runGuidedStep(true, true)">Pipeline complet (Interfaces → Code → Tests)</button>
        <button class="btn" style="background:#7c3aed;" onclick="runBuildFeature()">Module + Tests & Mémoriser (MES)</button>
        <button class="btn-green" id="btn-write-feature" disabled onclick="runWriteFeature()">Écrire Module + Tests sur disque</button>
      </div>
      <textarea id="cog-code-out" style="height:130px; font-size:12px; margin-top:10px; display:none;"></textarea>
    </div>

    <div class="card">
      <h3 style="margin-top:0; font-size:16px;">2. Simulateur de Patch (vérifier un code externe avant écriture)</h3>
      <div class="grid2" style="margin-bottom:8px;">
        <div style="display:flex; gap:8px;">
          <input type="file" id="sim-file-picker" accept=".py,.c,.h,.cpp,.hpp,.js,.ts,.tsx,.rs,.go,.java" onchange="pickSimFile(this)">
          <select id="sim-file" style="max-width:170px;"><option value="core.py">core.py</option></select>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn" onclick="runSimulatePatch()">Vérifier l'architecture</button>
          <button class="btn-green" id="btn-apply-patch" disabled onclick="runApplyPatch()">Appliquer sur disque</button>
        </div>
      </div>
      <textarea id="sim-code" style="height:105px; font-size:12px;" placeholder="Collez ici le code proposé par ChatGPT, Claude ou Qwen..."></textarea>
      <div id="sim-out"></div>
      <div id="sim-repair-box" style="display:none; margin-top:10px;" class="err">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <span>Prompt d'aiguillage pour corriger le LLM :</span>
          <button class="btn-sec" onclick="copyText('sim-repair-prompt')">Copier</button>
        </div>
        <textarea id="sim-repair-prompt" style="height:105px; font-size:12px;"></textarea>
      </div>
    </div>
  </div>

  <!-- ONGLET 3 : ASSISTANTS COGNITIFS -->
  <div id="tab-cog" class="panel">
    <div class="grid2">
      <div class="card">
        <h3 style="margin-top:0; font-size:16px;">1. Clarificateur en Langage Naturel (Cône Projectif)</h3>
        <p style="font-size:12px; color:var(--muted);">Décrivez votre besoin en français : l'agent extrait ce qui est connu et pose uniquement la question manquante.</p>
        <textarea id="cog-clar-text" style="height:75px; font-size:13px;" placeholder="Ex: Je veux ajouter une fonction de tri en Python"></textarea>
        <div style="display:flex; gap:8px; margin-top:8px;">
          <button class="btn" onclick="runClarifyNL()">Analyser la demande</button>
          <button class="btn-sec" onclick="clarKnown={}; document.getElementById('cog-clar-out').innerHTML='';">Réinitialiser</button>
        </div>
        <div id="cog-clar-out" style="font-size:12px; margin-top:8px;"></div>
      </div>
      <div class="card">
        <h3 style="margin-top:0; font-size:16px;">2. Recherche Web & Synthèse Patchwork</h3>
        <p style="font-size:12px; color:var(--muted);">Interroge le web, extrait les faits via votre LLM local et isole consensus vs contradictions.</p>
        <input type="text" id="cog-web-query" value="Python 3.14 release features" placeholder="Votre recherche internet...">
        <button class="btn-green" style="margin-top:8px;" onclick="runWebSearch()">Rechercher & Synthétiser (Patchwork)</button>
        <div id="cog-syn-out" style="font-size:12px; margin-top:8px;"></div>
      </div>
    </div>
    <div class="card">
      <h3 style="margin-top:0; font-size:16px;">3. Mémoire Évolutive Hiérarchique Persistante (MES — A. Ehresmann)</h3>
      <p style="font-size:12px; color:var(--muted);">Sauvegardée automatiquement dans <code>.democratic_ai_memory.json</code> : consolide les motifs en concepts-colimites et rappelle les analogies.</p>
      <div class="grid2" style="margin-bottom:8px;">
        <input type="text" id="mes-concept" value="ValidationDonnees" placeholder="Nom du concept-colimite">
        <input type="text" id="mes-pattern" value="SchemaStrictCQL" placeholder="Nom du pattern">
      </div>
      <div style="display:flex; gap:8px;">
        <input type="text" id="mes-nodes" value="RelationalSchema, CategoricalGuardrail" placeholder="Objets liés (séparés par virgule)">
        <button class="btn" onclick="runMesMemory()">Consolider & Rappeler</button>
      </div>
      <div id="mes-out" style="font-size:12px; margin-top:8px;"></div>
    </div>
  </div>

  <!-- ONGLET 4 : SYSTÈME & LLM LOCAL -->
  <div id="tab-llm" class="panel">
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <h3 style="margin:0; font-size:16px;">Diagnostic Matériel & Serveur LLM Local</h3>
        <button class="btn-sec" onclick="checkHardwareLlm()">Actualiser</button>
      </div>
      <div id="hw-info" style="font-size:13px; margin-top:12px;">Analyse en cours...</div>
      <div style="margin-top:10px; display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
        <label style="font-size:12px; font-weight:700;">Modèle actif pour l'UI :</label>
        <select id="active-llm-model" onchange="document.getElementById('header-model-badge').innerText = 'LLM : ' + this.value" style="max-width:340px;"><option value="qwen2.5-coder-1.5b-instruct">qwen2.5-coder-1.5b-instruct</option></select>
      </div>
      <div id="hw-install-box" style="display:none; margin-top:12px;" class="step">
        <span class="step-title">Commandes d'installation adaptées à votre PC :</span>
        <textarea id="hw-cmds" style="height:85px; font-size:12px;"></textarea>
        <button class="btn" style="margin-top:8px;" onclick="triggerGgufDownload()">Télécharger le modèle GGUF recommandé</button>
        <div id="hw-dl-msg" style="font-size:13px; margin-top:6px;"></div>
      </div>
    </div>
  </div>

  <script>
    function setTheme(t) {
      document.documentElement.setAttribute("data-theme", t);
      localStorage.setItem("dai_theme", t);
      const sel = document.getElementById("theme-select");
      if (sel) sel.value = t;
    }
    setTheme(localStorage.getItem("dai_theme") || "auto");

    function switchTab(id, btn) {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
      document.getElementById(id).classList.add("active");
      btn.classList.add("active");
    }

    function copyText(id) {
      const el = document.getElementById(id);
      el.select();
      navigator.clipboard.writeText(el.value);
    }

    async function renderAll(archData, gitData) {
      const banner = document.getElementById("arch-banner");
      if (!archData.ok) { banner.className = "err"; banner.innerText = "❌ " + archData.error; return; }
      banner.className = archData.is_valid ? "ok" : "err";
      banner.innerHTML = archData.is_valid
        ? `📁 Dossier actif : <strong>${archData.package_name}</strong> — ✅ Architecture saine : <strong>${archData.modules.length} modules</strong>, <strong>${archData.imports.length} dépendances</strong>, 0 cycle.`
        : `❌ Rupture dans <strong>${archData.package_name}</strong> : ${[...archData.layer_violations, ...archData.cycles.map(c => "Cycle: " + c.join(" -> "))].join(" | ")}`;

      document.getElementById("llm-contract").value = archData.llm_prompt || "";
      document.getElementById("test-scaffold").value = archData.test_scaffold || "";
      const rawMods = archData.modules || [];
      const defaultFile = archData.default_file || "new_module.py";
      const isCppProj = /\.(cpp|hpp|c|h)$/i.test(defaultFile);
      const cogInp = document.getElementById("cog-code-file");
      if (cogInp && !cogInp.dataset.edited) {
        cogInp.value = defaultFile;
        const specInp = document.getElementById("cog-code-spec");
        if (specInp && !specInp.dataset.edited) {
          specInp.value = isCppProj
            ? "Ajouter une fonction pure C++17 dans un header (#pragma once)"
            : "Ajouter une fonction pure count_objects(graph) -> int";
        }
      }
      const simFiles = (archData.file_list && archData.file_list.length) ? archData.file_list : rawMods.map(m => /\.[a-z0-9]+$/i.test(m) ? m : `${m}.py`);
      if (simFiles.length) {
        const simSel = document.getElementById("sim-file");
        const cur = simSel.value;
        simSel.innerHTML = simFiles.map(fn => `<option value="${fn}">${fn}</option>`).join("");
        if (Array.from(simSel.options).some(o => o.value === cur)) simSel.value = cur;
      }

      if (window.Viz && archData.dot) {
        const viz = await Viz.instance();
        const box = document.getElementById("arch-svg");
        box.innerHTML = "";
        box.appendChild(viz.renderSVGElement(archData.dot));
      }

      const gitCard = document.getElementById("git-card");
      if (gitData && gitData.is_git_repo) {
        gitCard.style.display = "block";
        document.getElementById("git-branch").innerText = gitData.branch;
        document.getElementById("git-files").innerHTML = gitData.modified_files.length
          ? gitData.modified_files.map(f => `<span class="badge">${f}</span>`).join(" ")
          : "Copie de travail propre.";
        const apports = Object.entries(gitData.added_apis || {});
        document.getElementById("git-apports").innerHTML = apports.length
          ? apports.map(([m, syms]) => `<div><strong>${m}</strong> : + ${syms.join(", ")}</div>`).join("")
          : "Aucun nouvel élément depuis HEAD.";
        document.getElementById("btn-push").disabled = !gitData.is_safe_to_push;
        const rBox = document.getElementById("repair-box");
        if (!gitData.is_safe_to_push && gitData.repair_prompt) {
          rBox.style.display = "block"; document.getElementById("btn-apply-patch").disabled = true;
          document.getElementById("repair-prompt").value = gitData.repair_prompt;
        } else {
          rBox.style.display = "none";
        }
      } else {
        gitCard.style.display = "none";
      }
    }

    async function refreshAll() {
      const cInp = document.getElementById("cog-code-file"); if (cInp) delete cInp.dataset.edited;
      const sInp = document.getElementById("cog-code-spec"); if (sInp) delete sInp.dataset.edited;
      const repo = document.getElementById("repo-select").value || ".";
      const [archRes, gitRes] = await Promise.all([
        fetch("/api/code-audit", { method: "POST", body: JSON.stringify({ pkg: repo }) }),
        fetch("/api/git-diff", { method: "POST", body: JSON.stringify({ repo }) })
      ]);
      renderAll(await archRes.json(), await gitRes.json());
    }

    async function handleFolderUpload(input) {
      const cInp = document.getElementById("cog-code-file"); if (cInp) delete cInp.dataset.edited;
      const sInp = document.getElementById("cog-code-spec"); if (sInp) delete sInp.dataset.edited;
      const files = Array.from(input.files || []).filter(f => /\.(py|c|h|cpp|cc|hpp|js|jsx|ts|tsx|rs|go|java)$/i.test(f.name) && !f.webkitRelativePath.includes(".venv"));
      if (!files.length) return;
      const pkgName = files[0].webkitRelativePath.split("/")[0] || "projet";
      const filesMap = {};
      for (const f of files) {
        const rel = f.webkitRelativePath;
        if (!rel.includes("/tests/") && !rel.includes("/build/") && !rel.includes("/__pycache__/")) filesMap[rel] = await f.text();
      }
      const res = await fetch("/api/code-audit-upload", { method: "POST", body: JSON.stringify({ pkg_name: pkgName, files: filesMap }) });
      renderAll(await res.json(), null);
    }

    async function pickSimFile(input) {
      const f = input.files && input.files[0];
      if (!f) return;
      const sel = document.getElementById("sim-file");
      if (!Array.from(sel.options).some(o => o.value === f.name)) {
        const opt = document.createElement("option"); opt.value = f.name; opt.textContent = f.name; sel.appendChild(opt);
      }
      sel.value = f.name;
      document.getElementById("sim-code").value = await f.text();
    }

    async function runSimulatePatch() {
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/simulate-patch", { method: "POST", body: JSON.stringify({ repo, filename: document.getElementById("sim-file").value, code: document.getElementById("sim-code").value }) });
      const data = await res.json();
      const box = document.getElementById("sim-out");
      const rBox = document.getElementById("sim-repair-box");
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + data.error; return; }
      box.className = data.is_valid ? "ok" : "err";
      if (data.is_valid) {
        box.innerHTML = `✅ Code compatible avec l'architecture (${data.modules.length} modules, 0 cycle) !`; document.getElementById("btn-apply-patch").disabled = false;
        rBox.style.display = "none";
      } else {
        box.innerHTML = `❌ Rejeté : ${[...data.layer_violations, ...data.cycles.map(c => "Cycle: " + c.join(" -> "))].join(" | ")}`;
        rBox.style.display = "block";
        document.getElementById("sim-repair-prompt").value = data.repair_prompt || "";
      }
    }

    async function runApplyPatch() {
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/apply-patch", { method: "POST", body: JSON.stringify({ repo, target_file: document.getElementById("sim-file").value, code: document.getElementById("sim-code").value }) });
      const d = await res.json();
      const box = document.getElementById("sim-out"); box.className = d.ok ? "ok" : "err"; box.innerText = d.ok ? "✅ " + d.message : "❌ " + d.error;
      refreshAll();
    }

    async function runMesMemory() {
      const nodes = document.getElementById("mes-nodes").value.split(",").map(s => s.trim()).filter(Boolean);
      const res = await fetch("/api/mes-memory", { method: "POST", body: JSON.stringify({ concept: document.getElementById("mes-concept").value, pattern: document.getElementById("mes-pattern").value, nodes }) });
      const d = await res.json();
      document.getElementById("mes-out").innerHTML = `<div class="ok">✅ État K_${d.time_step} — Concept <strong>${d.concept}</strong> (niveau ${d.level}, ${d.total_patterns} pattern(s)). Analogies trouvées : <strong>${d.analogous_patterns.join(", ") || "aucune encore"}</strong></div>`;
    }

    let clarKnown = {};
    async function runClarifyNL() {
      const box = document.getElementById("cog-clar-out");
      box.innerText = "⏳ Extraction des projections connues...";
      const res = await fetch("/api/clarify", { method: "POST", body: JSON.stringify({ user_text: document.getElementById("cog-clar-text").value, known: clarKnown }) });
      const d = await res.json();
      if (d.known) clarKnown = d.known;
      box.innerHTML = d.is_complete
        ? `<div class="ok"><pre style="margin:0;">${d.compiled_brief}</pre></div>`
        : `<div class="step"><strong>Connu :</strong> ${JSON.stringify(clarKnown)}<br><strong>Question minimale :</strong> ${d.next_question}</div>`;
    }

    async function runWebSearch() {
      const box = document.getElementById("cog-syn-out");
      box.innerText = "⏳ Recherche web et alignement Patchwork en cours...";
      const res = await fetch("/api/web-search", { method: "POST", body: JSON.stringify({ query: document.getElementById("cog-web-query").value }) });
      const d = await res.json();
      box.innerHTML = d.ok ? `<pre style="white-space:pre-wrap;">${d.context}</pre>` : `<div class="err">❌ ${d.error}</div>`;
    }

    async function runSynthesize() {
      const res = await fetch("/api/synthesize", { method: "POST", body: JSON.stringify({ sources: JSON.parse(document.getElementById("cog-syn-json").value) }) });
      const d = await res.json();
      document.getElementById("cog-syn-out").innerHTML = `<pre style="white-space:pre-wrap;">${d.context}</pre>`;
    }

    async function runWriteFeature() {
      if (!window._lastFeatureFiles) return;
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/apply-feature", { method: "POST", body: JSON.stringify({ repo, files: window._lastFeatureFiles }) });
      const d = await res.json();
      const box = document.getElementById("cog-code-out");
      box.value = d.ok ? "✅ Fichiers écrits sur disque :\n" + d.written.join("\n") : "❌ " + d.error;
      refreshAll();
    }

    async function runBuildFeature() {
      window._lastFeatureFiles = null;
      document.getElementById("btn-write-feature").disabled = true;
      const box = document.getElementById("cog-code-out");
      box.style.display = "block"; box.value = "⏳ Génération multi-fichiers (Module + Tests) et consolidation MES...";
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/build-feature", { method: "POST", body: JSON.stringify({ repo, target_file: document.getElementById("cog-code-file").value, spec: document.getElementById("cog-code-spec").value, model: document.getElementById("active-llm-model").value }) });
      const d = await res.json();
      if (!d.ok || !d.is_valid) { box.value = "❌ " + (d.diagnostic || d.error); return; }
      const filesTxt = Object.entries(d.files || {}).map(([k, v]) => `=== ${k} ===\n${v}`).join("\n\n");
      const mUsed = document.getElementById("active-llm-model").value;
      window._lastFeatureFiles = d.files;
      document.getElementById("btn-write-feature").disabled = false;
      box.value = `✅ [${mUsed}] ${d.diagnostic} (Concept MES : ${d.memory.concept}, niveau ${d.memory.level})\n\n${filesTxt}`;
    }

    async function runGuidedStep(useLlm, fullPipeline) {
      const box = document.getElementById("cog-code-out");
      box.style.display = "block"; box.value = "⏳ Génération et vérification catégorique en cours...";
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/guided-step", { method: "POST", body: JSON.stringify({ repo, target_file: document.getElementById("cog-code-file").value, spec: document.getElementById("cog-code-spec").value, use_llm: useLlm, full_pipeline: fullPipeline, model: document.getElementById("active-llm-model").value }) });
      const d = await res.json();
      if (!d.ok) { box.value = "❌ " + d.error; return; }
      if (d.mode === "prompt") { box.value = d.prompt; return; }
      if (d.mode === "pipeline") {
        box.value = d.steps.map(s => `${s.is_valid ? "✅" : "❌"} [${s.step_name} -> ${s.target_file}]\n${s.code || s.diagnostic}`).join("\n\n");
        return;
      }
      box.value = d.is_valid ? "✅ Code validé :\n" + d.code : "❌ Rejeté :\n" + (d.diagnostic || d.error);
    }

    async function checkHardwareLlm() {
      const res = await fetch("/api/hw-llm", { method: "POST", body: "{}" });
      const data = await res.json();
      const badge = data.active_server_url ? `<span class="badge" style="background:var(--ok-bg);color:var(--ok-fg);">Serveur actif : ${data.active_server_url}</span>` : `<span class="badge" style="background:var(--err-bg);color:var(--err-fg);">Aucun serveur actif</span>`;
      const loaded = (data.loaded_models && data.loaded_models.length) ? `<br><strong>Modèles exposés par le serveur :</strong> <span style="color:var(--ok-fg); font-weight:700;">${data.loaded_models.join(", ")}</span>` : "";
      const ggufs = (data.local_gguf_files && data.local_gguf_files.length) ? `<br><strong>Fichiers .gguf sur disque :</strong> ${data.local_gguf_files.join(", ")}` : "";
      document.getElementById("hw-info").innerHTML = `${badge} <strong>${data.ram_gb} Go RAM</strong> | <strong>${data.cpu_cores} threads (${data.recommended_threads || 4} P-cores optimaux)</strong> | <strong>${data.gpu_backend}</strong>${loaded}<br><strong>Recommandation :</strong> ${data.recommended_model_name}${ggufs}`;
      if (data.loaded_models && data.loaded_models.length) {
        const sel = document.getElementById("active-llm-model");
        sel.innerHTML = data.loaded_models.map(m => `<option value="${m}">${m}</option>`).join(""); document.getElementById("header-model-badge").innerText = "LLM : " + sel.value;
      }
      document.getElementById("hw-install-box").style.display = "block";
      document.getElementById("hw-cmds").value = (data.install_commands || []).join("\n");
    }

    async function triggerGgufDownload() {
      const msg = document.getElementById("hw-dl-msg");
      msg.innerText = "⏳ Téléchargement en cours depuis Hugging Face...";
      const res = await fetch("/api/hw-download", { method: "POST", body: "{}" });
      const data = await res.json();
      msg.innerText = data.ok ? "✅ Téléchargé : " + data.path : "❌ " + data.error;
      checkHardwareLlm();
    }

    async function doGitRollback() {
      if (!confirm("Annuler les modifications locales et revenir à HEAD ?")) return;
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/git-rollback", { method: "POST", body: JSON.stringify({ repo }) });
      const data = await res.json();
      const box = document.getElementById("git-action-msg"); box.className = data.ok ? "ok" : "err"; box.innerText = data.ok ? "✅ " + data.message : "❌ " + data.error;
      refreshAll();
    }

    async function doGitPush() {
      const repo = document.getElementById("repo-select").value || ".";
      const msg = document.getElementById("git-msg").value.trim() || "feat: verified architectural update";
      const res = await fetch("/api/git-push", { method: "POST", body: JSON.stringify({ repo, message: msg }) });
      const data = await res.json();
      const box = document.getElementById("git-action-msg"); box.className = data.ok ? "ok" : "err"; box.innerText = data.ok ? "✅ " + data.message : "❌ " + data.error;
      refreshAll();
    }

    window.addEventListener("DOMContentLoaded", async () => {
      const res = await fetch("/api/list-dirs", { method: "POST", body: "{}" });
      const data = await res.json();
      if (data.dirs && data.dirs.length) {
        document.getElementById("repo-select").innerHTML = data.dirs.map(d => `<option value="${d}">${d}</option>`).join("");
      }
      refreshAll();
      checkHardwareLlm();
    });
  </script>
</body>
</html>"""


HTML_SECONDARY = r"""<!DOCTYPE html>
<html lang="fr" data-theme="auto">
<head>
  <meta charset="utf-8">
  <title>democratic_ai — Outils Complémentaires</title>
  <style>
    :root { --bg: #f8fafc; --surface: #ffffff; --text: #0f172a; --border: #cbd5e1; --primary: #2563eb; }
    @media (prefers-color-scheme: dark) { html[data-theme="auto"] { --bg: #0b1120; --surface: #1e293b; --text: #f1f5f9; --border: #334155; --primary: #3b82f6; } }
    html[data-theme="dark"] { --bg: #0b1120; --surface: #1e293b; --text: #f1f5f9; --border: #334155; --primary: #3b82f6; }
    body { font-family: system-ui, sans-serif; max-width: 980px; margin: 20px auto; padding: 0 16px; background: var(--bg); color: var(--text); }
    header { background: linear-gradient(135deg, #0f172a, #1e40af); color: white; padding: 16px 22px; border-radius: 14px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; }
    header a { color: white; text-decoration: none; padding: 6px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; background: rgba(255,255,255,0.16); margin-left: 6px; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 16px; }
    .btn { background: var(--primary); color: white; border: none; padding: 9px 15px; border-radius: 8px; font-weight: 600; cursor: pointer; }
    select, textarea { width: 100%; padding: 8px; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 10px; box-sizing: border-box; background: var(--surface); color: var(--text); }
  </style>
  <script src="__VIZ_CDN__"></script>
</head>
<body>
  <header>
    <h1 style="margin:0; font-size:19px;">democratic_ai — __TITLE__</h1>
    <div><a href="/?mode=architect">Retour Workbench</a></div>
  </header>
  <div class="card" style="display:__DISP_MATH__">
    <h2>Explorateur SVG des Esquisses Standard</h2>
    <select id="viz-preset"><option value="group">Groupe (G, m, inv, e)</option><option value="category">Catégorie (Ob, Ar, dom, cod, comp)</option><option value="ring">Anneau (R, add, mul, neg, 0, 1)</option></select>
    <button class="btn" onclick="loadViz()">Afficher SVG</button>
    <div id="viz-box" style="margin-top:14px; text-align:center; overflow:auto;"></div>
  </div>
  <div class="card" style="display:__DISP_APPS__">
    <h2>Fusion rapide de deux CSV</h2>
    <textarea id="csv-a" style="height:70px;">email;nom;tel\nalice@test.fr;Alice;0601020304</textarea>
    <textarea id="csv-b" style="height:70px;">email;ville\nalice@test.fr;Paris\nbob@test.fr;Lyon</textarea>
    <button class="btn" onclick="mergeCsv()">Fusionner sur email</button>
    <pre id="csv-out"></pre>
  </div>
  <script>
    document.documentElement.setAttribute("data-theme", localStorage.getItem("dai_theme") || "auto");
    async function loadViz() {
      const res = await fetch("/api/sketch-dot", { method: "POST", body: JSON.stringify({ preset: document.getElementById("viz-preset").value }) });
      const data = await res.json();
      const viz = await Viz.instance();
      const box = document.getElementById("viz-box"); box.innerHTML = ""; box.appendChild(viz.renderSVGElement(data.dot));
    }
    async function mergeCsv() {
      const res = await fetch("/api/merge-csv", { method: "POST", body: JSON.stringify({ texte_a: document.getElementById("csv-a").value, texte_b: document.getElementById("csv-b").value, colonne_cle: "email" }) });
      const data = await res.json();
      document.getElementById("csv-out").innerText = data.csv_text;
    }
  </script>
</body>
</html>"""

def _render_page(mode: str) -> str:
    viz_cdn = "https://" + "cdn.jsdelivr.net" + "/npm/@viz-js/viz@3.4.0/lib/viz-standalone.js"
    if mode in ("math", "apps"):
        return (
            HTML_SECONDARY
            .replace("__VIZ_CDN__", viz_cdn)
            .replace("__TITLE__", "Esquisses SVG" if mode == "math" else "Outils CSV")
            .replace("__DISP_MATH__", "block" if mode == "math" else "none")
            .replace("__DISP_APPS__", "block" if mode == "apps" else "none")
        )
    return HTML_ARCHITECT.replace("__VIZ_CDN__", viz_cdn)

_WEB_MES = WebMemoryStore()

class _AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        mode = "math" if "mode=math" in self.path else ("apps" if "mode=apps" in self.path else "architect")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_render_page(mode).encode("utf-8"))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        default_v1 = "http://" + "127.0.0.1" + ":" + "8080" + "/v1"
        try:
            if self.path == "/api/apply-feature":
                paths = apply_feature_files(body.get("repo", "."), body.get("files", {}))
                out = json.dumps({"ok": True, "written": paths}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/build-feature":
                repo = body.get("repo", ".")
                tfile = body.get("target_file", "new_feature.py")
                spec = body.get("spec", "")
                fname = Path(tfile).stem
                llm_fn = make_openai_compat_backend(base_url=body.get("url", default_v1), model=body.get("model"), json_mode=False)
                delivery = FeatureOrchestrator(repo).build_and_memorize(fname, tfile, spec, llm_fn)
                out = json.dumps({"ok": True, "is_valid": delivery.is_valid, "files": delivery.files_generated, "memory": delivery.memory_record, "diagnostic": delivery.diagnostic}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/apply-patch":
                msg = apply_validated_patch(body.get("repo", "."), body.get("target_file", "core.py"), body.get("code", ""))
                out = json.dumps({"ok": True, "message": msg}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/mes-memory":
                res = _WEB_MES.record_and_recall(body.get("concept", "Concept"), body.get("pattern", "Pattern1"), body.get("nodes", []))
                out = json.dumps({"ok": True, **res}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/clarify":
                projs = body.get("projections") or {"langage": "Quel langage cible ?", "module": "Dans quel fichier ?", "objectif": "Quel est l'objectif précis ?"}
                clar = InteractiveConeClarifier(projs)
                if body.get("user_text", "").strip():
                    llm_fn = make_openai_compat_backend(base_url=body.get("url", default_v1), model=body.get("model"), json_mode=True)
                    step = extract_cone_slots_from_text(clar, body["user_text"], llm_fn, body.get("known", {}))
                else:
                    step = clar.evaluate(body.get("known", {}))
                out = json.dumps({"ok": True, "is_complete": step.is_complete, "known": step.known_slots, "missing": list(step.missing_slots), "next_question": step.next_question, "compiled_brief": step.compiled_brief}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/web-search":
                llm_fn = make_openai_compat_backend(base_url=body.get("url", default_v1), model=body.get("model"), json_mode=False)
                rep = search_and_synthesize_web(body.get("query", ""), llm_fn)
                out = json.dumps({"ok": True, "context": rep.compact_llm_context, "conflicts": len(rep.conflicts)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/synthesize":
                raw = {k: [tuple(t) for t in v] for k, v in body.get("sources", {}).items()}
                rep = PatchworkWebSynthesizer().synthesize(raw)
                out = json.dumps({"ok": True, "context": rep.compact_llm_context, "conflicts_count": len(rep.conflicts)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/guided-step":
                repo = body.get("repo", ".")
                tfile = body.get("target_file", "core.py")
                spec = body.get("spec", "")
                if not body.get("use_llm", False):
                    arch = audit_python_package(repo)
                    prompt = f"{arch.to_llm_context_prompt()}\n\nÉtape : {body.get('step_name', 'Implémentation')} -> `{tfile}`\nConsigne : {spec}"
                    out = json.dumps({"ok": True, "mode": "prompt", "prompt": prompt}, ensure_ascii=False).encode("utf-8")
                else:
                    llm_fn = make_openai_compat_backend(base_url=body.get("url", default_v1), model=body.get("model"), json_mode=False)
                    if body.get("full_pipeline", False):
                        steps = SketchGuidedCoder(repo).run_full_pipeline(tfile, spec, llm_fn)
                        out = json.dumps({"ok": True, "mode": "pipeline", "steps": [asdict(s) for s in steps]}, ensure_ascii=False).encode("utf-8")
                    else:
                        res = SketchGuidedCoder(repo).run_step(body.get("step_name", "Implémentation"), tfile, spec, llm_fn)
                        out = json.dumps({"ok": True, "mode": "exec", "is_valid": res.is_valid, "code": res.code, "diagnostic": res.diagnostic}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/hw-llm":
                out = json.dumps({"ok": True, **asdict(inspect_hardware_and_llm())}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/hw-download":
                out = json.dumps({"ok": True, "path": download_recommended_gguf("models")}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/list-dirs":
                cwd = Path.cwd()
                candidates = ["."]
                if cwd.parent.exists():
                    for sub in sorted(cwd.parent.iterdir()):
                        if sub.is_dir() and not sub.name.startswith(".") and sub != cwd and any(p.suffix in {".py", ".cpp", ".c", ".ts", ".js", ".rs", ".go", ".java"} for p in sub.rglob("*")):
                            candidates.append(str(sub))
                out = json.dumps({"ok": True, "dirs": candidates}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit":
                pkg_dir = Path(body.get("pkg", "."))
                ignore_d = {"build", ".git", ".venv", "__pycache__", "target", "node_modules", "thirdp"}
                all_src = [f for f in pkg_dir.rglob("*") if f.is_file() and not (set(f.parts) & ignore_d)] if pkg_dir.is_dir() else []
                py_files = [f for f in all_src if f.suffix.lower() == ".py"]
                other_files = [f for f in all_src if f.suffix.lower() in {".c", ".h", ".cpp", ".cc", ".hpp", ".rs", ".go", ".ts", ".js"}]
                if pkg_dir.is_dir() and len(other_files) > len(py_files):
                    src_map = {str(f.relative_to(pkg_dir)): f.read_text(encoding="utf-8", errors="ignore") for f in pkg_dir.rglob("*") if f.is_file() and f.suffix.lower() in {".c", ".h", ".cpp", ".cc", ".hpp", ".rs", ".go", ".ts", ".js"} and not (set(f.parts) & {"build", ".git", "target", "node_modules"})}
                    rep = audit_uploaded_sources(pkg_dir.resolve().name, src_map)
                else:
                    rep = audit_python_package(str(pkg_dir), forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                real_files = sorted(str(f.relative_to(pkg_dir)) for f in (other_files if len(other_files) > len(py_files) else py_files))
                exts = [Path(rf).suffix.lower() for rf in real_files]
                n_py, n_cpp, n_rs, n_go = exts.count(".py"), sum(e in {".cpp", ".cc", ".hpp", ".c", ".h"} for e in exts), exts.count(".rs"), exts.count(".go")
                def_f = "new_module.hpp" if n_cpp > n_py else ("lib.rs" if n_rs > n_py else ("helper.go" if n_go > n_py else "new_module.py"))
                out = json.dumps({"ok": True, "file_list": real_files, "default_file": def_f, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit-upload":
                fmap = body.get("files", {})
                rep = audit_uploaded_sources(body.get("pkg_name", "projet"), fmap)
                real_files = sorted(fmap.keys())
                exts = [Path(rf).suffix.lower() for rf in real_files]
                def_f = "new_module.hpp" if any(e in {".cpp", ".cc", ".hpp", ".c", ".h"} for e in exts) else ("lib.rs" if ".rs" in exts else ("helper.go" if ".go" in exts else "new_module.py"))
                out = json.dumps({"ok": True, "file_list": real_files, "default_file": def_f, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/simulate-patch":
                fname, pcode = body.get("filename", "module.py"), body.get("code", "")
                rep = simulate_patch_on_package(body.get("repo", "."), fname, pcode, forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                out = json.dumps({"ok": True, "is_valid": rep.is_valid, "modules": rep.modules, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "repair_prompt": build_patch_repair_prompt(rep, fname, pcode)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-diff":
                diff = compare_with_git_head(body.get("repo", "."), forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                out = json.dumps({"ok": True, **asdict(diff)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-rollback":
                out = json.dumps({"ok": True, "message": git_rollback_working_tree(body.get("repo", "."))}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-push":
                out = json.dumps({"ok": True, "message": git_commit_push(body.get("repo", "."), body.get("message", "feat: verified update"))}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/sketch-dot":
                sk, _ = getattr(StandardSketches, body.get("preset", "group"))()
                out = json.dumps({"ok": True, "dot": sk.to_dot(include_identities=False)}, ensure_ascii=False).encode("utf-8")
            else:
                out = json.dumps({"ok": True, **fusionner_textes_csv(body.get("texte_a", ""), body.get("texte_b", ""), body.get("colonne_cle", "email"))}, ensure_ascii=False).encode("utf-8")
        except Exception as exc:
            out = json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(out)

def launch_web_ui(port: int = 8500, mode: str = "architect", open_browser: bool = True) -> None:
    server = HTTPServer(("127.0.0.1", port), _AppHandler)
    url = f"http://127.0.0.1:{port}/?mode={mode}"
    print(f"Interface Web democratic_ai ({mode}) démarrée sur {url} (Ctrl+C pour quitter)")
    if open_browser:
        webbrowser.open(url)
    server.serve_forever()
