"""L'écurie : plusieurs bots tradent le BTC en direct, en argent fictif, sur les cours actuels.

Chaque bot a 10 000 $ fictifs et un carnet de preuves :
  - chaque trade est noté (sens, prix, mise, raison, résultat NET de frais et de coût d'emprunt) ;
  - valeur à 24 h / 72 h : où en est le prix 24 h et 72 h après chaque entrée (indice précoce d'avantage) ;
  - statistique t et nombre de trades encore nécessaires pour prouver un avantage ;
  - niveau de preuve de 1 à 4 (taux de réussite → profit → avantage t > 3 → et bat les témoins) ;
  - mise prudente : 10 % du capital tant que rien n'est prouvé, puis un quart de Kelly, plafonné à 25 % ;
  - coupe-circuit : à -20 % le bot s'arrête et passe « à analyser » ;
  - Monte-Carlo : la pire chute probable une fois sur 20 avec sa mise actuelle.
Deux témoins : « Garder » (achète et ne bouge plus) et « Hasard » (pile ou face). Un bot qui ne bat pas le
hasard n'a rien prouvé.
"""
import math
import random

import numpy as np
import pandas as pd

import agents
import btc_labo as labo

CAPITAL = 10_000.0
MISE_DEPART = 0.10
MISE_MAX = 0.25
COUPE_CIRCUIT = -0.20
MAX_BOTS_STRATEGIE = 8
FENETRE = 6000  # heures d'historique pour recalculer les signaux d'un bot
NIVEAUX = {1: "Taux de réussite", 2: "Profit", 3: "Avantage prouvé (t > 3)", 4: "Hors échantillon + bat les témoins"}


def _nouveau_bot(bid, nom, type_, maintenant, genome=None, origine=""):
    return {"id": bid, "nom": nom, "type": type_, "genome": genome, "origine": origine, "debut": maintenant,
            "cash": CAPITAL, "unites": 0.0, "sens": 0, "prix_entree": None, "t_entree": None, "mise_entree": 0.0,
            "frais_trade": 0.0, "statut": "actif", "trades": [], "historique": [], "dernier_t": None}


def _bot_de(h, maintenant, origine):
    return _nouveau_bot("s_" + h["id"], h["nom"], "strategie", maintenant, labo.corriger(dict(h["genome"])), origine)


def _barre_entree(h):
    """Un candidat n'entre dans l'écurie que s'il est positif en 2024 sur BTC ET ETH et robuste (plateau, pas pic)."""
    val = [a["validation"] for a in h["stats"]["actifs"].values()]
    rob = (h.get("robustesse") or {}).get("ratio")
    return all(v and v["sharpe"] > 0.5 for v in val) and (rob is None or rob >= 0.7)


