# AfriData – Cahier des charges

Version 2 (brouillon relu par l’équipe) – 11 décembre 2026. Document de référence : relu au début de chaque étape, mis à jour quand une décision change.

Changements depuis la v1 : ajout d'ILOSTAT pour l'emploi, équipe d'agents relecteurs, exigences d'interface moderne, publication GitHub.

---

## 1. Contexte et objectif

Les données sur le développement des pays africains existent, mais elles sont dispersées, techniques, en anglais, et **trompeuses quand on les regarde une par une** : un chômage bas peut cacher un emploi très précaire.

**AfriData** est une application web en français qui, pour un pays africain choisi :
1. met en regard **3 paires d'indicateurs qui se contredisent** et les explique simplement ;
2. compare le pays à ses voisins, à l'Afrique, aux BRICS et aux pays développés ;
3. **prévoit l'évolution** de ces indicateurs sur **5 ans**, en tenant compte des **chocs** (crises, récessions, conflits) ;
4. se **met à jour automatiquement** quand de nouvelles données sont publiées.

Sujet validé par le professeur le 5 décembre 2026.

## 2. Public visé
- **Tout public éduqué**, pas seulement des économistes : étudiants, enseignants, journalistes, associations, professionnels de santé, commerçants, citoyens.
- Aucune compétence en économie ou en statistique ne doit être nécessaire. Tout terme technique est évité ou expliqué en une phrase.
- Une partie du public consulte surtout sur **téléphone**.

## 3. Périmètre

**Inclus**
- Les 54 pays d'Afrique membres de l'ONU, sélectionnables ; Côte d'Ivoire par défaut.
- 3 paires d'indicateurs, indicateurs complémentaires d'emploi (ILOSTAT), indicateurs de chocs, prévisions à 5 ans.
- Interface en français, code publié sur GitHub (dépôt public), application en ligne.

**Exclu (cette version)**
- OMS et instituts nationaux de statistique (formats hétérogènes, recommandation du professeur).
- Données infranationales (régions, districts).
- Usage commercial, comptes utilisateurs.

## 4. Données

### 4.1 Sources
| Source | Rôle | Licence |
|---|---|---|
| Banque mondiale, API WDI (`api.worldbank.org/v2`) | Source principale : les 3 paires, les chocs, les groupes de comparaison | CC BY 4.0 |
| ILOSTAT (Organisation internationale du travail) | Uniquement pour enrichir la paire Emploi, avec des indicateurs absents ou incomplets à la Banque mondiale | À vérifier à l'étape 1 |

**Justification d'ILOSTAT (à transmettre au professeur) :** la Banque mondiale ne mesure pas directement l'emploi informel ni la pauvreté au travail, qui sont le cœur de la paire Emploi. ILOSTAT est une source internationale harmonisée, pas un institut national : le risque de formats hétérogènes est limité.

### 4.2 Paires d'indicateurs (Banque mondiale)
| Paire | Indicateur « vitrine » | Indicateur « réalité » |
|---|---|---|
| Emploi | Taux de chômage (`SL.UEM.TOTL.ZS`) | Emploi vulnérable (`SL.EMP.VULN.ZS`) |
| Éducation | Taux brut de scolarisation primaire (`SE.PRM.ENRR`) | Taux d'achèvement du primaire (`SE.PRM.CMPT.ZS`) |
| Énergie | Accès à l'électricité, national (`EG.ELC.ACCS.ZS`) | Accès à l'électricité, rural (`EG.ELC.ACCS.RU.ZS`) |

### 4.3 Compléments Emploi (ILOSTAT, codes à confirmer à l'étape 1)
- Taux d'emploi informel (% de l'emploi total).
- Pauvreté au travail : part des travailleurs vivant sous le seuil de pauvreté.
- Jeunes sans emploi, ni études, ni formation (% des 15-24 ans).

Ces séries viennent d'enquêtes et peuvent être rares (une année sur plusieurs). Elles servent à **expliquer**, et ne sont prévues que si elles ont assez de points.

