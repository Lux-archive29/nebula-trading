"""Le Cerveau du bot : il fait travailler tous les agents dans l'ordre, puis écrit
le résultat dans app/data.js pour que l'app l'affiche.

    python engine/run.py          # vrais prix (Yahoo Finance)
    python engine/run.py --demo   # prix inventés, rien n'est sauvegardé dans state/
"""
import argparse
import datetime as dt
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse import expliquer_ordre, phrase_du_jour, signaux_du_jour  # noqa: E402
import config  # noqa: E402
from donnees import collecter_demo, collecter_yahoo, nettoyer  # noqa: E402
import portefeuille as pf  # noqa: E402
from test_selection import choisir, juger, tester_tout  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAT = os.path.join(RACINE, "state")
NOMS = {s: n for s, n, _ in config.UNIVERS}

FAMILLES = [
    ("Données", "#4FC3F7", "Ils récupèrent et nettoient l'information brute."),
    ("Analyse technique", "#81C784", "Ils lisent les graphiques de prix."),
    ("Analyse IA", "#BA68C8", "Ils lisent du texte et expliquent."),
    ("Test et sélection", "#FFD54F", "Ils testent les stratégies et éliminent la chance."),
    ("Risque", "#E57373", "Ils protègent le capital. Les plus importants."),
    ("Exécution et suivi", "#4DB6AC", "Ils passent les ordres fictifs et racontent."),
]


def lire(nom, defaut):
    chemin = os.path.join(ETAT, nom)
    return json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else defaut


