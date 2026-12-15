"""Le conseil des agents : six « conseillers » tirés des méthodes d'ex-traders, branchés sur le champion.

Le champion propose une direction (acheter, parier à la baisse, sortir). Les agents décident s'il en a le droit,
avec quelle taille, et où sortir. Leurs réglages viennent des pros et sont FIGÉS (pas optimisés sur le passé).

  1. risque   — Gardien du risque (Seykota, Turtles) : stop à 2 N, taille = 1 % du capital ÷ distance au stop
  2. tendance — Filtre grande tendance (Tudor Jones) : pas d'achat sous la moyenne 200 jours, pas de baisse au-dessus
  3. raison   — « Pas de raison, pas de trade » (Turtles, Raschke) : ignore une entrée si la précédente dans le même
                sens a gagné, pause de 24 h après chaque sortie
  4. contexte — Sentinelle du contexte (Coates, Druckenmiller) : pas d'entrée si la volatilité 24 h dépasse 2 fois la
                normale ; demi-taille en euphorie (achat) ou en panique (baisse)
  5. series   — Gardien des séries : demi-taille après 3 pertes d'affilée ou 10 % de chute, pause de 30 jours à -20 %
  6. sortie   — Gestionnaire de sortie (Raschke, Seykota) : stop suiveur à 3 N, sortie si rien ne se passe en 48 h

N = amplitude moyenne d'une journée (plus haut - plus bas sur 24 h, moyenne sur 20 jours), comme le « N » des Turtles.
"""
import numpy as np
import pandas as pd

import btc_labo as labo

AGENTS = {
    "risque": {"nom": "Gardien du risque", "inspire": "Ed Seykota, les Turtles", "type": "défense",
               "regle": "Stop à 2 N avant l'entrée ; taille = 1 % du capital ÷ distance au stop (jamais plus de 100 %)."},
    "tendance": {"nom": "Filtre grande tendance", "inspire": "Paul Tudor Jones", "type": "sélection",
                 "regle": "Pas d'achat sous la moyenne 200 jours, pas de pari à la baisse au-dessus ; sort si le prix la traverse à contresens."},
    "raison": {"nom": "« Pas de raison, pas de trade »", "inspire": "Turtles, Linda Raschke", "type": "sélection",
               "regle": "Ignore une entrée si la précédente dans le même sens a gagné ; pause de 24 h après chaque sortie."},
    "contexte": {"nom": "Sentinelle du contexte", "inspire": "John Coates, Stanley Druckenmiller", "type": "défense",
                 "regle": "Pas d'entrée si la volatilité 24 h dépasse 2 fois sa normale (30 jours) ; demi-taille si euphorie > 80 (achat) ou panique < 20 (baisse)."},
    "series": {"nom": "Gardien des séries", "inspire": "Charles Schwab, Paul Tudor Jones", "type": "défense",
               "regle": "Demi-taille après 3 pertes d'affilée ou 10 % de chute ; pause de 30 jours à -20 % ; taille normale au nouveau plus haut."},
    "sortie": {"nom": "Gestionnaire de sortie", "inspire": "Linda Raschke, Ed Seykota", "type": "sélection",
               "regle": "Stop suiveur à 3 N du meilleur prix, qui ne recule jamais ; sort si le trade n'a pas avancé d'1 N en 48 h."},
}
TOUS = tuple(AGENTS)


def _indicateurs(c):
    n = (c.rolling(24).max() - c.rolling(24).min()).rolling(480, min_periods=120).mean()
    mm200 = c.rolling(4800, min_periods=2400).mean()
    vol24 = c.pct_change().rolling(24).std()
    vol_norm = vol24.rolling(720, min_periods=240).mean()
    return n.to_numpy(), mm200.to_numpy(), vol24.to_numpy(), vol_norm.to_numpy()


