"""Configuration d'AfriData (voir docs/cahier-des-charges.md, section 4).

Les codes pays sont les codes ISO à 3 lettres utilisés par la Banque mondiale et l'OIT.
"""

PAYS_PAR_DEFAUT = "CIV"
ANNEE_DEBUT = 1990

# Les 54 pays d'Afrique membres de l'ONU
PAYS_AFRICAINS = {
    "ZAF": "Afrique du Sud", "DZA": "Algérie", "AGO": "Angola", "BEN": "Bénin",
    "BWA": "Botswana", "BFA": "Burkina Faso", "BDI": "Burundi", "CMR": "Cameroun",
    "CPV": "Cap-Vert", "CAF": "République centrafricaine", "COM": "Comores",
    "COG": "Congo", "COD": "RD Congo", "CIV": "Côte d'Ivoire", "DJI": "Djibouti",
    "EGY": "Égypte", "ERI": "Érythrée", "SWZ": "Eswatini", "ETH": "Éthiopie",
    "GAB": "Gabon", "GMB": "Gambie", "GHA": "Ghana", "GIN": "Guinée",
    "GNB": "Guinée-Bissau", "GNQ": "Guinée équatoriale", "KEN": "Kenya",
    "LSO": "Lesotho", "LBR": "Liberia", "LBY": "Libye", "MDG": "Madagascar",
    "MWI": "Malawi", "MLI": "Mali", "MAR": "Maroc", "MUS": "Maurice",
    "MRT": "Mauritanie", "MOZ": "Mozambique", "NAM": "Namibie", "NER": "Niger",
    "NGA": "Nigeria", "UGA": "Ouganda", "RWA": "Rwanda",
    "STP": "São Tomé-et-Príncipe", "SEN": "Sénégal", "SYC": "Seychelles",
    "SLE": "Sierra Leone", "SOM": "Somalie", "SDN": "Soudan",
    "SSD": "Soudan du Sud", "TZA": "Tanzanie", "TCD": "Tchad", "TGO": "Togo",
    "TUN": "Tunisie", "ZMB": "Zambie", "ZWE": "Zimbabwe",
}

# BRICS : les 10 membres de plein droit retenus (décision ouverte n° 5)
BRICS = {
    "BRA": "Brésil", "RUS": "Russie", "IND": "Inde", "CHN": "Chine",
    "ZAF": "Afrique du Sud", "EGY": "Égypte", "ETH": "Éthiopie", "IRN": "Iran",
    "ARE": "Émirats arabes unis", "IDN": "Indonésie",
}

# Pays à revenu élevé : moyenne publiée par la Banque mondiale.
# Attention : l'API renvoie un code ISO vide pour cet agrégat ; collecte.py le remplace par "HIC".
CODE_REVENU_ELEVE = "HIC"

