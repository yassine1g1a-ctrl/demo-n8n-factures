# Démo : factures reçues par mail vers un tableur (n8n + extraction par IA)

Démo de portfolio. Toutes les données sont fictives. Aucun mail n'est envoyé, aucun compte n'est créé par ce dépôt.

**[▶ Voir la démo en vidéo (59 s)](media/demo_n8n_factures.mp4)** : schéma du workflow, CSV produit, journal d'erreurs, et ce qui n'a pas été testé. La vidéo est montée à partir des exécutions réelles du 23/12/2026 : captures de l'interface web de n8n (passage manuel réussi) et résultats de l'exécution en ligne de commande. Ce n'est pas un enregistrement d'écran en continu.

**[Tester la démo soi-même en 10 minutes, avec captures](TESTER_LA_DEMO.md)**

## À quoi sert le flux

Une boîte mail dédiée reçoit des factures en PDF. Le workflow n8n récupère chaque PDF, l'envoie à une API d'extraction (démo sœur : API FastAPI, `POST /documents`), ajoute une ligne par facture dans un tableur, et alerte quand l'API répond `statut = a_verifier`. Les erreurs sont journalisées.

Quand n8n ne suffit pas, le code prend le relais : le tri des pièces jointes est un nœud Code (JavaScript), l'extraction elle-même est un service Python séparé.

## Schéma des étapes

```
Réception des mails (IMAP) ──┐
Déclencheur manuel (test) ─> Lire les PDF d'exemple ┤
                                                     v
                              Filtrer les pièces jointes PDF   (1 élément par PDF)
                                                     v
                              Extraire la facture via l'API    (POST multipart, $env.EXTRACTION_API_URL)
                               │ sortie 1 (succès)                    │ sortie 2 (erreur HTTP)
                               v                                      v
                              Normaliser la ligne               Préparer l'entrée de journal <── Erreur du workflow (Error Trigger)
                               ├─> Convertir en CSV ─> Écrire le CSV (actif)              v
                               ├─> Google Sheets (désactivé)                    Convertir le journal en texte
                               └─> Statut à vérifier ? ─ oui ─> Alerte e-mail (désactivée)       v
                                                              └─> Alerte Slack (désactivée)   Écrire dans erreurs.log (ajout)

Variante non connectée (désactivée) : Extraire le texte du PDF -> Appeler un modèle de langage
```

Le workflow contient 28 nœuds, dont 10 sticky notes qui expliquent chaque étape.

## Contenu du dépôt

- `workflows/factures-mail-vers-tableur.json` : workflow importable.
- `docker-compose.yml` : n8n (image officielle) et le mock d'API.
- `mock_api/` : mock FastAPI de `POST /documents`.
- `samples/` : 3 PDF fictifs, leur script de génération, `sortie_attendue.csv`.
- `scripts/check_workflow.py` : validation statique du JSON.
- `APPRENDRE_N8N.md` : parcours d'apprentissage.

## Importer et tester

1. `docker compose up -d` puis ouvrir http://localhost:5678 (création du compte propriétaire local à la première visite).
2. Menu du workflow > Import from file > `workflows/factures-mail-vers-tableur.json`.
3. Test sans boîte mail : ouvrir le workflow, cliquer « Execute workflow » sur le déclencheur manuel. Il lit `samples/*.pdf` (monté dans `/files/samples`), appelle le mock (`http://extraction-mock:8000`) et écrit un CSV dans `./output/` (monté sur `/files/sorties`). Le résultat doit ressembler à `samples/sortie_attendue.csv` (hors colonne `expediteur`, qui vaut `test-manuel`).
4. Test du mock seul, sans n8n :
   ```
   pip install -r mock_api/requirements.txt
   cd mock_api && uvicorn main:app --port 8000
   curl -F "file=@../samples/facture_01_ok.pdf;type=application/pdf" localhost:8000/documents
   ```

## Credentials à configurer (dans n8n, jamais dans le JSON)

| Nœud | Type de credential | Remarque |
|---|---|---|
| Réception des mails (IMAP) | IMAP | boîte dédiée uniquement ; mot de passe d'application si le fournisseur l'exige |
| Ajouter une ligne (Google Sheets) | Google Sheets OAuth2 | nœud désactivé ; renseigner l'ID du tableur (`A_REMPLACER_ID_DU_TABLEUR`) et l'onglet `Factures` avec les colonnes du CSV d'exemple |
| Alerte par e-mail (SMTP) | SMTP | nœud désactivé ; adresses `exemple.invalid` à remplacer |
| Alerte Slack (webhook) | aucun | nœud désactivé ; URL dans la variable `SLACK_WEBHOOK_URL` |
| Appeler un modèle de langage | Header Auth | variante désactivée ; URL dans `LLM_API_URL` |

