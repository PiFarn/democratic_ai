# `isi_sketch` (`lair_sketch`) — Esquisses, Trames, Patchworks & IA Neuro-Symbolique

`isi_sketch` est une bibliothèque Python dédiée aux fondements catégoriques développés par **Charles Ehresmann**, **Christian Lair** (*graphes à composition, dualité, esquisses, systèmes tensoriels/enrichis, trames d'ordre $n$ et patchworks*) et **Alain Molinier** (*correspondance logique du premier ordre ↔ esquisses, purification et polarisation*), étendue aux **bases de données catégoriques** (D. Spivak) et aux **guardrails neuro-symboliques pour l'IA**.

## Architecture & Modules

* **Noyau optimisé (`core.py`)** : Graphes à composition (`CompositiveGraph`), dualité ($\mathcal{G}^{\mathrm{op}}$, $f^{\mathrm{op}}$), saturation par classes de chemins (`GraphBuilder`), foncteurs, cônes limites (`Cone`), cocônes colimites (`Cocone`) et validation de modèles dans $\mathbf{Set}$ (`SetModel`).
* **Modèles infinis & Catégorie $\mathbf{Mod}(\mathcal{S}, \mathbf{Set})$ (`lazy.py`)** : Ensembles infinis et générateurs (`LazySetModel`), déduction automatique des produits (`from_generators`) et composition de transformations naturelles (`SetModelMorphism`).
* **Bibliothèque standard & Visualisation (`library.py`)** : Esquisses et constructeurs prêts à l'emploi (`group`, `category`, `ring`), détection d'isomorphismes (`find_isomorphism`) et tableaux de bord HTML/SVG autonomes.
* **Modèles libres (`free.py`)** : Construction par point fixe et congruence du modèle initial engendré par générateurs et relations (`FreeModelBuilder`).
* **Bases de données catégoriques (`cql.py`)** : Schémas relationnels (`RelationalSchema`), intégrité référentielle, triplet complet des migrations adjointes ($\Sigma_F \dashv \Delta_F \dashv \Pi_F$) et rapports HTML comparatifs (`export_migration_report`).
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

### Exécuter la suite complète de tests unitaires (21 tests)

```bash
pytest -v
```

### Lancer la démonstration complète (9 chapitres)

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