def simuler(direction, c, actifs=TOUS, journal=None):
    """direction : série -1/0/1 voulue par le champion. Renvoie l'exposition signée (fraction du capital) heure par heure.
    Si `journal` est une liste, chaque décision des agents y est notée (entrées acceptées, refusées, sorties)."""
    actifs = set(actifs)
    d = direction.to_numpy()
    px = c.to_numpy()
    idx = c.index
    N, mm200, vol24, vol_norm = _indicateurs(c)
    fg = labo._contexte("fg", idx) if "contexte" in actifs else None
    expo = np.zeros(len(c))
    sens, taille, entree, i_entree, stop, meilleur = 0, 0.0, 0.0, 0, 0.0, 0.0
    equite, pic, pertes_suite, pause_jusqu, derniere_sortie = 1.0, 1.0, 0, -1, -10 ** 9
    dernier_gain = {1: None, -1: None}
    attendre = 0  # après une sortie forcée par un agent, on attend un NOUVEAU signal du champion
    ret = np.zeros(len(c))
    ret[1:] = px[1:] / px[:-1] - 1

    def note(i, quoi, raison):
        if journal is not None:
            journal.append({"i": i, "t": idx[i].isoformat(), "quoi": quoi, "raison": raison})

    for i in range(len(c)):
        if i:
            equite *= 1 + expo[i - 1] * ret[i]
            pic = max(pic, equite)
        if sens:
            meilleur = max(meilleur, px[i]) if sens > 0 else min(meilleur, px[i])
            raison = None
            if stop and sens * (px[i] - stop) <= 0:
                raison = "stop du Gardien du risque (2 N)" if "risque" in actifs else "stop"
            elif "sortie" in actifs and N[i] == N[i]:
                suiv = meilleur - sens * 3 * N[i]
                if sens * (px[i] - suiv) <= 0 and sens * (meilleur - entree) > 0:
                    raison = "stop suiveur du Gestionnaire de sortie (3 N)"
                elif i - i_entree >= 48 and sens * (px[i] - entree) < N[i] and sens * (meilleur - entree) < N[i]:
                    raison = "Gestionnaire de sortie : rien ne s'est passé en 48 h"
            if raison is None and "tendance" in actifs and mm200[i] == mm200[i] and sens * (px[i] - mm200[i]) < 0:
                raison = "Filtre tendance : le prix a traversé la moyenne 200 jours"
            if raison is None and d[i] != sens:
                raison = "le champion dit de sortir"
            if raison:
                gain = sens * (px[i] / entree - 1)
                dernier_gain[sens] = gain
                pertes_suite = pertes_suite + 1 if gain < 0 else 0
                note(i, "sortie", f"{raison} ({gain * 100:+.1f} %)")
                attendre = sens if raison != "le champion dit de sortir" else 0
                sens, taille, stop, derniere_sortie = 0, 0.0, 0.0, i
        if attendre and d[i] != attendre:
            attendre = 0
        if not sens and d[i] != 0 and not attendre:
            v = int(d[i])
            veto = None
            # le champion veut entrer : chaque agent donne son avis, dans l'ordre
            if i < pause_jusqu:
                veto = "Gardien des séries : pause après -20 %"
            elif "tendance" in actifs and mm200[i] == mm200[i] and v * (px[i] - mm200[i]) < 0:
                veto = "Filtre tendance : " + ("prix sous la moyenne 200 jours" if v > 0 else "prix au-dessus de la moyenne 200 jours")
            elif "raison" in actifs and i - derniere_sortie < 24:
                veto = "« Pas de raison » : pause de 24 h après une sortie"
            elif "raison" in actifs and dernier_gain[v] is not None and dernier_gain[v] > 0 and d[i - 1] != v:
                veto = "« Pas de raison » : la précédente entrée dans ce sens a gagné (règle des Turtles)"
                dernier_gain[v] = None  # on n'ignore qu'une seule cassure
            elif "contexte" in actifs and vol_norm[i] == vol_norm[i] and vol24[i] > 2 * vol_norm[i]:
                veto = "Sentinelle : volatilité 24 h plus de 2 fois la normale (tempête)"
            if veto:
                if i == 0 or d[i - 1] != v:  # on note le veto au moment où le champion propose l'entrée
                    note(i, "veto", veto)
            else:
                t = 1.0
                pourquoi = []
                if "risque" in actifs and N[i] == N[i] and N[i] > 0:
                    dist = 2 * N[i] / px[i]
                    t = min(1.0, 0.01 / dist)
                    stop = px[i] - v * 2 * N[i]
                    pourquoi.append(f"taille {t * 100:.0f} % (1 % de risque, stop à {dist * 100:.1f} %)")
                if "contexte" in actifs and fg is not None and fg[i] == fg[i] and ((v > 0 and fg[i] > 80) or (v < 0 and fg[i] < 20)):
                    t *= 0.5
                    pourquoi.append("demi-taille : " + ("euphorie" if v > 0 else "panique"))
                if "series" in actifs:
                    if equite / pic - 1 <= -0.20:
                        pause_jusqu = i + 720
                        pic = equite
                        note(i, "veto", "Gardien des séries : chute de 20 %, pause de 30 jours")
                        continue
                    if pertes_suite >= 3 or equite / pic - 1 <= -0.10:
                        t *= 0.5
                        pourquoi.append("demi-taille : mauvaise série")
                sens, taille, entree, i_entree, meilleur = v, t, px[i], i, px[i]
                note(i, "entrée", ("achat" if v > 0 else "pari à la baisse") + (" · " + " · ".join(pourquoi) if pourquoi else ""))
        expo[i] = sens * taille
    return pd.Series(expo, index=idx)


