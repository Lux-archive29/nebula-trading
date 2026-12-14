"""Le Labo crypto : il invente des stratégies, les teste sur BTC et ETH 2020-2023, garde les meilleures,
les fait « se reproduire » (mélange + petites modifications) et recommence.
Chaque passage repart de la population précédente : il s'améliore tout seul.

Garde-fou anti-surapprentissage :
  - ENTRAÎNEMENT  : 2020 → 2023, sur BTC ET ETH (hausse, krach 2022, reprise) : le seul que l'évolution voit
  - VALIDATION    : 2024 (sert à choisir le champion)
  - EXAMEN FINAL  : 2025 (jamais utilisé pour choisir : il dit seulement la vérité)
Une stratégie doit marcher sur les deux actifs : sa note mélange la moyenne et le pire des deux.
"""
import hashlib
import json
import random
import time

import numpy as np
import pandas as pd

FRAIS = 0.001 + 0.0005  # 0,1 % de frais + 0,05 % de glissement par ordre
HEURES_AN = 24 * 365
VERSION = 2
ACTIFS = {"BTCUSDT": "BTC", "ETHUSDT": "ETH"}
PERIODES = {
    "entrainement": ("2020-01-01", "2023-12-31 23:00"),
    "validation": ("2024-01-01", "2024-12-31 23:00"),
    "examen": ("2025-01-01", "2025-12-31 23:00"),
    "recent": ("2026-01-01", "2100-01-01"),
}

FAMILLES = {
    "tendance": {"nom": "Suivi de tendance", "params": {"rapide": (3, 200), "lente": (20, 900)},
                 "idee": "Acheter quand la moyenne courte passe au-dessus de la moyenne longue."},
    "rsi": {"nom": "Rebond RSI", "params": {"periode": (4, 60), "achat": (10, 45), "vente": (55, 90)},
            "idee": "Acheter après une forte baisse (RSI bas), revendre après une forte hausse."},
    "cassure": {"nom": "Cassure", "params": {"entree": (12, 600), "sortie": (6, 300)},
                "idee": "Acheter quand le prix bat son plus haut récent, vendre s'il casse son plus bas."},
    "bollinger": {"nom": "Retour à la moyenne", "params": {"n": (10, 300), "k": (1.0, 3.5)},
                  "idee": "Acheter quand le prix tombe très en dessous de sa moyenne, revendre au retour."},
    "macd": {"nom": "MACD", "params": {"rapide": (5, 60), "lente": (20, 250), "signal": (5, 60)},
             "idee": "Acheter quand l'élan du prix (MACD) repasse au-dessus de sa ligne de signal."},
}
COMMUNS = {"stop": (0.01, 0.20), "objectif": (0.02, 0.50), "filtre": (50, 1200)}
ENTIERS = {"rapide", "lente", "periode", "entree", "sortie", "n", "signal", "filtre"}


# ---------------------------------------------------------------- génomes
def _tirer(nom, bornes):
    lo, hi = bornes
    v = float(np.exp(random.uniform(np.log(lo), np.log(hi)))) if nom in ENTIERS or nom == "filtre" else random.uniform(lo, hi)
    return int(round(v)) if nom in ENTIERS else round(v, 3)


def nouveau(famille=None):
    famille = famille or random.choice(list(FAMILLES))
    g = {"famille": famille}
    for k, b in FAMILLES[famille]["params"].items():
        g[k] = _tirer(k, b)
    for k, b in COMMUNS.items():
        g[k] = _tirer(k, b) if random.random() < 0.5 else 0
    return corriger(g)


def corriger(g):
    if g["famille"] in ("tendance", "macd") and g["lente"] <= g["rapide"] * 1.3:
        g["lente"] = int(g["rapide"] * 1.3) + 2
    if g["famille"] == "cassure":
        g["sortie"] = min(g["sortie"], g["entree"])
    return g


def muter(g, force=0.25):
    e = dict(g)
    for k, b in {**FAMILLES[g["famille"]]["params"], **COMMUNS}.items():
        if random.random() < 0.4:
            if k in COMMUNS and random.random() < 0.15:
                e[k] = 0 if e[k] else _tirer(k, b)
                continue
            if not e[k]:
                continue
            v = e[k] * float(np.exp(random.gauss(0, force)))
            v = min(max(v, b[0]), b[1])
            e[k] = int(round(v)) if k in ENTIERS else round(v, 3)
    return corriger(e)


