"""Agents de la famille « Données » : Collecteur de prix et Nettoyeur de données."""
import numpy as np
import pandas as pd

from config import DEBUT_HISTORIQUE, UNIVERS


def collecter_yahoo():
    """Collecteur de prix : télécharge les cours journaliers sur Yahoo Finance (gratuit, sans compte)."""
    import yfinance as yf

    symboles = [s for s, _, _ in UNIVERS] + ["EURUSD=X"]
    brut = yf.download(symboles, start=DEBUT_HISTORIQUE, interval="1d",
                       auto_adjust=True, progress=False, group_by="column")
    close, volume = brut["Close"], brut["Volume"]
    manquants = [s for s in symboles if s not in close or close[s].dropna().empty]
    if manquants:
        raise SystemExit(f"Collecteur de prix : aucune donnée pour {manquants}")
    return close, volume


def collecter_demo(graine=1):
    """Prix INVENTÉS pour tester le programme sans internet."""
    rng = np.random.default_rng(graine)
    dates = pd.bdate_range(DEBUT_HISTORIQUE, pd.Timestamp.today().normalize())
    close, volume = {}, {}
    for i, (s, _, _) in enumerate(UNIVERS):
        r = rng.normal(0.0004, 0.012 + 0.003 * i, len(dates))
        close[s] = 100 * (1 + i) * np.exp(np.cumsum(r))
        volume[s] = rng.lognormal(15, 0.4, len(dates))
    close["EURUSD=X"] = 1.1 * np.exp(np.cumsum(rng.normal(0, 0.004, len(dates))))
    volume["EURUSD=X"] = 0
    return pd.DataFrame(close, index=dates), pd.DataFrame(volume, index=dates)


def nettoyer(close, volume):
    """Nettoyeur de données : met tout en euros, aligne les calendriers (Paris / New York), bouche les trous."""
    close = close.sort_index()
    trous = int(close[[s for s, _, _ in UNIVERS]].isna().sum().sum())
    close = close.ffill()
    eurusd = close["EURUSD=X"]
    prix = pd.DataFrame(index=close.index)
    for s, _, devise in UNIVERS:
        prix[s] = close[s] / eurusd if devise == "USD" else close[s]
    prix = prix.dropna()
    volume = volume.reindex(prix.index)[[s for s, _, _ in UNIVERS]].fillna(0)
    rapport = {
        "jours": len(prix),
        "trous_bouches": trous,
        "debut": str(prix.index[0].date()),
        "fin": str(prix.index[-1].date()),
    }
    return prix, volume, rapport
