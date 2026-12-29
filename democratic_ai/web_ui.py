from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import webbrowser

from .agent_orchestrator import InteractiveConeClarifier, PatchworkWebSynthesizer, SketchGuidedCoder
from .ai_discovery import TrameOpenWorldReasoner, align_agents_via_patchwork, discover_sketch_from_data
from .apps import auditer_factures, fusionner_textes_csv, verifier_planning
from .code_architect import (
    audit_python_package,
    audit_uploaded_sources,
    build_code_architecture_schema,
    compare_with_git_head,
    git_commit_push,
    git_rollback_working_tree,
    build_patch_repair_prompt,
    simulate_patch_on_package,
)
from dataclasses import asdict
from .library import StandardSketches
from .llm_setup import download_recommended_gguf, inspect_hardware_and_llm
from .llm_agent import CertifiedKnowledgeExtractor, make_openai_compat_backend
from .logic import And, EqPath, ForAll, UniqueKey, syntaxize_theory

HTML_ARCHITECT = r"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>democratic_ai — Architecte Code & Garde-fou Git</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 1080px; margin: 20px auto; padding: 0 18px; background: #f1f5f9; color: #1e293b; }
    header { background: linear-gradient(135deg, #0f172a, #1d4ed8); color: white; padding: 18px 24px; border-radius: 14px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    header h1 { margin: 0 0 4px 0; font-size: 21px; }
    header p { margin: 0; opacity: 0.9; font-size: 13px; }
    .nav-links a { color: white; text-decoration: none; padding: 6px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; background: rgba(255,255,255,0.16); margin-left: 6px; }
    .nav-links a.active { background: #38bdf8; color: #0f172a; }
    .card { background: white; border: 1px solid #cbd5e1; border-radius: 14px; padding: 20px; margin-bottom: 18px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
    .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .step { background: #f8fafc; border-left: 4px solid #2563eb; padding: 12px 15px; border-radius: 8px; margin-bottom: 14px; }
    .step-title { font-weight: 700; color: #1e40af; margin-bottom: 6px; display: block; font-size: 14px; }
    input[type="text"], select, textarea, input[type="file"] { width: 100%; padding: 8px 10px; border: 1px solid #94a3b8; border-radius: 8px; font-size: 13px; box-sizing: border-box; background: white; }
    textarea { font-family: monospace; }
    .btn { background: #2563eb; color: white; border: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn:hover { background: #1d4ed8; }
    .btn-green { background: #16a34a; color: white; border: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-green:disabled { background: #94a3b8; cursor: not-allowed; }
    .btn-red { background: #dc2626; color: white; border: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 13px; }
    .btn-sec { background: #e2e8f0; color: #1e293b; border: none; padding: 7px 12px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 12px; }
    .ok { background: #dcfce7; border: 1px solid #86efac; color: #166534; padding: 14px; border-radius: 10px; font-weight: 600; margin-top: 12px; }
    .err { background: #fee2e2; border: 1px solid #fca5a5; color: #991b1b; padding: 14px; border-radius: 10px; font-weight: 600; margin-top: 12px; }
    .badge { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; background: #e0f2fe; color: #0369a1; margin: 2px; }
  </style>
  <script src="__VIZ_CDN__"></script>
</head>
<body>
  <header>
    <div>
      <h1>democratic_ai — Architecte Code & Garde-fou Git</h1>
      <p>Vérification structurelle (AST + Esquisses) avant/après génération IA, Diff des apports & Push Git sécurisé</p>
    </div>
    <nav class="nav-links">
      <a href="/?mode=architect" class="active">Architecte Code & Git</a>
      <a href="/?mode=math">Labo Esquisses</a>
      <a href="/?mode=apps">Outils CSV/Factures</a>
    </nav>
  </header>

  <!-- 1. SÉLECTION DU DÉPÔT / DOSSIER -->
  <div class="card">
    <div class="grid2">
      <div>
        <label><strong>Dépôt Git / Projet local à surveiller :</strong></label>
        <div style="display:flex; gap:8px; margin-top:6px;">
          <select id="repo-select"></select>
          <button class="btn" onclick="refreshAll()">Analyser & Comparer à Git HEAD</button>
        </div>
      </div>
      <div>
        <label><strong>Ou parcourir un dossier externe :</strong></label>
        <input type="file" id="dir-picker" style="margin-top:6px;" webkitdirectory directory multiple onchange="handleFolderUpload(this)">
      </div>
    </div>
    <div id="arch-banner"></div>
  </div>

  <!-- 2. COMPARATEUR GIT (APPORTS VS RUPTURES + PUSH / ROLLBACK) -->
  <div class="card" id="git-card" style="display:none;">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
      <h2 style="margin:0; font-size:18px;">Contrôle Git (<span id="git-branch">main</span>) — Apports & Intégrité</h2>
      <div style="display:flex; gap:8px;">
        <button class="btn-red" id="btn-rollback" onclick="doGitRollback()">Annuler les modifs (Rollback HEAD)</button>
        <button class="btn-green" id="btn-push" onclick="doGitPush()">Committer & Pousser sur GitHub</button>
      </div>
    </div>

    <div class="grid2" style="margin-top:14px;">
      <div class="step" style="margin-bottom:0;">
        <span class="step-title">Apports détectés depuis le dernier commit (nouvelles API)</span>
        <div id="git-apports" style="font-size:13px;">Aucun changement détecté.</div>
      </div>
      <div class="step" style="margin-bottom:0; border-left-color:#0ea5e9;">
        <span class="step-title">Fichiers modifiés dans le dépôt</span>
        <div id="git-files" style="font-size:13px;">Copie de travail propre.</div>
      </div>
    </div>

    <div id="git-push-box" style="margin-top:12px; display:flex; gap:8px;">
      <input type="text" id="git-msg" placeholder="Message de commit (ex: feat: add new architectural module)">
    </div>
    <div id="git-action-msg"></div>

    <!-- PROMPT DE RÉPARATION SI L'IA A CASSÉ L'ARCHITECTURE -->
    <div id="repair-box" style="display:none; margin-top:14px; background:#fef2f2; border:1px solid #fca5a5; padding:14px; border-radius:10px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <strong style="color:#991b1b;">Proposition de réparation pour votre LLM (conserve vos apports, répare l'architecture) :</strong>
        <button class="btn-sec" onclick="copyText('repair-prompt')">Copier le prompt de réparation</button>
      </div>
      <textarea id="repair-prompt" style="height:110px; font-size:12px;"></textarea>
    </div>
  </div>

  <!-- SIMULATEUR DE CODE EXTERNE AVANT ÉCRITURE -->
  <div class="card">
    <h3 style="margin-top:0; font-size:16px;">Tester un code proposé par un LLM externe (avant de modifier vos fichiers)</h3>
    <div class="grid2" style="margin-bottom:8px;">
      <div>
        <label style="font-size:12px; font-weight:600;">1. Parcourir un fichier (.py) ou choisir un module cible :</label>
        <div style="display:flex; gap:8px; margin-top:4px;">
          <input type="file" id="sim-file-picker" accept=".py,.c,.h,.cpp,.hpp,.js,.ts,.tsx,.rs,.go,.java" onchange="pickSimFile(this)">
          <select id="sim-file" style="max-width:190px;"><option value="core.py">core.py</option></select>
        </div>
      </div>
      <div style="display:flex; align-items:flex-end;">
        <button class="btn" style="width:100%;" onclick="runSimulatePatch()">2. Vérifier si ce code respecte l'architecture</button>
      </div>
    </div>
    <textarea id="sim-code" style="height:95px; font-size:12px;" placeholder="Le contenu du fichier parcouru apparaît ici — ou collez directement le code proposé par ChatGPT / Claude / Qwen..."></textarea>
    <div id="sim-out"></div>
    <div id="sim-repair-box" style="display:none; margin-top:12px; background:#fef2f2; border:1px solid #fca5a5; padding:12px; border-radius:10px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <strong style="color:#991b1b; font-size:13px;">Solution proposée & Prompt d'aiguillage pour votre LLM externe :</strong>
        <button class="btn-sec" onclick="copyText('sim-repair-prompt')">Copier le prompt</button>
      </div>
      <textarea id="sim-repair-prompt" style="height:125px; font-size:12px;"></textarea>
    </div>
  </div>

  <!-- 3. PROMPTS IA & SQUELETTE DE TESTS -->
  <div class="grid2">
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <h3 style="margin:0; font-size:16px;">Contrat Architectural pour votre LLM</h3>
        <button class="btn-green" style="padding:6px 12px; font-size:12px;" onclick="copyText('llm-contract')">Copier</button>
      </div>
      <p style="font-size:12px; color:#475569; margin-top:0;">À coller en début de session dans Claude, ChatGPT ou Qwen pour cadrer les dépendances :</p>
      <textarea id="llm-contract" style="height:165px; font-size:12px;"></textarea>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <h3 style="margin:0; font-size:16px;">Squelette de Tests Unitaires (pytest)</h3>
        <button class="btn-sec" onclick="copyText('test-scaffold')">Copier</button>
      </div>
      <p style="font-size:12px; color:#475569; margin-top:0;">Généré automatiquement à partir des signatures publiques détectées par l'AST :</p>
      <textarea id="test-scaffold" style="height:165px; font-size:12px;"></textarea>
    </div>
  </div>

  <!-- 4. CARTE GRAPHIQUE DES DÉPENDANCES -->
  <div class="card">
    <h3 style="margin-top:0; font-size:16px;">Carte Graphique des Dépendances (Esquisse des Modules)</h3>
    <div id="arch-svg" style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:14px; overflow:auto; text-align:center;"></div>
  </div>

  <script>
    function copyText(id) {
      const el = document.getElementById(id);
      el.select();
      navigator.clipboard.writeText(el.value);
    }

    async function renderAll(archData, gitData) {
      const banner = document.getElementById("arch-banner");
      if (!archData.ok) {
        banner.className = "err";
        banner.innerText = "❌ " + archData.error;
        return;
      }
      banner.className = archData.is_valid ? "ok" : "err";
      banner.innerHTML = archData.is_valid
        ? `✅ Architecture saine (<strong>${archData.package_name}</strong>) : <strong>${archData.modules.length} modules</strong>, <strong>${archData.imports.length} dépendances</strong>, 0 cycle.`
        : `❌ Rupture architecturale dans <strong>${archData.package_name}</strong> : ${[...archData.layer_violations, ...archData.cycles.map(c => "Cycle: " + c.join(" -> "))].join(" | ")}`;

      document.getElementById("llm-contract").value = archData.llm_prompt || "";
      if (archData.modules && archData.modules.length) {
        const simSel = document.getElementById("sim-file");
        const cur = simSel.value;
        simSel.innerHTML = archData.modules.map(m => `<option value="${m}.py">${m}.py</option>`).join("");
        if (Array.from(simSel.options).some(o => o.value === cur)) simSel.value = cur;
      }
      document.getElementById("test-scaffold").value = archData.test_scaffold || "";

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
          : "Aucune modification non committée.";

        const apportsEntries = Object.entries(gitData.added_apis || {});
        document.getElementById("git-apports").innerHTML = apportsEntries.length
          ? apportsEntries.map(([m, syms]) => `<div><strong>${m}.py</strong> : + ${syms.join(", ")}</div>`).join("")
          : "Aucune nouvelle fonction/classe ajoutée depuis HEAD.";

        document.getElementById("btn-push").disabled = !gitData.is_safe_to_push;
        const repairBox = document.getElementById("repair-box");
        if (!gitData.is_safe_to_push && gitData.repair_prompt) {
          repairBox.style.display = "block";
          document.getElementById("repair-prompt").value = gitData.repair_prompt;
        } else {
          repairBox.style.display = "none";
        }
      } else {
        gitCard.style.display = "none";
      }
    }

    async function refreshAll() {
      const repo = document.getElementById("repo-select").value || ".";
      const [archRes, gitRes] = await Promise.all([
        fetch("/api/code-audit", { method: "POST", body: JSON.stringify({ pkg: repo }) }),
        fetch("/api/git-diff", { method: "POST", body: JSON.stringify({ repo }) })
      ]);
      renderAll(await archRes.json(), await gitRes.json());
    }

    async function handleFolderUpload(input) {
      const files = Array.from(input.files || []).filter(f => /\.(py|c|h|cpp|cc|hpp|js|jsx|ts|tsx|rs|go|java)$/i.test(f.name) && !f.webkitRelativePath.includes(".venv"));
      if (!files.length) return;
      const pkgName = files[0].webkitRelativePath.split("/")[0] || "projet";
      const filesMap = {};
      for (const f of files) {
        const rel = f.webkitRelativePath;
        if (!rel.includes("/tests/") && !rel.includes("/build/") && !rel.includes("/__pycache__/")) {
          filesMap[rel] = await f.text();
        }
      }
      const res = await fetch("/api/code-audit-upload", { method: "POST", body: JSON.stringify({ pkg_name: pkgName, files: filesMap }) });
      renderAll(await res.json(), null);
    }

    async function pickSimFile(input) {
      const f = input.files && input.files[0];
      if (!f) return;
      const sel = document.getElementById("sim-file");
      if (!Array.from(sel.options).some(o => o.value === f.name)) {
        const opt = document.createElement("option");
        opt.value = f.name;
        opt.textContent = f.name;
        sel.appendChild(opt);
      }
      sel.value = f.name;
      document.getElementById("sim-code").value = await f.text();
    }

    async function runSimulatePatch() {
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/simulate-patch", { method: "POST", body: JSON.stringify({ repo, filename: document.getElementById("sim-file").value, code: document.getElementById("sim-code").value }) });
      const data = await res.json();
      const box = document.getElementById("sim-out");
      if (!data.ok) { box.className = "err"; box.innerText = "❌ " + data.error; return; }
      box.className = data.is_valid ? "ok" : "err";
      const rBox = document.getElementById("sim-repair-box");
      if (data.is_valid) {
        box.innerHTML = `✅ Code compatible avec l'architecture (${data.modules.length} modules, 0 cycle, 0 violation) !`;
        rBox.style.display = "none";
      } else {
        box.innerHTML = `❌ Code rejeté : ${[...data.layer_violations, ...data.cycles.map(c => "Cycle: " + c.join(" -> "))].join(" | ")}`;
        rBox.style.display = "block";
        document.getElementById("sim-repair-prompt").value = data.repair_prompt || "";
      }
    }

    async function doGitRollback() {
      if (!confirm("Annuler toutes les modifications locales non committées et revenir à HEAD ?")) return;
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/git-rollback", { method: "POST", body: JSON.stringify({ repo }) });
      const data = await res.json();
      const box = document.getElementById("git-action-msg");
      box.className = data.ok ? "ok" : "err";
      box.innerText = data.ok ? "✅ " + data.message : "❌ " + data.error;
      refreshAll();
    }

    async function doGitPush() {
      const repo = document.getElementById("repo-select").value || ".";
      const msg = document.getElementById("git-msg").value.trim() || "feat: verified architectural update";
      const res = await fetch("/api/git-push", { method: "POST", body: JSON.stringify({ repo, message: msg }) });
      const data = await res.json();
      const box = document.getElementById("git-action-msg");
      box.className = data.ok ? "ok" : "err";
      box.innerText = data.ok ? "✅ " + data.message : "❌ " + data.error;
      refreshAll();
    }

    async function runClarify() {
      const res = await fetch("/api/clarify", { method: "POST", body: document.getElementById("cog-clar-json").value });
      const d = await res.json();
      const out = document.getElementById("cog-clar-out");
      out.innerHTML = d.is_complete ? `<pre>${d.compiled_brief}</pre>` : `<strong>Question minimale :</strong> ${d.next_question} <em>(manquant : ${d.missing.join(", ")})</em>`;
    }

    async function runSynthesize() {
      const res = await fetch("/api/synthesize", { method: "POST", body: JSON.stringify({ sources: JSON.parse(document.getElementById("cog-syn-json").value) }) });
      const d = await res.json();
      document.getElementById("cog-syn-out").innerHTML = `<pre style="white-space:pre-wrap;">${d.context}</pre>`;
    }

    async function runGuidedStep(useLlm) {
      const box = document.getElementById("cog-code-out");
      box.style.display = "block"; box.value = "⏳ Préparation / exécution de la micro-étape...";
      const repo = document.getElementById("repo-select").value || ".";
      const res = await fetch("/api/guided-step", { method: "POST", body: JSON.stringify({ repo, target_file: document.getElementById("cog-code-file").value, spec: document.getElementById("cog-code-spec").value, use_llm: useLlm }) });
      const d = await res.json();
      box.value = d.mode === "prompt" ? d.prompt : (d.is_valid ? "✅ Code validé :\n" + d.code : "❌ Rejeté :\n" + (d.diagnostic || d.error));
    }

    async function checkHardwareLlm() {
      const res = await fetch("/api/hw-llm", { method: "POST", body: "{}" });
      const data = await res.json();
      const box = document.getElementById("hw-info");
      const statusBadge = data.active_server_url
        ? `<span class="badge" style="background:#dcfce7;color:#166534;">Serveur actif : ${data.active_server_url}</span>`
        : `<span class="badge" style="background:#fee2e2;color:#991b1b;">Aucun serveur actif</span>`;
      const ggufs = (data.local_gguf_files && data.local_gguf_files.length)
        ? `<br><strong>Fichiers .gguf détectés :</strong> ${data.local_gguf_files.join(", ")}`
        : "";
      box.innerHTML = `${statusBadge} <strong>${data.ram_gb} Go RAM</strong> | <strong>${data.cpu_cores} cœurs</strong> | <strong>${data.gpu_backend}</strong> (${data.gpu_name})<br><strong>Recommandation (${data.tier}) :</strong> ${data.recommended_model_name}${ggufs}`;
      document.getElementById("hw-install-box").style.display = "block";
      document.getElementById("hw-cmds").value = (data.install_commands || []).join("\n");
    }

    async function triggerGgufDownload() {
      const msg = document.getElementById("hw-dl-msg");
      msg.innerText = "⏳ Téléchargement en cours depuis Hugging Face (peut prendre 1 à 2 min)...";
      const res = await fetch("/api/hw-download", { method: "POST", body: "{}" });
      const data = await res.json();
      msg.innerText = data.ok ? "✅ Téléchargé dans : " + data.path : "❌ Erreur : " + data.error;
      checkHardwareLlm();
    }

    window.addEventListener("DOMContentLoaded", async () => {
      checkHardwareLlm();
      const res = await fetch("/api/list-dirs", { method: "POST", body: "{}" });
      const data = await res.json();
      if (data.dirs && data.dirs.length) {
        document.getElementById("repo-select").innerHTML = data.dirs.map(d => `<option value="${d}">${d}</option>`).join("");
      }
      refreshAll();
    });
  </script>
  <!-- 4B. ACCÉLÉRATEURS COGNITIFS ACTIFS (CÔNES, PATCHWORKS WEB, CODEUR PAS-À-PAS) -->
  <div class="card">
    <h3 style="margin-top:0; font-size:16px;">Accélérateurs Cognitifs pour LLM Légers (Clarifier → Synthétiser → Coder)</h3>
    <div class="grid2">
      <div class="step" style="margin-bottom:0;">
        <span class="step-title">1. Clarificateur par Cône Projectif</span>
        <textarea id="cog-clar-json" style="height:75px; font-size:12px;">{"projections": {"lang": "Quel langage ?", "cible": "Quel fichier cible ?"}, "known": {"lang": "Python"}}</textarea>
        <button class="btn" style="margin-top:6px; padding:7px 12px;" onclick="runClarify()">Évaluer les manques</button>
        <div id="cog-clar-out" style="font-size:12px; margin-top:6px;"></div>
      </div>
      <div class="step" style="margin-bottom:0; border-left-color:#16a34a;">
        <span class="step-title">2. Synthèse Web Multi-Sources (Patchwork)</span>
        <textarea id="cog-syn-json" style="height:75px; font-size:12px;">{"Source_A": [["Python", "version", "3.14"], ["Lair", "sujet", "Esquisses"]], "Source_B": [["Python", "version", "3.14"], ["Lair", "sujet", "Topologie"]]}</textarea>
        <button class="btn-green" style="margin-top:6px; padding:7px 12px;" onclick="runSynthesize()">Fusionner & Détecter conflits</button>
        <div id="cog-syn-out" style="font-size:12px; margin-top:6px;"></div>
      </div>
    </div>
    <div class="step" style="margin-top:14px; margin-bottom:0; border-left-color:#7c3aed;">
      <span class="step-title">3. Producteur de Code Pas-à-Pas (SketchGuidedCoder)</span>
      <div class="grid2" style="margin-bottom:6px;">
        <input type="text" id="cog-code-file" value="core.py" placeholder="Fichier cible">
        <input type="text" id="cog-code-spec" value="Ajouter une fonction pure count_objects(graph) -> int" placeholder="Micro-consigne">
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="btn" style="padding:7px 12px;" onclick="runGuidedStep(false)">Générer le micro-prompt cadré (LLM en ligne)</button>
        <button class="btn-sec" onclick="runGuidedStep(true)">Exécuter avec mon serveur LLM local</button>
      </div>
      <textarea id="cog-code-out" style="height:85px; font-size:12px; margin-top:8px; display:none;"></textarea>
    </div>
  </div>

  <!-- 5. DIAGNOSTIC MATÉRIEL & INSTALLATION LLM LOCAL -->
  <div class="card">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
      <h3 style="margin:0; font-size:16px;">Configuration & Installation LLM Local (Adapté à votre PC)</h3>
      <button class="btn-sec" onclick="checkHardwareLlm()">Actualiser le diagnostic</button>
    </div>
    <div id="hw-info" style="font-size:13px; margin-top:10px;">Chargement de la configuration matérielle...</div>
    <div id="hw-install-box" style="display:none; margin-top:10px;" class="step">
      <span class="step-title">Installation rapide recommandée pour votre machine :</span>
      <textarea id="hw-cmds" style="height:85px; font-size:12px;"></textarea>
      <button class="btn" style="margin-top:8px;" onclick="triggerGgufDownload()">Télécharger automatiquement le modèle GGUF recommandé</button>
      <div id="hw-dl-msg" style="font-size:13px; margin-top:6px;"></div>
    </div>
  </div>

</body>
</html>"""


HTML_SECONDARY = r"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>democratic_ai — Outils Complémentaires</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 980px; margin: 20px auto; padding: 0 18px; background: #f1f5f9; color: #1e293b; }
    header { background: linear-gradient(135deg, #0f172a, #1d4ed8); color: white; padding: 18px 24px; border-radius: 14px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; }
    .nav-links a { color: white; text-decoration: none; padding: 6px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; background: rgba(255,255,255,0.16); margin-left: 6px; }
    .nav-links a.active { background: #38bdf8; color: #0f172a; }
    .card { background: white; border: 1px solid #cbd5e1; border-radius: 14px; padding: 20px; margin-bottom: 18px; }
    .btn { background: #2563eb; color: white; border: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; }
    select, textarea { width: 100%; padding: 8px; border: 1px solid #94a3b8; border-radius: 8px; margin-bottom: 10px; box-sizing: border-box; }
    .ok { background: #dcfce7; color: #166534; padding: 12px; border-radius: 8px; margin-top: 10px; font-weight: 600; }
  </style>
  <script src="__VIZ_CDN__"></script>
</head>
<body>
  <header>
    <div><h1 style="margin:0; font-size:20px;">democratic_ai — __TITLE__</h1></div>
    <nav class="nav-links">
      <a href="/?mode=architect">Architecte Code & Git</a>
      <a href="/?mode=math" class="__ACT_MATH__">Labo Esquisses</a>
      <a href="/?mode=apps" class="__ACT_APPS__">Outils CSV/Factures</a>
    </nav>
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
    <div id="csv-out"></div>
  </div>
  <script>
    async function loadViz() {
      const res = await fetch("/api/sketch-dot", { method: "POST", body: JSON.stringify({ preset: document.getElementById("viz-preset").value }) });
      const data = await res.json();
      const viz = await Viz.instance();
      const box = document.getElementById("viz-box"); box.innerHTML = ""; box.appendChild(viz.renderSVGElement(data.dot));
    }
    async function mergeCsv() {
      const res = await fetch("/api/merge-csv", { method: "POST", body: JSON.stringify({ texte_a: document.getElementById("csv-a").value, texte_b: document.getElementById("csv-b").value, colonne_cle: "email" }) });
      const data = await res.json();
      const out = document.getElementById("csv-out"); out.className = "ok"; out.innerHTML = `<pre>${data.csv_text}</pre>`;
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
            .replace("__TITLE__", "Labo Esquisses" if mode == "math" else "Outils Pratiques")
            .replace("__ACT_MATH__", "active" if mode == "math" else "")
            .replace("__ACT_APPS__", "active" if mode == "apps" else "")
            .replace("__DISP_MATH__", "block" if mode == "math" else "none")
            .replace("__DISP_APPS__", "block" if mode == "apps" else "none")
        )
    return HTML_ARCHITECT.replace("__VIZ_CDN__", viz_cdn)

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
        try:
            if self.path == "/api/clarify":
                step = InteractiveConeClarifier(body.get("projections", {})).evaluate(body.get("known", {}))
                out = json.dumps({"ok": True, "is_complete": step.is_complete, "missing": list(step.missing_slots), "next_question": step.next_question, "compiled_brief": step.compiled_brief}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/synthesize":
                raw = {k: [tuple(t) for t in v] for k, v in body.get("sources", {}).items()}
                rep = PatchworkWebSynthesizer().synthesize(raw)
                out = json.dumps({"ok": True, "context": rep.compact_llm_context, "conflicts_count": len(rep.conflicts)}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/guided-step":
                repo = body.get("repo", ".")
                tfile = body.get("target_file", "core.py")
                spec = body.get("spec", "")
                use_llm = body.get("use_llm", False)
                if not use_llm:
                    arch = audit_python_package(repo)
                    prompt = f"{arch.to_llm_context_prompt()}\n\nÉtape : {body.get('step_name', 'Implémentation')} -> `{tfile}`\nConsigne : {spec}"
                    out = json.dumps({"ok": True, "mode": "prompt", "prompt": prompt}, ensure_ascii=False).encode("utf-8")
                else:
                    llm_fn = make_openai_compat_backend(base_url=body.get("url", "http://127.0.0.1:8080/v1"), model=body.get("model", "qwen2.5-coder-1.5b-instruct"), json_mode=False)
                    res = SketchGuidedCoder(repo).run_step(body.get("step_name", "Implémentation"), tfile, spec, llm_fn)
                    out = json.dumps({"ok": True, "mode": "exec", "is_valid": res.is_valid, "code": res.code, "diagnostic": res.diagnostic}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/hw-llm":
                out = json.dumps({"ok": True, **asdict(inspect_hardware_and_llm())}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/hw-download":
                path = download_recommended_gguf("models")
                out = json.dumps({"ok": True, "path": path}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/list-dirs":
                cwd = Path.cwd()
                candidates = ["."]
                if cwd.parent.exists():
                    for sub in sorted(cwd.parent.iterdir()):
                        if sub.is_dir() and not sub.name.startswith(".") and sub != cwd and any(p.suffix in {".py", ".cpp", ".c", ".ts", ".js", ".rs", ".go", ".java"} for p in sub.rglob("*")):
                            candidates.append(str(sub))
                out = json.dumps({"ok": True, "dirs": candidates}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit":
                rep = audit_python_package(body.get("pkg", "."), forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                out = json.dumps({"ok": True, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/code-audit-upload":
                rep = audit_uploaded_sources(body.get("pkg_name", "projet"), body.get("files", {}))
                out = json.dumps({"ok": True, "package_name": rep.package_name, "is_valid": rep.is_valid, "modules": rep.modules, "imports": rep.imports, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "dot": rep.to_dot(), "llm_prompt": rep.to_llm_context_prompt(), "test_scaffold": rep.generate_test_scaffold()}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/simulate-patch":
                fname = body.get("filename", "module.py")
                pcode = body.get("code", "")
                rep = simulate_patch_on_package(body.get("repo", "."), fname, pcode, forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                r_prompt = build_patch_repair_prompt(rep, fname, pcode)
                out = json.dumps({"ok": True, "is_valid": rep.is_valid, "modules": rep.modules, "cycles": rep.cycles, "layer_violations": rep.layer_violations, "repair_prompt": r_prompt}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-diff":
                diff = compare_with_git_head(body.get("repo", "."), forbidden_deps=[("core", "web_ui"), ("core", "llm_agent"), ("logic", "web_ui")])
                out = json.dumps({"ok": True, "is_git_repo": diff.is_git_repo, "branch": diff.branch, "modified_files": diff.modified_files, "added_apis": diff.added_apis, "removed_apis": diff.removed_apis, "new_cycles": diff.new_cycles, "new_violations": diff.new_violations, "is_safe_to_push": diff.is_safe_to_push, "repair_prompt": diff.repair_prompt}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-rollback":
                msg = git_rollback_working_tree(body.get("repo", "."))
                out = json.dumps({"ok": True, "message": msg}, ensure_ascii=False).encode("utf-8")
            elif self.path == "/api/git-push":
                msg = git_commit_push(body.get("repo", "."), body.get("message", "feat: verified update"))
                out = json.dumps({"ok": True, "message": msg}, ensure_ascii=False).encode("utf-8")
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
