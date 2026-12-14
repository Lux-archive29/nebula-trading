"""Collecteur crypto : bougies d'une heure (BTC/USDT, ETH/USDT), depuis des API publiques sans compte.

Les années terminées sont gardées dans state/btc/ (elles ne changent plus) ;
l'année en cours est retéléchargée depuis le dernier point connu."""
import datetime as dt
import json
import os
import time
import urllib.request

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(RACINE, "state", "btc")
HEURE = 3_600_000


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "nebula-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _binance(symbole, debut_ms, fin_ms):
    """API publique de données de marché Binance (sans clé)."""
    lignes, t = [], debut_ms
    while t < fin_ms:
        lot = _get(f"https://data-api.binance.vision/api/v3/klines?symbol={symbole}&interval=1h"
                   f"&startTime={t}&endTime={fin_ms - 1}&limit=1000")
        if not lot:
            break
        lignes += [(l[0], float(l[1]), float(l[2]), float(l[3]), float(l[4]), float(l[5])) for l in lot]
        t = lot[-1][0] + HEURE
    return lignes


def _coinbase(symbole, debut_ms, fin_ms):
    """Secours : API publique Coinbase (300 bougies par appel)."""
    lignes, t = [], debut_ms
    while t < fin_ms:
        f = min(fin_ms, t + 300 * HEURE)
        iso = lambda ms: dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).isoformat()
        lot = _get(f"https://api.exchange.coinbase.com/products/{symbole.replace("USDT", "")}-USD/candles?granularity=3600&start={iso(t)}&end={iso(f)}")
        lignes += [(c[0] * 1000, float(c[3]), float(c[2]), float(c[1]), float(c[4]), float(c[5])) for c in lot]
        t = f
        time.sleep(0.15)
    return lignes


def _telecharger(symbole, debut_ms, fin_ms):
    for source in (_binance, _coinbase):
        try:
            lignes = source(symbole, debut_ms, fin_ms)
            if lignes:
                df = pd.DataFrame(lignes, columns=["t", "open", "high", "low", "close", "volume"])
                df = df.drop_duplicates("t").sort_values("t")
                print(f"Collecteur {symbole} : {len(df)} bougies via {source.__name__[1:]}")
                return df
        except Exception as e:  # noqa: BLE001
            print(f"Collecteur {symbole} : {source.__name__[1:]} indisponible ({e})")
    raise SystemExit(f"Collecteur {symbole} : aucune source de prix ne répond")


def _ms(annee):
    return int(dt.datetime(annee, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)


def charger(symbole="BTCUSDT", premiere_annee=2024):
    os.makedirs(CACHE, exist_ok=True)
    maintenant = dt.datetime.now(dt.timezone.utc)
    morceaux = []
    for annee in range(premiere_annee, maintenant.year + 1):
        chemin = os.path.join(CACHE, f"{symbole}_1h_{annee}.csv.gz")
        ancien = pd.read_csv(chemin) if os.path.exists(chemin) else None
        if annee < maintenant.year and ancien is not None and len(ancien) > 8000:
            morceaux.append(ancien)
            continue
        debut = int(ancien["t"].iloc[-1]) + HEURE if ancien is not None and len(ancien) else _ms(annee)
        fin = min(_ms(annee + 1), int(maintenant.timestamp() * 1000) // HEURE * HEURE)  # bougies terminées seulement
        neuf = _telecharger(symbole, debut, fin) if debut < fin else None
        df = pd.concat([x for x in (ancien, neuf) if x is not None]).drop_duplicates("t").sort_values("t")
        df.to_csv(chemin, index=False)
        morceaux.append(df)
    df = pd.concat(morceaux).drop_duplicates("t").sort_values("t")
    df.index = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df[["open", "high", "low", "close", "volume"]]


def demo(symbole="BTCUSDT", premiere_annee=2024):
    """Prix INVENTÉS (marche aléatoire) pour tester sans internet."""
    rng = np.random.default_rng(3 if symbole == "BTCUSDT" else 5)
    idx = pd.date_range(f"{premiere_annee}-01-01", dt.datetime.now(dt.timezone.utc).replace(tzinfo=None),
                        freq="h", tz="UTC")
    close = (42_000 if symbole == "BTCUSDT" else 2_500) * np.exp(np.cumsum(rng.normal(0.00004, 0.006, len(idx))))
    bruit = np.abs(rng.normal(0, 0.003, len(idx)))
    return pd.DataFrame({"open": close, "high": close * (1 + bruit), "low": close * (1 - bruit),
                         "close": close, "volume": rng.lognormal(6, .5, len(idx))}, index=idx)
