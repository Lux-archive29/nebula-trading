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
EMPRUNT_H = 0.0001 / 8   # pari à la baisse : coût d'emprunt (funding Binance par défaut 0,01 % / 8 h)
STOP_BAISSE = 0.10        # stop obligatoire d'un pari à la baisse s'il n'en a pas (la perte n'a pas de limite)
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
# Techniques trouvées sur le web (voir TECHNIQUES plus bas pour les sources et exemples)
FAMILLES.update({
    "rsi2": {"nom": "RSI 2 de Connors", "params": {"periode": (2, 6), "seuil": (2, 20), "sortie_mm": (3, 72)},
             "idee": "Acheter un repli très court (RSI 2 très bas), revendre dès que le prix repasse au-dessus d'une moyenne courte."},
    "supertrend": {"nom": "Supertrend", "params": {"atr_n": (5, 120), "mult": (1.0, 6.0)},
                   "idee": "Rester acheté tant que le prix reste au-dessus d'une ligne qui suit la tendance à distance de volatilité (ATR)."},
    "squeeze": {"nom": "Squeeze Bollinger/Keltner", "params": {"n": (10, 200), "k_bb": (1.5, 2.5), "k_kc": (1.0, 2.5)},
                "idee": "Quand le marché se comprime (bandes de Bollinger dans le canal de Keltner), acheter la sortie par le haut."},
    "ichimoku": {"nom": "Ichimoku", "params": {"tenkan": (6, 60), "kijun": (20, 200)},
                 "idee": "Acheter quand la ligne rapide (tenkan) passe au-dessus de la lente (kijun) et que le prix est au-dessus du nuage."},
    "stochastique": {"nom": "Stochastique", "params": {"k": (5, 120), "d": (3, 20), "bas": (5, 30), "haut": (70, 95)},
                     "idee": "Acheter quand le %K recroise le %D vers le haut en zone basse, revendre en zone haute."},
    "volbreak": {"nom": "Cassure de volatilité (Larry Williams)", "params": {"portee": (6, 72), "k": (0.3, 1.5), "sortie_mm": (6, 120)},
                 "idee": "Acheter quand le prix dépasse le prix d'il y a N heures + une fraction de l'amplitude récente."},
})
COMMUNS = {"stop": (0.01, 0.20), "objectif": (0.02, 0.50), "filtre": (50, 1200), "suiveur_atr": (1.5, 8.0),
           # contexte (0 = ignoré) : peur/euphorie du marché crypto et tension dans l'actualité mondiale
           "fg_haut": (55, 95), "fg_bas": (5, 45), "tension": (0.5, 3.0)}
BINAIRES = {"baisse"}  # 1 = a aussi le droit de parier à la baisse
CONTEXTE = {}          # {"fg": série journalière 0-100, "tension": série journalière (écart à la normale)}
ENTIERS = {"rapide", "lente", "periode", "entree", "sortie", "n", "signal", "filtre", "seuil", "sortie_mm", "fg_haut", "fg_bas",
           "atr_n", "tenkan", "kijun", "d", "bas", "haut", "portee"}
ENTIERS_FAM = {"k": {"stochastique"}}

