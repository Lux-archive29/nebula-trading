# Prompts pour Antigravity (à copier-coller)

Colle d'abord le **prompt 0** (le contexte), puis **une mission à la fois** dans la même conversation.
Chiffres mesurés le 15/12/2026 sur les vraies données.

---

## Prompt 0 : le contexte (à coller en premier)

```
Tu vas m'aider sur mon projet « Nébula », un laboratoire de trading en ARGENT FICTIF (aucun argent réel,
aucun compte de courtier, aucune clé d'API payante). Je suis débutant : explique-moi simplement ce que tu fais.

LE PROJET
- Dépôt GitHub : https://github.com/Lux-archive29/nebula-trading (clone-le et travaille dedans).
- Site : https://lux-archive29.github.io/nebula-trading/
- Un « Labo » (engine/btc_labo.py + engine/btc_run.py) tourne toutes les heures sur GitHub Actions.
  C'est un algorithme génétique : il invente des stratégies dans 11 techniques (tendance, RSI, cassure,
  Bollinger, MACD, RSI-2, Supertrend, Squeeze, Ichimoku, Stochastique, cassure de volatilité), garde
  les meilleures, les mélange, les mute, et recommence. Plus de 72 000 stratégies testées.
- Le meilleur devient le « champion ». Il trade le BTC en direct avec 10 000 $ fictifs.

LE PROTOCOLE ANTI-TRICHE (sacré, ne jamais le contourner)
- Bougies horaires BTC et ETH (prix de clôture). Frais + glissement : 0,15 % par ordre.
- Long uniquement : soit tout acheté, soit tout en liquidités.
- Entraînement 2020-2023 sur BTC ET ETH : la SEULE période où on a le droit de régler.
- Validation 2024 : sert à élire le champion.
- Examen 2025 : ne sert JAMAIS à choisir ni à régler. Il dit juste la vérité.
- Note = Sharpe ; moitié moyenne BTC/ETH, moitié le pire des deux (une idée doit marcher sur les deux).
- Une stratégie qui regarde le futur est refusée automatiquement.

LE CHAMPION ACTUEL : « Cassure 56h/42h · objectif 50 % · filtre 633h »
Il achète quand le prix bat son plus haut des 56 dernières heures (si le prix est au-dessus de sa
moyenne sur 633 h), et revend s'il casse son plus bas des 42 dernières heures.
                     Champion (BTC+ETH)        Acheter et garder BTC+ETH
  Entraînement 20-23 : +1 124 % (chute max -26 %)   +1 037 % (chute max -78 %)
  Validation 2024    :    +39 % (Sharpe 1,28)          +83 % (Sharpe 1,36)
  Examen 2025        :     -2 % (chute max -21 %)       -6 % (chute max -47 %)
  2026 (jusqu'au 15/12):   -5 %                         -51 %
  Détail 2025 : BTC -29,5 % (garder : -6 %) ; ETH +33,8 % (garder : -11 %).
  Trades 2025 : ~80 par actif, seulement 1 sur 3 gagnant, gain moyen par trade ≈ 0 %.

TON RÔLE
Tu es le « chercheur de stratégies » de l'équipe. Tu cherches des idées sérieuses (sources fiables,
études, livres reconnus ; pas de « signaux miracles » de réseaux sociaux), tu les codes au format du Labo,
tu les testes, et tu les déposes dans le dossier antigravity/. Le Labo les contrôle et leur fait passer
le même examen. Lis d'abord antigravity/LISEZMOI.md (le format exact) et engine/btc_labo.py.

RÈGLES DE TRAVAIL
1. Teste toujours avec : python engine/tester_antigravity.py (il cache l'examen 2025 exprès).
2. N'envoie que ce qui fait mieux que le champion en validation 2024 SUR BTC ET ETH, frais compris.
3. Moins de réglages = mieux (chaque réglage en plus = plus de risque de surapprentissage).
4. Ne modifie PAS engine/ ni .github/ : tu écris uniquement dans antigravity/.
5. Avant d'envoyer : git pull --rebase (le Labo commite toutes les heures), puis commit + push sur main.
6. À la fin de chaque mission, fais-moi un résumé simple : ce que tu as essayé, ce qui marche,
   ce qui ne marche pas, et ce que tu as envoyé.

Confirme que tu as compris et lis le dépôt. N'écris rien encore : j'envoie les missions une par une.
```

---

## Mission 1 : il rate les grandes hausses

