# Prévoir la volatilité des cryptomonnaies

Projet de machine learning réalisé en groupe de trois.

**Question étudiée :** le machine learning prévoit-il mieux la volatilité quotidienne des cryptomonnaies qu'un modèle économétrique simple, et aide-t-il à mieux contrôler le risque d'un investisseur, en particulier les jours de krach ?

**État du projet :** la préparation des données est faite. Les modèles restent à construire.

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger_binance.py` | Télécharge les données brutes de Binance |
| `01_exploration.ipynb` | Vérifie les données, calcule la volatilité et crée la table finale |
| `rv_daily.csv` | Table finale : une ligne par jour et par crypto |

Les données brutes (`data/`) ne sont pas dans le dépôt, car elles sont trop lourdes. On les recrée avec les étapes 1 et 2.

## D'où viennent les données

- **Source :** [data.binance.vision](https://data.binance.vision/), le site de données publiques de Binance. Le format est décrit dans [binance-public-data](https://github.com/binance/binance-public-data).
- **Cryptos :** Bitcoin (BTC), Ethereum (ETH), Solana (SOL), BNB et XRP. Les prix sont en USDT, une crypto dont la valeur suit le dollar.
- **Période :** janvier 2019 à novembre 2026. SOL commence en août 2020.
- **Format :** des bougies de 5 minutes. Une bougie résume 5 minutes d'échanges : prix d'ouverture, plus haut, plus bas, prix de clôture et volume échangé. Il y en a 288 par jour, car le marché ne ferme jamais.

## Comment la table finale est obtenue

### Étape 0. Installer les bibliothèques

```powershell
py -m pip install pandas numpy matplotlib ipykernel
```

### Étape 1. Télécharger

```powershell
py telecharger_binance.py
```

Le script récupère un fichier zip par crypto et par mois, soit 456 fichiers, et les range dans `data/raw/`. S'il est interrompu, il suffit de le relancer : il ne reprend que ce qui manque. Il va jusqu'au dernier mois complet, donc une exécution plus tardive donnera plus de fichiers.

### Étape 2. Extraire les CSV

```powershell
foreach ($s in "BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT") {
    Get-ChildItem data\raw\$s\*.zip | Expand-Archive -DestinationPath data\csv\$s -Force
}
```

Les étapes suivantes sont dans `01_exploration.ipynb`.

### Étape 3. Lire les fichiers et convertir les dates

Deux particularités sont à traiter :

- **Pas de ligne de titres.** Les 12 noms de colonnes sont donnés à la lecture.
- **L'unité de temps change.** Les dates sont en millisecondes (13 chiffres) jusqu'en décembre 2024, puis en microsecondes (16 chiffres) à partir de janvier 2025. L'unité est choisie pour chaque fichier selon le nombre de chiffres, avant de réunir les mois.

Les dates sont en heure universelle (UTC).

### Étape 4. Vérifier la qualité

Résultats pour le Bitcoin :

| Vérification | Résultat |
|---|---|
| Bougies attendues | 832 608 (2 891 jours × 288) |
| Bougies présentes | 831 794 |
| Bougies manquantes | 814, soit 0,1 % |
| Interruptions | 21, la plus longue d'environ 10 heures |
| Doublons | 0 |

**Choix fait :** les bougies manquantes ne sont pas remplacées. Aucune journée n'est vide, et le premier rendement après une interruption contient toute la variation du prix pendant l'arrêt. La volatilité de ces quelques jours est seulement mesurée moins finement.

### Étape 5. Calculer les rendements

Pour chaque bougie $i$, le rendement logarithmique compare le prix de clôture $P_i$ au précédent $P_{i-1}$ :

$$
r_i = \ln\left(\frac{P_i}{P_{i-1}}\right)
$$

Exemple : de 95 000 à 95 190, le rendement vaut environ 0,2 %.

### Étape 6. Calculer la volatilité de chaque jour

La volatilité réalisée $RV_t$ du jour $t$ mesure l'agitation du prix pendant la journée :

$$
RV_t = \sqrt{\sum_{i=1}^{n_t} r_{t,i}^2}
$$

où $r_{t,i}$ est le rendement de la bougie $i$ du jour $t$, et $n_t$ le nombre de bougies de ce jour (288 si la journée est complète).

Exemple : trois rendements de 1 %, −2 % et 2 % donnent une volatilité de 3 %.

### Étape 7. Construire la table finale

Les bougies sont regroupées par jour, puis les 5 cryptos sont réunies dans `rv_daily.csv` :

| Colonne | Contenu |
|---|---|
| `jour` | Date (UTC) |
| `rv` | Volatilité réalisée du jour : 0,03 veut dire 3 % |
| `r` | Rendement logarithmique du jour |
| `volume` | Quantité échangée, dans l'unité de la crypto |
| `close` | Dernier prix du jour, en USDT |
| `nb_bougies` | Nombre de bougies du jour (288 si complet) |
| `crypto` | Symbole, par exemple `BTCUSDT` |

## Premiers résultats sur le Bitcoin

La volatilité dépend de son passé, le rendement presque pas :

| Comparaison | Corrélation |
|---|---|
| Volatilité (en logarithme) avec celle de la veille | 0,70 |
| Avec celle d'il y a 7 jours | 0,59 |
| Avec celle d'il y a 30 jours | 0,28 |
| Rendement du jour avec celui de la veille | −0,07 |

C'est ce qui justifie de prévoir la volatilité plutôt que le prix.

## Limites des données

- Elles viennent d'une seule plateforme, Binance.
- SOL a un historique plus court et ne couvre pas le krach de mars 2020.
- Le marché est nettement plus calme depuis 2023. Un modèle entraîné sur 2019-2022 sera donc testé dans des conditions différentes.
- Les jours extrêmes sont rares, ce qui limite les conclusions à leur sujet.

## Suite prévue

1. Créer les entrées des modèles et couper les données dans l'ordre du temps.
2. Mesurer deux références : « demain = aujourd'hui », et HAR, une régression sur la volatilité du jour, de la semaine et du mois.
3. Comparer avec des modèles de machine learning.
4. Étudier la quantité de données, les jours extrêmes et le contrôle du risque.