TECHNIQUES = [
    {"cle": "tendance", "nom": "Croisement de moyennes mobiles", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/moving-averages-simple-and-exponential",
     "regles": "Achat quand la moyenne courte croise au-dessus de la longue ; vente au croisement inverse.",
     "exemple": "Moyennes 50 et 200 jours (le « golden cross ») : en 2020, le BTC croise vers le haut à ~9 000 $ et reste acheté une bonne partie de la hausse."},
    {"cle": "cassure", "nom": "Tortues (canal de Donchian)", "source": "https://www.ig.com/en/trading-opportunities/turtle-trading--what-is-it-and-what-are-the-rules--180904",
     "regles": "Achat quand le prix bat son plus haut des 20 (ou 55) derniers jours ; sortie s'il casse son plus bas des 10 (ou 20) jours ; stop à 2 ATR.",
     "exemple": "Le BTC passe au-dessus de son plus haut des 20 jours à 30 000 $ : on achète. Il retombe sous son plus bas des 10 jours : on sort, même en perte."},
    {"cle": "rsi", "nom": "RSI classique (30/70)", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/relative-strength-index-rsi",
     "regles": "Achat quand le RSI 14 descend sous 30 (survendu) ; vente au-dessus de 70 (suracheté).",
     "exemple": "Après une chute de 15 % en 3 jours, le RSI tombe à 25 : on achète en pariant sur un rebond."},
    {"cle": "rsi2", "nom": "RSI 2 de Larry Connors", "source": "https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2",
     "regles": "Seulement si le prix est au-dessus de sa moyenne 200 jours : achat quand le RSI 2 passe sous 10 ; sortie quand le prix repasse au-dessus de sa moyenne 5 jours.",
     "exemple": "Le marché est en tendance haussière, mais 2 jours de baisse font tomber le RSI 2 à 4 : on achète le repli, on revend 3 jours plus tard au retour sur la moyenne."},
    {"cle": "bollinger", "nom": "Retour à la moyenne (Bollinger)", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/bollinger-bands",
     "regles": "Achat quand le prix sort sous la bande basse (moyenne − 2 écarts-types) ; vente au retour sur la moyenne.",
     "exemple": "Une mèche brutale fait passer le BTC 2 écarts-types sous sa moyenne 20 jours : on achète, on revend quand il revient à la moyenne."},
    {"cle": "macd", "nom": "MACD", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/macd-moving-average-convergence-divergence-oscillator",
     "regles": "Achat quand la ligne MACD (12/26) croise au-dessus de sa ligne de signal (9) ; vente au croisement inverse.",
     "exemple": "Après une baisse, le MACD repasse au-dessus du signal : l'élan revient, on achète."},
    {"cle": "supertrend", "nom": "Supertrend", "source": "https://www.barchart.com/education/technical-indicators/supertrend",
     "regles": "Ligne à 3 ATR sous le prix qui ne fait que monter tant que la tendance tient. Achat quand le prix passe au-dessus, vente quand il casse dessous.",
     "exemple": "Réglage classique 10 périodes × 3 : la ligne suit le BTC à distance pendant la hausse et le fait sortir quand la tendance se retourne."},
    {"cle": "squeeze", "nom": "Squeeze Bollinger / Keltner (TTM)", "source": "https://medium.com/mudrex/bollinger-band-and-keltner-channel-trading-strategy-4772f47f06d7",
     "regles": "Quand les bandes de Bollinger rentrent dans le canal de Keltner, le marché se comprime. Achat à la libération si le prix casse par le haut.",
     "exemple": "Le BTC stagne 2 semaines entre 60 000 et 62 000 $, les bandes se resserrent, puis il casse 62 500 $ : on achète l'explosion de volatilité."},
    {"cle": "ichimoku", "nom": "Ichimoku Kinko Hyo", "source": "https://www.oanda.com/us-en/skills-and-insights/education/technical-analysis/indicators-and-oscillators/ichimoku-cloud-trading-guide-key-strategies/",
     "regles": "Achat quand la tenkan (9) croise au-dessus de la kijun (26) avec le prix au-dessus du nuage ; sortie quand le prix repasse dans le nuage.",
     "exemple": "Le prix sort du nuage par le haut, la tenkan croise la kijun : les 3 signaux sont alignés, on achète."},
    {"cle": "stochastique", "nom": "Oscillateur stochastique", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/stochastic-oscillator",
     "regles": "%K = position du prix dans son range récent. Achat quand %K recroise %D vers le haut sous 20 ; vente au-dessus de 80.",
     "exemple": "Le BTC est collé en bas de son range de 14 jours (%K à 8), puis %K remonte au-dessus de %D : on achète."},
    {"cle": "volbreak", "nom": "Cassure de volatilité (Larry Williams)", "source": "https://www.luxalgo.com/library/concept/volatility-breakout/",
     "regles": "Achat quand le prix dépasse l'ouverture + une fraction (ex. 0,6) de l'amplitude de la veille.",
     "exemple": "Hier le BTC a bougé de 2 000 $. Aujourd'hui il ouvre à 60 000 $ : on achète s'il dépasse 61 200 $."},
    {"cle": "suiveur_atr", "nom": "Stop suiveur ATR (Chandelier)", "source": "https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/chandelier-exit",
     "regles": "Module de sortie, combinable avec toutes les techniques : on sort si le prix tombe à plus de 3 ATR sous son plus haut depuis l'achat.",
     "exemple": "Acheté à 50 000 $, le BTC monte à 70 000 $ ; avec un ATR de 2 000 $, le stop remonte à 64 000 $ et protège le gain."},
]