### 4.4 Indicateurs de chocs (Banque mondiale, disponibilité à vérifier à l'étape 1)
- Croissance du PIB (`NY.GDP.MKTP.KD.ZG`), inflation (`FP.CPI.TOTL.ZG`), décès liés aux conflits (`VC.BTL.DETH`).

### 4.5 Groupes de comparaison
| Groupe | Composition | Calcul |
|---|---|---|
| Voisins | Pays frontaliers du pays choisi (table à construire) | Valeurs individuelles |
| Afrique | Les 54 pays | Moyenne simple calculée par nous |
| BRICS | Brésil, Russie, Inde, Chine, Afrique du Sud, Égypte, Éthiopie, Iran, Émirats arabes unis, Indonésie | Moyenne simple calculée par nous |
| Pays développés | Groupe « revenu élevé » de la Banque mondiale (`HIC`) | Moyenne publiée par la Banque mondiale |

## 5. Exigences fonctionnelles
| N° | Exigence |
|---|---|
| F1 | Choisir n'importe lequel des 54 pays (liste ou carte) ; tout se recalcule automatiquement. |
| F2 | Pour chaque paire : valeurs actuelles, évolution historique, écart vitrine/réalité, explication en langage courant. |
| F3 | Comparer le pays aux 4 groupes. |
| F4 | Prévision à 5 ans avec une fourchette d'incertitude, expliquée simplement. |
| F5 | Deux scénarios : « sans choc » et « avec choc ». |
| F6 | Chocs passés signalés sur les graphiques. |
| F7 | Données manquantes ou anciennes clairement signalées. |
| F8 | Source et année de chaque chiffre. |
| F9 | Mise à jour automatique des données et des prévisions. |

## 6. Exigences d'interface (renforcées après la relecture du 11 décembre)
- **Les phrases d'abord, les graphiques ensuite** : l'écran d'un pays commence par une phrase par paire, avec un chiffre « sur 10 » quand c'est possible (« 7 travailleurs sur 10… »). Ces phrases sont **calculées** à partir des données, jamais écrites à la main.
- **Vocabulaire courant à l'écran** : aucun terme technique (ARIMA, HIC, indicateur, moyenne simple…). Les paires s'appellent « ce qu'on cite souvent / ce que ça cache » (et non « vitrine / réalité », jugé accusateur). Chaque mot nécessaire s'explique quand on **touche** le mot (pas « au survol », impossible sur téléphone).
- **Mobile d'abord** : page légère, chargement rapide avec une connexion faible, pas de graphique qui exige de zoomer.
- **Étiquette sur chaque chiffre** : « mesuré », « estimé » ou « projection ». Une projection est toujours une fourchette, jamais un chiffre seul, avec la mention « estimation, pas certitude ».
- **Confiance** : sous chaque chiffre, source, année, lien vers la donnée d'origine ; date de la dernière mise à jour ; page « Comment c'est calculé » en langage courant, avec les erreurs passées du modèle.
- **Partage** : bouton « Citer ce chiffre » (phrase prête avec source et année) ; graphiques téléchargeables en image (partage WhatsApp) ; données en CSV ; fiche imprimable par pays.
- **Interactif et visuel** : graphiques interactifs, carte de l'Afrique pour choisir un pays, couleur constante par pays ou groupe, couleurs lisibles par les daltoniens.
- **Outil** : Streamlit + Plotly au départ ; l'affichage mobile est testé dès la maquette (étape 8). S'il ne convient pas, passage à une application web dédiée.

## 7. Exigences du modèle de prévision
- **Horizon :** 5 ans.
- **Méthodes comparées :** référence naïve, tendance, ETS/ARIMA avec variables de choc, modèle « panel » entraîné sur tous les pays.
- **Validation historique obligatoire :** un modèle n'est retenu que s'il bat la référence naïve sur des années passées non vues.
- **Chocs :** repérage automatique des années de choc ; variables indicatrices ; effet typique d'un choc mesuré sur les 54 pays (ampleur, durée de récupération) ; scénario « avec choc ».
- **Bornes :** un pourcentage reste entre 0 et 100.
- **Transparence :** limites expliquées (données annuelles, estimations OIT, chocs imprévisibles).