# ---------------------------------------------------------------------------
# Indicateurs. Chaque indicateur a une source, un libellé courant (pour l'écran)
# et une définition d'une phrase (affichée quand on touche le mot).
# ---------------------------------------------------------------------------
INDICATEURS = {
    # Emploi
    "SL.UEM.TOTL.ZS": {
        "source": "wb", "libelle": "Chômage",
        "definition": "Part des personnes qui cherchent un travail sans en trouver.",
        "unite": "%", "nature": "estimé",  # estimation modélisée de l'OIT
    },
    "SL.EMP.VULN.ZS": {
        "source": "wb", "libelle": "Travail à son compte ou aide familiale",
        "definition": "Part des travailleurs qui travaillent à leur compte sans salarié "
                      "ou qui aident un membre de leur famille. Ces emplois sont souvent "
                      "fragiles, mais ce n'est pas exactement l'emploi informel.",
        "unite": "%", "nature": "estimé",
    },
    "EMP_NIFL_SEX_RT_A": {
        "source": "ilo", "libelle": "Emploi informel",
        "definition": "Part des emplois qui ne sont ni déclarés ni protégés "
                      "(pas de contrat, pas de cotisations).",
        "unite": "%", "nature": "mesuré",  # issu d'enquêtes
    },
    "SDG_0111_SEX_AGE_RT_A": {
        "source": "ilo", "libelle": "Travailleurs pauvres",
        "definition": "Part des travailleurs qui vivent sous le seuil international de pauvreté "
                      "extrême fixé par la Banque mondiale (quelques dollars par jour, ajustés au "
                      "coût de la vie local).",
        "unite": "%", "nature": "estimé",
    },
    # Éducation
    "SE.PRM.UNER.ZS": {
        "source": "wb", "libelle": "Enfants qui ne vont pas à l'école primaire",
        "definition": "Part des enfants en âge d'aller en primaire qui ne sont pas scolarisés.",
        "unite": "%", "nature": "mesuré",
    },
    "AFD.SCOLARISES": {
        "source": "calcul", "libelle": "Enfants qui vont à l'école primaire",
        "definition": "Part des enfants en âge d'aller en primaire qui sont scolarisés "
                      "(100 moins la part des enfants non scolarisés).",
        "unite": "%", "nature": "mesuré", "calcul": ("100 -", "SE.PRM.UNER.ZS"),
    },
    "SE.PRM.ENRR": {
        "source": "wb", "libelle": "Enfants inscrits en primaire",
        "definition": "Nombre d'élèves inscrits en primaire pour 100 enfants en âge d'y être. "
                      "Peut dépasser 100 à cause des redoublants.",
        "unite": "%", "nature": "mesuré",
    },
    "SE.PRM.CMPT.ZS": {
        "source": "wb", "libelle": "Enfants qui terminent le primaire",
        "definition": "Nombre d'élèves qui arrivent en dernière année de primaire, "
                      "pour 100 enfants de cet âge.",
        "unite": "%", "nature": "mesuré",
    },
    "SE.LPV.PRIM": {
        "source": "wb", "libelle": "Enfants de 10 ans qui ne savent pas lire un texte simple",
        "definition": "Part des enfants en fin de primaire incapables de lire et comprendre "
                      "un texte simple (enfants non scolarisés compris).",
        "unite": "%", "nature": "mesuré",
    },
    # Énergie
    "EG.ELC.ACCS.ZS": {
        "source": "wb", "libelle": "Accès à l'électricité",
        "definition": "Part de la population qui a l'électricité à la maison.",
        "unite": "%", "nature": "estimé",
    },
    "EG.ELC.ACCS.RU.ZS": {
        "source": "wb", "libelle": "Accès à l'électricité à la campagne",
        "definition": "Part des habitants des zones rurales qui ont l'électricité.",
        "unite": "%", "nature": "estimé",
    },
    "EG.CFT.ACCS.ZS": {
        "source": "wb", "libelle": "Cuisine au gaz ou à l'électricité",
        "definition": "Part de la population qui cuisine au gaz ou à l'électricité, "
                      "et non au bois ou au charbon.",
        "unite": "%", "nature": "estimé",
    },
    # Chocs et contexte
    "NY.GDP.MKTP.KD.ZG": {
        "source": "wb", "libelle": "Croissance de l'économie",
        "definition": "Variation de la richesse produite dans le pays en un an.",
        "unite": "%", "nature": "mesuré",
    },
    "FP.CPI.TOTL.ZG": {
        "source": "wb", "libelle": "Hausse des prix",
        "definition": "Augmentation moyenne des prix à la consommation en un an.",
        "unite": "%", "nature": "mesuré",
    },
    "SP.POP.TOTL": {
        "source": "wb", "libelle": "Population", "definition": "Nombre d'habitants.",
        "unite": "habitants", "nature": "estimé",
    },
    # --- Ajouts de la refonte du contenu (économiste, 12 décembre 2026) ---
    "SL.TLF.CACT.ZS": {
        "source": "wb", "libelle": "Adultes qui travaillent ou cherchent du travail",
        "definition": "Part des 15 ans et plus qui ont un travail ou en cherchent un.",
        "unite": "%", "nature": "estimé",
    },
    "SL.EMP.TOTL.SP.ZS": {
        "source": "wb", "libelle": "Adultes qui ont un travail",
        "definition": "Part des 15 ans et plus qui ont travaillé au moins une heure dans la semaine.",
        "unite": "%", "nature": "estimé",
    },
    "SL.EMP.WORK.ZS": {
        "source": "wb", "libelle": "Travailleurs salariés",
        "definition": "Part des travailleurs payés par un employeur (salaire ou traitement).",
        "unite": "%", "nature": "estimé",
    },
    "EG.ELC.ACCS.UR.ZS": {
        "source": "wb", "libelle": "Électricité en ville",
        "definition": "Part des habitants des villes qui ont l'électricité.",
        "unite": "%", "nature": "estimé",
    },
    "EG.CFT.ACCS.UR.ZS": {
        "source": "wb", "libelle": "Cuisine au gaz ou à l'électricité en ville",
        "definition": "Part des habitants des villes qui cuisinent au gaz ou à l'électricité.",
        "unite": "%", "nature": "estimé",
    },
    "EG.CFT.ACCS.RU.ZS": {
        "source": "wb", "libelle": "Cuisine au gaz ou à l'électricité à la campagne",
        "definition": "Part des habitants des campagnes qui cuisinent au gaz ou à l'électricité.",
        "unite": "%", "nature": "estimé",
    },
    "SP.URB.TOTL.IN.ZS": {
        "source": "wb", "libelle": "Population urbaine",
        "definition": "Part de la population qui vit en ville.",
        "unite": "%", "nature": "estimé",
    },
    "SE.SEC.CMPT.LO.ZS": {
        "source": "wb", "libelle": "Enfants qui terminent le collège",
        "definition": "Élèves qui arrivent en dernière année du collège (premier cycle du secondaire), "
                      "pour 100 jeunes de cet âge. Peut dépasser 100.",
        "unite": "%", "nature": "mesuré",
    },
    "UIS.CR.1": {
        "source": "wb", "source_wb": 12, "groupes": False,
        "libelle": "Jeunes qui ont fini le primaire (enquêtes)",
        "definition": "Part des jeunes un peu plus âgés que l'âge normal de fin du primaire "
                      "qui l'ont terminé, d'après les enquêtes auprès des ménages.",
        "unite": "%", "nature": "mesuré",
    },
    "UIS.CR.2": {
        "source": "wb", "source_wb": 12, "groupes": False,
        "libelle": "Jeunes qui ont fini le collège (enquêtes)",
        "definition": "Même mesure pour le collège (premier cycle du secondaire).",
        "unite": "%", "nature": "mesuré",
    },
    "UIS.CR.3": {
        "source": "wb", "source_wb": 12, "groupes": False,
        "libelle": "Jeunes qui ont fini le lycée (enquêtes)",
        "definition": "Même mesure pour le lycée (second cycle du secondaire).",
        "unite": "%", "nature": "mesuré",
    },
    "SE.TER.ENRR": {
        "source": "wb", "libelle": "Inscrits dans le supérieur",
        "definition": "Étudiants du supérieur pour 100 jeunes de 5 ans après la fin du lycée. Peut dépasser 100.",
        "unite": "%", "nature": "mesuré",
    },
}

