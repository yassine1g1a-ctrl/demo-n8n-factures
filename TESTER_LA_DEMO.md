# Tester la démo soi-même (10 minutes)

Ce guide permet de rejouer la démo sur votre machine, sans compte externe et sans boîte mail. Toutes les données sont fictives. Les captures ont été prises le 23/12/2026 pendant une exécution réelle (n8n 3.7.5, Docker Desktop sous Windows).

## Prérequis

- Docker Desktop (ou Docker + Docker Compose) démarré.
- Les ports 5678 (n8n) et 8000 (mock de l'API d'extraction) libres.
- Ce dépôt cloné ou téléchargé.

## 1. Démarrer

Dans un terminal, depuis le dossier du dépôt :

```
docker compose up -d
```

Attendez une quinzaine de secondes, puis ouvrez http://localhost:5678.

À la première visite, n8n demande de créer un compte propriétaire. Il est local à votre machine : une adresse fictive et un mot de passe de votre choix suffisent (8 caractères minimum, une majuscule, un chiffre).

## 2. Charger le workflow

Importez `workflows/factures-mail-vers-tableur.json` (menu du workflow, « Import from file »). Le README donne le détail. Limite connue : l'auteur a importé ce fichier en ligne de commande, pas par l'interface web.

Vous obtenez ce schéma. De gauche à droite : réception, filtre PDF, extraction par l'API, mise en forme, écriture du CSV. En bas, la branche d'erreur. Les nœuds grisés (Google Sheets, e-mail, Slack, variante LLM) sont désactivés volontairement.

![Le workflow dans n8n](media/guide/01_workflow.png)

## 3. Lancer le cas nominal

Cliquez sur « Execute workflow » en bas du canvas. Le déclencheur manuel lit les 3 PDF d'exemple et les envoie au mock.

Résultat attendu : les nœuds passent au vert et n8n affiche « Workflow executed successfully ». Les liens indiquent le nombre d'éléments qui passent (3 factures).

![Exécution réussie](media/guide/02_execution_reussie.png)

Ouvrez le dossier `output/` : un fichier `factures_AAAAMMJJ_HHMMSS.csv` vient d'apparaître. Il doit contenir :

| fichier | fournisseur | numéro | total TTC | statut | anomalies |
|---|---|---|---|---|---|
| facture_01_ok.pdf | Atelier Exemple SARL | FA-2026-0101 | 1440 | auto_valide | |
| facture_02_total_incoherent.pdf | Papeterie Fictive SAS | PF-88231 | 430 | a_verifier | total_incoherent |
| facture_03_sans_numero.pdf | Cafe Imaginaire | (vide) | 101.4 | a_verifier | numero_manquant |

Une facture sûre est validée automatiquement. Les deux autres sont marquées à vérifier : aucune alerte ne part sans validation humaine, et les nœuds d'alerte sont désactivés par défaut.

La colonne `expediteur` vaut `test-manuel` (le test n'utilise pas de boîte mail) et les montants sont écrits sans décimale inutile.

## 4. Provoquer une panne

Arrêtez le mock d'extraction :

```
docker compose stop extraction-mock
```

Relancez « Execute workflow ». L'étape d'extraction ne peut plus joindre l'API : les 3 factures partent dans la branche d'erreur, qui écrit dans `output/erreurs.log`.

![Exécution avec le mock arrêté](media/guide/03_execution_erreur.png)

Le journal contient une ligne par facture en échec, par exemple :

```
2026-12-23T22:43:11.523+01:00 | source=extraction | workflow=factures | message=getaddrinfo ENOTFOUND extraction-mock
```

n8n affiche « Workflow executed successfully » parce que l'erreur est prise en charge par le workflow lui-même : l'échec est journalisé au lieu de bloquer le flux. C'est voulu.

## 5. Arrêter

```
docker compose start extraction-mock   # pour refaire un essai
docker compose stop                    # pour tout arrêter, sans rien supprimer
docker compose down -v                 # pour tout effacer, y compris le compte n8n local
```

## Ce que ce test ne couvre pas

- La vraie boîte mail (IMAP), Google Sheets, l'e-mail d'alerte, Slack et la variante avec un modèle de langage : nœuds désactivés ou sans identifiants.
- L'extraction réelle : le mock lit des libellés dans les PDF d'exemple, il n'extrait rien. Le moteur d'extraction est une démo séparée.
- Les vraies factures : dédoublonnage, OCR et RGPD sont à prévoir pour un usage réel (voir « Limites » dans le README).

Une version adaptée à votre cas (votre boîte mail, votre tableur, votre outil d'extraction) peut être réalisée au forfait.
