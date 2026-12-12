# AfriData — note de rendu

**Auteur :** Habib FANNY
**Date :** 12 décembre 2026

**Version web (aucune installation) :** https://afridata.streamlit.app
**Code source :** https://github.com/fanny-oss/afridata

## 1. Le problème
Les chiffres du développement les plus cités donnent souvent une image trompeuse. Le chômage
ivoirien est d'environ 2 %, alors que 60 adultes sur 100 travaillent sans protection sociale.
L'électricité progresse, mais à la campagne seulement 11 habitants sur 100 cuisinent au gaz
ou à l'électricité. 87 % des enfants vont à l'école primaire, mais 20 sur 100 savent lire à
10 ans. Ces contradictions existent dans la plupart des pays africains, mais on ne les voit
jamais côte à côte.

## 2. Les données
- **API de la Banque mondiale** (World Development Indicators, v2) : source principale, 24
  séries pour les 54 pays africains, les 10 BRICS et l'agrégat « pays à revenu élevé »,
  de 1990 à aujourd'hui.
- **API ILOSTAT** (Organisation internationale du Travail) : 2 séries sur l'emploi informel et la pauvreté au travail,
  que la Banque mondiale ne publie pas.
- Collecte automatique (`src/collecte.py`), mise en cache dans `data/cache/`, et mise à jour
  chaque lundi par GitHub Actions.

## 3. Ce que fait le programme
Pour le pays choisi (la Côte d'Ivoire par défaut, et les 54 pays au choix) :
1. Trois paires « ce qu'on cite / ce que ça cache » : emploi, énergie, école.
2. Une comparaison avec les **BRICS** et les **pays à revenu élevé**, et le **rang du pays parmi les
   pays africains**.
3. L'évolution depuis 2000 et une **projection à 5 ans**, avec une fourchette d'incertitude.
   La méthode est choisie par validation sur le passé (naïf, tendance amortie ou gradient
   boosting en panel). Un scénario « si une crise arrive » est proposé quand l'effet des crises
   passées est mesurable.
4. Une phrase à citer, un lexique, une section « Questions du public » et le téléchargement
   des chiffres en CSV.

## 4. Comment l'ouvrir
- **En ligne :** https://afridata.streamlit.app
- **En local (Windows) :** décompresser le zip, puis dans PowerShell :
  ```
  cd afridata
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements-dev.txt
  streamlit run app.py
  ```
- **Tests :** `python -m pytest -q` (38 tests). L'application a aussi été vérifiée sans erreur
  pour les 54 pays et les 3 sujets.

## 5. Contenu du dossier
| Élément | Rôle |
|---|---|
| `app.py` | l'application |
| `src/` | collecte, calculs, comparaisons, projections, design |
| `tests/` | tests automatiques |
| `data/cache/` | données téléchargées et projections (l'application marche hors ligne) |
| `docs/cahier-des-charges.md` | cahier des charges et suivi des étapes |
| `docs/specification-contenu.md` | choix des indicateurs (spécification de l'économiste) |
| `docs/rapport-projections.md` | méthode et validation des projections |
| `docs/dialogue-economiste-panel.md` | relectures et questions du panel |
| `.github/workflows/` | tests et mise à jour automatiques |

## 6. Limites connues
- Chômage et emploi sont souvent des estimations de l'OIT. L'emploi informel est mesuré par des
  enquêtes espacées, donc certaines barres combinent deux années, toujours affichées.
- Le chômage ivoirien change de méthode en 2013 : aucune évolution n'est calculée à travers.
- La fin de chaque niveau scolaire vient d'enquêtes (2016-2019) : ces chiffres décrivent une
  génération déjà sortie de l'école.
- Les projections prolongent des tendances : environ une fois sur cinq, la réalité sortira de
  la fourchette.

## 7. Méthode de travail
Le projet a été mené étape par étape avec un cahier des charges, en suivant les recommandations
du professeur : API Banque mondiale d'abord, ILOSTAT seulement pour l'indicateur manquant, et
3 paires expliquées. Chaque étape a été relue par un économiste du développement, un designer,
un relecteur technique et un panel de cinq lecteurs non économistes. Ces relecteurs étaient des
agents d'IA (Claude), qui m'ont aussi assisté pour le code ; j'ai cadré le projet, fait les
choix et validé chaque étape.