# ---------------------------------------------------------------- génomes
def _entier(nom, famille=None):
    return nom in ENTIERS or famille in ENTIERS_FAM.get(nom, ())


def _tirer(nom, bornes, famille=None):
    lo, hi = bornes
    v = float(np.exp(random.uniform(np.log(lo), np.log(hi)))) if _entier(nom, famille) else random.uniform(lo, hi)
    return int(round(v)) if _entier(nom, famille) else round(v, 3)


def nouveau(famille=None):
    famille = famille or random.choice(list(FAMILLES))
    g = {"famille": famille}
    for k, b in FAMILLES[famille]["params"].items():
        g[k] = _tirer(k, b, famille)
    for k, b in COMMUNS.items():
        g[k] = _tirer(k, b) if random.random() < (0.5 if k in ("stop", "objectif", "filtre", "suiveur_atr") else 0.2) else 0
    g["baisse"] = int(random.random() < 0.3)
    return corriger(g)


def corriger(g):
    if g["famille"] in ("tendance", "macd") and g["lente"] <= g["rapide"] * 1.3:
        g["lente"] = int(g["rapide"] * 1.3) + 2
    if g["famille"] == "cassure":
        g["sortie"] = min(g["sortie"], g["entree"])
    if g["famille"] == "ichimoku" and g["kijun"] <= g["tenkan"]:
        g["kijun"] = g["tenkan"] * 2 + 1
    if g["famille"] == "squeeze" and g["k_kc"] >= g["k_bb"]:
        g["k_kc"] = round(g["k_bb"] * 0.75, 3)
    for k in COMMUNS:
        g.setdefault(k, 0)
    g["baisse"] = int(bool(g.get("baisse")))
    return g


def muter(g, force=0.25):
    e = dict(g)
    for k, b in {**FAMILLES[g["famille"]]["params"], **COMMUNS}.items():
        if random.random() < 0.4:
            if k in COMMUNS and random.random() < 0.15:
                e[k] = 0 if e.get(k) else _tirer(k, b)
                continue
            if not e.get(k):
                continue
            v = e[k] * float(np.exp(random.gauss(0, force)))
            v = min(max(v, b[0]), b[1])
            e[k] = int(round(v)) if _entier(k, g["famille"]) else round(v, 3)
    if random.random() < 0.08:
        e["baisse"] = 1 - int(bool(e.get("baisse")))
    return corriger(e)


