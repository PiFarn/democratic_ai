# `isi_sketch` (`lair_sketch`) — Filet de Sécurité Mathématique pour l'IA & Théorie des Esquisses

`isi_sketch` est une bibliothèque Python sans dépendance externe qui apporte une **couche de vérification logique et structurelle** aux modèles d'Intelligence Artificielle (LLM locaux ou en ligne) ainsi qu'aux bases de données, fondée sur la **théorie des esquisses, trames et patchworks** (C. Ehresmann, C. Lair, A. Molinier).

### Vision : Pourquoi coupler les LLM à la Théorie des Esquisses ?

1. **Rendre les petits LLM locaux (1.5B–3B sur CPU/iGPU) viables sans gros GPU** : Un modèle léger est rapide et privé, mais sujet aux erreurs relationnelles. Couplé en boucle fermée (`refine_loop`) à une esquisse, chaque erreur logique est rejetée avec un diagnostic précis qui force le petit modèle à s'auto-corriger, atteignant la fiabilité d'un modèle géant.
2. **Passer du mimétisme statistique à un apprentissage structurel réel** : Plutôt que de mémoriser des fréquences de mots, `isi_sketch` permet d'**induire la structure profonde** d'un domaine (`discover_sketch_from_data`), de **transférer des raisonnements** d'un domaine à un autre par foncteurs ($\Sigma_F, \Delta_F, \Pi_F$) et de produire des **déductions constructives et explicables** (`TrameSemantics`).

---

## À quoi ça sert concrètement quand on utilise une IA ?

Les LLM (ChatGPT, Claude, Gemini, Qwen, Mistral) prédisent le texte statistiquement, mais **ils ne vérifient jamais la cohérence logique globale** de leurs réponses. `isi_sketch` agit comme un **garde-fou mathématique** dans 4 cas quotidiens :

### 1. Extraire des données de textes/emails sans hallucination (`examples/1_extracteur_emails_contrats.py`)
Vous définissez vos règles métier (ex. : *« toute facture doit pointer vers un contrat existant et avoir la même devise »*). Si l'IA se trompe ou invente un lien, `isi_sketch` **rejette la réponse, lui renvoie le diagnostic exact et la force à se corriger** avant de valider le résultat.

```bash
# Test immédiat sans serveur IA (simulation d'auto-correction)
python examples/1_extracteur_emails_contrats.py --backend mock

# Avec votre serveur local llama.cpp / Ollama (ex: Qwen 1.5B rapide sur CPU/iGPU)
python examples/1_extracteur_emails_contrats.py --backend local --url http://127.0.0.1:8080/v1 --model qwen2.5-coder-1.5b-instruct

# Avec n'importe quelle IA en ligne (ChatGPT, Claude, Gemini) par copier-coller guidé
python examples/1_extracteur_emails_contrats.py --backend browser
```

### 2. Découvrir les règles cachées d'un fichier brut & fusionner 2 IA (`examples/2_decouverte_patterns_et_fusion_ia.py`)
* **Induction de patterns (`discover_sketch_from_data`)** : Scanne un tableau JSON/CSV inconnu, détecte automatiquement les identifiants uniques et les dépendances cachées entre colonnes, et génère les axiomes logiques pour guider l'IA.
* **Fusion multi-IA (`align_agents_via_patchwork` + `migrate_sigma`)** : Réconcilie les fiches extraites par deux IA aux vocabulaires différents (ex. français/anglais) et les fusionne sans doublon.

```bash
python examples/2_decouverte_patterns_et_fusion_ia.py
```

### 3. Empêcher l'IA d'inventer quand l'information manque (`examples/3_raisonnement_monde_ouvert.py`)
Grâce aux **Trames de C. Lair** (logique sans tiers exclu), `TrameOpenWorldReasoner` sépare strictement ce qui est **prouvé vrai**, **prouvé faux** et **inconnu**, empêchant le LLM de combler les blancs par des suppositions.

```bash
python examples/3_raisonnement_monde_ouvert.py
```

### 4. Interface Web Interactive (`--mode ai | math | apps`)
Lancez l'interface graphique locale dans votre navigateur (zéro dépendance) :

```bash
python -m isi_sketch ui --mode ai     # Workbench IA : Découverte de patterns, Guardrail LLM, Patchworks & Trames
python -m isi_sketch ui --mode math   # Labo Mathématique : Graphes SVG, Isomorphismes de groupes, Compilateur Logique
python -m isi_sketch ui --mode apps   # Outils Pratiques : Fusion CSV/Excel, Audit Devis/Factures, Planning
```

---

## Installation & Tests

```bash
pip install --no-build-isolation -e .
pytest -v          # Exécute les 30 tests unitaires
python demo.py     # Exécute la démonstration complète (10 chapitres) + visuels HTML dans ./demo_outputs/
```

## Architecture des modules

* **IA Neuro-Symbolique & Découverte** : `llm_agent.py` (adaptateurs `llama.cpp`/Ollama, `.gguf` local, navigateur), `guardrail.py` (boucle *Self-Refine*), `ai_discovery.py` (induction d'esquisses, alignement patchwork, raisonnement monde ouvert).
* **Logique & Esquisses étendues (Molinier)** : `logic.py` (compilateur logique du 1er ordre $\leftrightarrow$ esquisses, classification de théories), `families.py` (familles monomorphes/épimorphes, purification $\mathrm{Pure}(\mathbb{E})$, polarisation $\mathrm{Pol}(\mathbb{E})$).
* **Structures d'ordre supérieur (C. Lair)** : `trames.py` (trames récursives d'ordre $n$, atlas logique sans topos, sémantique effective), `patchworks.py` (patchworks de degré $n$, $C$-connexions en zigzag, standards), `tensor.py` & `enriched.py` (produits tensoriels creux/plein/cartésien, $\mathcal{J}$-systèmes enrichis), `prototypes.py` (propagateurs et prototypes engendrés).
* **Noyau, Bases de données & CLI** : `core.py`, `lazy.py`, `free.py`, `library.py`, `cql.py` ($\Sigma_F \dashv \Delta_F \dashv \Pi_F$), `apps.py`, `web_ui.py`, `io.py`, `__main__.py`.
