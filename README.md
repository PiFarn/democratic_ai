# `isi_sketch` (`lair_sketch`) — Architecte Code IA, Garde-fou Git & Théorie des Esquisses

`isi_sketch` est une bibliothèque Python **100 % autonome (zéro dépendance externe)** conçue pour permettre aux développeurs de coder avec des **LLM légers en local (CPU / GPU intégré sans VRAM dédiée)** ou des **LLM en ligne** (Claude, ChatGPT, Gemini) **sans jamais casser l'architecture de leur projet**, fondée sur la **théorie des esquisses, trames et patchworks** (C. Ehresmann, C. Lair, A. Molinier).

---

## Démarrage rapide pour développeurs (PC portable / sans GPU)

### 1. Installation en 1 ligne (aucune dépendance lourde)
```bash
pip install --no-build-isolation git+https://github.com
```

### 2. Lancer l'Architecte Code & Garde-fou Git (Page unique)
```bash
python -m isi_sketch ui
```
* **Avant de coder avec votre IA** : Copiez en 1 clic le **Contrat Architectural** (carte AST exacte des modules, dépendances autorisées et signatures publiques) pour cadrer `qwen2.5-coder`, Claude ou ChatGPT.
* **Avant d'appliquer un code proposé par un LLM externe** : Collez le code dans le **Simulateur de Patch** pour vérifier qu'il n'introduit aucun cycle d'imports ni violation de couche.
* **Après modification des fichiers** : L'outil compare l'esquisse actuelle à `git HEAD`, liste les **apports fonctionnels**, bloque le push en cas de rupture (avec un **Prompt de réparation** prêt à copier ou un **Rollback HEAD** en 1 clic), ou **Committe & Pousse sur GitHub** une fois validé.

### 3. Activer le garde-fou automatique dans n'importe quel dépôt Git
```bash
python -m isi_sketch install-hook   # Installe .git/hooks/pre-push
python -m isi_sketch guard          # Vérification CLI rapide (idéal pour agents Aider/Cline/CI)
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
