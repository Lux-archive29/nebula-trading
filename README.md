# 🕳️ Nébula

Un bot de trading **en argent fictif** pour apprendre : 22 agents (dont 18 déjà actifs) testent des stratégies sur 6 actions, gardent celles qui résistent au surapprentissage, et gèrent un portefeuille fictif de 10 000 €. Le tout s'affiche dans une app en forme de galaxie.

> ⚠️ Aucun argent réel. Le bot n'est relié à aucun courtier et ne connaît aucun mot de passe.

## Le site
👉 **https://lux-archive29.github.io/nebula-trading/** (mis à jour toutes les heures)

## Le Labo BTC (toutes les heures, `engine/btc_run.py`)
Le Labo invente des stratégies BTC, les note sur **janvier-août 2024**, garde les meilleures, les mélange et les modifie (algorithme génétique), et recommence. Sa population est sauvegardée dans `state/btc_labo.json` : chaque passage repart de là, il s'améliore tout seul.

Garde-fou anti-surapprentissage : le champion est choisi sur **septembre-décembre 2024** (validation), et passe un **examen final sur 2025** qui ne sert jamais à choisir. Le champion trade ensuite le BTC en direct, en argent fictif (10 000 $). Le compte rendu (ce qui marche très bien, ce qui marche, ce qu'il faut améliorer) est écrit à chaque passage.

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
  python engine/btc_run.py --demo --budget 30   # Labo BTC, 30 s, prix inventés
  ```

## Tout arrêter
**Actions** → **Bot du soir** ou **Labo BTC** → **⋯** → **Disable workflow**.
