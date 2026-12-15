# Dossier Antigravity : comment proposer des idées au Labo Nébula

Ce dossier est la « boîte aux lettres » entre Antigravity et le Labo. Toutes les heures, le Labo
(GitHub Actions, `engine/btc_run.py`) lit ce dossier, contrôle ce qu'il y trouve, et fait passer
à chaque idée **exactement le même examen** qu'à ses propres stratégies. Les résultats s'affichent
sur le site, onglet **Entraînement du champion → Renforts Antigravity**.

## Le protocole (à ne jamais contourner)

| Période | Années | Sert à |
|---|---|---|
| Entraînement | 2020 → 2023, BTC **et** ETH | la seule période sur laquelle on a le droit de régler |
| Validation | 2024 | choisir le champion |
| Examen | 2025 | dire la vérité. **Jamais utilisé pour choisir ou régler** |
| Récent | 2026 | suivi en direct |

- Bougies **horaires**, prix de clôture. Frais + glissement : **0,15 % par ordre** (achat ou vente).
- Long uniquement (acheté ou en liquidités), tout le capital ou rien.
- Note d'une stratégie = Sharpe annualisé, moitié moyenne BTC/ETH, moitié le pire des deux
  (une idée doit marcher sur les deux). Pénalités : moins de 3 trades/an, pire chute au-delà de -45 %,
  plus de 180 trades/an.
- Un nouveau champion n'est élu que s'il fait mieux en validation 2024 (avec une marge de 0,05).

## 1. Proposer un réglage d'une technique existante → `propositions/<nom>.json`

```json
{
  "titre": "Cassure plus lente pour moins de faux départs",
  "point_faible": "Trop de trades : les frais mangent le gain",
  "pourquoi": "Explication simple, avec la source si possible.",
  "genome": {"famille": "cassure", "entree": 120, "sortie": 60,
             "stop": 0, "objectif": 0, "filtre": 900, "suiveur_atr": 0}
}
```

Familles et réglages possibles (bornes dans `engine/btc_labo.py`, `FAMILLES` et `COMMUNS`) :
`tendance` (rapide, lente), `rsi` (periode, achat, vente), `cassure` (entree, sortie),
`bollinger` (n, k), `macd` (rapide, lente, signal), `rsi2` (periode, seuil, sortie_mm),
`supertrend` (atr_n, mult), `squeeze` (n, k_bb, k_kc), `ichimoku` (tenkan, kijun),
`stochastique` (k, d, bas, haut), `volbreak` (portee, k, sortie_mm), plus les techniques `ag_<fichier>` que tu ajoutes.
Réglages communs (0 = désactivé) : `stop` (0,01-0,20), `objectif` (0,02-0,50), `filtre` (50-1200 h,
n'achète que si le prix est au-dessus de sa moyenne sur N heures), `suiveur_atr` (1,5-8, stop suiveur ATR).
Les durées sont en **heures**. Une valeur hors bornes est ramenée dans les bornes.

## 2. Ajouter une nouvelle technique → `techniques/<nom>.py`

Copie `techniques/_modele.py` (les fichiers qui commencent par `_` sont ignorés). Le contrat :
`signaux(c, g)` reçoit les clôtures horaires `c` et les réglages `g`, et renvoie `(achat, vente)`,
deux séries vrai/faux. Le Labo ajoute lui-même stop, objectif, filtre et suiveur, puis fait évoluer les réglages.

Contrôles automatiques : le fichier doit se charger, renvoyer la bonne forme, et **ne pas regarder le futur**
(on compare ses signaux sur un historique coupé et complet). Sinon il est refusé, avec la raison sur le site.
Une erreur ne casse jamais le Labo.

## 3. Tester avant d'envoyer

```bash
pip install -r requirements.txt
python engine/tester_antigravity.py            # vraies données (Binance), il faut internet
python engine/tester_antigravity.py --demo     # prix inventés, juste pour vérifier que ça tourne
```

Le banc d'essai montre seulement l'entraînement et la validation, comparés au champion et à « acheter et garder ».
L'examen 2025 reste caché exprès.

## 4. Envoyer

`git pull --rebase` (le Labo commite toutes les heures), puis commit + push sur `main`.
Le prochain passage horaire (à hh:07 UTC) prend l'idée en compte.
