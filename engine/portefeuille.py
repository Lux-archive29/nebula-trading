"""Agents « Risque » et « Exécution » : Gardien des pertes, Calculateur de mise,
Agent diversification, Trader fictif, Comptable.

Tout est en argent FICTIF. Aucun courtier, aucun ordre réel."""
from config import (CAPITAL_DEPART, FRAIS, GLISSEMENT, IMPOT, LIMITE_PERTE,
                    MAX_PAR_POSITION, SEUIL_ORDRE)

COUT = FRAIS + GLISSEMENT


def nouveau(date, prix_du_jour):
    return {
        "debut": date, "cash": CAPITAL_DEPART, "positions": {}, "statut": "actif",
        "sommet": CAPITAL_DEPART, "frais_total": 0.0,
        "prix_depart": {s: float(v) for s, v in prix_du_jour.items()},
        "historique": [], "ordres": [],
    }


def valeur(etat, prix):
    return etat["cash"] + sum(q * float(prix[s]) for s, q in etat["positions"].items())


def poids_cible(nb_actions):
    """Calculateur de mise : part égale, mais jamais plus que MAX_PAR_POSITION."""
    return min(1 / nb_actions, MAX_PAR_POSITION)


def passer_ordre(etat, date, s, montant, prix, raison, agent, evenements):
    quantite = montant / prix
    frais = abs(montant) * COUT
    etat["positions"][s] = etat["positions"].get(s, 0.0) + quantite
    if abs(etat["positions"][s]) < 1e-9:
        del etat["positions"][s]
    etat["cash"] -= montant + frais
    etat["frais_total"] += frais
    o = {"date": date, "symbole": s, "ordre": "ACHAT" if montant > 0 else "VENTE",
         "quantite": round(abs(quantite), 4), "prix": round(prix, 2),
         "montant": round(abs(montant), 2), "frais": round(frais, 2), "raison": raison, "agent": agent}
    etat["ordres"].append(o)
    evenements.append({"date": date, "famille": "Exécution et suivi",
                       "texte": f"{agent} : {o['ordre'].lower()} de {o['montant']:.0f} € de {s}",
                       "detail": raison})


def une_journee(etat, date, prix, cibles, raisons):
    """Une journée de bourse. `cibles` = {symbole: 0 ou 1} décidé la veille par le Cerveau."""
    evenements = []
    v = valeur(etat, prix)
    etat["sommet"] = max(etat["sommet"], v)
    chute = v / etat["sommet"] - 1

    # Gardien des pertes
    if etat["statut"] == "actif" and chute <= LIMITE_PERTE:
        for s, q in list(etat["positions"].items()):
            passer_ordre(etat, date, s, -q * float(prix[s]), float(prix[s]),
                         f"Le portefeuille a perdu {chute:.0%} depuis son sommet : limite de {LIMITE_PERTE:.0%} atteinte, je coupe tout.",
                         "Gardien des pertes", evenements)
        etat["statut"] = "arrêté"
        evenements.append({"date": date, "famille": "Risque",
                           "texte": "Gardien des pertes : ARRÊT D'URGENCE, tout est vendu",
                           "detail": "Le bot ne reprendra pas tout seul. Il faut comprendre ce qui s'est passé avant de relancer."})

    if etat["statut"] == "actif":
        w = poids_cible(len(prix))
        v = valeur(etat, prix)
        for s in prix.index:
            p = float(prix[s])
            actuel = etat["positions"].get(s, 0.0) * p
            cible = v * w * cibles.get(s, 0)
            ecart = cible - actuel
            if abs(ecart) > SEUIL_ORDRE * v:
                if cibles.get(s, 0) and actuel > 0 and ecart < 0:
                    agent = "Agent diversification"
                    raison = f"{s} pèse trop lourd dans le portefeuille : je reviens à {w:.0%}."
                elif cibles.get(s, 0) and actuel > 0:
                    agent = "Calculateur de mise"
                    raison = f"{s} pèse trop peu : je complète pour revenir à {w:.0%}."
                else:
                    agent = "Trader fictif"
                    raison = raisons.get(s, "Décision du Cerveau.")
                passer_ordre(etat, date, s, ecart, p, raison, agent, evenements)

    v = valeur(etat, prix)
    ref = CAPITAL_DEPART * sum(float(prix[s]) / etat["prix_depart"][s] for s in prix.index) / len(prix)
    etat["historique"].append({"date": date, "valeur": round(v, 2), "reference": round(ref, 2),
                               "chute": round(v / etat["sommet"] - 1, 4)})
    return evenements


def comptable(etat, prix):
    v = valeur(etat, prix)
    gain = v - CAPITAL_DEPART
    impot = max(0.0, gain) * IMPOT
    lignes = []
    for s, q in etat["positions"].items():
        achats = [o for o in etat["ordres"] if o["symbole"] == s and o["ordre"] == "ACHAT"]
        prix_moyen = (sum(o["montant"] for o in achats) / sum(o["quantite"] for o in achats)) if achats else float(prix[s])
        lignes.append({"symbole": s, "quantite": round(q, 4), "prix_achat": round(prix_moyen, 2),
                       "prix_actuel": round(float(prix[s]), 2), "valeur": round(q * float(prix[s]), 2),
                       "gain": round(float(prix[s]) / prix_moyen - 1, 4),
                       "poids": round(q * float(prix[s]) / v, 4)})
    return {
        "valeur": round(v, 2), "cash": round(etat["cash"], 2), "gain": round(gain, 2),
        "gain_pct": round(gain / CAPITAL_DEPART, 4), "frais_total": round(etat["frais_total"], 2),
        "impot_estime": round(impot, 2), "gain_net": round(gain - impot, 2),
        "positions": sorted(lignes, key=lambda l: -l["valeur"]),
    }
