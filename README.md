# `isi_sketch` — Théorie des Esquisses & Modélisation Catégorique en Python

`isi_sketch` est une bibliothèque Python haute performance dédiée à la **théorie des esquisses d'Ehresmann** (*sketches*), à la saturation automatique de graphes compositifs, à la validation de modèles dans \(\mathbf{Set}\) (finis ou infinis) et à la **migration fonctorielle de bases de données**.

## Fonctionnalités principales

* **Noyau optimisé (`core.py`)** : Structures immuables (`@dataclass(frozen=True, slots=True)`), cache de composition en O(1), validation des foncteurs, cônes limites et cocônes colimites (via backtracking élagué et Union-Find).
* **Saturation automatique (`GraphBuilder`)** : Clôture par composition et congruence de chemins à partir de générateurs et d'équations.
* **Modèles infinis & Catégorie \(\mathbf{Mod}(\mathcal{S}, \mathbf{Set})\) (`lazy.py`)** : Support des ensembles infinis et fonctions `Callable` (`LazySetModel`), déduction automatique des produits et flèches médiatrices (`from_generators`), composition de morphismes (`g @ f`) et identités.
* **Bibliothèque standard & Isomorphismes (`library.py`)** : Esquisses et constructeurs prêts à l'emploi (`group`, `category`, `ring`), recherche rapide d'isomorphismes (`find_isomorphism`) par invariants d'endomorphismes, et export visuel HTML/SVG autonome.
* **Modèles libres (`free.py`)** : Construction automatique du modèle initial engendré par des générateurs et des relations (`FreeModelBuilder`).
* **Bases de données catégoriques (`cql.py`)** : Définition de schémas relationnels (`RelationalSchema`), vérification d'intégrité référentielle, triplet complet des migrations fonctorielles (\(\Sigma_F \dashv \Delta_F \dashv \Pi_F\)) et génération de rapports HTML (`export_migration_report`).
* **IA Neuro-Symbolique & Guardrails (`guardrail.py`)** : Vérificateur anti-hallucination (`CategoricalGuardrail`) validant les sorties JSON des LLM contre les contraintes relationnelles d'une esquisse avec boucle d'auto-correction (`refine_loop`) et consolidation GraphRAG via \(\Sigma_F\).
* **Sérialisation JSON & CLI (`io.py`, `__main__.py`)** : Sauvegarde/chargement complet des esquisses, modèles et foncteurs et outil en ligne de commande.

## Installation & Démonstration

Depuis le répertoire contenant `pyproject.toml` :

```bash
pip install --no-build-isolation -e .
```

### Lancer la démonstration complète (7 chapitres)

```bash
python demo.py
```

Ce script exécute tous les cas d'usage et génère dans `./demo_outputs/` les visualisations HTML interactives :
* `group_sketch.html`, `category_sketch.html`, `ring_sketch.html` : diagrammes vectoriels des esquisses standard.
* `klein_v4.html`, `ring_z3_mul.html` : tableaux de bord avec tables de Cayley colorées.
* `iso_z4.html` : comparaison visuelle d'isomorphisme avec réalignement automatique par bijection.
* `graphrag_fusion.html` : fusion de sous-graphes extraits par IA (GraphRAG \(\Sigma_F\)).
* `migration_sigma.html` : rapport comparatif avant/après migration fonctorielle \(\Sigma_F\).

### Exécuter la suite de tests unitaires

```bash
pytest -v
```

## Utilisation en ligne de commande (CLI)

```bash
# Afficher les informations d'une esquisse prédéfinie
python -m isi_sketch info --preset group

# Exporter le diagramme vectoriel d'une esquisse en HTML autonome
python -m isi_sketch export-html --preset category -o category.html

# Sauvegarder une esquisse prédéfinie en JSON
python -m isi_sketch save-preset ring -o ring.json

# Valider un modèle JSON sauvegardé
python -m isi_sketch validate --model z4_add.json

# Comparer deux modèles JSON et générer la comparaison des tables de Cayley
python -m isi_sketch compare --model1 z4_add.json --model2 z4_mul.json --carrier G --op m -o diff.html

# Exécuter une migration de base de données (delta, sigma ou pi)
python -m isi_sketch migrate --kind sigma --instance source.json --mapping foncteur.json --output-model out.json --report-html rapport.html
```
