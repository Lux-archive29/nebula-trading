# 🕳️ Nébula

Un bot de trading **en argent fictif** pour apprendre : 22 agents (dont 18 déjà actifs) testent des stratégies sur 6 actions, gardent celles qui résistent au surapprentissage, et gèrent un portefeuille fictif de 10 000 €. Le tout s'affiche dans une app en forme de galaxie.

> ⚠️ Aucun argent réel. Le bot n'est relié à aucun courtier et ne connaît aucun mot de passe.

## Ouvrir l'app
1. Sur cette page GitHub : bouton vert **Code** → **Download ZIP**.
2. Décompresse le fichier.
3. Ouvre le dossier `app`, puis double-clique sur **`index.html`**. L'app s'ouvre dans ton navigateur (pas besoin d'internet).

Les données se mettent à jour chaque soir sur GitHub. Pour voir les nouvelles, retélécharge le ZIP.

## Comment ça marche
Chaque soir de semaine à 23h30 (heure de Paris), GitHub lance le **Bot du soir** (onglet **Actions**) :

| Étape | Agents | Fichier |
|---|---|---|
| 1. Récupérer les prix et tout convertir en euros | Collecteur de prix, Nettoyeur | `engine/donnees.py` |
| 2. Tester 29 stratégies sur 2020-2024, vérifier sur 2025 | Testeur, Juge anti-chance, Comparateur, Multi-années | `engine/test_selection.py` |
| 3. Lire les graphiques du jour | Tendance, Rebond, Cassure, Volatilité, Volume, Explicateur | `engine/analyse.py` |
| 4. Passer les ordres fictifs, protéger le capital | Trader fictif, Gardien des pertes, Calculateur de mise, Diversification, Comptable | `engine/portefeuille.py` |
| 5. Tout écrire pour l'app | Cerveau, Journaliste | `engine/run.py` → `app/data.js` |

Le portefeuille fictif est sauvegardé dans `state/`. Tous les réglages (actions suivies, frais, limite de perte) sont dans `engine/config.py`.

## Lancer à la main
- Sur GitHub : **Actions** → **Bot du soir** → **Run workflow**.
- Sur ton ordinateur (Python 3) :
  ```
  pip install -r requirements.txt
  python engine/run.py          # vrais prix
  python engine/run.py --demo   # prix inventés, pour tester
  ```

## Tout arrêter
**Actions** → **Bot du soir** → **⋯** → **Disable workflow**.