def croiser(a, b):
    if a["famille"] != b["famille"]:
        return muter(a)
    return corriger({k: random.choice([a.get(k, 0), b.get(k, 0)]) for k in set(a) | set(b)})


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
        "rsi2": lambda: f"RSI-2 Connors ({p['periode']}h < {p['seuil']}, sortie MM {p['sortie_mm']}h)",
        "supertrend": lambda: f"Supertrend {p['atr_n']}h ×{p['mult']:.1f}",
        "squeeze": lambda: f"Squeeze {p['n']}h (BB {p['k_bb']:.1f} / KC {p['k_kc']:.1f})",
        "ichimoku": lambda: f"Ichimoku {p['tenkan']}/{p['kijun']}",
        "stochastique": lambda: f"Stochastique {p['k']}/{p['d']} ({p['bas']}/{p['haut']})",
        "volbreak": lambda: f"Cassure de volatilité {p['portee']}h ×{p['k']:.2f}",
    }.get(f, lambda: FAMILLES[f]["nom"] + " (" + ", ".join(f"{k} {p[k]}" for k in FAMILLES[f]["params"]) + ")")()
    extras = []
    if g.get("stop"):
        extras.append(f"stop {g['stop'] * 100:.0f} %")
    if g.get("objectif"):
        extras.append(f"objectif {g['objectif'] * 100:.0f} %")
    if g.get("filtre"):
        extras.append(f"filtre {g['filtre']}h")
    if g.get("suiveur_atr"):
        extras.append(f"suiveur {g['suiveur_atr']:.1f} ATR")
    if g.get("fg_haut"):
        extras.append(f"euphorie < {g['fg_haut']}")
    if g.get("fg_bas"):
        extras.append(f"peur > {g['fg_bas']}")
    if g.get("tension"):
        extras.append(f"tension < {g['tension']:.1f}")
    if g.get("baisse"):
        extras.append("⇅ hausse et baisse")
    return base + (" · " + " · ".join(extras) if extras else "")


def expliquer(g):
    t = FAMILLES[g["famille"]]["idee"]
    if g.get("stop"):
        t += f" Vend si la perte atteint {g['stop'] * 100:.0f} %."
    if g.get("objectif"):
        t += f" Encaisse le gain à +{g['objectif'] * 100:.0f} %."
    if g.get("filtre"):
        t += f" N'achète que si le prix est au-dessus de sa moyenne sur {g['filtre']} heures ({g['filtre'] / 24:.0f} jours)."
    if g.get("suiveur_atr"):
        t += f" Stop suiveur : sort si le prix recule de {g['suiveur_atr']:.1f} fois la volatilité (ATR) sous son plus haut depuis l'achat."
    if g.get("baisse"):
        t += (" Parie aussi à la baisse : quand le signal de vente arrive" + (" et que le prix est sous sa moyenne longue" if g.get("filtre") else "")
              + f", il vend à découvert (stop obligatoire à {(g.get('stop') or STOP_BAISSE) * 100:.0f} %).")
    if g.get("fg_haut"):
        t += f" N'achète pas quand le marché crypto est en euphorie (indice Fear & Greed au-dessus de {g['fg_haut']})."
    if g.get("fg_bas"):
        t += f" Ne parie pas à la baisse en pleine panique (Fear & Greed sous {g['fg_bas']})."
    if g.get("tension"):
        t += f" N'achète pas quand les actualités mondiales parlent anormalement de guerre et de crise (tension au-dessus de {g['tension']:.1f})."
    return t


# ---------------------------------------------------------------- simulation
def _rsi(c, n):
    d = c.diff()
    h = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    b = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + h / b.replace(0, np.nan))


EXTERNES = {}  # techniques apportées par Antigravity (engine/antigravity.py les branche ici)


