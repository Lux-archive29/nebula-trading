"""Le passage horaire du Labo BTC : prix → évolution → champion → trading fictif → compte rendu.

    python engine/btc_run.py --budget 420      # 7 minutes d'entraînement, vrais prix
    python engine/btc_run.py --demo --budget 30
"""
import argparse
import datetime as dt
import json
import os
import random
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import btc_donnees  # noqa: E402
import btc_labo as labo  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAT = os.path.join(RACINE, "state")
CAPITAL = 10_000.0


def lire(nom, defaut, demo):
    if demo:
        return defaut
    chemin = os.path.join(ETAT, nom)
    return json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else defaut


def ecrire(nom, contenu):
    os.makedirs(ETAT, exist_ok=True)
    json.dump(contenu, open(os.path.join(ETAT, nom), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- trading fictif en direct
def trader(pf, champion, c, maintenant):
    """Trader BTC fictif : applique la position du champion à la dernière heure terminée."""
    prix = float(c.iloc[-1])
    if pf is None:
        pf = {"debut": maintenant, "cash": CAPITAL, "btc": 0.0, "prix_depart": prix, "frais": 0.0,
              "historique": [], "ordres": [], "prix_entree": None}
    voulu = int(labo.positions(champion["genome"], c).iloc[-1]) if champion else 0  # c = BTC
    tenu = pf["btc"] > 0
    evenement = None
    if voulu and not tenu:
        montant = pf["cash"]
        frais = montant * labo.FRAIS
        pf["btc"] = (montant - frais) / prix
        pf["cash"], pf["frais"], pf["prix_entree"] = 0.0, pf["frais"] + frais, prix
        evenement = {"t": maintenant, "ordre": "ACHAT", "prix": round(prix, 2), "montant": round(montant, 2),
                     "frais": round(frais, 2), "raison": f"« {champion['nom']} » donne un signal d'achat. {labo.expliquer(champion['genome'])}"}
    elif not voulu and tenu:
        montant = pf["btc"] * prix
        frais = montant * labo.FRAIS
        res = prix / pf["prix_entree"] - 1 if pf.get("prix_entree") else None
        pf["cash"], pf["btc"], pf["frais"] = montant - frais, 0.0, pf["frais"] + frais
        evenement = {"t": maintenant, "ordre": "VENTE", "prix": round(prix, 2), "montant": round(montant, 2),
                     "frais": round(frais, 2), "resultat": round(res, 4) if res is not None else None,
                     "raison": f"« {champion['nom'] if champion else '—'} » dit de sortir (signal de vente, stop ou objectif atteint)."}
    if evenement:
        pf["ordres"].append(evenement)
        pf["ordres"] = pf["ordres"][-200:]
    valeur = pf["cash"] + pf["btc"] * prix
    pf["historique"].append({"t": maintenant, "valeur": round(valeur, 2),
                             "reference": round(CAPITAL * prix / pf["prix_depart"], 2), "prix": round(prix, 2)})
    pf["historique"] = pf["historique"][-2000:]
    return pf, evenement


# ---------------------------------------------------------------- compte rendu
def pct(x):
    return f"{x * 100:+.1f} %".replace(".", ",")


def compte_rendu(etat, bh, pf):
    ch = etat.get("champion_info")
    temple = etat.get("temple", [])
    R = {"resume": [], "tres_bien": [], "marche": [], "ameliorer": [], "familles": []}
    if not ch:
        R["resume"].append("Le Labo n'a pas encore trouvé de stratégie qui gagne à l'entraînement. Il continue de chercher.")
        return R
    s = ch["stats"]
    e, v, x = s["entrainement"], s["validation"], s.get("examen")
    R["resume"].append(f"{etat['generations']} générations, {etat['testees']} stratégies essayées depuis le début.")
    R["resume"].append(f"Champion actuel : « {ch['nom']} ». {labo.expliquer(ch['genome'])}")
    R["resume"].append("Les chiffres sont ceux d'un panier 50 % BTC / 50 % ETH, comparé au fait de simplement garder les deux.")
    R["resume"].append(f"Entraînement (2020-2023) : {pct(e['rendement'])} contre {pct(bh['entrainement']['rendement'])} pour « acheter et garder ».")
    R["resume"].append(f"Validation (2024) : {pct(v['rendement'])} contre {pct(bh['validation']['rendement'])}.")
    if x:
        R["resume"].append(f"Examen final 2025 (jamais vu) : {pct(x['rendement'])} contre {pct(bh['examen']['rendement'])}, pire chute {pct(x['pire_chute'])}.")
    if pf and len(pf["historique"]) > 1:
        h = pf["historique"][-1]
        R["resume"].append(f"Trading fictif en direct : {h['valeur']:,.0f} $ ({pct(h['valeur'] / CAPITAL - 1)}) contre {h['reference']:,.0f} $ en gardant simplement du BTC.".replace(",", " "))

    def bat(st, ref):
        return st and ref and st["sharpe"] > ref["sharpe"]

    # Ce qui marche très bien : bon partout, y compris à l'examen qu'il n'a jamais vu
    for h in temple:
        st = h["stats"]
        if h["score"] > 0 and bat(st["validation"], bh["validation"]) and bat(st.get("examen"), bh["examen"]) and st["examen"]["rendement"] > 0:
            R["tres_bien"].append({"nom": h["nom"], "texte": f"Bat « acheter et garder » en entraînement, en validation ET à l'examen 2025 ({pct(st['examen']['rendement'])}, Sharpe {st['examen']['sharpe']}).", "id": h["id"]})
    # Ce qui marche : bon à l'entraînement et en validation
    for h in temple:
        st = h["stats"]
        if h["score"] > 0 and st["validation"] and st["validation"]["sharpe"] > 0 and not any(t["id"] == h["id"] for t in R["tres_bien"]):
            R["marche"].append({"nom": h["nom"], "texte": f"Gagne à l'entraînement et en validation ({pct(st['validation']['rendement'])}), mais pas encore convaincant à l'examen.", "id": h["id"]})
    R["tres_bien"], R["marche"] = R["tres_bien"][:6], R["marche"][:6]

    # À améliorer : diagnostic automatique du champion
    A = R["ameliorer"]
    if v["sharpe"] < e["sharpe"] * 0.5:
        A.append("Le champion est nettement moins bon en validation qu'à l'entraînement : signe de surapprentissage. Piste : des stratégies plus simples, ou un entraînement sur plusieurs années.")
    if x and x["rendement"] < 0:
        A.append("Le champion perd de l'argent à l'examen 2025 : ce qu'il a appris ne s'applique pas tel quel à 2025. Piste : des règles plus simples, ou ajouter d'autres actifs pour vérifier.")
    if x and not bat(x, bh["examen"]):
        A.append("À l'examen 2025, il ne fait pas mieux que garder simplement du BTC (en tenant compte du risque).")
    if min(e["pire_chute"], v["pire_chute"]) < -0.25:
        A.append(f"Pire chute importante ({pct(min(e['pire_chute'], v['pire_chute']))}). Piste : ajouter ou resserrer un stop de perte.")
    if e["trades"] / max(e["annees"], 0.1) > 150:
        A.append(f"{e['trades'] / max(e['annees'], 0.1):.0f} allers-retours par an : les frais pèsent lourd. Piste : un filtre de tendance pour trader moins.")
    ea = s["actifs"]
    if ea["BTC"]["entrainement"] and ea["ETH"]["entrainement"] and min(ea["BTC"]["entrainement"]["sharpe"], ea["ETH"]["entrainement"]["sharpe"]) < 0:
        faible = "BTC" if ea["BTC"]["entrainement"]["sharpe"] < ea["ETH"]["entrainement"]["sharpe"] else "ETH"
        A.append(f"Le champion perd sur {faible} à l'entraînement : il ne marche que sur un des deux actifs.")
    rob = ch.get("robustesse") or {}
    if rob.get("ratio") is not None and rob["ratio"] < 0.5:
        A.append(f"Peu robuste : en bougeant ses réglages de 15 %, sa note tombe à {rob['ratio'] * 100:.0f} % de l'originale. Il est peut-être « appris par cœur ».")
    elif rob.get("ratio") is not None and rob["ratio"] >= 0.8:
        R["tres_bien"].insert(0, {"nom": "Robustesse du champion", "texte": f"En bougeant ses réglages de 15 %, il garde {rob['ratio'] * 100:.0f} % de sa note : ce n'est pas un coup de chance sur un réglage précis.", "id": ch["id"]})
    if e["exposition"] and e["exposition"] < 0.15:
        A.append("Le champion est rarement investi (moins de 15 % du temps) : il rate une partie des hausses.")
    if not A:
        A.append("Rien d'alarmant. Prochaine étape : valider sur d'autres périodes (2022-2023) avant de lui faire confiance.")

    # Les familles
    for f, info in labo.FAMILLES.items():
        membres = [h for h in temple if h["famille"] == f]
        if membres:
            m = max(membres, key=lambda h: h["score_val"])
            R["familles"].append({"cle": f, "nom": info["nom"], "idee": info["idee"], "nb": len(membres),
                                  "val_moyenne": round(float(np.mean([h["score_val"] for h in membres])), 2),
                                  "meilleur": m["nom"]})
        else:
            R["familles"].append({"cle": f, "nom": info["nom"], "idee": info["idee"], "nb": 0, "val_moyenne": None, "meilleur": None})
    R["familles"].sort(key=lambda x: -(x["val_moyenne"] if x["val_moyenne"] is not None else -99))
    if R["familles"] and R["familles"][-1]["nb"] == 0:
        A.append(f"La famille « {R['familles'][-1]['nom']} » n'a placé aucune stratégie dans le temple : elle ne marche pas sur BTC et ETH 2020-2023.")
    return R


# ---------------------------------------------------------------- programme
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--budget", type=int, default=420, help="secondes d'entraînement")
    args = ap.parse_args()
    random.seed()
    maintenant = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")

    prix = {}
    for sym in labo.ACTIFS:
        df = btc_donnees.demo(sym, 2019) if args.demo else btc_donnees.charger(sym, 2019)
        prix[sym] = df["close"][df.index >= pd.Timestamp("2019-10-01", tz="UTC")]
    c = prix["BTCUSDT"]
    print(f"BTC : {len(c)} heures, dernier prix {c.iloc[-1]:,.0f} $ le {c.index[-1]}")

    etat = lire("btc_labo.json", {}, args.demo)
    if etat.get("version") != labo.VERSION:  # nouvelles règles d'entraînement : on repart de zéro
        etat = {"version": labo.VERSION, "historique_versions": etat.get("historique_versions", []) + (
            [{"version": etat.get("version", 1), "generations": etat.get("generations"), "champion": (etat.get("champion_info") or {}).get("nom")}] if etat else [])}
    gens, essais, change = labo.mettre_a_jour(etat, prix, args.budget)
    ch = etat.get("champion_info")
    print(f"Labo : {gens} générations, {essais} stratégies, champion = {ch['nom'] if ch else '—'}")

    pf, evt = trader(lire("btc_portefeuille.json", None, args.demo), ch, c, maintenant)
    activite = lire("btc_activite.json", [], args.demo)
    if change:
        activite.append({"t": maintenant, "texte": f"Nouveau champion : « {ch['nom']} »", "detail": f"Note de validation {ch['score_val']}."})
    if evt:
        activite.append({"t": maintenant, "texte": f"Trader BTC fictif : {evt['ordre'].lower()} à {evt['prix']:,.0f} $".replace(",", " "), "detail": evt["raison"]})
    activite.append({"t": maintenant, "texte": f"Labo : {gens} générations de plus ({etat['generations']} au total)", "detail": f"{essais} stratégies essayées pendant ce passage."})
    activite = activite[-150:]

    bh = labo.buy_hold(prix)
    rapport = compte_rendu(etat, bh, pf)
    temple = etat["temple"]
    sortie = {
        "genere_le": maintenant, "mode": "demo" if args.demo else "reel",
        "prix": {"dernier": round(float(c.iloc[-1]), 2), "date": c.index[-1].isoformat(),
                 "variation_24h": round(float(c.iloc[-1] / c.iloc[-25] - 1), 4)},
        "periodes": {k: v for k, v in labo.PERIODES.items()}, "buy_hold": bh, "actifs": list(labo.ACTIFS.values()),
        "ref_nom": "Garder BTC + ETH", "anciennes_versions": etat.get("historique_versions", []),
        "compteurs": {"generations": etat["generations"], "testees": etat["testees"], "passages": len(etat["progression"])},
        "champion": ch and {"id": ch["id"], "nom": ch["nom"], "famille": ch["famille"], "explication": labo.expliquer(ch["genome"]),
                            "genome": ch["genome"], "stats": ch["stats"], "score": ch["score"], "score_val": ch["score_val"],
                            "robustesse": ch.get("robustesse"), "courbe": labo.courbe(ch["genome"], prix)},
        "temple": [{k: h[k] for k in ("id", "nom", "famille", "stats", "score", "score_val")} for h in temple[:25]],
        "familles": {k: {"nom": v["nom"], "idee": v["idee"]} for k, v in labo.FAMILLES.items()},
        "progression": etat["progression"][-300:],
        "portefeuille": {**{k: pf[k] for k in ("debut", "cash", "btc", "frais", "prix_depart")},
                         "historique": pf["historique"][-720:], "ordres": pf["ordres"][-40:][::-1],
                         "valeur": pf["historique"][-1]["valeur"], "reference": pf["historique"][-1]["reference"]},
        "activite": activite[::-1][:40], "rapport": rapport,
    }
    if not args.demo:
        ecrire("btc_labo.json", etat)
        ecrire("btc_portefeuille.json", pf)
        ecrire("btc_activite.json", activite)
    with open(os.path.join(RACINE, "app", "btc.js"), "w", encoding="utf-8") as f:
        f.write("// Écrit automatiquement par engine/btc_run.py. Ne pas modifier à la main.\n")
        f.write("window.NEBULA_BTC = " + json.dumps(sortie, ensure_ascii=False, separators=(",", ":"), default=float) + ";\n")
    print("app/btc.js écrit")


if __name__ == "__main__":
    main()
