"""Réglages du bot. Tout est modifiable ici, en un seul endroit."""
import datetime as dt

# Les actions suivies : (symbole Yahoo, nom, devise)
UNIVERS = [
    ("SPY", "S&P 500 (ETF)", "USD"),
    ("AAPL", "Apple", "USD"),
    ("MSFT", "Microsoft", "USD"),
    ("MC.PA", "LVMH", "EUR"),
    ("AIR.PA", "Airbus", "EUR"),
    ("CW8.PA", "ETF Monde", "EUR"),
]

DEBUT_HISTORIQUE = "2019-06-01"  # un peu avant 2020 pour que les indicateurs aient de l'historique

# Périodes : on choisit les stratégies sur l'ENTRAÎNEMENT, on les juge sur la VÉRIFICATION.
ANNEE_VERIF = dt.date.today().year - 1          # l'an dernier
ANNEES_ENTRAINEMENT = list(range(ANNEE_VERIF - 5, ANNEE_VERIF))  # les 5 années d'avant

# Coûts
FRAIS = 0.001        # 0,1 % par ordre (courtier en ligne)
GLISSEMENT = 0.0005  # 0,05 % : on n'obtient jamais exactement le prix affiché

# Portefeuille fictif
CAPITAL_DEPART = 10_000.0      # euros fictifs
MAX_PAR_POSITION = 0.20        # Calculateur de mise : jamais plus de 20 % sur une action
LIMITE_PERTE = -0.20           # Gardien des pertes : tout s'arrête à -20 % depuis le sommet
SEUIL_ORDRE = 0.02             # on ne bouge pas une position pour moins de 2 % du portefeuille (limite les frais)

IMPOT = 0.30  # flat tax française sur les plus-values (estimation)
