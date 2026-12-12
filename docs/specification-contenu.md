# Spécification du contenu (version 2) – économiste du développement

12 décembre 2026. Remplace les paires « chômage / informel en courbe », « électricité / cuisine », « inscrits / fin du primaire ».
Règle commune : chaque chiffre porte « mesuré », « estimé » ou « projection », sa source et son année ; le pays choisi en couleur forte, le reste en gris.

## Emploi – « Peu de chômage, mais beaucoup de précarité »
1. **Barre empilée « Sur 100 adultes de 15 ans et plus »** (pays choisi, Afrique du Sud, moyenne africaine, pays à revenu élevé).
   a = `SL.TLF.CACT.ZS`, e = `SL.EMP.TOTL.SP.ZS`, inf = `EMP_NIFL_SEX_RT_A` :
   hors activité = 100 − a ; au chômage = a − e ; emploi informel = e × inf/100 ; emploi formel = e × (1 − inf/100).
   Contrôle : a − e ≈ a × `SL.UEM.TOTL.ZS`/100 (écart > 0,5 point signalé). inf seulement s'il a 8 ans ou moins ;
   sinon repli : salariés = e × `SL.EMP.WORK.ZS`/100 et non-salariés = e − salariés.
   Phrase : « Sur 100 adultes, X sont au chômage, mais Y travaillent sans contrat ni protection. »
2. **Nuage de points** des pays africains : x = chômage, y = emploi informel, bulle = population ; pays choisi, Afrique du Sud, Niger annotés.
   Phrase affichée seulement si la corrélation de rang < −0,4 : « Les pays où le chômage est le plus bas sont ceux où le travail est le plus précaire. »
3. **Encadré « Pourquoi le chômage est bas ? »** : pas d'allocation chômage ; une heure de travail payé dans la semaine suffit pour ne pas être « chômeur » (définition OIT) ; le chômage mesure surtout ceux qui peuvent se permettre d'attendre.
   Signaler la rupture du chômage ivoirien vers 2013 (« changement de méthode »).

## Énergie – « Le pourcentage monte, les exclus restent »
1. **Haltères ville / campagne** (2024) : électricité `EG.ELC.ACCS.UR.ZS` / `EG.ELC.ACCS.RU.ZS` ; cuisine propre `EG.CFT.ACCS.UR.ZS` / `EG.CFT.ACCS.RU.ZS`.
   Phrase : « En ville, X % ont l'électricité, mais Y % cuisinent encore au bois ou au charbon ; à la campagne, Z %. »
2. **Personnes privées, en millions** (2000 → dernière année) : population × (100 − accès)/100, pour l'électricité et la cuisine propre.
   Phrase : « L'accès est passé de A % à B %, mais N millions de personnes en sont encore privées (contre M millions en 2000). »

## École – « L'entonnoir »
1. **Entonnoir en vedette – enquêtes auprès des ménages** `UIS.CR.1/2/3` (même génération) : « Sur 100 jeunes, X finissent le primaire, Y le collège, Z le lycée (année) ». Bandeau « mesuré en …, dernière enquête disponible » ; pas d'affichage si l'enquête date de 2012 ou avant.
2. **À côté, en plus léger – chiffres des écoles (dernière année)** : fin du primaire `SE.PRM.CMPT.ZS`, fin du collège `SE.SEC.CMPT.LO.ZS`, plafonnés à 100, avec l'avertissement « compte les élèves en retard » ; lycée : « non publié ». Jamais d'écart calculé entre enquêtes et chiffres des écoles.
3. **Marche distincte** : « savent lire à 10 ans » = 100 − `SE.LPV.PRIM`, datée.

## Comparaison dans le temps (tous les sujets)
Petits graphiques en lignes depuis 2000 : pays, moyenne africaine (simple, bouton « pondérée par la population »), BRICS (simple), pays à revenu élevé (agrégat pondéré de la Banque mondiale). Interpolation seulement à l'intérieur des séries ; année masquée si moins de 70 % des pays du groupe ont une valeur ; nombre de pays au toucher.
- Emploi : chômage, emploi vulnérable, salariés.
- Énergie : électricité, cuisine propre.
- École : fin du primaire, fin du collège.

## Projections à 5 ans
À projeter (avec fourchette) : chômage, emploi vulnérable, électricité, cuisine propre, scolarisés, fin du primaire.
À ne pas projeter : emploi informel, sous-utilisation de la main-d'œuvre, barre « Sur 100 adultes », entonnoir d'enquête, fin du collège, lecture, séries ville/campagne (séries rares, ruptures, ou déjà modélisées : fausse précision).

## Risques d'interprétation à signaler au public
1. « Chômage bas = économie saine » : souvent l'inverse.
2. Taux bruts (> 100, entonnoir qui « remonte ») et valeurs estimées ou interpolées ≠ mesures.
3. Moyenne simple ≠ moyenne pondérée ; un pourcentage qui monte peut cacher un nombre d'exclus stable.