def preparer(ec, etat, maintenant):
    """Crée l'écurie au premier passage, puis y fait entrer un nouveau champion s'il passe la barre."""
    journal = []
    if not ec:
        ec = {"bots": [_nouveau_bot("garder", "Témoin « Garder »", "garder", maintenant),
                       _nouveau_bot("hasard", "Témoin « Hasard »", "hasard", maintenant)], "ordres": [], "signaux": []}
        temple = sorted(etat.get("temple", []), key=lambda h: -h["score_val"])
        ch = etat.get("champion_info")
        choisis, familles = [], set()
        if ch:
            choisis.append((ch, "champion du Labo"))
            familles.add(ch["famille"])
        for h in temple:
            if len(choisis) >= 4:
                break
            if h["famille"] not in familles and h["score"] > 0:
                choisis.append((h, "parmi les meilleurs du temple en 2024"))
                familles.add(h["famille"])
        for h, origine in choisis:
            ec["bots"].insert(-2, _bot_de(h, maintenant, origine))
            journal.append(f"« {h['nom']} » entre dans l'écurie ({origine}).")
    else:
        ch = etat.get("champion_info")
        ids = {b["id"] for b in ec["bots"]}
        nb_strat = sum(b["type"] == "strategie" for b in ec["bots"])
        if ch and "s_" + ch["id"] not in ids:
            if not _barre_entree(ch):
                journal.append(f"Nouveau champion « {ch['nom']} » refusé dans l'écurie : pas assez solide sur BTC ET ETH en 2024, ou pas robuste.")
            elif nb_strat >= MAX_BOTS_STRATEGIE:
                journal.append(f"Nouveau champion « {ch['nom']} » en attente : l'écurie est pleine.")
            else:
                pos = next((k for k, b in enumerate(ec["bots"]) if b["type"] in ("garder", "hasard")), len(ec["bots"]))
                ec["bots"].insert(pos, _bot_de(ch, maintenant, "nouveau champion du Labo"))
                journal.append(f"« {ch['nom']} » entre dans l'écurie (nouveau champion du Labo).")
    # le champion du Labo a toujours un « jumeau » entouré du conseil des agents
    ch = etat.get("champion_info")
    if ch and "s_" + ch["id"] in {b["id"] for b in ec["bots"]} and "c_" + ch["id"] not in {b["id"] for b in ec["bots"]}:
        actifs = list(etat.get("agents_actifs") or agents.TOUS)
        bot = _nouveau_bot("c_" + ch["id"], ch["nom"].split(" · ")[0] + " + conseil des agents", "conseil", maintenant,
                           labo.corriger(dict(ch["genome"])), "le champion, entouré des agents : " + ", ".join(agents.AGENTS[a]["nom"] for a in actifs))
        bot["agents"] = actifs
        i = next(k for k, b in enumerate(ec["bots"]) if b["id"] == "s_" + ch["id"])
        ec["bots"].insert(i + 1, bot)
        journal.append(f"« {bot['nom']} » entre dans l'écurie : le champion et son conseil d'agents ({', '.join(agents.AGENTS[a]['nom'] for a in actifs)}).")
    return ec, journal


# ---------------------------------------------------------------- statistiques de preuve
def preuves(bot, garder=None, hasard=None):
    tr = [t for t in bot["trades"] if t.get("t_sortie")]
    r = np.array([t["resultat"] for t in tr], dtype=float)
    n = len(r)
    out = {"n": n, "gagnants": int((r > 0).sum()) if n else 0}
    out["reussite_brute"] = round(float((r > 0).mean()), 3) if n else None
    out["reussite_prudente"] = round((out["gagnants"] + 2) / (n + 4), 3)  # rétrécie vers 50 % (Beta(2,2))
    m = float(r.mean()) if n else 0.0
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    t = m / (sd / math.sqrt(n)) if n > 1 and sd > 0 else 0.0
    out.update({"gain_moyen": round(m, 5), "ecart_type": round(sd, 5), "t": round(t, 2)})
    out["trades_necessaires"] = int(math.ceil((3 * sd / m) ** 2)) if m > 0 and sd > 0 else None
    clv = [x["clv24"] for x in bot["trades"] if x.get("clv24") is not None]
    out["clv24"] = round(float(np.mean(clv)), 4) if clv else None
    clv72 = [x["clv72"] for x in bot["trades"] if x.get("clv72") is not None]
    out["clv72"] = round(float(np.mean(clv72)), 4) if clv72 else None
    perf = bot["historique"][-1]["valeur"] / CAPITAL - 1 if bot["historique"] else 0.0
    out["perf"] = round(perf, 4)
    niveau = 1
    if n >= 10 and perf > 0:
        niveau = 2
    if niveau == 2 and n >= 30 and t > 3:
        niveau = 3
    temoins = [x for x in (garder, hasard) if x and x["historique"]]
    if niveau == 3 and all(perf > x["historique"][-1]["valeur"] / CAPITAL - 1 for x in temoins) and (out["clv24"] or 0) > 0:
        niveau = 4
    out["niveau"], out["niveau_nom"] = niveau, NIVEAUX[niveau]
    kelly = m / sd ** 2 if sd > 0 and m > 0 else 0.0
    out["kelly"] = round(kelly, 3)
    out["mise"] = MISE_DEPART if niveau < 3 else float(min(MISE_MAX, max(MISE_DEPART, 0.25 * kelly)))
    return out