def signaux(g, c):
    f = g["famille"]
    if f in EXTERNES:
        return EXTERNES[f](c, g)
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
    if f == "rsi2":
        return _rsi(c, g["periode"]) < g["seuil"], c > c.rolling(g["sortie_mm"]).mean()
    if f == "supertrend":
        haut = _supertrend(c.to_numpy(), _atr(c, g["atr_n"]).to_numpy(), g["mult"])
        h = pd.Series(haut, index=c.index)
        return h, ~h
    if f == "squeeze":
        m, sd, atr = c.rolling(g["n"]).mean(), c.rolling(g["n"]).std(), _atr(c, g["n"])
        serre = (m + g["k_bb"] * sd) < (m + g["k_kc"] * atr * 1.5)
        libere = serre.shift(1, fill_value=False) & ~serre
        return libere & (c > m), c < m
    if f == "ichimoku":
        mid = lambda n: (c.rolling(n).max() + c.rolling(n).min()) / 2  # noqa: E731
        tk, kj = mid(g["tenkan"]), mid(g["kijun"])
        a = ((tk + kj) / 2).shift(g["kijun"])
        b = mid(g["kijun"] * 2).shift(g["kijun"])
        haut_nuage, bas_nuage = np.maximum(a, b), np.minimum(a, b)
        return (tk > kj) & (c > haut_nuage), (c < bas_nuage) | (tk < kj)
    if f == "stochastique":
        lo, hi = c.rolling(g["k"]).min(), c.rolling(g["k"]).max()
        k = 100 * (c - lo) / (hi - lo).replace(0, np.nan)
        d = k.rolling(g["d"]).mean()
        croise_haut = (k > d) & (k.shift(1) <= d.shift(1))
        return croise_haut & (k < g["bas"] + 15), k > g["haut"]
    if f == "volbreak":
        ref = c.shift(g["portee"])
        amplitude = (c.rolling(g["portee"]).max() - c.rolling(g["portee"]).min()).shift(g["portee"])
        return c > ref + g["k"] * amplitude, c < c.rolling(g["sortie_mm"]).mean()
    if f == "macd":
        macd = c.ewm(span=g["rapide"], adjust=False).mean() - c.ewm(span=g["lente"], adjust=False).mean()
        sig = macd.ewm(span=g["signal"], adjust=False).mean()
        return macd > sig, macd < sig
    raise ValueError(f)


def _atr(c, n):
    """Volatilité moyenne (ATR) calculée sur les clôtures horaires."""
    return c.diff().abs().rolling(int(n)).mean()


def _supertrend(px, atr, mult):
    haut = np.zeros(len(px), bool)
    ligne_bas, ligne_haut, tendance = np.nan, np.nan, False
    for i in range(len(px)):
        if np.isnan(atr[i]):
            continue
        bas = px[i] - mult * atr[i]
        hautb = px[i] + mult * atr[i]
        ligne_bas = bas if np.isnan(ligne_bas) or px[i - 1] < ligne_bas else max(bas, ligne_bas)
        ligne_haut = hautb if np.isnan(ligne_haut) or px[i - 1] > ligne_haut else min(hautb, ligne_haut)
        if tendance and px[i] < ligne_bas:
            tendance = False
        elif not tendance and px[i] > ligne_haut:
            tendance = True
        haut[i] = tendance
    return haut


def _contexte(nom, index):
    """Série de contexte alignée sur les heures des prix (valeur de la VEILLE : jamais d'information future)."""
    ser = CONTEXTE.get(nom)
    if ser is None or not len(ser):
        return np.full(len(index), np.nan)
    h = ser.copy()
    h.index = h.index + pd.Timedelta(days=1)  # la note du jour J n'est utilisable qu'à partir de J+1
    return h.reindex(h.index.union(index)).ffill().reindex(index).to_numpy(dtype=float)


