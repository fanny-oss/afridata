# 🌍 AfriData

**Les chiffres du développement en Afrique, et ce qu'ils ne disent pas.**

[![Ouvrir l'application](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://afridata.streamlit.app)

👉 **Version web, sans installation : https://afridata.streamlit.app**

AfriData est une application web gratuite, en français, pour un public non spécialiste.
Pour chacun des 54 pays africains, elle met côte à côte un chiffre souvent cité et un
chiffre qui raconte une autre histoire :

| Sujet | Ce qu'on cite souvent | Ce que ça cache |
|---|---|---|
| 👷🏾 Emploi | Taux de chômage | Adultes qui travaillent sans protection sociale (emploi informel) |
| 💡 Énergie | Accès à l'électricité | Cuisine au gaz ou à l'électricité, en ville et à la campagne |
| 🎒 École | Enfants qui vont à l'école primaire | Enfants qui savent lire à 10 ans, et jeunes qui finissent chaque niveau |

Exemple (Côte d'Ivoire) : *sur 100 adultes, 2 sont au chômage, mais 60 travaillent sans
protection sociale.*

Chaque pays est comparé, dans le temps depuis 2000, aux **grands pays émergents (BRICS)**
et aux **pays à revenu élevé**, et situé par son **rang parmi les pays africains**.
L'application **projette l'évolution sur 5 ans**, avec une fourchette d'incertitude et,
quand l'effet est mesurable, un scénario « si une crise arrive ».

| Téléphone | Ordinateur |
|---|---|
| <img src="docs/captures/mobile.png" width="260"> | <img src="docs/captures/ordinateur.png" width="520"> |

## Pour le professeur
Note de rendu (problème, données, programme, limites) : [`docs/note-de-rendu.md`](docs/note-de-rendu.md).

## Sources
- **Banque mondiale**, World Development Indicators, API v2 (licence CC BY 4.0) : source principale.
- **Organisation internationale du Travail**, ILOSTAT : uniquement pour l'emploi informel,
  que la Banque mondiale ne publie pas.
- Chaque chiffre affiche son année, sa source et s'il est **mesuré** (enquête) ou **estimé** (modèle).
- AfriData n'est ni affilié ni soutenu par la Banque mondiale ou l'OIT.

## Limites (à lire avant de citer un chiffre)
- Chômage et emploi sont souvent des **estimations** de l'OIT ; l'emploi informel n'est mesuré
  que par des enquêtes espacées. La barre « sur 100 adultes » combine donc parfois des années
  différentes (par exemple 2022 et 2025 pour la Côte d'Ivoire), toujours affichées.
- Le chômage ivoirien change de méthode en 2013 : aucune évolution n'est calculée à travers cette rupture.
- Les jeunes qui finissent chaque niveau viennent d'enquêtes (2016-2019 selon les pays) : ils
  décrivent une génération déjà sortie de l'école. Les chiffres des écoles, plus récents,
  peuvent dépasser 100 % (élèves en retard).
- Moyenne des BRICS : moyenne simple, composition de 2024 appliquée à toutes les années.
  Pays à revenu élevé : agrégat publié par la Banque mondiale (pondéré par la population).
- Les projections **prolongent des tendances testées sur le passé** : environ une fois sur
  cinq, la réalité sort de la fourchette. Méthode : [`docs/rapport-projections.md`](docs/rapport-projections.md).

## Installation (Windows, PowerShell)

```powershell
git clone https://github.com/fanny-oss/afridata.git
cd afridata
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
```

Sous macOS ou Linux : `source .venv/bin/activate` à la place de la 4e ligne.
Sous Windows, on peut aussi double-cliquer sur `outils\lancer_application.bat`.

## Commandes utiles

| Commande | Ce qu'elle fait |
|---|---|
| `streamlit run app.py` | Lance l'application (http://localhost:8501) |
| `python -m src.collecte` | Télécharge toutes les données dans `data/cache/` |
| `python -m src.projections` | Calcule les projections à 5 ans |
| `python -m pytest -q` | Lance les tests automatiques |
| `python -m scripts.explorer_api` | Vérifie quelles séries sont disponibles dans les API |
| `outils\mettre_a_jour.bat` | Collecte + projections + tests, en un double-clic (Windows) |
| `outils\publier_github.bat` | Envoie les modifications sur GitHub (Windows) |

## Mise à jour automatique
Chaque lundi, une tâche GitHub Actions (`.github/workflows/mise-a-jour.yml`) télécharge les
nouvelles données, recalcule les projections et ouvre une *pull request* à relire avant
publication. Les tests tournent à chaque modification (`.github/workflows/tests.yml`).

## Organisation du code

```
app.py                       application Streamlit (pages, graphiques)
src/config.py                pays, groupes (BRICS), indicateurs, paires
src/collecte.py              téléchargement Banque mondiale + ILOSTAT, cache
src/calculs.py               dernière valeur, évolution, phrases en langage courant
src/indicateurs_derives.py   « sur 100 adultes », rang africain, entonnoir, moyennes de groupe
src/comparaisons.py          moyennes de groupe récentes
src/crises.py                repérage des années de crise
src/projections.py           projections à 5 ans, validation sur le passé, effet des crises
src/voisins.py               pays voisins (fonctions de comparaison)
src/design.py                thème visuel « papier et sapin » (clair et sombre)
scripts/explorer_api.py      exploration automatique des API
outils/*.bat                 raccourcis Windows (lancer, mettre à jour, publier)
tests/                       tests automatiques
data/cache/                  données téléchargées et projections
docs/                        cahier des charges, spécification, rapports, captures
```

## Méthode de travail
Projet réalisé étape par étape selon un cahier des charges (`docs/cahier-des-charges.md`).
Chaque étape a été relue par un économiste du développement, un designer, un relecteur
technique et un panel de lecteurs non économistes (`docs/dialogue-economiste-panel.md`).

## Licence
Code : MIT (voir `LICENSE`), © Habib FANNY. Données : licences de leurs producteurs.
