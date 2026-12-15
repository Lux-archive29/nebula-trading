"""Banc d'essai pour Antigravity : teste tes idées AVANT de les envoyer au Labo.

    python engine/tester_antigravity.py            # vraies données BTC + ETH (Binance, il faut internet)
    python engine/tester_antigravity.py --demo     # prix inventés, juste pour vérifier que le code tourne
    python engine/tester_antigravity.py --secondes 120   # temps de recherche de réglages par technique

Il affiche UNIQUEMENT l'entraînement (2020-2023) et la validation (2024).
L'examen 2025 reste caché exprès : si on règle une stratégie en regardant 2025, l'examen ne prouve plus rien.
"""
import argparse
import json
import os
import random
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import antigravity as ag  # noqa: E402
import btc_donnees  # noqa: E402
import btc_labo as labo  # noqa: E402


def ligne(nom, ev):
    t, v = ev["entrainement"], ev["validation"]
    return (f"  {nom[:70]:<70}\n"
            f"     entraînement 2020-23 : {t['rendement'] * 100:+8.1f} %  Sharpe {t['sharpe']:5.2f}  pire chute {t['pire_chute'] * 100:6.1f} %  {t['trades']} trades\n"
            f"     validation 2024      : {v['rendement'] * 100:+8.1f} %  Sharpe {v['sharpe']:5.2f}  pire chute {v['pire_chute'] * 100:6.1f} %  {v['trades']} trades\n"
            f"     par actif (entraînement / 2024) : " + " · ".join(f"{a} {x['entrainement']['rendement'] * 100:+.0f} % / {x['validation']['rendement'] * 100:+.0f} %" for a, x in ev["actifs"].items()) + "\n"
            f"     note entraînement {labo.score(ev):+.2f} · note validation {labo.score_validation(ev):+.2f}")


def chercher(cle, prix, secondes):
    """Mini-évolution limitée à une seule technique, pour lui trouver de bons réglages (sur 2020-2023 seulement)."""
    t0, pop, memo = time.time(), [labo.nouveau(cle) for _ in range(20)], {}
    while time.time() - t0 < secondes:
        for g in pop:
            k = labo.cle(g)
            if k not in memo:
                memo[k] = (labo.evaluer(g, prix), g)
        notes = sorted(memo.values(), key=lambda x: -labo.score(x[0]))[:6]
        pop = [labo.muter(g) for _, g in notes for _ in range(3)] + [labo.nouveau(cle) for _ in range(2)]
    return sorted(memo.values(), key=lambda x: -labo.score(x[0]))[:3], len(memo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--secondes", type=int, default=60)
    args = ap.parse_args()
    random.seed()
    prix = {}
    for sym in labo.ACTIFS:
        df = btc_donnees.demo(sym, 2019) if args.demo else btc_donnees.charger(sym, 2019)
        prix[sym] = df["close"][df.index >= pd.Timestamp("2019-10-01", tz="UTC")]
    print(f"Données : {', '.join(labo.ACTIFS.values())} jusqu'au {prix['BTCUSDT'].index[-1]:%d/%m/%Y}" + ("  (PRIX INVENTÉS)" if args.demo else ""))

    etat_fichier = os.path.join(ag.RACINE, "state", "btc_labo.json")
    ref = []
    if os.path.exists(etat_fichier):
        with open(etat_fichier, encoding="utf-8") as f:
            ch = (json.load(f).get("champion_info") or {})
        if ch.get("genome", {}).get("famille") in labo.FAMILLES:
            ref.append(("CHAMPION ACTUEL : " + ch["nom"], labo.evaluer(ch["genome"], prix)))
    ref.append(("ACHETER ET GARDER (BTC + ETH)", labo.buy_hold(prix)))
    print("\n=== À battre ===")
    for nom, ev in ref:
        print(ligne(nom, ev))

    print("\n=== Nouvelles techniques (antigravity/techniques/) ===")
    for t in ag.charger_techniques():
        if t["statut"] != "branchée":
            print(f"  ✗ {t['fichier']} REFUSÉE : {t['raison']}")
            continue
        print(f"  ✓ {t['fichier']} branchée. Recherche de réglages pendant {args.secondes} s (entraînement seulement)…")
        meilleurs, n = chercher(t["cle"], prix, args.secondes)
        print(f"    {n} réglages essayés. Les 3 meilleurs à l'entraînement :")
        for ev, g in meilleurs:
            print(ligne(labo.nommer(g), ev))
            print(f"     génome : {json.dumps(g, ensure_ascii=False)}")

    print("\n=== Réglages proposés (antigravity/propositions/) ===")
    genomes, rapport = ag.charger_propositions()
    for r in rapport:
        if r["statut"] != "testée":
            print(f"  ✗ {r['fichier']} REFUSÉE : {r['raison']}")
            continue
        print(ligne(f"{r['titre']} — {labo.nommer(r['genome'])}", labo.evaluer(r["genome"], prix)))
    if not rapport:
        print("  (aucune pour l'instant)")
    print("\nRappel : une idée n'est bonne que si elle marche AUSSI en validation 2024, sur BTC ET ETH, frais compris.")


if __name__ == "__main__":
    main()
