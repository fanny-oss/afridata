# 🌍 AfriData

**Les chiffres du développement en Afrique, et ce qu'ils ne disent pas.**

AfriData est une application web gratuite, en français, pour tout public. Pour chacun des
54 pays africains, elle met côte à côte un chiffre souvent cité et un chiffre qui raconte
une autre histoire :

| Sujet | Ce qu'on cite souvent | Ce que ça cache |
|---|---|---|
| 👷🏾 Emploi | Chômage | Emploi informel (non déclaré, sans protection) |
| 🎒 École | Enfants qui vont à l'école primaire | Enfants qui vont jusqu'à la dernière année |
| 💡 Énergie | Accès à l'électricité | Cuisine au gaz ou à l'électricité (et non au bois ou au charbon) |

Exemple (Côte d'Ivoire) : *2 personnes sur 100 qui veulent travailler sont au chômage,
mais 9 travailleurs sur 10 ont un emploi informel.*

L'application compare aussi chaque pays à ses voisins, à la moyenne africaine, aux grands
pays émergents (BRICS) et aux pays à revenu élevé, et **projette l'évolution sur 5 ans**,
avec une fourchette d'incertitude et, quand c'est mesurable, un scénario « si une crise arrive ».

| Téléphone | Ordinateur |
|---|---|
| <img src="docs/captures/mobile.png" width="260"> | <img src="docs/captures/ordinateur.png" width="520"> |

## Sources et honnêteté
- Données : Banque mondiale, World Development Indicators (licence CC BY 4.0) et
  Organisation internationale du Travail, ILOSTAT.
- Chaque chiffre affiche son année, sa source et s'il est **mesuré** (enquête) ou **estimé** (modèle).
- Les projections sont des **prolongements de tendances testés sur le passé**, pas des certitudes.
  Méthode et limites : [`docs/rapport-projections.md`](docs/rapport-projections.md).
- AfriData n'est ni affilié ni soutenu par la Banque mondiale ou l'OIT.

## Installation (Windows, PowerShell)

```powershell
git clone https://github.com/<votre-compte>/afridata.git
cd afridata
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
```

Sous macOS ou Linux : `source .venv/bin/activate` à la place de la 4e ligne.

## Commandes utiles

| Commande | Ce qu'elle fait |
|---|---|
| `streamlit run app.py` | Lance l'application (http://localhost:8501) |
| `python -m scripts.explorer_api` | Explore les API et écrit `docs/disponibilite.csv` |
| `python -m src.collecte` | Télécharge toutes les données dans `data/cache/` |
| `python -m src.projections` | Calcule les projections à 5 ans (≈ 40 s) |
| `python -m pytest -q` | Lance les tests automatiques |

## Mise à jour automatique
Chaque lundi, une tâche GitHub Actions (`.github/workflows/mise-a-jour.yml`) télécharge les
nouvelles données, recalcule les projections et ouvre une *pull request* à relire avant
publication. Les tests tournent à chaque modification (`.github/workflows/tests.yml`).

## Organisation du code

```
app.py                   application Streamlit
src/config.py            pays, groupes, indicateurs, paires
src/collecte.py          téléchargement Banque mondiale + ILOSTAT, cache
src/voisins.py           pays voisins (ou proches pour les îles)
src/comparaisons.py      moyennes Afrique / BRICS, revenu élevé, voisins
src/calculs.py           dernière valeur, évolution, phrases en langage courant
src/projections.py       projections à 5 ans, validation sur le passé, effet des crises
scripts/explorer_api.py  exploration automatique des API
tests/                   tests automatiques
docs/                    cahier des charges, rapports d'étape, captures
```

## Méthode de travail
Projet réalisé étape par étape selon un cahier des charges (`docs/cahier-des-charges.md`).
Chaque étape a été relue par un panel de lecteurs non économistes et par un relecteur
technique avant validation.

## Licence
Code : MIT (voir `LICENSE`). Données : licences de leurs producteurs.