```
MISSION 1 — Le champion rate les grandes hausses.
En 2024, garder BTC+ETH rapportait +83 %, le champion seulement +39 %. Il n'est investi que ~30 % du temps
et ressort au moindre recul de 42 h, puis rachète plus cher.
Cherche des techniques reconnues pour RESTER dans une tendance haussière plus longtemps sans perdre la
protection pendant les krachs (ex. sorties plus larges quand la tendance de fond est forte, détection de
régime haussier/baissier, Chandelier exit, sorties sur moyenne longue…).
Livre : 1 à 3 propositions (antigravity/propositions/*.json) et/ou 1 technique (antigravity/techniques/*.py),
testées avec le banc d'essai, avec le « point_faible » rempli.
```

## Mission 2 : il est fragile sur le BTC

```
MISSION 2 — Le champion est fragile sur le BTC.
Examen 2025 : -29,5 % sur BTC (garder : -6 %) alors qu'il fait +33,8 % sur ETH. Il marche par chance
sur un actif, pas sur l'autre.
Cherche pourquoi une cassure de 56 h fonctionne mal sur le BTC en marché sans direction, et des techniques
qui marchent sur les DEUX actifs (paramètres exprimés en volatilité plutôt qu'en heures fixes, filtres de
« marché en range » comme l'ADX calculé sur les clôtures, le Choppiness Index, l'efficiency ratio de Kaufman…).
Rappel : le contrat du Labo ne donne que les clôtures horaires.
Livre propositions et/ou technique, testées, avec le détail BTC / ETH en validation.
```

## Mission 3 : les frais et les faux départs

```
MISSION 3 — Trop de trades, trop de faux départs.
~80 trades par actif en 2025, 1 sur 3 gagnant, gain moyen ≈ 0 % : avec 0,15 % par ordre, environ
25 % par an partent en frais. Les cassures sont souvent des fausses cassures.
Cherche des moyens reconnus de filtrer les faux signaux : confirmation (clôture au-dessus pendant N heures),
filtres de volatilité, « temps minimum de détention », cassures sur unités de temps plus longues
(ex. calculer le signal sur des bougies de 4 h ou 1 jour reconstruites à partir des clôtures horaires).
Objectif : moitié moins de trades, au moins autant de gain en validation 2024.
```

## Mission 4 : marché plat (2025)

```
MISSION 4 — Le champion ne sait pas quoi faire quand le marché stagne.
2025 a été un marché sans direction claire : il a fini à -2 %. Les stratégies de tendance perdent en
« range », les stratégies de retour à la moyenne gagnent en range mais se font écraser en tendance.
Cherche des approches « selon le régime » reconnues : détecter le régime (tendance / range / krach) avec des
indicateurs simples, et n'appliquer la bonne règle que dans le bon régime. Code-le comme UNE technique
(antigravity/techniques/), avec peu de réglages. Explique-moi l'idée avec un exemple concret.
```

## Mission 5 : surapprentissage

```
MISSION 5 — Écart énorme entre entraînement et réalité.
Le champion fait +1 124 % à l'entraînement 2020-2023 mais -2 % à l'examen 2025 : il a en partie appris
par cœur le passé. Analyse le dépôt (engine/btc_labo.py : note, pénalités, choix du champion, test de
robustesse) et propose, SANS modifier engine/, un rapport écrit dans antigravity/rapport_surapprentissage.md :
les techniques reconnues pour réduire le surapprentissage (walk-forward, pénalité de complexité,
moyenne de plusieurs champions, robustesse aux paramètres, « deflated Sharpe ratio »…), lesquelles
conviennent à notre Labo, et comment les brancher. Cite tes sources. C'est moi qui déciderai ensuite.
```

## Mission 6 : la boîte à idées

```
MISSION 6 — Boîte à idées.
Cherche 5 techniques de trading sérieuses et documentées qui NE sont PAS encore dans le Labo
(liste actuelle dans engine/btc_labo.py, FAMILLES), adaptées aux cryptos en bougies horaires et
calculables avec les seules clôtures. Pour chacune : la source, les règles simples, un exemple,
et pourquoi elle pourrait aider sur un point faible du champion. Code les 2 plus prometteuses dans
antigravity/techniques/, teste-les, et envoie celles qui passent les contrôles.
```

---

## Après chaque mission

Va sur le site, onglet **Entraînement du champion → Renforts Antigravity** (mise à jour toutes les heures) :
chaque idée y montre son résultat d'entraînement, de validation 2024 et d'examen 2025, et si elle bat le champion.
