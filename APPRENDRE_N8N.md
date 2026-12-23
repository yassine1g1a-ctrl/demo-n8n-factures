# Apprendre n8n en environ 8 heures

Parcours pour un développeur qui connaît déjà Python et les API HTTP. Les liens ci-dessous viennent de l'index officiel `https://docs.n8n.io/llms.txt` (consulté le 14/12/2026) ; je n'ai lu que leurs intitulés, pas leur contenu en détail. Pour tout le reste (pages de chaque nœud : IMAP, Google Sheets, Convert to File, Error Trigger, etc.), aller sur https://docs.n8n.io et utiliser la recherche : je n'ai pas pu vérifier d'URL précise pour ces pages.

## Concepts clés (1 h)

- Nœud, connexion, exécution ; un nœud traite une liste d'éléments (items) `json` + `binary`.
- Expressions `{{ ... }}` et variables (`$json`, `$('Nom du nœud').item`, `$env`).
- Credentials : stockés dans n8n, jamais dans le workflow.
- Branches, fusion, boucles ; sortie d'erreur d'un nœud ; Error Trigger.
- Données épinglées (pinned data) pour développer sans relancer les déclencheurs.

Lectures : https://docs.n8n.io/build-your-first-workflow.md, https://docs.n8n.io/key-concept-glossary.md, https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation.md, https://docs.n8n.io/build/flow-logic.md, https://docs.n8n.io/build/understand-workflows/understand-executions.md, https://docs.n8n.io/build/work-with-data/pin-and-mock-data.md, https://docs.n8n.io/build/understand-workflows/create-and-edit-credentials.md

Cours officiels : https://docs.n8n.io/learning-paths.md

## Installation locale (30 min)

`docker-compose.yml` de cette démo, ou https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose.md. Variables d'environnement : https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables.md

## 5 exercices progressifs (environ 6 h 30)

1. Extraction de documents (1 h 30). Manual Trigger, lecture d'un PDF depuis le disque, HTTP Request multipart vers l'API d'extraction (le mock de cette démo), affichage du JSON. Objectif : comprendre items, binaire, expressions. Pas de compte requis.
2. Tri de mails (1 h 30). Déclencheur IMAP sur une boîte de test que tu crées toi-même, filtrage des pièces jointes avec un nœud Code, étiquetage ou routage par sujet avec un nœud IF/Switch. Objectif : boucler sur les pièces jointes. Utilise des mails fictifs uniquement.
3. Appel d'API LLM (1 h 30). Extraire le texte d'un PDF, appeler un modèle de langage en HTTP Request avec un credential Header Auth, exiger une réponse JSON, valider les champs dans un nœud Code ; gérer la réponse invalide par une sortie d'erreur. Objectif : fiabiliser une sortie non déterministe. Surveiller le coût des appels. Pour l'approche par nœuds IA de n8n : https://docs.n8n.io/build/integrate-ai/understand-ai-components.md
4. Tableur (1 h). Écrire les résultats dans un CSV local, puis dans Google Sheets (compte de test). Objectif : mapping de colonnes, ajout vs mise à jour (clé de dédoublonnage = numéro de facture). Voir le nœud Google Sheets via la recherche de docs.n8n.io.
5. Alertes et erreurs (1 h). Branche « a_verifier » vers un webhook ou un e-mail (testé d'abord vers une adresse à toi), Error Trigger qui journalise, workflow d'erreur dédié. Objectif : un flux qui échoue proprement. Lecture : https://docs.n8n.io/build/flow-logic/handle-errors-gracefully.md

## Pour finir (30 min)

- Documenter avec des sticky notes : https://docs.n8n.io/build/understand-workflows/workflow-components/add-notes-and-documentation.md
- Nœud Code : https://docs.n8n.io/build/code-in-n8n/using-the-code-node.md
- Exporter le workflow en JSON, le relire pour vérifier qu'aucun secret n'y figure (`python3 scripts/check_workflow.py`).

## Repères de mise en production (hors des 8 h)

Hébergement, sauvegarde des credentials, mise à jour de version, licence selon l'usage (voir https://docs.n8n.io/choose-how-to-use-n8n.md) : à étudier avant de livrer à un client.