def rendements(expo, c):
    e = expo.shift(1).fillna(0).to_numpy()
    r = c.pct_change().fillna(0).to_numpy()
    chg = np.abs(np.diff(e, prepend=0))
    # chg sert à compter les ordres : 1 à chaque changement de position, quelle que soit la taille
    return (pd.Series(e * r - chg * labo.FRAIS - (e < 0) * np.abs(e) * labo.EMPRUNT_H, index=c.index),
            pd.Series((chg > 0).astype(float), index=c.index))


def evaluer(direction_par_actif, prix, actifs):
    rs, chgs, ex = [], [], []
    par_actif = {}
    for sym, c in prix.items():
        e = simuler(direction_par_actif[sym], c, actifs) if actifs is not None else direction_par_actif[sym].astype(float)
        r, chg = rendements(e, c)
        par_actif[labo.ACTIFS[sym]] = labo._par_periode(r, chg, e.abs())
        rs.append(r), chgs.append(chg), ex.append(e.abs())
    r = pd.concat(rs, axis=1).fillna(0).mean(axis=1)
    out = labo._par_periode(r, pd.concat(chgs, axis=1).fillna(0).sum(axis=1), pd.concat(ex, axis=1).fillna(0).mean(axis=1))
    out["actifs"] = par_actif
    out["_jour"] = (1 + r).resample("1D").prod() - 1
    return out


def direction_hasard(c, graine):
    rng = np.random.default_rng(graine)
    chg = rng.random(len(c)) < 1 / 72
    choix = rng.choice([-1, 0, 1], len(c))
    d = np.zeros(len(c), np.int8)
    cur = 0
    for i in range(len(c)):
        if chg[i]:
            cur = choix[i]
        d[i] = cur
    return pd.Series(d, index=c.index)


def _t_diff(a, b, debut):
    x = (a - b)[a.index >= pd.Timestamp(debut, tz="UTC")]
    return round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 30 and x.std() > 0 else 0.0


def banc_d_essai(genome, prix):
    """Compare : champion seul, + chaque agent seul, + les 6 ; et la même chose sur le témoin au hasard.
    Décision d'activer un agent : sur la validation 2024 seulement. L'examen 2025-2026 confirme ou dément."""
    dir_ch = {s: labo.positions(genome, c) for s, c in prix.items()}
    dir_h = {s: direction_hasard(c, 11 + k) for k, (s, c) in enumerate(prix.items())}
    variantes = [("seul", None)] + [(a, (a,)) for a in TOUS] + [("tous", TOUS)]
    res = {}
    for nom, act in variantes:
        res[nom] = {"champion": evaluer(dir_ch, prix, act), "hasard": evaluer(dir_h, prix, act)}
    base, base_h = res["seul"]["champion"], res["seul"]["hasard"]
    lignes = []
    for nom, act in variantes:
        ev, evh = res[nom]["champion"], res[nom]["hasard"]
        v, vb = ev["validation"], base["validation"]
        if nom == "seul":
            verdict = "référence"
        elif nom == "tous":
            verdict = None
        else:
            if AGENTS[nom]["type"] == "défense":
                ok = v["pire_chute"] > vb["pire_chute"] * 0.8 and v["sharpe"] >= vb["sharpe"] - 0.1
            else:
                ok = v["sharpe"] >= vb["sharpe"] + 0.1
            verdict = "activé" if ok else "pas activé"
        hors = [ev[p] for p in ("examen", "recent") if ev.get(p)]
        hors_b = [base[p] for p in ("examen", "recent") if base.get(p)]
        lignes.append({
            "cle": nom, "nom": "Champion seul" if nom == "seul" else "Champion + les 6 agents" if nom == "tous" else "+ " + AGENTS[nom]["nom"],
            "type": AGENTS[nom]["type"] if nom in AGENTS else "",
            "stats": {p: ev[p] for p in ("entrainement", "validation", "examen", "recent")},
            "hasard": {p: evh[p] for p in ("validation", "examen", "recent")},
            "hasard_seul": {p: base_h[p] for p in ("validation", "examen", "recent")},
            "t_hors": _t_diff(ev["_jour"], base["_jour"], labo.PERIODES["examen"][0]) if nom != "seul" else None,
            "verdict_2024": verdict,
            "confirme_hors": (None if nom == "seul" or not hors else
                              all(h["sharpe"] > hb["sharpe"] for h, hb in zip(hors, hors_b))),
        })
    actives = [x["cle"] for x in lignes if x["verdict_2024"] == "activé"]
    lignes[-1]["verdict_2024"] = "comparaison"
    return {"lignes": lignes, "actives": actives, "agents": AGENTS, "barre_t": 2.6}