def croiser(a, b):
    if a["famille"] != b["famille"]:
        return muter(a)
    return corriger({k: random.choice([a[k], b[k]]) for k in a})


def cle(g):
    return hashlib.md5(json.dumps(g, sort_keys=True).encode()).hexdigest()[:10]


def nommer(g):
    f, p = g["famille"], g
    base = {
        "tendance": lambda: f"Tendance {p['rapide']}h/{p['lente']}h",
        "rsi": lambda: f"RSI {p['periode']}h ({p['achat']:.0f}/{p['vente']:.0f})",
        "cassure": lambda: f"Cassure {p['entree']}h/{p['sortie']}h",
        "bollinger": lambda: f"Retour moyenne {p['n']}h ×{p['k']:.1f}",
        "macd": lambda: f"MACD {p['rapide']}/{p['lente']}/{p['signal']}",
    }[f]()
    extras = []
    if g.get("stop"):
        extras.append(f"stop {g['stop'] * 100:.0f} %")
    if g.get("objectif"):
        extras.append(f"objectif {g['objectif'] * 100:.0f} %")
    if g.get("filtre"):
        extras.append(f"filtre {g['filtre']}h")
    return base + (" · " + " · ".join(extras) if extras else "")


def expliquer(g):
    t = FAMILLES[g["famille"]]["idee"]
    if g.get("stop"):
        t += f" Vend si la perte atteint {g['stop'] * 100:.0f} %."
    if g.get("objectif"):
        t += f" Encaisse le gain à +{g['objectif'] * 100:.0f} %."
    if g.get("filtre"):
        t += f" N'achète que si le prix est au-dessus de sa moyenne sur {g['filtre']} heures ({g['filtre'] / 24:.0f} jours)."
    return t


# ---------------------------------------------------------------- simulation
def _rsi(c, n):
    d = c.diff()
    h = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    b = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + h / b.replace(0, np.nan))


def signaux(g, c):
    f = g["famille"]
    if f == "tendance":
        haut = c.rolling(g["rapide"]).mean() > c.rolling(g["lente"]).mean()
        return haut, ~haut
    if f == "rsi":
        r = _rsi(c, g["periode"])
        return r < g["achat"], r > g["vente"]
    if f == "cassure":
        return c > c.rolling(g["entree"]).max().shift(1), c < c.rolling(g["sortie"]).min().shift(1)
    if f == "bollinger":
        m, s = c.rolling(g["n"]).mean(), c.rolling(g["n"]).std()
        return c < m - g["k"] * s, c > m
    if f == "macd":
        macd = c.ewm(span=g["rapide"], adjust=False).mean() - c.ewm(span=g["lente"], adjust=False).mean()
        sig = macd.ewm(span=g["signal"], adjust=False).mean()
        return macd > sig, macd < sig
    raise ValueError(f)


def positions(g, c):
    """Pour chaque heure : 1 si on détient du BTC après la clôture, 0 sinon (décidé à la clôture)."""
    entree, sortie = signaux(g, c)
    filtre = (c > c.rolling(g["filtre"]).mean()).to_numpy() if g.get("filtre") else np.ones(len(c), bool)
    e, s, px = entree.fillna(False).to_numpy(), sortie.fillna(False).to_numpy(), c.to_numpy()
    stop, obj = g.get("stop") or 0, g.get("objectif") or 0
    pos = np.zeros(len(c), np.int8)
    dedans, prix_entree = 0, 0.0
    for i in range(len(c)):
        if dedans:
            perf = px[i] / prix_entree - 1
            if s[i] or (stop and perf <= -stop) or (obj and perf >= obj):
                dedans = 0
        elif e[i] and filtre[i]:
            dedans, prix_entree = 1, px[i]
        pos[i] = dedans
    return pd.Series(pos, index=c.index)


def rendements(pos, c):
    p = pos.shift(1).fillna(0).to_numpy()  # la position décidée à la clôture vaut pour l'heure suivante
    r = c.pct_change().fillna(0).to_numpy()
    chg = np.abs(np.diff(p, prepend=0))
    return pd.Series(p * r - chg * FRAIS, index=c.index), pd.Series(chg, index=c.index)


