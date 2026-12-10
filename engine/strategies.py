"""Les stratégies. Chacune renvoie, pour chaque jour, 1 (on détient l'action) ou 0 (on est en cash)."""
import numpy as np
import pandas as pd


def buy_hold(p):
    return pd.Series(1, index=p.index)


def moyennes_mobiles(p, courte, longue):
    return (p.rolling(courte).mean() > p.rolling(longue).mean()).astype(int)


def rsi(p, periode=14):
    d = p.diff()
    hausse = d.clip(lower=0).rolling(periode).mean()
    baisse = (-d.clip(upper=0)).rolling(periode).mean()
    return 100 - 100 / (1 + hausse / baisse.replace(0, np.nan))


def rebond_rsi(p, periode, achat, vente):
    r = rsi(p, periode).to_numpy()
    pos, dedans = np.zeros(len(r), dtype=int), 0
    for i, v in enumerate(r):
        if not np.isnan(v):
            if v < achat:
                dedans = 1
            elif v > vente:
                dedans = 0
        pos[i] = dedans
    return pd.Series(pos, index=p.index)


def cassure(p, n):
    haut = p.rolling(n).max().shift(1)
    bas = p.rolling(max(n // 2, 5)).min().shift(1)
    pos, dedans = np.zeros(len(p), dtype=int), 0
    for i, (v, h, b) in enumerate(zip(p.to_numpy(), haut.to_numpy(), bas.to_numpy())):
        if not np.isnan(h):
            if v > h:
                dedans = 1
            elif v < b:
                dedans = 0
        pos[i] = dedans
    return pd.Series(pos, index=p.index)


def combo_tendance_risque(p, stop):
    tendance = moyennes_mobiles(p, 10, 50)
    chute = p < p.rolling(20).max() * (1 - stop)
    return (tendance.astype(bool) & ~chute).astype(int)


def catalogue():
    """Toutes les stratégies que le Testeur va essayer : (id, nom, famille, explication, fonction)."""
    s = []
    for c, l in [(5, 20), (10, 50), (20, 50), (20, 100), (50, 200)]:
        s.append((f"mm-{c}-{l}", f"Moyennes mobiles {c}/{l}", "Tendance",
                  f"J'achète quand la moyenne des {c} derniers jours passe au-dessus de celle des {l} jours, je vends dans le cas inverse.",
                  lambda p, c=c, l=l: moyennes_mobiles(p, c, l)))
    for per in (7, 14):
        for a in (25, 30, 40):
            for v in (60, 70, 80):
                s.append((f"rsi-{per}-{a}-{v}", f"RSI {per} ({a}/{v})", "Rebond",
                          f"J'achète quand le RSI {per} jours descend sous {a} (forte baisse), je vends quand il dépasse {v}.",
                          lambda p, per=per, a=a, v=v: rebond_rsi(p, per, a, v)))
    for n in (20, 50, 100):
        s.append((f"cassure-{n}", f"Cassure {n} jours", "Cassure",
                  f"J'achète quand le prix dépasse son plus haut des {n} derniers jours, je vends s'il casse son plus bas des {max(n // 2, 5)} jours.",
                  lambda p, n=n: cassure(p, n)))
    for stop in (0.05, 0.08, 0.12):
        s.append((f"combo-{int(stop * 100)}", f"Combo tendance + stop {int(stop * 100)} %", "Mixte",
                  f"Comme Moyennes mobiles 10/50, mais je vends aussi si le prix chute de {int(stop * 100)} % sous son plus haut des 20 jours.",
                  lambda p, stop=stop: combo_tendance_risque(p, stop)))
    return s


REFERENCE = ("reference", "Acheter et garder", "Référence",
             "J'achète tout le panier le premier jour et je ne touche plus à rien.", buy_hold)
