"""Agents « Test et sélection » : Testeur de stratégies, Juge anti-chance,
Comparateur de référence et Testeur multi-années."""
import numpy as np
import pandas as pd

from config import ANNEE_VERIF, ANNEES_ENTRAINEMENT, FRAIS, GLISSEMENT
from strategies import REFERENCE, catalogue

COUT = FRAIS + GLISSEMENT


def periode(annees):
    return pd.Timestamp(f"{min(annees)}-01-01"), pd.Timestamp(f"{max(annees)}-12-31")


def rendements_panier(prix, positions, debut, fin):
    """Rendement journalier du panier : chaque action reçoit la même part du capital."""
    morceaux, ordres = [], 0
    for s in prix:
        p = prix[s]
        pos = positions[s].shift(1).fillna(0)  # décidé à la clôture, appliqué le lendemain : pas de triche
        masque = (p.index >= debut) & (p.index <= fin)
        p, pos = p[masque], pos[masque]
        if p.empty:
            continue
        changements = pos.diff().abs()
        changements.iloc[0] = pos.iloc[0]
        ordres += int(changements.sum())
        r = pos * p.pct_change().fillna(0) - changements * COUT
        morceaux.append((1 + r).cumprod())
    capital = pd.concat(morceaux, axis=1).mean(axis=1)
    return capital, ordres


def stats(capital, ordres):
    r = capital.pct_change().fillna(0)
    return {
        "rendement": round(float(capital.iloc[-1] - 1), 4),  # le capital part de 1
        "pire_chute": round(float((capital / capital.cummax() - 1).min()), 4),
        "sharpe": round(float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else 0.0, 2),
        "ordres": ordres,
    }


def derniers_ordres(prix, positions, debut, fin, explication, n=12):
    lignes = []
    for s in prix:
        pos = positions[s].shift(1).fillna(0)
        masque = (prix.index >= debut) & (prix.index <= fin)
        p, pos = prix[s][masque], pos[masque]
        entree = None
        for d, (a, b) in zip(pos.index[1:], zip(pos.to_numpy()[:-1], pos.to_numpy()[1:])):
            if b > a:
                entree = p[d]
                lignes.append({"date": str(d.date()), "symbole": s, "ordre": "ACHAT", "prix": round(float(p[d]), 2), "resultat": None})
            elif b < a:
                res = round(float(p[d] / entree - 1), 4) if entree else None
                lignes.append({"date": str(d.date()), "symbole": s, "ordre": "VENTE", "prix": round(float(p[d]), 2), "resultat": res})
    lignes.sort(key=lambda x: x["date"], reverse=True)
    for l in lignes:
        l["raison"] = explication
    return lignes[:n]


def tester_tout(prix):
    d_train, f_train = periode(ANNEES_ENTRAINEMENT)
    d_verif, f_verif = periode([ANNEE_VERIF])
    resultats = []
    for sid, nom, famille, explication, f in [REFERENCE] + catalogue():
        positions = pd.DataFrame({s: f(prix[s]) for s in prix})
        cap_train, o_train = rendements_panier(prix, positions, d_train, f_train)
        cap_verif, o_verif = rendements_panier(prix, positions, d_verif, f_verif)
        cap_tout, _ = rendements_panier(prix, positions, d_train, f_verif)
        par_annee = {}
        for a in ANNEES_ENTRAINEMENT + [ANNEE_VERIF]:
            c, o = rendements_panier(prix, positions, *periode([a]))
            par_annee[str(a)] = stats(c, o)["rendement"]
        hebdo = cap_tout.resample("W-FRI").last().dropna()
        resultats.append({
            "id": sid, "nom": nom, "famille": famille, "explication": explication,
            "entrainement": stats(cap_train, o_train),
            "verification": stats(cap_verif, o_verif),
            "par_annee": par_annee,
            "courbe": {"dates": [str(d.date()) for d in hebdo.index], "valeurs": [round(float(v), 4) for v in hebdo]},
            "ordres_recents": derniers_ordres(prix, positions, d_verif, f_verif, explication),
            "_positions": positions,
        })
    return resultats, {"entrainement": [str(d_train.date()), str(f_train.date())],
                       "verification": [str(d_verif.date()), str(f_verif.date())]}


def juger(resultats):
    """Juge anti-chance + Comparateur de référence.
    On compare le Sharpe (gain par unité de risque) à celui de « acheter et garder »."""
    ref = next(r for r in resultats if r["id"] == "reference")
    for r in resultats:
        if r is ref:
            r["verdict"], r["couleur"] = "Référence", "bleu"
            continue
        bat_train = r["entrainement"]["sharpe"] > ref["entrainement"]["sharpe"]
        bat_verif = r["verification"]["sharpe"] > ref["verification"]["sharpe"]
        annees_gagnees = sum(r["par_annee"][a] > ref["par_annee"][a] for a in r["par_annee"])
        r["annees_gagnees"] = annees_gagnees
        if bat_train and bat_verif:
            r["verdict"], r["couleur"] = "Solide", "vert"
        elif bat_train and not bat_verif:
            r["verdict"], r["couleur"] = "Surapprentissage", "rouge"
        elif not bat_train and bat_verif:
            r["verdict"], r["couleur"] = "Chance en vérification", "or"
        else:
            r["verdict"], r["couleur"] = "Ne bat pas la référence", "rouge"
    ref["annees_gagnees"] = None
    return ref


def choisir(resultats):
    """Le Cerveau choisit parmi les stratégies « Solide » celle qui avait le meilleur Sharpe
    à l'ENTRAÎNEMENT (pas à la vérification, sinon on tricherait). Aucune ? Il garde la référence."""
    solides = [r for r in resultats if r["verdict"] == "Solide"]
    if not solides:
        return next(r for r in resultats if r["id"] == "reference")
    return max(solides, key=lambda r: r["entrainement"]["sharpe"])
