# `isi_sketch` (`lair_sketch`) — Esquisses, Trames, Patchworks & IA Neuro-Symbolique

`isi_sketch` est une bibliothèque Python dédiée aux fondements catégoriques développés par **Charles Ehresmann**, **Christian Lair** (*graphes à composition, dualité, esquisses, systèmes tensoriels/enrichis, trames d'ordre $n$ et patchworks*) et **Alain Molinier** (*correspondance logique du premier ordre ↔ esquisses, purification et polarisation*), étendue aux **bases de données catégoriques** (D. Spivak) et aux **guardrails neuro-symboliques pour l'IA**.

## Architecture & Modules

* **Noyau optimisé (`core.py`)** : Graphes à composition (`CompositiveGraph`), dualité ($\mathcal{G}^{\mathrm{op}}$, $f^{\mathrm{op}}$), saturation par classes de chemins (`GraphBuilder`), foncteurs, cônes limites (`Cone`), cocônes colimites (`Cocone`) et validation de modèles dans $\mathbf{Set}$ (`SetModel`).
* **Modèles infinis & Catégorie $\mathbf{Mod}(\mathcal{S}, \mathbf{Set})$ (`lazy.py`)** : Ensembles infinis et générateurs (`LazySetModel`), déduction automatique des produits (`from_generators`) et composition de transformations naturelles (`SetModelMorphism`).
* **Bibliothèque standard & Visualisation (`library.py`)** : Esquisses et constructeurs prêts à l'emploi (`group`, `category`, `ring`), détection d'isomorphismes (`find_isomorphism`) et tableaux de bord HTML/SVG autonomes.
* **Modèles libres (`free.py`)** : Construction par point fixe et congruence du modèle initial engendré par générateurs et relations (`FreeModelBuilder`).
* **Bases de données catégoriques (`cql.py`)** : Schémas relationnels (`RelationalSchema`), intégrité référentielle, triplet complet des migrations adjointes ($\Sigma_F \dashv \Delta_F \dashv \Pi_F$) et rapports HTML comparatifs (`export_migration_report`).
* **Extracteur IA Universel (`llm_agent.py`)** : Pipeline `CertifiedKnowledgeExtractor` compatible avec `llama-server`/Ollama (`make_openai_compat_backend`), modèles `.gguf` locaux (`make_llamacpp_backend`) et LLMs web (`make_browser_cli_backend`), couplant extraction JSON, normalisation et boucle anti-hallucination.
* **IA Neuro-Symbolique & Guardrails (`guardrail.py`)** : Vérificateur anti-hallucination (`CategoricalGuardrail`) validant les sorties structurées d'un LLM contre les invariants d'une esquisse avec boucle d'auto-correction (`refine_loop`).
* **Familles monomorphes/épimorphes, Purification & Polarisation (`families.py`)** : Contraintes d'unicité (`ProjectiveFamily`), de couverture (`InductiveFamily`), purification complète $\mathbb{E} \mapsto \mathrm{Pure}(\mathbb{E})$ en cônes projectifs/inductifs et polarisation $\mathrm{Pol}(\mathbb{E})$ (Molinier, Chap. 3).
* **Compilateur Logique du 1er Ordre (`logic.py`)** : Syntaxisation (`syntaxize_theory`) d'axiomes logiques ($\forall, \land, =, \text{UniqueKey}, \text{SurjectiveCover}$) en esquisses et sémantisation inverse (`semantize_sketch`) (Molinier, Chap. 5 & 6).
* **Produits tensoriels & Graphes de foncteurs (`tensor.py`)** : Produits et foncteurs tensoriels creux (`tensor_square`, `tensor_square_functors`), pleins (`tensor_full`, `tensor_full_functors`), cartésiens (`tensor_cartesian`) et catégorie des foncteurs $\mathbf{Fonc}(\mathcal{G}, \mathcal{C})$ (`functor_graph`) (C. Lair, *Diagrammes* 43-44 & 47-48).
* **Trames récursives d'ordre $n$ (`trames.py`)** : Prolongements universels ($\mathbf{H}^+$) et co-universels ($\mathbf{H}^-$), clôture héréditaire $[\Sigma]$ (`TrameSystem`), et atlas complet des opérations logiques et de types isolées sans topos : conjonction (`conjunction_trame`), disjonction (`disjunction_trame`), quantificateurs (`existential_trame`, `universal_trame`), négation autonome (`negation_trame`), image (`image_trame`), entiers naturels (`nat_trame`), booléens (`bool_trame`), et types inductifs $\lambda$-calcul 2ᵉ ordre (`list_trame`) (C. Lair, *Diagrammes* 18).
* **Patchworks de degré $n$ (`patchworks.py`)** : Figures attachées $F = (T, \alpha, C)$ (`PatchworkTriangle`, `PatchworkCone`, `PatchworkFigure`), homomorphismes de patchworks (`PatchworkMorphism`) et validation des modèles par $C$-factorisations et $C$-connexions en zigzag (C. Lair, *Diagrammes* 29).
* **Sérialisation JSON & CLI (`io.py`, `__main__.py`)** : Import/export JSON complet et interface en ligne de commande.

## Installation & Démonstration

```bash
pip install --no-build-isolation -e .
```

### Exécuter la suite complète de tests unitaires (30 tests)

```bash
pytest -v
```

### Lancer la démonstration complète (10 chapitres)

```bash
python demo.py
```

Les visualisations HTML interactives sont générées dans `./demo_outputs/` (`group_sketch.html`, `category_sketch.html`, `ring_sketch.html`, `klein_v4.html`, `iso_z4.html`, `ring_z3_mul.html`, `migration_sigma.html`, `graphrag_fusion.html`).

## Utilisation en ligne de commande (CLI)

```bash
python -m isi_sketch info --preset group
python -m isi_sketch export-html --preset category -o category.html
python -m isi_sketch save-preset ring -o ring.json
python -m isi_sketch validate --model z4_add.json
python -m isi_sketch compare --model1 z4_add.json --model2 z4_mul.json --carrier G --op m -o diff.html
python -m isi_sketch migrate --kind sigma --instance source.json --mapping foncteur.json --output-model out.json --report-html rapport.html
```

## Agent IA Neuro-Symbolique (Anti-Hallucination & GraphRAG)

```bash
# Avec un serveur local llama.cpp / Ollama (GPU Vulkan/CUDA ou CPU)
python examples/ai_neuro_symbolic_agent.py --backend openai --url http://127.0.0.1:8080/v1 --model qwen2.5-coder-3b-instruct

# Avec un fichier .gguf quantifié local
python examples/ai_neuro_symbolic_agent.py --backend gguf --model ../isi_ia/isi_lair/models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf

# Avec n'importe quel LLM en ligne (ChatGPT, Claude, Gemini, Mistral) par copier-coller
python examples/ai_neuro_symbolic_agent.py --backend browser
```

## Extensions avancées (Lair & Molinier)

* **Propagateurs & Prototypes engendrés (`prototypes.py`)** : `Propagator`, `NaturalMetamorphosis` et complétion `generate_prototype` (*Diagrammes* 49-50).
* **$\mathcal{J}$-Systèmes tensoriels & enrichis (`enriched.py`)** : `JTensorSystem`, `JEnrichedSystem` et catégories compagnons $\mathbf{A}^*_J$ (*Diagrammes* 43-44).
* **Sémantique effective des Trames (`trames.py`)** : Évaluation des opérateurs de prolongement $a_h, b_h$ via `TrameSemantics` (*Diagrammes* 18).
* **Standards & Protocoles de Patchworks (`patchworks.py`)** : `TransformationStandard` et `ComparisonProtocol` (*Diagrammes* 29).
* **Classification de théories (`logic.py`)** : Détection automatique des théories équationnelles, substantiellement algébriques, existentielles ou géométriques (`classify_theory`, Molinier Chap. 2.5).

## Découverte de Patterns & Raisonnement IA (`ai_discovery.py`)

* **Induction d'esquisses (`discover_sketch_from_data`)** : Découverte automatique des clés d'unicité, des dépendances fonctionnelles cachées (équations de chemins) et des axiomes logiques à partir d'échantillons de données brutes.
* **Alignement souple d'agents (`align_agents_via_patchwork`)** : Réconciliation de vocabulaires hétérogènes entre agents IA via un Patchwork et une C-connexion en zigzag.
* **Raisonnement Monde Ouvert (`TrameOpenWorldReasoner`)** : Déduction non-booléenne sans tiers exclu isolant les faits inconnus via les trames de C. Lair.

## Interface Web Spécialisée (`--mode ai | math | apps`)

Lancez l'interface graphique adaptée à votre usage :

```bash
# 1. Workbench IA Neuro-Symbolique (Découverte de patterns, LLM Anti-Hallucination, Patchworks & Trames)
python -m isi_sketch ui --mode ai

# 2. Laboratoire Mathématique (Explorateur SVG, Isomorphismes de groupes finis, Compilateur Logique & Tenseurs)
python -m isi_sketch ui --mode math

# 3. Assistants Pratiques Grand Public (Fusion CSV/Excel, Audit Devis/Factures, Vérificateur de Planning)
python -m isi_sketch ui --mode apps
```