def ecrire(nom, contenu):
    os.makedirs(ETAT, exist_ok=True)
    json.dump(contenu, open(os.path.join(ETAT, nom), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    maintenant = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")

    # 1. Données
    close, volume = collecter_demo() if args.demo else collecter_yahoo()
    prix, volume, rapport = nettoyer(close, volume)
    print(f"Données : {rapport}")

    # 2. Test et sélection
    resultats, periodes = tester_tout(prix)
    ref = juger(resultats)
    choisie = choisir(resultats)
    print(f"Cerveau : stratégie choisie = {choisie['nom']}")

    # 3. Analyse technique
    signaux = signaux_du_jour(prix, volume)

    # 4. Portefeuille fictif, jour par jour depuis la dernière fois
    if args.demo:
        etat, activite = None, []
        depart = prix.index[-60]
    else:
        etat, activite = lire("portefeuille.json", None), lire("activite.json", [])
        depart = prix.index[-1]
    if etat and etat.get("strategie") and etat["strategie"] != choisie["id"]:
        activite.append({"date": str(prix.index[-1].date()), "famille": "Test et sélection",
                         "texte": f"Cerveau : changement de stratégie pour « {choisie['nom']} »",
                         "detail": "Le Juge anti-chance a revu son classement avec les nouvelles données."})
    positions = choisie["_positions"]
    jours = [d for d in prix.index if d >= depart and (not etat or str(d.date()) > etat["historique"][-1]["date"])]
    for d in jours:
        i = prix.index.get_loc(d)
        veille = prix.index[i - 1]
        cibles = {s: int(positions[s].loc[veille]) for s in prix}
        if etat is None:
            etat = pf.nouveau(str(d.date()), prix.loc[d])
        tenu = {s: etat["positions"].get(s, 0) > 0 for s in prix}
        raisons = {s: expliquer_ordre(s, NOMS[s], bool(cibles[s]), choisie) for s in prix if bool(cibles[s]) != tenu[s]}
        activite += pf.une_journee(etat, str(d.date()), prix.loc[d], cibles, raisons)
    etat["strategie"] = choisie["id"]
    compta = pf.comptable(etat, prix.iloc[-1])

    # 5. Journaliste
    nb_solides = sum(r["verdict"] == "Solide" for r in resultats)
    nb_surapp = sum(r["verdict"] == "Surapprentissage" for r in resultats)
    activite.append({"date": str(prix.index[-1].date()), "famille": "Test et sélection",
                     "texte": f"Juge anti-chance : {nb_solides} stratégie(s) solide(s), {nb_surapp} rejetée(s) pour surapprentissage",
                     "detail": f"{len(resultats) - 1} stratégies testées sur {len(config.UNIVERS)} actions."})
    activite = activite[-80:]

    # 6. Les 22 agents et ce qu'ils disent aujourd'hui
    dernier = etat["historique"][-1]
    ordres_jour = [o for o in etat["ordres"] if o["date"] == dernier["date"]]
    plus_gros = max([p["poids"] for p in compta["positions"]], default=0)
    agents = [
        ("Collecteur de prix", "Données", True, "Télécharge chaque jour les cours de clôture sur Yahoo Finance.",
         f"{rapport['jours']} jours de cours, du {rapport['debut']} au {rapport['fin']}" + (" (prix INVENTÉS, mode démo)" if args.demo else ""), None),
        ("Nettoyeur de données", "Données", True, "Convertit tout en euros, aligne Paris et New York, bouche les trous.",
         f"{rapport['trous_bouches']} trous bouchés, tout est en euros", None),
        ("Veilleur de news", "Données", False, "Lira les titres d'actualité sur les actions suivies.",
         "À construire : demande une source de news", None),
        ("Calendrier des annonces", "Données", False, "Connaîtra les dates de résultats et de banques centrales.",
         "À construire", None),
        ("Agent tendance", "Analyse technique", True, "Compare la moyenne des 10 derniers jours à celle des 50 jours.",
         f"{sum(x['tendance'] == 'hausse' for x in signaux.values())} action(s) sur {len(signaux)} en hausse", "tendance"),
        ("Agent rebond", "Analyse technique", True, "Calcule le RSI 14 jours : sous 30 = survendu, au-dessus de 70 = suracheté.",
         ", ".join(f"{s} {x['rebond']}" for s, x in signaux.items() if x["rebond"] != "neutre") or "Rien d'extrême aujourd'hui", "rsi"),
        ("Agent cassure", "Analyse technique", True, "Repère les actions qui battent leur plus haut des 50 derniers jours.",
         ", ".join(s for s, x in signaux.items() if x["cassure"]) or "Aucune cassure aujourd'hui", "distance_plus_haut"),
        ("Agent volatilité", "Analyse technique", True, "Mesure si le marché est calme ou agité par rapport à d'habitude.",
         ", ".join(f"{s} {x['climat']}" for s, x in signaux.items() if x["climat"] != "normal") or "Climat normal partout", "volatilite"),
        ("Agent volume", "Analyse technique", True, "Compare le volume échangé aujourd'hui à la moyenne des 20 jours.",
         "Volume le plus inhabituel : " + max(signaux, key=lambda s: signaux[s]["volume_ratio"]) + f" (x{max(x['volume_ratio'] for x in signaux.values())})", "volume_ratio"),
        ("Analyste de sentiment", "Analyse IA", False, "Lira les news et dira si le ton est positif ou négatif.",
         "À construire : demande une clé d'API IA (payante)", None),
        ("Lecteur de résultats", "Analyse IA", False, "Résumera les rapports trimestriels des entreprises.",
         "À construire : demande une clé d'API IA (payante)", None),
        ("Explicateur", "Analyse IA", True, "Explique en français chaque décision (version simple, sans IA pour l'instant).",
         phrase_du_jour(signaux, NOMS), None),
        ("Testeur de stratégies", "Test et sélection", True, "Rejoue chaque stratégie sur le passé, frais compris.",
         f"{len(resultats) - 1} stratégies testées sur {config.ANNEES_ENTRAINEMENT[0]}-{config.ANNEE_VERIF}", None),
        ("Juge anti-chance", "Test et sélection", True, "Vérifie chaque stratégie sur une année jamais vue pendant le choix.",
         f"{nb_solides} solide(s), {nb_surapp} surapprentissage(s)", None),
        ("Comparateur de référence", "Test et sélection", True, "Compare tout à « acheter et garder » le même panier.",
         f"Référence en {config.ANNEE_VERIF} : {ref['verification']['rendement']:+.1%}", None),
        ("Testeur multi-années", "Test et sélection", True, "Regarde année par année si une stratégie tient dans le temps.",
         f"« {choisie['nom']} » bat la référence {choisie.get('annees_gagnees') or 0} année(s) sur {len(choisie['par_annee'])}" if choisie["id"] != "reference" else "Aucune stratégie retenue", None),
        ("Gardien des pertes", "Risque", True, f"Coupe tout si le portefeuille perd {abs(config.LIMITE_PERTE):.0%} depuis son sommet.",
         f"Chute actuelle {dernier['chute']:+.1%} · limite {config.LIMITE_PERTE:.0%} · {etat['statut']}", None),
        ("Calculateur de mise", "Risque", True, f"Jamais plus de {config.MAX_PAR_POSITION:.0%} du portefeuille sur une seule action.",
         f"Mise par action : {pf.poids_cible(len(config.UNIVERS)):.1%}", None),
        ("Agent diversification", "Risque", True, "Rééquilibre si une action devient trop lourde.",
         f"Plus grosse position : {plus_gros:.1%}", None),
        ("Trader fictif", "Exécution et suivi", True, "Passe les ordres en argent fictif, au prix de clôture.",
         f"{len(ordres_jour)} ordre(s) le {dernier['date']} · {len(etat['ordres'])} au total", None),
        ("Journaliste", "Exécution et suivi", True, "Tient le fil d'actualité du bot.",
         f"{len(activite)} événements dans le fil", None),
        ("Comptable", "Exécution et suivi", True, "Calcule frais, impôts estimés et gain net.",
         f"Frais {compta['frais_total']:.2f} € · impôt estimé {compta['impot_estime']:.2f} €", None),
    ]

    # 7. Sauvegarde
    for r in resultats:
        r.pop("_positions")
    donnees = {
        "genere_le": maintenant, "mode": "demo" if args.demo else "reel",
        "rapport_donnees": rapport, "periodes": periodes,
        "univers": [{"symbole": s, "nom": n, "devise": d} for s, n, d in config.UNIVERS],
        "reglages": {"capital": config.CAPITAL_DEPART, "limite_perte": config.LIMITE_PERTE,
                     "max_position": config.MAX_PAR_POSITION, "frais": config.FRAIS + config.GLISSEMENT},
        "familles": [{"nom": n, "couleur": c, "description": d} for n, c, d in FAMILLES],
        "agents": [{"nom": n, "famille": f, "actif": a, "role": r, "sortie": s, "signal": k} for n, f, a, r, s, k in agents],
        "cerveau": {"strategie": choisie["id"], "nom": choisie["nom"],
                    "pourquoi": ("Meilleur Sharpe à l'entraînement parmi les stratégies jugées solides."
                                 if choisie["id"] != "reference" else
                                 "Aucune stratégie n'a battu la référence à l'entraînement ET à la vérification : le bot garde le panier.")},
        "signaux": signaux, "strategies": resultats,
        "portefeuille": {"debut": etat["debut"], "statut": etat["statut"], "historique": etat["historique"],
                         "ordres": etat["ordres"][-40:][::-1], **compta},
        "activite": activite[::-1],
    }
    if not args.demo:
        ecrire("portefeuille.json", etat)
        ecrire("activite.json", activite)
    with open(os.path.join(RACINE, "app", "data.js"), "w", encoding="utf-8") as f:
        f.write("// Fichier écrit automatiquement par engine/run.py. Ne pas modifier à la main.\n")
        f.write("window.NEBULA = " + json.dumps(donnees, ensure_ascii=False, default=float) + ";\n")
    print(f"Portefeuille fictif : {compta['valeur']:.2f} € ({compta['gain_pct']:+.2%}) · app/data.js écrit")


if __name__ == "__main__":
    main()
