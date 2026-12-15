"""MODÈLE de technique pour le Labo Nébula. Copie ce fichier sous un nom sans « _ » au début
(ex. antigravity/techniques/keltner_tendance.py) : le Labo le chargera tout seul au prochain passage.

Règles du contrat :
  - `c` = les prix de CLÔTURE horaires (pandas.Series, index en dates UTC). Rien d'autre (pas de volume pour l'instant).
  - `g` = un dictionnaire avec tes réglages (les clés de PARAMS), choisis et ajustés par le Labo.
  - signaux() renvoie (achat, vente) : deux pandas.Series vrai/faux de la même longueur que `c`.
    achat[i] = True  → on achète à la clôture de l'heure i (si on n'a rien)
    vente[i] = True  → on vend à la clôture de l'heure i (si on détient)
  - INTERDIT de regarder le futur : pas de shift(-1), pas de centre=True, pas de normalisation sur toute la série.
    Le Labo le vérifie automatiquement et refuse la technique sinon.
  - Ne mets PAS stop, objectif, filtre ni suiveur_atr dans PARAMS : le Labo les ajoute et les règle lui-même.
  - Reste rapide : moins de ~50 ms pour 55 000 heures (utilise pandas/numpy, évite les boucles Python).
"""
import pandas as pd  # noqa: F401

NOM = "Nom court affiché sur le site"
IDEE = "Une phrase simple : quand on achète, quand on vend."
REGLES = "Les règles précises, en français."
SOURCE = "https://lien-vers-la-source-serieuse"
PARAMS = {"n": (10, 300), "k": (0.5, 3.0)}   # réglage: (minimum, maximum), tous > 0
ENTIERS = {"n"}                                # réglages qui doivent être des nombres entiers


def signaux(c, g):
    moyenne = c.rolling(g["n"]).mean()
    ecart = c.rolling(g["n"]).std()
    achat = c > moyenne + g["k"] * ecart
    vente = c < moyenne
    return achat, vente
