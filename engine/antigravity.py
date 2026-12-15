"""Le pont Antigravity : branche dans le Labo ce qu'Antigravity propose, avec les mêmes garde-fous.

Deux façons de proposer quelque chose (voir antigravity/LISEZMOI.md) :
  1. antigravity/techniques/<nom>.py   : une NOUVELLE technique (règles d'achat / de vente)
  2. antigravity/propositions/<nom>.json : un réglage précis d'une technique existante

Chaque technique est contrôlée avant d'entrer au Labo :
  - elle doit renvoyer deux séries vrai/faux (achat, vente) de la bonne longueur ;
  - elle ne doit PAS regarder le futur (on compare ses signaux sur un historique coupé et complet) ;
  - une erreur ne casse jamais le Labo : la technique est juste mise de côté, avec la raison.
Ensuite elle passe exactement le même examen que les autres : entraînement 2020-2023, choix sur 2024, examen 2025.
"""
import glob
import importlib.util
import json
import os

import numpy as np
import pandas as pd

import btc_labo as labo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, "antigravity")


def _serie_test(n=3000, graine=11):
    rng = np.random.default_rng(graine)
    idx = pd.date_range("2021-01-01", periods=n, freq="h", tz="UTC")
    return pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, 0.008, n))), index=idx)


def _controler(cle, mod):
    """Renvoie None si tout va bien, sinon la raison du refus (en français simple)."""
    for attr in ("NOM", "IDEE", "PARAMS", "signaux"):
        if not hasattr(mod, attr):
            return f"il manque {attr}"
    if not isinstance(mod.PARAMS, dict) or not mod.PARAMS:
        return "PARAMS doit lister au moins un réglage avec ses bornes (min, max)"
    for k, b in mod.PARAMS.items():
        if k in labo.COMMUNS:
            return f"le réglage « {k} » est réservé au Labo (stop, objectif, filtre, suiveur_atr, baisse et filtres de contexte sont ajoutés automatiquement)"
        if not (isinstance(b, (tuple, list)) and len(b) == 2 and 0 < b[0] < b[1]):
            return f"bornes invalides pour « {k} » (il faut (min, max) avec 0 < min < max)"
    c = _serie_test()
    for essai in range(3):
        g = labo.corriger({"famille": cle, **{k: labo._tirer(k, b, cle) for k, b in mod.PARAMS.items()}})
        try:
            a, v = mod.signaux(c, g)
            a_court, v_court = mod.signaux(c.iloc[:2000], g)
        except Exception as e:  # noqa: BLE001
            return f"erreur pendant le calcul : {type(e).__name__}: {e}"
        for s in (a, v):
            if not isinstance(s, pd.Series) or len(s) != len(c):
                return "signaux() doit renvoyer deux pandas.Series de la même longueur que les prix"
        # Anti-triche : un signal passé ne doit pas changer quand on ajoute des données futures
        for long, court in ((a, a_court), (v, v_court)):
            l = long.iloc[:2000].fillna(False).astype(bool).to_numpy()
            k = court.fillna(False).astype(bool).to_numpy()
            if (l != k).any():
                return "elle regarde le futur (ses signaux passés changent quand on ajoute des données) : refusée"
    return None


def charger_techniques():
    """Branche les techniques valides dans le Labo. Renvoie le rapport de chaque fichier."""
    rapport = []
    for chemin in sorted(glob.glob(os.path.join(DOSSIER, "techniques", "*.py"))):
        nom_fichier = os.path.splitext(os.path.basename(chemin))[0]
        if nom_fichier.startswith("_"):
            continue
        cle = "ag_" + nom_fichier
        info = {"cle": cle, "fichier": f"antigravity/techniques/{nom_fichier}.py", "nom": nom_fichier}
        try:
            spec = importlib.util.spec_from_file_location(cle, chemin)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:  # noqa: BLE001
            rapport.append({**info, "statut": "refusée", "raison": f"le fichier ne se charge pas : {type(e).__name__}: {e}"})
            continue
        info.update({"nom": getattr(mod, "NOM", nom_fichier), "idee": getattr(mod, "IDEE", ""),
                     "source": getattr(mod, "SOURCE", ""), "regles": getattr(mod, "REGLES", "")})
        labo.FAMILLES[cle] = {"nom": info["nom"], "params": dict(getattr(mod, "PARAMS", {}) or {}), "idee": info["idee"]}
        for k in getattr(mod, "ENTIERS", ()):
            labo.ENTIERS_FAM.setdefault(k, set()).add(cle)
        raison = _controler(cle, mod)
        if raison:
            del labo.FAMILLES[cle]
            rapport.append({**info, "statut": "refusée", "raison": raison})
            continue
        sig = mod.signaux
        labo.EXTERNES[cle] = lambda c, g, _s=sig: tuple(x.fillna(False).astype(bool) for x in _s(c, g))
        rapport.append({**info, "statut": "branchée", "raison": None})
    return rapport


