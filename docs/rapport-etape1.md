# Étape 1 – Rapport de disponibilité des données

Exploration réalisée le 11 décembre 2026 sur l'API de la Banque mondiale (mise à jour du
11 novembre 2026) et l'API ILOSTAT, pour les 54 pays africains. Elle a été lancée depuis le
navigateur de l'ordinateur de l'étudiant (l'espace de travail de Claude n'a pas accès à ces API).
Le script `scripts/explorer_api.py` la refait automatiquement à tout moment
(`python -m scripts.explorer_api`) et écrit le détail par pays dans `docs/disponibilite.csv`,
avec le nombre d'années manquantes sur les 10 dernières années (les « trous »).

## Résumé

| Indicateur | Source | Pays africains avec données | Dernière année (médiane) | Pays à jour (2022 ou après) | Verdict |
|---|---|---|---|---|---|
| Chômage | Banque mondiale (estimation OIT) | 53 | 2025 | 53 | Excellent ; Seychelles absentes |
| Emploi vulnérable (sans contrat ni protection) | Banque mondiale (estimation OIT) | 53 | 2025 | 53 | Excellent |
| Emploi informel | **ILOSTAT** | 46 | 2023 | 35 (depuis 2020) | Bon pour expliquer ; trop rare pour projeter (5 années en moyenne) |
| Travailleurs pauvres | **ILOSTAT** | 48 | 2025 | 48 | Excellent, annuel |
| Emploi informel | Banque mondiale (`SL.ISV.IFRM.ZS`) | 0 | – | 0 | **N'existe plus** : ILOSTAT est indispensable |
| Jeunes sans emploi ni formation | Banque mondiale | 51 | 2022 | 34 | Moyen (6 années en moyenne) |
| Inscrits en primaire (taux brut) | Banque mondiale | 53 | 2024 | 44 | Bon, mais dépasse souvent 100 % |
| Inscrits en primaire (taux net, et taux net ajusté) | Banque mondiale | 52 | 2017 | **0** | **Abandonnés** : plus publiés depuis 2018 |
| Enfants non scolarisés en primaire | Banque mondiale | 50 | 2023 | 42 (depuis 2020) | **Retenu** : « vont à l'école » = 100 − non scolarisés |
| Terminent le primaire | Banque mondiale | 51 | 2023 | 35 | Bon |
| Ne savent pas lire à 10 ans | Banque mondiale | 29 | 2019 | 1 | Très parlant mais rare (1 à 2 mesures par pays) |
| Accès à l'électricité | Banque mondiale | 54 | 2024 | 54 | Excellent |
| Électricité à la campagne | Banque mondiale | 54 | 2024 | 52 | Excellent |
| Cuisine avec un combustible propre | Banque mondiale | 54 | 2024 | 54 | Excellent |
| Croissance de l'économie | Banque mondiale | 54 | 2025 | 52 | Excellent |
| Hausse des prix | Banque mondiale | 52 | 2025 | 50 | Excellent ; Érythrée et Somalie absentes |
| Décès liés aux conflits | Banque mondiale | 38 | 2024 | 25 | **Inutilisable tel quel** : une absence peut vouloir dire « zéro » ou « inconnu » |
| Population | Banque mondiale | 54 | 2025 | 54 | Excellent |

## Ce que ça change

1. **ILOSTAT est justifié** pour le professeur : la Banque mondiale ne publie plus l'emploi informel. En Côte d'Ivoire, l'emploi informel atteint 92 % en 2022 (ILOSTAT), alors que le chômage est à 2,3 % (estimation OIT 2025).
2. **Le taux net de scolarisation est abandonné** : aucun pays africain n'a de donnée après 2018.
3. **La paire Énergie « électricité / cuisine propre » est confirmée** : données complètes et récentes pour les 54 pays.
4. **Les chocs** se repéreront avec la croissance et la hausse des prix (complètes). Les décès liés aux conflits ne servent pas tels quels.
5. **Attention aux années récentes** : pour le chômage et l'emploi vulnérable, les valeurs 2024-2025 sont des estimations modélisées par l'OIT, pas des mesures.

## Choix qui en découlent (à valider)

- **Emploi** : « chômage » face à « emploi informel » (ILOSTAT) ; si l'emploi informel manque ou a plus de 8 ans, repli sur « travail à son compte ou aide familiale » (Banque mondiale), correctement nommé.
- **École** : « enfants qui vont à l'école primaire » face à « enfants qui vont jusqu'à la dernière année » ; « ne savent pas lire à 10 ans » affiché en complément quand il existe.
- **Énergie** : « accès à l'électricité » face à « cuisine au gaz ou à l'électricité ».

## Premiers résultats (Côte d'Ivoire)

- Chômage 2,3 % (2025, estimé) ; emploi vulnérable 69 % (2025, estimé) ; emploi informel 92 % (2022, mesuré).
- Vont à l'école primaire 87 % (2024) ; inscrits en primaire, taux brut 93 (2024) ; terminent le primaire 80 (2024) ; ne savent pas lire à 10 ans 80 % (2019).
- Électricité 73 % (2024) ; électricité à la campagne 48 % ; cuisine propre 48 %.
