"""Le contexte du marché, en données gratuites et testables sur le passé :

  - fg      : indice crypto « Fear & Greed » (alternative.me), 0 = panique, 100 = euphorie, un chiffre par jour depuis 2018
  - tension : part des actualités mondiales qui parlent de guerre, missiles, sanctions, droits de douane (GDELT,
              depuis 2017), exprimée en « écart à la normale » des 90 jours précédents (0 = normal, 2 = très inhabituel)

Les séries sont mises en cache dans state/contexte/. Si une source ne répond pas, on garde le cache :
le Labo n'est jamais bloqué, la stratégie ignore juste le filtre là où il manque des données.
"""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(RACINE, "state", "contexte")
REQUETE_TENSION = "(war OR invasion OR missile OR sanctions OR tariffs OR airstrike)"


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "nebula-labo/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _lire(nom):
    chemin = os.path.join(CACHE, nom)
    if not os.path.exists(chemin):
        return None
    df = pd.read_csv(chemin)
    return pd.Series(df["valeur"].to_numpy(dtype=float), index=pd.to_datetime(df["jour"], utc=True))


def _ecrire(nom, ser):
    os.makedirs(CACHE, exist_ok=True)
    pd.DataFrame({"jour": ser.index.strftime("%Y-%m-%d"), "valeur": ser.round(4).to_numpy()}).to_csv(os.path.join(CACHE, nom), index=False)


def fear_greed():
    ancien = _lire("fear_greed.csv")
    try:
        d = _get("https://api.alternative.me/fng/?limit=0&format=json")["data"]
        ser = pd.Series({pd.Timestamp(int(x["timestamp"]), unit="s", tz="UTC").normalize(): float(x["value"]) for x in d}).sort_index()
        if ancien is not None:
            ser = ser.combine_first(ancien)
        _ecrire("fear_greed.csv", ser)
        print(f"Contexte Fear & Greed : {len(ser)} jours, dernier = {ser.iloc[-1]:.0f}")
        return ser
    except Exception as e:  # noqa: BLE001
        print(f"Contexte Fear & Greed indisponible ({e}) : cache utilisé")
        return ancien


def _gdelt_annee(annee, fin):
    debut = f"{annee}0101000000"
    fin_txt = min(fin, dt.datetime(annee, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc)).strftime("%Y%m%d%H%M%S")
    url = ("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
        {"query": REQUETE_TENSION, "mode": "timelinevol", "format": "json",
         "STARTDATETIME": debut, "ENDDATETIME": fin_txt}))
    data = _get(url, timeout=90)["timeline"][0]["data"]
    ser = pd.Series({pd.Timestamp(x["date"]).tz_localize("UTC") if pd.Timestamp(x["date"]).tzinfo is None
                     else pd.Timestamp(x["date"]): float(x["value"]) for x in data}).sort_index()
    return ser.resample("1D").mean().dropna()


def tension_brute(premiere_annee=2019):
    """Volume journalier des actualités « guerre / crise » (en % de toutes les actualités suivies par GDELT)."""
    ancien = _lire("gdelt_volume.csv")
    maintenant = dt.datetime.now(dt.timezone.utc)
    morceaux = [] if ancien is None else [ancien]
    # GDELT limite fortement les requêtes : UNE seule par passage. Les années manquantes arrivent une par heure,
    # puis on rafraîchit l'année en cours.
    manquantes = [a for a in range(premiere_annee, maintenant.year)
                  if ancien is None or (ancien.index.year == a).sum() < 300]
    annee = manquantes[0] if manquantes else maintenant.year
    try:
        morceaux.append(_gdelt_annee(annee, maintenant))
    except Exception as e:  # noqa: BLE001
        print(f"Contexte GDELT {annee} indisponible ({e}) : on réessaie au prochain passage")
    if not morceaux:
        return None
    ser = pd.concat(morceaux)
    ser = ser[~ser.index.duplicated(keep="last")].sort_index()
    _ecrire("gdelt_volume.csv", ser)
    print(f"Contexte GDELT : {len(ser)} jours, du {ser.index[0]:%d/%m/%Y} au {ser.index[-1]:%d/%m/%Y}")
    return ser


def en_ecart(ser, fenetre=90):
    """Transforme un volume en « écart à la normale » (z-score) par rapport aux 90 jours PRÉCÉDENTS."""
    passe = ser.shift(1).rolling(fenetre, min_periods=30)
    return ((ser - passe.mean()) / passe.std()).clip(-5, 5)


def demo(index):
    """Contexte INVENTÉ pour les tests hors ligne."""
    jours = pd.date_range(index[0].normalize(), index[-1].normalize(), freq="D")
    rng = np.random.default_rng(7)
    x = np.zeros(len(jours))
    for i in range(1, len(jours)):
        x[i] = 0.93 * x[i - 1] + rng.normal(0, 7)
    fg = pd.Series(np.clip(50 + x, 1, 99), index=jours)
    vol = pd.Series(np.abs(1 + np.cumsum(rng.normal(0, 0.05, len(jours))) * 0.1 + rng.gamma(1, 0.2, len(jours))), index=jours)
    return {"fg": fg, "tension": en_ecart(vol)}


def charger(index, demo_mode=False):
    if demo_mode:
        return demo(index)
    out = {}
    fg = fear_greed()
    if fg is not None:
        out["fg"] = fg
    vol = tension_brute()
    if vol is not None:
        out["tension"] = en_ecart(vol)
    return out


def resume(ctx):
    """Dernières valeurs, pour l'affichage sur le site."""
    out = {}
    if ctx.get("fg") is not None and len(ctx["fg"]):
        v = float(ctx["fg"].iloc[-1])
        out["fg"] = {"valeur": round(v), "date": ctx["fg"].index[-1].strftime("%Y-%m-%d"),
                     "mot": "panique" if v < 25 else "peur" if v < 45 else "neutre" if v <= 55 else "envie" if v <= 75 else "euphorie",
                     "historique": [[d.strftime("%Y-%m-%d"), round(float(x))] for d, x in ctx["fg"].iloc[-120:].items()]}
    if ctx.get("tension") is not None and ctx["tension"].dropna().size:
        t = ctx["tension"].dropna()
        v = float(t.iloc[-1])
        out["tension"] = {"valeur": round(v, 2), "date": t.index[-1].strftime("%Y-%m-%d"),
                          "mot": "très inhabituelle" if v > 2 else "élevée" if v > 1 else "normale" if v > -1 else "calme",
                          "historique": [[d.strftime("%Y-%m-%d"), round(float(x), 2)] for d, x in t.iloc[-120:].items()]}
    return out