def charger_propositions():
    """Lit les réglages proposés. Renvoie (génomes valides, rapport)."""
    genomes, rapport = [], []
    for chemin in sorted(glob.glob(os.path.join(DOSSIER, "propositions", "*.json"))):
        fichier = "antigravity/propositions/" + os.path.basename(chemin)
        if os.path.basename(chemin).startswith("_"):
            continue
        try:
            with open(chemin, encoding="utf-8") as f:
                p = json.load(f)
            g = dict(p["genome"])
            fam = g.get("famille")
            if fam not in labo.FAMILLES:
                raise ValueError(f"famille inconnue « {fam} » (familles possibles : {', '.join(labo.FAMILLES)})")
            bornes = {**labo.FAMILLES[fam]["params"], **labo.COMMUNS}
            manquants = [k for k in labo.FAMILLES[fam]["params"] if k not in g]
            if manquants:
                raise ValueError("réglages manquants : " + ", ".join(manquants))
            propre = {"famille": fam}
            for k, b in bornes.items():
                v = g.get(k) or 0
                if v:
                    v = min(max(float(v), b[0]), b[1])
                    v = int(round(v)) if labo._entier(k, fam) else round(v, 3)
                propre[k] = v
            propre["baisse"] = int(bool(g.get("baisse")))
            propre = labo.corriger(propre)
            genomes.append(propre)
            rapport.append({"fichier": fichier, "titre": p.get("titre", os.path.basename(chemin)),
                            "pourquoi": p.get("pourquoi", ""), "point_faible": p.get("point_faible", ""),
                            "genome": propre, "id": labo.cle(propre), "statut": "testée", "raison": None})
        except Exception as e:  # noqa: BLE001
            rapport.append({"fichier": fichier, "titre": os.path.basename(chemin), "statut": "refusée",
                            "raison": f"{type(e).__name__}: {e}"})
    return genomes, rapport


def resultats(rapport_props, rapport_tech, prix, etat):
    """Note chaque proposition et chaque technique avec le protocole officiel, pour le site."""
    ch = etat.get("champion_info") or {}
    def court(st):
        return {k: (st.get(k) or {}).get("rendement") for k in ("entrainement", "validation", "examen", "recent")}
    for r in rapport_props:
        if r["statut"] != "testée":
            continue
        ev = labo.evaluer(r["genome"], prix)
        r.update({"nom": labo.nommer(r["genome"]), "score": labo.score(ev), "score_val": labo.score_validation(ev),
                  "rendements": court(ev), "bat_champion": labo.score_validation(ev) > (ch.get("score_val") or -9)})
    for t in rapport_tech:
        if t["statut"] != "branchée":
            continue
        membres = [h for h in etat.get("temple", []) if h["famille"] == t["cle"]]
        meilleur = max(membres, key=lambda h: h["score_val"], default=None)
        t.update({"nb_temple": len(membres), "est_champion": ch.get("famille") == t["cle"],
                  "meilleur": meilleur and {"nom": meilleur["nom"], "score_val": meilleur["score_val"],
                                            "rendements": court(meilleur["stats"])}})
    return {"techniques": rapport_tech, "propositions": rapport_props,
            "champion": ch and {"nom": ch.get("nom"), "score_val": ch.get("score_val")}}