## 8. Exigences techniques et de publication
| Domaine | Exigence |
|---|---|
| Langue | Interface et textes en français ; code commenté en français. |
| Technique | Python 3.10+, Streamlit, pandas, requests, Plotly, statsmodels, scikit-learn. |
| Performance | Page d'un pays en moins de 3 secondes (données en cache). |
| Qualité | Tests automatiques, exécutés sur GitHub à chaque modification. |
| Publication | Dépôt GitHub public `afridata`, licence MIT, README clair avec captures d'écran. |
| Hébergement | Streamlit Community Cloud (gratuit, non commercial). |
| Licences des données | Attribution Banque mondiale et OIT ; pas de logo ni d'aval implicite. |

## 9. Organisation : l'équipe
- **L'étudiant (chef de projet)** : fixe les objectifs, tranche les désaccords, teste et **valide chaque étape**.
- **Claude (développeur)** : écrit le code, les tests, la documentation ; explique ses choix ; demande de l'aide quand il en a besoin (lancer le code, accès GitHub, décisions).
- **Équipe de relecture (agents)** : relit chaque livrable sans connaître les intentions de Claude.

| Agent | Profil | Regarde surtout |
|---|---|---|
| Aminata, 34 ans | Infirmière à Abidjan, surtout sur téléphone | Lisibilité mobile, clarté rapide |
| Koffi, 22 ans | Étudiant en droit | Logique, sources, honnêteté des affirmations |
| Marie, 45 ans | Professeure de lycée à Dakar | Vocabulaire ; peut-elle l'expliquer à ses élèves ? |
| Ibrahim, 52 ans | Commerçant, association de quartier, peu à l'aise avec le numérique | Simplicité, aucun jargon |
| Sophie, 28 ans | Journaliste généraliste | Ce que ça apprend, messages clés |
| Relecteur technique | Data scientist | Justesse des données, calculs, prévisions, code |

**Déroulé de chaque étape :** relecture du cahier → travail de Claude → relecture séparée par les agents → corrections → synthèse à l'étudiant (avis, changements, désaccords) → validation par l'étudiant → mise à jour du suivi.

## 10. Étapes, livrables et critères d'acceptation
| Étape | Livrable | Critères d'acceptation |
|---|---|---|
| 0. Environnement | Dépôt GitHub, structure du projet, environnement Python | « Bonjour AfriData » s'ouvre ; code sur GitHub |
| 1. Exploration automatique des API | Script d'exploration Banque mondiale + ILOSTAT, rapport de disponibilité | Pour chaque pays et indicateur : dernière année, nombre d'années, trous repérés |
| 2. Collecte | Module de collecte, cache, gestion des erreurs | Indicateurs de n'importe quel pays récupérés et enregistrés |
| 3. Comparaisons | Table des voisins, moyennes Afrique et BRICS, groupe HIC | 4 points de comparaison pour un pays choisi |
| 4. Calculs | Écarts vitrine/réalité, évolutions sur 10 ans, tests | Résultats par paire et par pays ; tests qui passent |
| 5. Préparation pour la prévision | Données nettoyées, chocs repérés, découpage entraînement/validation | Jeu prêt, années de choc marquées |
| 6. Modèles de référence | Méthodes comparées, validation historique | Tableau d'erreurs par méthode et indicateur |
| 7. Modèle final et scénarios | Meilleur modèle, effet des chocs, scénarios, incertitude | Prévisions à 5 ans, avec et sans choc |
| 8. Maquette de l'interface | Maquette visuelle des écrans, relue par les agents | Les 5 agents grand public comprennent l'écran principal |
| 9. Interface | Application Streamlit complète | Fonctionne sur ordinateur et téléphone pour la Côte d'Ivoire et 2 autres pays |
| 10. Mises à jour automatiques | Tâche planifiée GitHub Actions | Données et prévisions mises à jour sans intervention |
| 11. Explications et tests | Textes, mentions, glossaire, tests utilisateurs | Les agents comprennent chaque paire sans aide ; erreurs corrigées |
| 12. Mise en ligne et présentation | Application en ligne, README, support de présentation | Adresse web fonctionnelle ; projet prêt à rendre |