def monte_carlo(resultats, mise, n_trades=100, n_sim=3000, graine=1):
    r = np.asarray(resultats, dtype=float)
    if len(r) < 5:
        return None
    rng = np.random.default_rng(graine)
    tirages = rng.choice(r, size=(n_sim, n_trades))
    eq = np.cumprod(1 + mise * tirages, axis=1)
    dd = (eq / np.maximum.accumulate(eq, axis=1) - 1).min(axis=1)
    fin = eq[:, -1]
    return {"trades": n_trades, "mise": round(mise, 3), "median": round(float(np.median(fin)) - 1, 4),
            "p5": round(float(np.percentile(fin, 5)) - 1, 4), "p95": round(float(np.percentile(fin, 95)) - 1, 4),
            "pire_chute_1_sur_20": round(float(np.percentile(dd, 5)), 4), "chance_perte": round(float((fin < 1).mean()), 3)}


def _trades_backtest(genome, c):
    """Trades hors échantillon (2025 →) du bot, nets de frais : base du Monte-Carlo tant qu'il a peu de trades en direct."""
    j = []
    labo.positions(genome, c, j)
    debut = pd.Timestamp(labo.PERIODES["examen"][0], tz="UTC")
    return [x["resultat"] - 2 * labo.FRAIS for x in j if x["i_sortie"] is not None and c.index[x["i_entree"]] >= debut]


# ---------------------------------------------------------------- trading en direct
def _valeur(bot, prix):
    return bot["cash"] + bot["unites"] * prix


def _ordre(ec, bot, t, quoi, prix, montant, resultat=None, raison=""):
    ec["ordres"].append({"t": t, "bot": bot["nom"], "bot_id": bot["id"], "ordre": quoi, "prix": round(prix, 2),
                         "montant": round(montant, 2), "resultat": None if resultat is None else round(resultat, 4), "raison": raison})


def _fermer(ec, bot, t, prix, raison):
    sens, u = bot["sens"], bot["unites"]
    frais = abs(u) * prix * labo.FRAIS
    bot["cash"] += u * prix - frais
    pnl = u * (prix - bot["prix_entree"]) - bot["frais_trade"] - frais
    res = pnl / bot["mise_entree"] if bot["mise_entree"] else 0.0
    tr = bot["trades"][-1]
    tr.update({"t_sortie": t, "prix_sortie": round(prix, 2), "resultat": round(res, 5), "raison_sortie": raison})
    _ordre(ec, bot, t, "VENTE" if sens > 0 else "RACHAT (fin du pari à la baisse)", prix, abs(u) * prix, res, raison)
    bot.update({"unites": 0.0, "sens": 0, "prix_entree": None, "t_entree": None, "mise_entree": 0.0, "frais_trade": 0.0})


def _ouvrir(ec, bot, t, prix, sens, mise_frac, raison):
    valeur = _valeur(bot, prix)
    mise = valeur * mise_frac
    frais = mise * labo.FRAIS
    bot["unites"] = sens * mise / prix
    bot["cash"] -= sens * mise + frais
    bot.update({"sens": sens, "prix_entree": prix, "t_entree": t, "mise_entree": mise, "frais_trade": frais})
    bot["trades"].append({"t_entree": t, "sens": sens, "prix_entree": round(prix, 2), "mise": round(mise, 2),
                          "mise_frac": round(mise_frac, 3), "raison_entree": raison})
    _ordre(ec, bot, t, "ACHAT" if sens > 0 else "VENTE À DÉCOUVERT", prix, mise, None, raison)


def _voulu_hasard(bot, t):
    rng = random.Random(f"{bot['id']}|{t}")
    if rng.random() < 1 / 72:  # change d'avis en moyenne tous les 3 jours
        return rng.choice([-1, 0, 1])
    return bot["sens"]


