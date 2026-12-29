# `isi_sketch` (`lair_sketch`) — Architecte Code IA, Garde-fou Git & Théorie des Esquisses

![Interface Architecte Code & Garde-fou Git](docs/screenshot.png)

`isi_sketch` est une bibliothèque Python **100 % autonome (zéro dépendance externe)** conçue pour permettre aux développeurs de coder avec des **LLM légers en local (CPU / GPU intégré sans VRAM dédiée)** ou des **LLM en ligne** (Claude, ChatGPT, Gemini) **sans jamais casser l'architecture de leur projet**, fondée sur la **théorie des esquisses, trames et patchworks** (C. Ehresmann, C. Lair, A. Molinier).

---

## Démarrage rapide pour développeurs (PC portable / sans GPU)

### 1. Installation en 1 ligne (zéro dépendance externe)
```bash
pip install git+https://github.com/PiFarn/lair_sketch.git

```

### 2. Lancer l'Architecte Code & Garde-fou Git (`python -m isi_sketch ui`)
```bash
python -m isi_sketch ui
```
L'interface web locale (page unique dédiée) vous accompagne à chaque étape de vos sessions de développement assistées par IA :

1. **Avant de coder avec votre IA** : Sélectionnez votre dépôt local ou parcourez n'importe quel dossier Python. Copiez en 1 clic le **Contrat Architectural** (carte AST exacte des modules, dépendances autorisées et signatures publiques) pour cadrer `qwen2.5-coder`, Claude ou ChatGPT.
2. **Avant d'appliquer un code proposé par un LLM externe** : Parcourez le fichier cible (`.py`) ou collez le code dans le **Simulateur de Patch**. `isi_sketch` vérifie instantanément qu'il n'introduit aucun cycle d'imports ni violation de couche — et, en cas de rejet, génère des **solutions de refactoring** ainsi qu'un **Prompt d'aiguillage prêt à copier** pour que l'IA corrige le tir en conservant vos ajouts.
3. **Après modification des fichiers (Garde-fou Git)** : L'outil compare l'esquisse actuelle à `git HEAD`, liste les **apports fonctionnels** (nouvelles classes/fonctions), bloque le push en cas de rupture (avec **Rollback HEAD** en 1 clic ou **Prompt de réparation**), ou **Committe & Pousse sur GitHub** une fois validé.
4. **Génération automatique de tests (`pytest`)** : Produit un squelette de tests unitaires prêt à copier à partir des signatures publiques détectées par l'AST.

### 3. Garde-fou automatique en ligne de commande & Hook Git
```bash
python -m isi_sketch install-hook   # Installe .git/hooks/pre-push pour bloquer tout push cassant l'architecture
python -m isi_sketch guard          # Vérification CLI rapide (idéal pour agents Aider/Cline ou CI/CD)
```

---

## Autres capacités & Exemples guidés

* **Extracteur Anti-Hallucination multi-LLM (`examples/1_extracteur_emails_contrats.py`)** : Compatible avec `llama-server` / Ollama (`--backend local`), modèles `.gguf` quantifiés (`make_llamacpp_backend`) ou copier-coller web (`--backend browser`).
* **Découverte de patterns & Fusion multi-IA (`examples/2_decouverte_patterns_et_fusion_ia.py`)** : Induction automatique d'esquisses (`discover_sketch_from_data`) et alignement souple par Patchworks (`align_agents_via_patchwork`).
* **Raisonnement Monde Ouvert (`examples/3_raisonnement_monde_ouvert.py`)** : Séparation stricte Vrai / Faux / Inconnu sans tiers exclu via les Trames de C. Lair (`TrameOpenWorldReasoner`).
* **Garde-fou d'Architecture Logicielle (`examples/4_architecte_code_ia.py`)** : Audit AST et validation de plans de code `Feature -> Module == Test -> Module`.

## Tests & Démonstration mathématique complète

```bash
pytest -v          # 31 tests unitaires (esquisses, trames, patchworks, CQL, guardrails, AST)
python demo.py     # Démonstration complète en 10 chapitres + rapports SVG/HTML dans ./demo_outputs/
```

---

## Nouveautés v1.0.0 : Multi-langage, Mémoire Évolutive (MES), C++ & Serveur MCP

### 1. Audit Multi-langage & Accélérateur C++ (`code_architect.py`, `cpp_accel/`)
* **Support natif multi-langage** : Python, C/C++ (`#include`), JavaScript/TypeScript (`import`/`require`), Rust (`use`/`mod`), Go et Java.
* **Accélérateur C++17 (`libgraph_sat.so`)** : Compilation automatique via `g++`/`clang++` pour la saturation rapide par congruence de chemins (`fast_saturate_paths`), avec repli transparent sur Python pur.

### 2. Systèmes Évolutifs à Mémoire (`mes.py` — A. Ehresmann)
* **Catégories évolutives $\mathcal{K}_t$ (`MemoryEvolutiveSystem`)** : Suivi temporel de l'évolution d'un système par foncteurs de transition.
* **Principe de Multiplicité & Complexification** : Liaison de patterns en concepts-colimites (`bind_pattern_to_concept`) et rappel par analogie structurelle (`find_analogous_patterns`).

### 3. Intégration directe aux éditeurs IA via Serveur MCP (`mcp_server.py`)
Expose les outils `audit_architecture`, `simulate_patch` et `git_guard` sur `stdio` (JSON-RPC 2.0) pour **VS Code, Cline, Continue.dev, Cursor ou Claude Desktop** :

```json
{
  "mcpServers": {
    "isi_sketch": {
      "command": "python",
      "args": ["-m", "isi_sketch", "mcp"]
    }
  }
}
```

---

## Guide pratique d'utilisation au quotidien

### 1. Configuration initiale (1 seule fois par PC ou projet)
* **Diagnostiquer le matériel et configurer un LLM local léger** :
  ```bash
  python -m isi_sketch setup-llm
  ```
* **Activer le verrou automatique sur un dépôt Git** (bloque tout push cassant l'architecture) :
  ```bash
  python -m isi_sketch install-hook
  ```

### 2. Mode A — Avec un LLM dans votre navigateur (ChatGPT, Claude, Gemini)
1. Lancez l'interface locale : `python -m isi_sketch ui`
2. **Avant de coder** : Sélectionnez votre dépôt (ou parcourez un dossier Python, C/C++, JS/TS, Rust, Go ou Java) et cliquez sur **Copier** dans *Contrat Architectural* pour cadrer l'IA dès le premier message.
3. **Avant d'écrire sur disque** : Collez le code généré par l'IA dans le *Simulateur de Patch* ; en cas de rejet, copiez le **Prompt d'aiguillage** généré et renvoyez-le tel quel au LLM.
4. **Après modification** : Cliquez sur **Analyser & Comparer à Git HEAD** pour contrôler les apports, récupérer le squelette `pytest`, puis cliquez sur **Committer & Pousser sur GitHub** (ou **Rollback HEAD**).

### 3. Mode B — Avec un agent intégré (VS Code, Cline, Continue, Claude Desktop)
Une fois le serveur MCP configuré (`python -m isi_sketch mcp`), l'agent IA appelle automatiquement `audit_architecture`, `simulate_patch` et `git_guard` pour s'auto-vérifier avant chaque modification de fichier.
