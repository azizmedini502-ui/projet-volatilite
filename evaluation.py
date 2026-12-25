"""Découpage des données et mesures d'erreur, communs aux parties A, B et C.

Les cibles et les prévisions sont toujours des logarithmes de volatilité.
"""
import math

import numpy as np
import pandas as pd

ENTREES = ["y_jour", "y_semaine", "y_mois"]


def preparer_donnees(chemin="rv_daily.csv"):
    """Crée les entrées et la cible à partir de rv_daily.csv."""
    table = pd.read_csv(chemin, parse_dates=["jour"])
    table = table.sort_values(["crypto", "jour"]).reset_index(drop=True)

    # groupby : sinon les moyennes mélangent la fin d'une crypto et le début d'une autre
    table["y_jour"] = np.log(table["rv"])
    par_crypto = table.groupby("crypto")["y_jour"]
    table["y_semaine"] = par_crypto.transform(lambda s: s.rolling(7).mean())
    table["y_mois"] = par_crypto.transform(lambda s: s.rolling(30).mean())

    # on ramène la valeur du lendemain sur la ligne du jour
    table["cible"] = par_crypto.shift(-1)
    table["jour_prevu"] = table.groupby("crypto")["jour"].shift(-1)

    # on perd les 29 premiers jours et le dernier de chaque crypto
    return table.dropna(subset=ENTREES + ["cible"]).reset_index(drop=True)


def decouper(donnees):
    """Renvoie train (2019-2022), validation (2023) et test (à partir de 2024)."""
    # jour_prevu et pas jour : le 31/12/2022 prévoit déjà 2023
    annee = donnees["jour_prevu"].dt.year
    train = donnees[annee <= 2022]
    validation = donnees[annee == 2023]
    test = donnees[annee >= 2024]
    return train, validation, test


def erreur_quadratique(cible, prevision):
    """Une erreur par jour, la moyenne se fait après."""
    return (cible - prevision) ** 2


def qlike(cible, prevision):
    """QLIKE de chaque jour. Sous-estimer coûte plus cher que surestimer."""
    # ln(sigma2 / h) ; le 2 vient du passage de la volatilité à la variance
    ecart = 2 * (cible - prevision)
    return np.exp(ecart) - ecart - 1


def gain_sur_har(erreur_modele, erreur_har):
    """Gain en %, négatif si le modèle fait moins bien que HAR."""
    return 100 * (1 - np.mean(erreur_modele) / np.mean(erreur_har))


def diebold_mariano(erreur_a, erreur_b):
    """Teste si deux modèles ont la même erreur moyenne. Une crypto à la fois.

    stat < 0 : A se trompe moins que B.
    Attention, on suppose que les écarts d'un jour à l'autre ne sont pas corrélés.
    """
    d = np.asarray(erreur_a) - np.asarray(erreur_b)
    stat = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    p_valeur = math.erfc(abs(stat) / math.sqrt(2))  # loi normale, test bilatéral
    return stat, p_valeur
