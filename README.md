# Prévoir la volatilité des cryptomonnaies

Projet de machine learning réalisé en groupe de trois.

**Question étudiée :** le machine learning prévoit-il mieux la volatilité quotidienne des cryptomonnaies qu'un modèle économétrique simple, et aide-t-il à mieux contrôler le risque d'un investisseur, en particulier les jours de krach ?

**État du projet :** les données et la base commune sont prêtes, avec deux modèles de référence (naïf et HAR). Les modèles de machine learning restent à construire.

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger_binance.py` | Télécharge les données brutes de Binance |
| `01_exploration.ipynb` | Vérifie les données, calcule la volatilité et crée la table finale |
| `rv_daily.csv` | Table finale : une ligne par jour et par crypto |
| `evaluation.py` | Entrées, découpage et mesures d'erreur, communs à tout le groupe |
| `02_references.ipynb` | Construit la base commune et mesure les modèles naïf et HAR |
| `previsions_references.csv` | Prévisions des modèles naïf et HAR, de 2023 à novembre 2026 |

Les données brutes (`data/`) ne sont pas dans le dépôt, car elles sont trop lourdes. On les recrée avec les étapes 1 et 2.

## D'où viennent les données

- **Source :** [data.binance.vision](https://data.binance.vision/), le site de données publiques de Binance. Le format est décrit dans [binance-public-data](https://github.com/binance/binance-public-data).
- **Cryptos :** Bitcoin (BTC), Ethereum (ETH), Solana (SOL), BNB et XRP. Les prix sont en USDT, une crypto dont la valeur suit le dollar.
- **Période :** janvier 2019 à novembre 2026. SOL commence en août 2020.
- **Format :** des bougies de 5 minutes. Une bougie résume 5 minutes d'échanges : prix d'ouverture, plus haut, plus bas, prix de clôture et volume échangé. Il y en a 288 par jour, car le marché ne ferme jamais.

## Comment la table finale est obtenue

### Étape 0. Installer les bibliothèques

```powershell
py -m pip install pandas numpy matplotlib ipykernel scikit-learn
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

## La base commune

Avant de comparer des modèles, il faut qu'ils partent des mêmes données et soient notés de la même façon. C'est le rôle de `evaluation.py`. Le notebook `02_references.ipynb` montre les calculs pas à pas.

### Ce qu'on donne aux modèles

Chaque soir, on connaît la volatilité du jour, sa moyenne sur 7 jours et sa moyenne sur 30 jours. Ce sont les trois entrées. La cible, ce qu'on cherche à prévoir, est la volatilité du lendemain.

Tout est en logarithme, pour que les jours de krach n'écrasent pas les autres. Une volatilité de 3 % devient $\ln(0{,}03) \approx -3{,}51$.

Les 29 premiers jours de chaque crypto n'ont pas de moyenne sur 30 jours, et le dernier n'a pas de lendemain. On retire ces lignes : il en reste 13 717 sur 13 867.

### Le découpage

| Période | Rôle | Lignes |
|---|---|---|
| 2019-2022 | Entraînement : le modèle apprend | 6 567 |
| 2023 | Validation : on choisit les réglages | 1 825 |
| Janvier 2024 à novembre 2026 | Test : la note finale | 5 325 |

On coupe selon la date prévue. Le 31 décembre 2022 sert à prévoir le 1er janvier 2023, donc cette ligne va dans la validation.

Aucune erreur n'a encore été calculée sur la période de test. On le fera une seule fois, à la fin.

### Les mesures d'erreur

- L'erreur quadratique (MSE) est l'écart au carré entre la prévision et la réalité, en logarithme.
- QLIKE compare les variances et pénalise davantage une volatilité sous-estimée. Une variance prévue 4 fois trop petite coûte 1,61, contre 0,64 si elle est 4 fois trop grande.
- Le gain sur HAR dit de combien un modèle fait mieux que HAR, en %.
- Le test de Diebold-Mariano aide à savoir si l'écart entre deux modèles peut venir du hasard. Notre version suppose que les écarts d'un jour à l'autre ne sont pas corrélés.

### Les deux modèles de référence

Le modèle naïf dit que demain sera comme aujourd'hui. Il n'apprend rien.

HAR est une régression linéaire sur les trois entrées, entraînée séparément pour chaque crypto :

$$
\hat y_{t+1} = \beta_0 + \beta_d\, y_t + \beta_w\, y_t^{(w)} + \beta_m\, y_t^{(m)}
$$

où $y_t$ est le logarithme de la volatilité du jour $t$, et $y_t^{(w)}$, $y_t^{(m)}$ ses moyennes sur 7 et 30 jours.

Erreurs sur 2023 :

| Crypto | MSE naïf | MSE HAR | QLIKE naïf | QLIKE HAR |
|---|---|---|---|---|
| BTC | 0,234 | 0,171 | 0,822 | 0,601 |
| ETH | 0,185 | 0,139 | 0,602 | 0,434 |
| SOL | 0,136 | 0,112 | 0,452 | 0,337 |
| BNB | 0,167 | 0,130 | 0,528 | 0,358 |
| XRP | 0,240 | 0,181 | 1,326 | 1,018 |
| Moyenne | 0,192 | 0,146 | 0,746 | 0,550 |

HAR se trompe moins que le modèle naïf sur les 5 cryptos, d'environ 25 % en moyenne. Pour XRP, l'écart en QLIKE n'est pas significatif (p = 0,077). Le 13 juillet 2023, sa volatilité a atteint 25,7 % alors que HAR prévoyait 2,0 %, et ce jour pèse très lourd dans le score.

HAR est donc le modèle à battre.

### Utiliser la base dans un notebook

```python
from evaluation import ENTREES, preparer_donnees, decouper, erreur_quadratique, qlike

train, validation, test = decouper(preparer_donnees())

# exemple avec le modèle naïf : la prévision est la valeur du jour
prevision = validation["y_jour"]
print(erreur_quadratique(validation["cible"], prevision).mean())   # 0.192
print(qlike(validation["cible"], prevision).mean())                # 0.746
```

Les colonnes d'entrée sont dans `ENTREES`, la cible dans `cible`.

### Enregistrer ses prévisions

Chaque modèle enregistre un fichier CSV avec les colonnes `jour`, `crypto`, `modele` et `prevision`, comme `previsions_references.csv`. `jour` est la date prévue.

Attention à l'unité : `prevision` est en logarithme, alors que `rv` dans `rv_daily.csv` est la vraie volatilité. Pour passer de l'un à l'autre, on utilise `np.exp(prevision)`.

## Limites des données

- Elles viennent d'une seule plateforme, Binance.
- SOL a un historique plus court et ne couvre pas le krach de mars 2020.
- Le marché est nettement plus calme depuis 2023. Un modèle entraîné sur 2019-2022 sera donc testé dans des conditions différentes.
- Les jours extrêmes sont rares, ce qui limite les conclusions à leur sujet.

## Suite prévue

- Partie A : voir si Lasso et LightGBM font mieux que HAR.
- Partie B : mesurer l'effet de la quantité de données et de la méthode de validation, avec HAR, LightGBM et un LSTM.
- Partie C : chercher quel modèle protège le mieux un investisseur, surtout les jours de krach.