Les identifiants de credentials du JSON (`A_CONFIGURER`) sont des valeurs de remplacement : après l'import, rouvrir chaque nœud concerné et choisir le credential créé.

Pour utiliser la vraie API d'extraction à la place du mock : définir `EXTRACTION_API_URL` (sans `/documents` final). Le champ multipart attendu est `file`, comme dans l'API réelle (`POST /documents`).

## Ce qui a été testé ici, et ce qui ne l'a pas été

Exécuté le 23/12/2026 sur un PC Windows (Docker Desktop, n8n 3.7.5, mock FastAPI) :
- Import du workflow dans n8n (`n8n import:workflow`) : réussi.
- Exécution complète du chemin de test (déclencheur manuel, lecture des 3 PDF, appel au mock, normalisation, CSV) via `n8n execute` : statut `success`. Le CSV produit contient les mêmes lignes et les mêmes statuts que `samples/sortie_attendue.csv` (`auto_valide`, `total_incoherent`, `numero_manquant`), avec `expediteur = test-manuel` ; les montants sont écrits sans décimale inutile (1200 au lieu de 1200.0).
- Branche d'erreur : mock arrêté, nouvelle exécution : trois lignes ajoutées à `output/erreurs.log` (`getaddrinfo ENOTFOUND extraction-mock`).
- Défaut corrigé à cette occasion : les deux nœuds d'écriture de fichier utilisaient `n8n-nodes-base.writeBinaryFile`, supprimé des versions récentes de n8n ; ils utilisent maintenant `n8n-nodes-base.readWriteFile` (opération `write`, version 1.1).
- Avant : validation statique avec `scripts/check_workflow.py`, mock lancé avec uvicorn et appelé avec curl, `docker compose config`.

Non testé :
- L'import du fichier JSON par l'interface web : l'import a été fait en ligne de commande (`n8n import:workflow`). Dans l'interface web, seul le passage manuel du déclencheur (bouton « Execute workflow ») a été fait, une fois, le 23/12/2026 : message « Workflow executed successfully », sans relecture des fichiers produits par ce passage.
- La connexion IMAP, Google Sheets, SMTP, Slack, la variante LLM (nœuds désactivés ou sans identifiants).
- Le comportement avec une vraie facture (le mock lit des libellés dans les PDF d'exemple, il n'extrait rien).

## Limites

- Un CSV par exécution (nom horodaté) : pas d'ajout dans un fichier existant. Pour un tableur unique, utiliser l'option Google Sheets.
- Le nœud « Normaliser » type les montants en nombre : une réponse avec montant `null` peut faire échouer l'étape selon la version de n8n (non testé) ; l'erreur serait alors journalisée par l'Error Trigger.
- Pas de dédoublonnage : une facture reçue deux fois produit deux lignes.
- Le mock ne fait pas d'extraction réelle ; il lit des libellés dans les PDF d'exemple (voir `mock_api/main.py`).
- Les alertes sont désactivées par défaut ; aucun anti-spam ni regroupement.
- Pas d'OCR dans le workflow : la qualité dépend de l'API d'extraction ; la variante LLM suppose un PDF avec couche texte.
- Un seul fournisseur de boîte mail testé : aucun (voir plus haut).
- Données personnelles : une vraie boîte de factures contient des données de tiers ; prévoir mentions RGPD, durée de conservation et hébergement avant tout usage réel.

## Script de la vidéo de 2 minutes

- 0:00 à 0:15 : « Une boîte mail reçoit des factures en PDF. Aujourd'hui quelqu'un les ressaisit dans un tableur. Voici le même processus automatisé. » Montrer le schéma du README.
- 0:15 à 0:40 : ouvrir le workflow dans n8n. Parcourir les sticky notes de gauche à droite : réception, filtre PDF, extraction, mise en forme. Préciser que les identifiants sont dans les credentials n8n, pas dans le fichier.
- 0:40 à 1:10 : lancer le déclencheur manuel. Montrer les 3 PDF d'exemple, l'appel à l'API, puis le CSV généré dans `output/`.
- 1:10 à 1:35 : montrer les deux factures `a_verifier` (total incohérent, numéro manquant) et la branche d'alerte, désactivée par défaut. Expliquer pourquoi : aucun envoi sans validation humaine.
- 1:35 à 1:50 : provoquer une erreur (arrêter le mock), relancer, ouvrir `erreurs.log`.
- 1:50 à 2:00 : « Ce qui n'est pas couvert : dédoublonnage, OCR, vraie boîte mail. Je peux l'adapter à votre cas en forfait. » Afficher le contact.

Le workflow a été exécuté pour de vrai le 23/12/2026 (voir « Ce qui a été testé »), en ligne de commande, puis une fois dans l'interface web (passage manuel, message « Workflow executed successfully »). La vidéo publiée (`media/demo_n8n_factures.mp4`) en reprend les résultats.