## 11. Suivi
| Étape | État | Validée le |
|---|---|---|
| 0 | Fait : application lancée chez l'étudiant ; dépôt GitHub à créer | 11/12/2026 |
| 1 | Fait (`docs/rapport-etape1.md`), relu par l'équipe | 11/12/2026 |
| 2 | Fait : collecte réelle réussie chez l'étudiant | 11/12/2026 |
| 3 | Fait, relu par l'équipe | 11/12/2026 |
| 4 | Fait (19 tests), phrases relues par l'équipe | 11/12/2026 |
| 5-7 | Fait (`docs/rapport-projections.md`), relu deux fois par l'agent technique ; à valider | |
| 8-9 | Interface faite ; 2 relectures du panel (notes passées de 4-7 à 6-8/10) et 1 relecture technique ; testée sans erreur pour les 54 pays | 11/12/2026 |
| 10 | Workflows GitHub Actions écrits (tests + mise à jour hebdomadaire avec relecture) ; actifs dès la publication du dépôt | |
| 11 | Explications, lexique, citations, captures : faits ; restent la fiche imprimable et le lien vers chaque donnée d'origine | |
| 12 | Bloqué : dépôt GitHub à créer (action de l'étudiant), puis déploiement Streamlit Community Cloud et support de présentation | |

## 12. Risques
| Risque | Parade |
|---|---|
| Données manquantes pour certains pays | Rapport de disponibilité ; trous affichés |
| Séries ILOSTAT rares | Utilisées pour expliquer, pas forcément pour prévoir |
| Séries courtes pour un modèle complexe | Validation historique ; repli sur un modèle simple |
| Chocs imprévisibles | Scénarios et fourchettes, pas de chiffre unique |
| Public non spécialiste qui se trompe de lecture | Relecture par les agents à chaque étape |
| Changement d'une API | Collecte isolée dans un module ; tests |

## 13. Décisions ouvertes (après la relecture de l'équipe, 11 décembre)
1. **Paire Énergie** : l'accès rural fait partie de l'accès national ; ce n'est pas une contradiction. Proposition : « accès à l'électricité » / « ménages qui cuisinent avec un combustible propre » (`EG.CFT.ACCS.ZS`) ; l'écart ville/campagne reste affiché en détail.
2. **Paire Éducation** : le taux brut dépasse souvent 100 %. Proposition : taux net de scolarisation primaire (`SE.PRM.NENR`) / taux d'achèvement ; en complément, si les données suffisent, « enfants de 10 ans qui ne savent pas lire un texte simple » (`SE.LPV.PRIM`).
3. **ILOSTAT** : vérifier d'abord à l'étape 1 si la Banque mondiale a déjà l'emploi informel (`SL.ISV.IFRM.ZS`) et les jeunes sans emploi ni formation (`SL.UEM.NEET.ZS`). ILOSTAT seulement pour ce qui manque, et informer le professeur.
4. **Moyennes** : garder la moyenne des 54 pays, mais afficher le nombre de pays pris en compte chaque année et proposer aussi une moyenne pondérée par la population ; nommer le groupe HIC « pays à revenu élevé ».
5. **BRICS** : garder (en le justifiant, et en signalant que l'Égypte, l'Éthiopie et l'Afrique du Sud sont aussi dans la moyenne africaine), ou remplacer par des pays repères connus.
6. **Voisins des pays insulaires** (Madagascar, Maurice, Seychelles, Comores, Cap-Vert, São Tomé) : utiliser les pays les plus proches ou de la même région.
7. **Prévisions** : parler de « projections » et de « scénarios » ; méthodes réduites à référence naïve, tendance amortie et modèle panel simple ; fourchettes calculées à partir des erreurs passées ; calcul hors ligne ; vérification humaine avant de publier de nouvelles projections.
8. **Ordre de travail** : version minimale d'abord (données, comparaisons, calculs, interface sans projection), puis les projections, puis les mises à jour automatiques.
9. **Calendrier** : date de rendu du projet à préciser.
10. **Sujets demandés par le public** (santé, vie chère) : hors périmètre pour rester à 3 paires (recommandation du professeur), ou 4e paire.
11. Indicateurs à projeter : les 6, ou seulement les 3 « ce que ça cache ».