def avancer(ec, c, maintenant):
    """Rejoue chaque heure terminée depuis le dernier passage (au plus 72) pour chaque bot."""
    fen = c.iloc[-FENETRE:]
    garder = next((b for b in ec["bots"] if b["id"] == "garder"), None)
    hasard = next((b for b in ec["bots"] if b["id"] == "hasard"), None)
    for bot in ec["bots"]:
        dernier = pd.Timestamp(bot["dernier_t"]) if bot["dernier_t"] else None
        heures = fen.index[fen.index > dernier][-72:] if dernier is not None else fen.index[-1:]
        if not len(heures):
            continue
        voulu = None
        if bot["type"] == "conseil":
            if bot["genome"]["famille"] not in labo.FAMILLES:
                bot["statut"] = "technique retirée"
            else:
                dec = []
                voulu = agents.simuler(labo.positions(bot["genome"], fen), fen, bot.get("agents") or agents.TOUS, dec)
                bot["decisions"] = [x for x in dec if x["i"] >= len(fen) - 24 * 30][-40:]
        elif bot["type"] == "strategie":
            if bot["genome"]["famille"] not in labo.FAMILLES:
                bot["statut"] = "technique retirée"
            else:
                voulu = labo.positions(bot["genome"], fen)
        for h in heures:
            prix, t = float(fen[h]), h.isoformat()
            if bot["sens"] < 0:  # coût d'emprunt d'un pari à la baisse
                cout = abs(bot["unites"]) * prix * labo.EMPRUNT_H
                bot["cash"] -= cout
                bot["frais_trade"] += cout
            if bot["statut"] == "actif":
                if bot["type"] == "garder":
                    v = 1
                elif bot["type"] == "hasard":
                    v = _voulu_hasard(bot, t)
                elif bot["type"] == "conseil":
                    v = int(np.sign(voulu[h]))
                else:
                    v = int(voulu[h])
                if bot["type"] != "garder" and bot["historique"] and _valeur(bot, prix) / CAPITAL - 1 <= COUPE_CIRCUIT:
                    if bot["sens"]:
                        _fermer(ec, bot, t, prix, "coupe-circuit")
                    bot["statut"] = "à analyser"
                    v = 0
                if v != bot["sens"] and bot["statut"] == "actif":
                    if bot["sens"]:
                        _fermer(ec, bot, t, prix, "le bot change de position" if bot["type"] != "strategie" else
                                ("signal de sortie, stop ou objectif" if v == 0 else "signal inverse"))
                    if v:
                        mise = (1.0 if bot["type"] == "garder" else abs(float(voulu[h])) if bot["type"] == "conseil"
                                else preuves(bot)["mise"])
                        raison = ("Témoin : achète au début et garde." if bot["type"] == "garder" else
                                  next((x["raison"] for x in reversed(bot.get("decisions", [])) if x["quoi"] == "entrée"), "Le conseil des agents accepte le signal du champion.")
                                  if bot["type"] == "conseil" else
                                  "Témoin : pile ou face." if bot["type"] == "hasard" else labo.expliquer(bot["genome"]))
                        _ouvrir(ec, bot, t, prix, v, mise, raison)
            bot["historique"].append({"t": t[:16], "valeur": round(_valeur(bot, prix), 2)})
            bot["dernier_t"] = t
        # on garde l'heure par heure sur 30 jours, puis un point par jour (l'état reste léger)
        if len(bot["historique"]) > 720:
            vieux, bot["historique"] = bot["historique"][:-720], bot["historique"][-720:]
            jours = bot.setdefault("jours", [])
            for x in vieux:
                if jours and jours[-1]["t"][:10] == x["t"][:10]:
                    jours[-1] = x
                else:
                    jours.append(x)
    # valeur à 24 h / 72 h après chaque entrée
    for bot in ec["bots"]:
        for tr in bot["trades"][-200:]:
            t0 = pd.Timestamp(tr["t_entree"])
            for k, dh in (("clv24", 24), ("clv72", 72)):
                if tr.get(k) is None and t0 + pd.Timedelta(hours=dh) <= c.index[-1]:
                    p = float(c.asof(t0 + pd.Timedelta(hours=dh)))
                    tr[k] = round(tr["sens"] * (p / tr["prix_entree"] - 1), 4)
    ec["ordres"] = ec["ordres"][-300:]
    return ec, garder, hasard