def stats(r, chg):
    if len(r) < 2:
        return None
    cap = (1 + r).cumprod()
    sd = r.std()
    n = float(chg.sum())
    return {
        "rendement": round(float(cap.iloc[-1] - 1), 4),
        "sharpe": round(float(r.mean() / sd * np.sqrt(HEURES_AN)) if sd > 0 else 0.0, 2),
        "pire_chute": round(float((cap / cap.cummax() - 1).min()), 4),
        "trades": int(n // 2 + n % 2),
        "annees": round(len(r) / HEURES_AN, 2),
        "exposition": None,
    }


def _par_periode(r, chg, pos):
    out = {}
    for nom, (d, f) in PERIODES.items():
        m = (r.index >= pd.Timestamp(d, tz="UTC")) & (r.index <= pd.Timestamp(f, tz="UTC"))
        st = stats(r[m], chg[m])
        if st:
            st["exposition"] = round(float(pos[m].mean()), 3)
        out[nom] = st
    return out


def evaluer(g, prix):
    """prix = {symbole: série des clôtures}. Renvoie les stats du panier 50/50 par période,
    et dans « actifs » les stats de chaque actif."""
    rs, chgs, poss, actifs = [], [], [], {}
    for sym, c in prix.items():
        pos = positions(g, c) if g is not None else pd.Series(1, index=c.index)
        r, chg = rendements(pos, c)
        actifs[ACTIFS[sym]] = _par_periode(r, chg, pos)
        rs.append(r), chgs.append(chg), poss.append(pos)
    r = pd.concat(rs, axis=1).fillna(0).mean(axis=1)
    chg = pd.concat(chgs, axis=1).fillna(0).sum(axis=1)
    pos = pd.concat(poss, axis=1).fillna(0).mean(axis=1)
    out = _par_periode(r, chg, pos)
    out["actifs"] = actifs
    return out


def _note(s):
    if not s:
        return -9
    note = s["sharpe"]
    if s["trades"] < 3 * max(s["annees"], 0.3):
        note -= 1.5           # trop peu d'ordres : résultat dû au hasard
    if s["pire_chute"] < -0.45:
        note -= 1.0           # chute insupportable
    note -= max(0, s["trades"] / max(s["annees"], 0.1) - 180) * 0.005  # les frais mangent tout
    return note


def score(ev, periode="entrainement"):
    """La note que l'évolution cherche à maximiser (sur l'entraînement uniquement) :
    moitié moyenne des actifs, moitié le pire actif. Une stratégie doit marcher partout."""
    notes = [_note(a[periode]) for a in ev["actifs"].values()]
    return round(0.5 * float(np.mean(notes)) + 0.5 * min(notes), 3)


def score_validation(ev):
    return score(ev, "validation")


# ---------------------------------------------------------------- évolution
def evoluer(etat, c, budget_s=420, taille=40):
    """Fait tourner des générations jusqu'à épuisement du budget de temps."""
    t0 = time.time()
    pop = etat.get("population") or [nouveau() for _ in range(taille)]
    memo = {}

    def note(g):
        k = cle(g)
        if k not in memo:
            memo[k] = (evaluer(g, c), g)
        ev = memo[k][0]
        return score(ev)

    gens = 0
    while time.time() - t0 < budget_s:
        notes = sorted(((note(g), g) for g in pop), key=lambda x: -x[0])
        elite = [g for _, g in notes[:6]]

        def tournoi():
            a, b = random.sample(notes[:max(10, taille // 2)], 2)
            return a[1] if a[0] > b[0] else b[1]
        enfants = []
        while len(enfants) < taille - len(elite) - 4:
            enfants.append(muter(croiser(tournoi(), tournoi()) if random.random() < 0.5 else tournoi()))
        pop = elite + enfants + [nouveau() for _ in range(4)]  # 4 « immigrants » pour garder de la diversité
        gens += 1
    for g in pop:
        note(g)
    etat["population"] = pop
    return gens, memo


def mettre_a_jour(etat, c, budget_s=420):
    gens, memo = evoluer(etat, c, budget_s)
    temple = {h["id"]: h for h in etat.get("temple", [])}
    for k, (ev, g) in memo.items():
        temple[k] = {"id": k, "genome": g, "nom": nommer(g), "famille": g["famille"], "stats": ev,
                     "score": score(ev), "score_val": score_validation(ev)}
    # on réévalue les anciens (les données récentes changent)
    for h in temple.values():
        if h["id"] not in memo:
            h["stats"] = evaluer(h["genome"], c)
            h["score"], h["score_val"] = score(h["stats"]), score_validation(h["stats"])
    classement = sorted(temple.values(), key=lambda h: -h["score"])
    # Temple de la renommée : les 40 meilleurs à l'entraînement, en gardant de la variété de familles
    garde, par_fam, vus = [], {}, set()
    for h in classement:
        st = h["stats"]
        # deux stratégies qui font exactement les mêmes ordres sont des doublons : on n'en garde qu'une
        empreinte = (st["entrainement"]["rendement"], st["entrainement"]["trades"], h["score_val"])
        if empreinte in vus:
            continue
        vus.add(empreinte)
        if par_fam.get(h["famille"], 0) < 12:
            garde.append(h)
            par_fam[h["famille"]] = par_fam.get(h["famille"], 0) + 1
        if len(garde) >= 40:
            break
    etat["temple"] = garde

    # Le Juge de validation choisit le champion parmi les 15 meilleurs à l'entraînement
    candidats = [h for h in garde[:15] if h["score"] > 0]
    meilleur = max(candidats, key=lambda h: h["score_val"], default=None)
    ancien = next((h for h in garde if etat.get("champion") and h["id"] == etat["champion"]), None)
    if ancien is None and etat.get("champion_info"):
        ancien = etat["champion_info"]
        ancien["stats"] = evaluer(ancien["genome"], c)
        ancien["score"], ancien["score_val"] = score(ancien["stats"]), score_validation(ancien["stats"])
    change = False
    if meilleur and (ancien is None or meilleur["score_val"] > ancien["score_val"] + 0.05):
        change = ancien is None or meilleur["id"] != ancien["id"]
        ancien = meilleur
    if ancien:
        etat["champion"], etat["champion_info"] = ancien["id"], ancien
        ancien["robustesse"] = robustesse(ancien["genome"], c)
    etat["generations"] = etat.get("generations", 0) + gens
    etat["testees"] = etat.get("testees", 0) + len(memo)
    etat.setdefault("progression", []).append({
        "t": pd.Timestamp.now(tz="UTC").isoformat(timespec="minutes"), "generations": etat["generations"],
        "meilleur_entrainement": garde[0]["score"] if garde else None,
        "champion_validation": ancien["score_val"] if ancien else None,
        "champion": ancien["nom"] if ancien else None})
    etat["progression"] = etat["progression"][-300:]
    return gens, len(memo), change


def robustesse(g, c, n=10):
    """Testeur de robustesse : on bouge chaque réglage de ±15 %. Une vraie bonne stratégie
    reste bonne ; une stratégie « apprise par cœur » s'effondre."""
    base = score(evaluer(g, c))
    rng_state = random.getstate()
    random.seed(cle(g))
    notes = [score(evaluer(muter(g, force=0.15), c)) for _ in range(n)]
    random.setstate(rng_state)
    moy = float(np.mean(notes))
    return {"score_base": base, "score_voisins": round(moy, 3),
            "ratio": round(moy / base, 2) if base > 0 else None}


def courbe(g, prix, pas="1D"):
    """Courbe du panier 50/50 (stratégie) contre « garder les deux » (référence)."""
    rs, refs = [], []
    for c in prix.values():
        r, _ = rendements(positions(g, c), c)
        rs.append(r)
        refs.append(c.pct_change().fillna(0))
    cap = (1 + pd.concat(rs, axis=1).fillna(0).mean(axis=1)).cumprod().resample(pas).last()
    ref = (1 + pd.concat(refs, axis=1).fillna(0).mean(axis=1)).cumprod().resample(pas).last()
    return {"dates": [d.strftime("%Y-%m-%d") for d in cap.index], "strategie": [round(float(v), 4) for v in cap],
            "reference": [round(float(v), 4) for v in ref]}


def buy_hold(prix):
    return evaluer(None, prix)
