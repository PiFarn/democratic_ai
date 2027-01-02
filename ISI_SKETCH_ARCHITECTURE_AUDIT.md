ISI_SKETCH — AUDIT ARCHITECTURAL

Version : 0.1 — Audit préliminaire
Projet : democratic_ai / isi_sketch
Référence : branche main
Statut : En cours de validation

1. Finalité

isi_sketch vise à réunir quatre ambitions dans une architecture unifiée :

Implémenter effectivement des structures mathématiques issues de la théorie des esquisses et des travaux catégoriques.
Construire un moteur de raisonnement neuro-symbolique.
Développer un système d'intelligence artificielle capable de découvrir, structurer et faire évoluer des connaissances.
Fournir une architecture logicielle ouverte, extensible et vérifiable.

La cohérence mathématique, la modularité et la vérifiabilité constituent les principes fondamentaux du projet.

2. État initial

État communiqué par le développeur :

Indicateur	Valeur
Modules déclarés dans la carte	35
Fichiers Python dans democratic_ai	27
Tests réussis	44
Tests échoués	0
Temps des tests	5,13 s
CLI	Fonctionnelle
Accélération C++	Disponible

Ces résultats constituent une référence expérimentale initiale.

Ils ne constituent pas une preuve de correction mathématique générale.

3. Architecture générale

Le projet comprend les ensembles fonctionnels suivants :

3.1 Noyau catégorique
core
enriched
families
free
lazy
tensor
prototypes
3.2 Structures relationnelles et logiques
cql
logic
trames
patchworks
io
library
3.3 Raisonnement et découverte
ai_discovery
guardrail
llm_agent
mes
agent_orchestrator
3.4 Applications et intégration
apps
code_architect
llm_setup
web_researcher
web_ui
mcp_server
main
3.5 Accélération native
cpp_accel
3.6 Exemples

Huit programmes applicatifs sont présents dans examples/.

4. Architecture prescrite

La carte de dépendances fournie par le développeur constitue le contrat architectural de référence.

Les règles impératives sont :

Le graphe des dépendances internes doit être un DAG strict.
Le noyau métier ne doit importer aucune interface UI ou CLI.
Les signatures des API publiques doivent rester compatibles.
Toute modification doit disposer de tests associés.
5. Architecture constatée

Une extraction AST effectuée sur le dépôt identifie 27 fichiers Python dans democratic_ai.

Les dépendances observées correspondent globalement à la carte prescrite.

Les dépendances suivantes sont notamment confirmées :

cql → core, free
logic → cql, families
ai_discovery → core, cql, families, logic, patchworks, trames
agent_orchestrator → ai_discovery, code_architect, mes
mcp_server → agent_orchestrator, code_architect, mes
web_researcher → agent_orchestrator
web_ui → agent_orchestrator, ai_discovery, apps, code_architect, library, llm_agent, llm_setup, web_researcher

Aucun cycle n'a été détecté dans l'extraction communiquée.

La conformité complète reste à établir.

6. Analyse du noyau

Le module core ne présente aucune dépendance interne détectée.

C'est une propriété architecturale particulièrement positive.

Il constitue le socle sur lequel reposent les structures catégoriques et les modules mathématiques supérieurs.

Cette indépendance doit être conservée.

7. Analyse de la façade publique

Le fichier democratic_ai/init.py expose une grande partie des fonctionnalités du package.

Il constitue une façade publique centralisée.

Points positifs :

Accès simplifié aux structures mathématiques.
API utilisateur relativement ergonomique.
Centralisation des exports principaux.

Points à améliorer :

Certains symboles sont importés après la déclaration de all.
La distinction entre API garantie et API simplement accessible n'est pas entièrement explicite.
L'importation du package entraîne le chargement de nombreuses fonctionnalités.

Une stratégie de compatibilité devra précéder toute modification.

8. Analyse de code_architect

Le module possède déjà :

ArchitectureReport.
Extraction AST.
Détection de cycles.
Analyse de plusieurs langages.
Comparaison avec Git HEAD.
Simulation de modifications.
Génération de prompts de réparation.
Installation d'un hook pre-push.

Cependant, plusieurs limitations sont identifiées.

8.1 Imports Python

L'extraction actuelle ne couvre pas correctement toutes les formes d'importation.

En particulier :

import absolu avec ast.Import ;
import relatif sans module explicite ;
résolution complète des packages imbriqués.
8.2 Nommage des modules

L'utilisation de Path.stem entraîne une perte de la hiérarchie des packages.

Il faut adopter des noms qualifiés.

8.3 Modules ignorés

Les fichiers init.py sont exclus de l'analyse.

Cela empêche notamment de vérifier complètement les dépendances introduites par les façades.

8.4 Compatibilité des API

Les suppressions d'API sont détectées mais ne participent pas actuellement à la décision is_safe_to_push.

Cette anomalie doit être corrigée.

8.5 Politique architecturale

Les interdictions de dépendances sont actuellement répétées dans plusieurs interfaces.

Une politique centralisée est nécessaire.

9. Analyse des interfaces

Les interfaces identifiées sont :

CLI : main
Web : web_ui
MCP : mcp_server

Les dépendances observées respectent globalement le sens attendu.

Les imports d'interfaces dans main sont légitimes.

Le principe à préserver est l'orientation des dépendances vers le noyau métier et non l'inverse.

10. Accélération C++

Le package cpp_accel contient :

init.py
graph_sat.cpp
libgraph_sat.so

La disponibilité du moteur natif a été confirmée par le développeur.

Les tests différentiels entre les implémentations Python et C++ restent à approfondir.

11. Forces identifiées
Noyau mathématique indépendant.
Architecture modulaire.
Dépendances globalement conformes à la carte prescrite.
Tests automatisés fonctionnels.
CLI opérationnelle.
Accélération native disponible.
Présence d'un mécanisme de garde-fou architectural.
Séparation générale entre structures mathématiques et interfaces.
Absence de dépendances obligatoires supplémentaires annoncée dans la configuration du package.
12. Faiblesses identifiées

Priorité P0 :

Extraction incomplète des dépendances Python.
Vérification insuffisante des API publiques supprimées.
Absence de contrôle exhaustif des dépendances autorisées.

Priorité P1 :

Façade publique trop chargée.
Politique architecturale dispersée.
Nommage des modules insuffisamment précis.
Vérification différentielle C++/Python à approfondir.

Priorité P2 :

Documentation architecturale à centraliser.
Formalisation du contrat des API publiques.
Amélioration de la visualisation du graphe architectural.
13. Plan de consolidation
Phase A — Architecture
Analyse complète des imports.
Graphe qualifié.
Vérification du DAG.
Contrôle des dépendances autorisées.
Contrôle des API publiques.
Tests automatiques des invariants.
Phase B — Mathématiques
Vérification des fondements catégoriques.
Vérification des migrations CQL.
Vérification des structures logiques.
Vérification des trames et patchworks.
Tests des propriétés mathématiques attendues.
Phase C — Certification
Introduction d'un système de certificats.
Traçabilité des hypothèses.
Distinction entre preuve et vérification expérimentale.
Validation neuro-symbolique structurée.
14. Conclusion

isi_sketch dispose déjà d'une architecture substantielle et fonctionnelle.

La priorité n'est pas une reconstruction, mais une consolidation progressive.

La phase A doit rendre les garanties architecturales automatiques et fiables.

La phase B doit établir la solidité mathématique des structures effectivement implémentées.

La phase C doit fournir un système transversal de certification.

Aucune modification ne devra compromettre les API existantes ni introduire de cycles de dépendances.
