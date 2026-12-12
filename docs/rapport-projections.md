# Étapes 5 à 7 – Rapport sur les projections

Calculé le 11 décembre 2026 sur les données réelles (collecte du 11 décembre 2026).
Relancer : `python -m src.projections` (environ 40 secondes) → `data/cache/projections.csv`.

## Méthode
- Trois méthodes comparées : **la valeur reste stable** (référence), **tendance qui ralentit**, **modèle « panel »** qui apprend sur les 54 pays à la fois.
- **Test sur le passé** : on se place en 2010, 2011… 2019, on projette 1 à 5 ans, on compare à ce qui s'est vraiment passé. Séries coupées avant d'être complétées (aucune donnée « du futur ») ; erreurs mesurées seulement sur des valeurs réellement observées.
- Une méthode ne remplace la référence que si elle fait **au moins 5 % mieux**, et pas pire à 5 ans.
- **Fourchettes** : 8 chances sur 10, d'après les erreurs passées, adaptées à la volatilité de chaque pays.
- **Crises** (récession ou hausse des prix > 20 %) : effet mesuré l'année de la crise et les 2 suivantes, après avoir retiré les particularités de chaque pays et de chaque année ; incertitude par rééchantillonnage des pays. Pas de scénario de crise pour le chômage (estimation de l'OIT déjà calculée à partir de la croissance).

## Résultats

| Chiffre | Méthode retenue | Erreur moyenne (points) : stable / tendance / panel | Pays | Scénario de crise |
|---|---|---|---|---|
| Chômage | stable | 0,90 / 0,98 / 0,98 | 53 | non (raisonnement circulaire) |
| Travail à son compte ou aide familiale | panel | 1,07 / 1,02 / 0,96 | 53 | oui : +0,35 point sur 3 ans |
| Enfants qui vont à l'école | stable | 3,68 / 4,00 / 3,79 | 31 | oui : −1,2 point sur 3 ans |
| Enfants qui terminent le primaire | stable | 5,38 / 6,49 / 6,13 | 33 | oui : −2,2 points sur 3 ans |
| Accès à l'électricité | panel | 4,93 / 3,38 / 3,06 | 54 | non (pas d'effet mesurable) |
| Cuisine au gaz ou à l'électricité | panel | 3,03 / 1,87 / 1,24 | 54 | non (pas d'effet mesurable) |

## Ce qu'il faut dire honnêtement
- Ce sont des **prolongements de tendances**, pas des prévisions ; environ 1 fois sur 5, la réalité sort de la fourchette.
- Pour le chômage, l'école et la fin du primaire, **aucune méthode ne fait mieux que « ça reste stable »**.
- Le modèle panel tend à **sous-estimer les pays qui progressent vite** (ex. cuisine propre en Côte d'Ivoire).
- L'effet des crises est un **ordre de grandeur**, pas une relation de cause à effet démontrée.
- Le chômage et le travail à son compte sont déjà des estimations de l'OIT ; l'emploi informel (enquêtes) n'est pas projeté.
