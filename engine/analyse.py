"""Agents « Analyse technique » (tendance, rebond, cassure, volatilité, volume)
et l'Explicateur (version simple, sans IA : des phrases toutes faites)."""
import numpy as np

from strategies import rsi


def signaux_du_jour(prix, volume):
    """Ce que chaque agent d'analyse voit sur chaque action, au dernier jour connu."""
    out = {}
    for s in prix:
        p = prix[s]
        mm10, mm50 = p.rolling(10).mean().iloc[-1], p.rolling(50).mean().iloc[-1]
        r = float(rsi(p, 14).iloc[-1])
        haut50 = p.rolling(50).max().iloc[-1]
        vol20 = float(p.pct_change().rolling(20).std().iloc[-1] * np.sqrt(252))
        vol_med = float(p.pct_change().rolling(20).std().rolling(252).median().iloc[-1] * np.sqrt(252))
        v = volume[s]
        ratio_vol = float(v.iloc[-1] / v.rolling(20).mean().iloc[-1]) if v.rolling(20).mean().iloc[-1] else 1.0
        out[s] = {
            "tendance": "hausse" if mm10 > mm50 else "baisse",
            "rsi": round(r, 1),
            "rebond": "survendu" if r < 30 else "suracheté" if r > 70 else "neutre",
            "distance_plus_haut": round(float(p.iloc[-1] / haut50 - 1), 4),
            "cassure": bool(p.iloc[-1] >= haut50),
            "volatilite": round(vol20, 4),
            "climat": "agité" if vol20 > 1.3 * vol_med else "calme" if vol20 < 0.8 * vol_med else "normal",
            "volume_ratio": round(ratio_vol, 2),
            "variation_jour": round(float(p.pct_change().iloc[-1]), 4),
        }
    return out


def expliquer_ordre(symbole, nom, achat, strategie):
    if strategie["id"] == "reference":
        return f"J'achète {nom} une fois pour toutes : aucune stratégie n'a battu « acheter et garder », donc je garde le panier."
    verbe = "J'achète" if achat else "Je vends"
    return f"{verbe} {nom} ({symbole}) : la stratégie « {strategie['nom']} » le demande. Règle : {strategie['explication']}"


def phrase_du_jour(signaux, noms):
    hausse = [noms[s] for s, x in signaux.items() if x["tendance"] == "hausse"]
    agite = [noms[s] for s, x in signaux.items() if x["climat"] == "agité"]
    p = f"{len(hausse)} action(s) sur {len(signaux)} sont en tendance haussière"
    p += f" ({', '.join(hausse)})." if hausse else "."
    if agite:
        p += f" Attention, le marché est agité sur {', '.join(agite)}."
    return p