def positions(g, c, journal=None):
    """Pour chaque heure : 1 = acheté, -1 = parié à la baisse, 0 = en liquidités (décidé à la clôture).
    Si `journal` est une liste, on y note chaque trade avec la raison de sortie."""
    entree, sortie = signaux(g, c)
    if g.get("filtre"):
        mm = c.rolling(g["filtre"]).mean()
        f_haut, f_bas = (c > mm).to_numpy(), (c < mm).to_numpy()
    else:
        f_haut = f_bas = np.ones(len(c), bool)
    ok_long, ok_court = np.ones(len(c), bool), np.ones(len(c), bool)
    if g.get("fg_haut") or g.get("fg_bas"):
        fg = _contexte("fg", c.index)
        if g.get("fg_haut"):
            ok_long &= ~(fg > g["fg_haut"])
        if g.get("fg_bas"):
            ok_court &= ~(fg < g["fg_bas"])
    if g.get("tension"):
        ok_long &= ~(_contexte("tension", c.index) > g["tension"])
    e, s, px = entree.fillna(False).to_numpy(), sortie.fillna(False).to_numpy(), c.to_numpy()
    baisse = bool(g.get("baisse"))
    stop, obj, suiv = g.get("stop") or 0, g.get("objectif") or 0, g.get("suiveur_atr") or 0
    atr = _atr(c, 48).to_numpy() if suiv else None
    pos = np.zeros(len(c), np.int8)
    sens, prix_entree, extreme, i_entree = 0, 0.0, 0.0, 0
    for i in range(len(c)):
        sorti_sur_stop = False
        if sens:
            extreme = max(extreme, px[i]) if sens > 0 else min(extreme, px[i])
            perf = sens * (px[i] / prix_entree - 1)
            st = stop or (STOP_BAISSE if sens < 0 else 0)
            raison = None
            if st and perf <= -st:
                raison = f"stop de perte ({-st * 100:.0f} %)"
            elif obj and perf >= obj:
                raison = f"objectif atteint (+{obj * 100:.0f} %)"
            elif suiv and atr[i] == atr[i] and sens * (px[i] - extreme) < -suiv * atr[i]:
                raison = "stop suiveur ATR"
            elif (s[i] if sens > 0 else e[i]):
                raison = "signal de vente" if sens > 0 else "signal d'achat (fin du pari à la baisse)"
            if raison:
                if journal is not None:
                    journal.append({"i_entree": i_entree, "i_sortie": i, "prix_entree": float(prix_entree), "sens": int(sens),
                                    "prix_sortie": float(px[i]), "resultat": float(perf), "sortie": raison})
                sorti_sur_stop = not raison.startswith("signal")
                sens = 0
        if not sens and not sorti_sur_stop:
            if e[i] and f_haut[i] and ok_long[i]:
                sens = 1
            elif baisse and s[i] and f_bas[i] and ok_court[i]:
                sens = -1
            if sens:
                prix_entree, extreme, i_entree = px[i], px[i], i
        pos[i] = sens
    if sens and journal is not None:
        journal.append({"i_entree": i_entree, "i_sortie": None, "prix_entree": float(prix_entree), "sens": int(sens),
                        "prix_sortie": float(px[-1]), "resultat": float(sens * (px[-1] / prix_entree - 1)), "sortie": "toujours en cours"})
    return pd.Series(pos, index=c.index)


def rendements(pos, c):
    p = pos.shift(1).fillna(0).to_numpy()  # la position décidée à la clôture vaut pour l'heure suivante
    r = c.pct_change().fillna(0).to_numpy()
    chg = np.abs(np.diff(p, prepend=0))
    return pd.Series(p * r - chg * FRAIS - (p < 0) * EMPRUNT_H, index=c.index), pd.Series(chg, index=c.index)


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
            st["exposition"] = round(float(pos[m].abs().mean()), 3)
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
    pos = pd.concat(poss, axis=1).fillna(0).abs().mean(axis=1)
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
def evoluer(etat, c, budget_s=420, taille=40, graines=()):
    """Fait tourner des générations jusqu'à épuisement du budget de temps.
    `graines` : stratégies proposées de l'extérieur (Antigravity), ajoutées à la population de départ."""
    t0 = time.time()
    pop = [corriger(dict(g)) for g in etat.get("population", []) if g.get("famille") in FAMILLES] or [nouveau() for _ in range(taille)]
    pop += [corriger(dict(g)) for g in graines]
    presentes = {g["famille"] for g in pop}
    pop += [nouveau(f) for f in FAMILLES if f not in presentes for _ in range(2)]  # nouvelles techniques : on leur donne une chance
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


def mettre_a_jour(etat, c, budget_s=420, graines=()):
    gens, memo = evoluer(etat, c, budget_s, graines=graines)
    temple = {h["id"]: h for h in etat.get("temple", []) if h["famille"] in FAMILLES}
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
        empreinte = (round(st["entrainement"]["rendement"], 2), st["entrainement"]["trades"] // 3, round(h["score_val"], 1))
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
    if ancien is None and (etat.get("champion_info") or {}).get("famille") in FAMILLES:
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
