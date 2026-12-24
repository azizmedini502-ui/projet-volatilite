"""Télécharge les bougies de 5 minutes de Binance, un fichier zip par mois.

Utilisation :
    python telecharger_binance.py                      # tout
    python telecharger_binance.py BTCUSDT 2024-12 2025-01   # une crypto, une période
Relancer le script reprend là où il s'est arrêté.
"""
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

SYMBOLES = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
DEBUT = "2019-01"
INTERVALLE = "5m"
DOSSIER = Path("data/raw")
BASE = "https://data.binance.vision/data/spot/monthly/klines"


def dernier_mois_complet():
    a = date.today()
    return f"{a.year - 1}-12" if a.month == 1 else f"{a.year}-{a.month - 1:02d}"


def liste_mois(debut, fin):
    annee, mois = map(int, debut.split("-"))
    while f"{annee}-{mois:02d}" <= fin:
        yield f"{annee}-{mois:02d}"
        annee, mois = (annee + 1, 1) if mois == 12 else (annee, mois + 1)


def telecharger(symbole, mois):
    nom = f"{symbole}-{INTERVALLE}-{mois}.zip"
    cible = DOSSIER / symbole / nom
    if cible.exists():
        return "déjà là"
    cible.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(f"{BASE}/{symbole}/{INTERVALLE}/{nom}", timeout=60) as r:
            contenu = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "absent chez Binance (crypto pas encore cotée, ou mois pas encore publié)"
        return f"ERREUR HTTP {e.code}"
    except OSError as e:
        return f"ERREUR réseau : {e}"
    temporaire = cible.with_suffix(".part")
    temporaire.write_bytes(contenu)
    temporaire.replace(cible)
    return "ok"


if __name__ == "__main__":
    args = sys.argv[1:]
    symboles = [args[0]] if args else SYMBOLES
    debut = args[1] if len(args) > 1 else DEBUT
    fin = args[2] if len(args) > 2 else dernier_mois_complet()
    erreurs = 0
    for s in symboles:
        for m in liste_mois(debut, fin):
            statut = telecharger(s, m)
            erreurs += statut.startswith("ERREUR")
            print(f"{s} {m} : {statut}", flush=True)
    print(f"Terminé, {erreurs} erreur(s). Fichiers dans {DOSSIER.resolve()}")