def signal_ecosysteme(ec, stats):
    """Vote des bots de stratégie actifs, pondéré par leur niveau de preuve."""
    poids = tot = 0.0
    votes = []
    for b in ec["bots"]:
        if b["type"] not in ("strategie", "conseil") or b["statut"] != "actif":
            continue
        w = stats[b["id"]]["niveau"]
        poids += w * b["sens"]
        tot += w
        votes.append({"bot": b["nom"], "sens": b["sens"], "poids": w})
    score = poids / tot if tot else 0.0
    ordre = "ACHAT" if score > 0.3 else "VENTE À DÉCOUVERT" if score < -0.3 else "ATTENTE"
    preuve = max((stats[b["id"]]["niveau"] for b in ec["bots"] if b["type"] in ("strategie", "conseil")), default=1)
    return {"ordre": ordre, "score": round(score, 2), "votes": votes, "preuve_max": preuve,
            "avertissement": None if preuve >= 3 else "Aucun bot n'a encore prouvé d'avantage : ce signal est indicatif, pas une recommandation."}


def sortie_site(ec, c, maintenant, nb_tests):
    garder = next((b for b in ec["bots"] if b["id"] == "garder"), None)
    hasard = next((b for b in ec["bots"] if b["id"] == "hasard"), None)
    stats = {b["id"]: preuves(b, garder if b is not garder else None, hasard if b is not hasard else None) for b in ec["bots"]}
    sig = signal_ecosysteme(ec, stats)
    ec["signaux"].append({"t": maintenant, "ordre": sig["ordre"], "score": sig["score"]})
    ec["signaux"] = ec["signaux"][-500:]
    prix = float(c.iloc[-1])
    bots = []
    for b in ec["bots"]:
        st = stats[b["id"]]
        mc = None
        if b["type"] in ("strategie", "conseil") and b["genome"]["famille"] in labo.FAMILLES:
            vivants = [t["resultat"] for t in b["trades"] if t.get("t_sortie")]
            base = vivants if len(vivants) >= 10 else _trades_backtest(b["genome"], c)
            mc = monte_carlo(base, st["mise"] if b["type"] == "strategie" else 0.17)
            if mc:
                mc["base"] = "trades en direct" if len(vivants) >= 10 else "trades 2025-2026 (jamais vus à l'entraînement)"
        h = b.get("jours", []) + b["historique"]
        pas = max(1, len(h) // 300)
        bots.append({"id": b["id"], "nom": b["nom"], "type": b["type"], "origine": b["origine"], "statut": b["statut"],
                     "debut": b["debut"], "valeur": round(_valeur(b, prix), 2), "sens": b["sens"],
                     "position": {"sens": b["sens"], "prix_entree": b["prix_entree"], "depuis": b["t_entree"],
                                  "mise": round(b["mise_entree"], 2),
                                  "latent": round(b["sens"] * (prix / b["prix_entree"] - 1), 4) if b["sens"] else None},
                     "explication": ("Le champion propose : " + labo.expliquer(b["genome"]) + " Les agents décident s'il en a le droit, la taille (1 % de risque par trade) et la sortie."
                                     if b["type"] == "conseil" and b["genome"]["famille"] in labo.FAMILLES else
                                     labo.expliquer(b["genome"])) if b["genome"] and b["genome"]["famille"] in labo.FAMILLES else
                     ("Achète au début et ne bouge plus. Sert de référence." if b["type"] == "garder" else
                      "Choisit au hasard (pile ou face) d'acheter, de parier à la baisse ou d'attendre, en moyenne tous les 3 jours. Sert de témoin." if b["type"] == "hasard" else ""),
                     "preuves": st, "monte_carlo": mc, "agents": b.get("agents"), "decisions": (b.get("decisions") or [])[::-1][:15], "trades": b["trades"][-30:][::-1], "nb_trades_total": len(b["trades"]),
                     "courbe": [[x["t"], x["valeur"]] for x in h[::pas]] + ([[h[-1]["t"], h[-1]["valeur"]]] if h else [])})
    return {"bots": bots, "signal": sig, "signaux": ec["signaux"][-200:], "ordres": ec["ordres"][-60:][::-1],
            "regles": {"capital": CAPITAL, "mise_depart": MISE_DEPART, "mise_max": MISE_MAX, "coupe_circuit": COUPE_CIRCUIT,
                       "frais": labo.FRAIS, "emprunt_8h": labo.EMPRUNT_H * 8, "stop_baisse": labo.STOP_BAISSE},
            "barre_hasard": {"tests": nb_tests, "t_hasard": round(math.sqrt(2 * math.log(max(nb_tests, 2))), 2)}}