# ---------------------------------------------------------------------------
# Les 3 paires « ce qu'on cite souvent / ce que ça cache ».
# `cite` : l'indicateur souvent mis en avant ; `cache` : ce qu'il ne montre pas ;
# `complements` : indicateurs affichés en détail (pas forcément projetés).
# Choix issus du rapport de l'étape 1 (docs/rapport-etape1.md) – à valider.
# ---------------------------------------------------------------------------
PAIRES = {
    "emploi": {
        "titre": "Emploi",
        "cite": "SL.UEM.TOTL.ZS",
        "cache": "EMP_NIFL_SEX_RT_A",          # emploi informel (ILOSTAT, enquêtes)
        "repli": "SL.EMP.VULN.ZS",             # si l'informel manque ou date trop
        "complements": ["SL.EMP.VULN.ZS", "SDG_0111_SEX_AGE_RT_A"],
        "sens_bon": {"SL.UEM.TOTL.ZS": "bas", "EMP_NIFL_SEX_RT_A": "bas"},
    },
    "education": {
        "titre": "École",
        "cite": "AFD.SCOLARISES",
        "cache": "SE.PRM.CMPT.ZS",
        "complements": ["SE.LPV.PRIM"],
        "sens_bon": {"AFD.SCOLARISES": "haut", "SE.PRM.CMPT.ZS": "haut"},
    },
    "energie": {
        "titre": "Énergie",
        "cite": "EG.ELC.ACCS.ZS",
        "cache": "EG.CFT.ACCS.ZS",
        "complements": ["EG.ELC.ACCS.RU.ZS"],
        "sens_bon": {"EG.ELC.ACCS.ZS": "haut", "EG.CFT.ACCS.ZS": "haut"},
    },
}

INDICATEURS_CHOCS = ["NY.GDP.MKTP.KD.ZG", "FP.CPI.TOTL.ZG"]

SOURCES = {
    "wb": "Banque mondiale, World Development Indicators (licence CC BY 4.0)",
    "ilo": "Organisation internationale du Travail, ILOSTAT",
    "calcul": "Calcul AfriData à partir des données de la Banque mondiale",
}

assert len(PAYS_AFRICAINS) == 54
assert PAYS_PAR_DEFAUT in PAYS_AFRICAINS
for _p in PAIRES.values():
    for _code in [_p["cite"], _p["cache"], *_p["complements"], *([_p["repli"]] if "repli" in _p else [])]:
        assert _code in INDICATEURS, _code
