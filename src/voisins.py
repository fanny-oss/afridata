"""Pays voisins de chaque pays africain.

Pays continentaux : pays ayant une frontière terrestre (hors pays non africains
et hors Sahara occidental, non membre de l'ONU).
Pays insulaires (et Maroc, dont la seule frontière reconnue est l'Algérie) :
pays les plus proches de la même région, marqués comme « proches ».
"""

VOISINS = {
    "DZA": ["TUN", "LBY", "NER", "MLI", "MRT", "MAR"],
    "AGO": ["COD", "COG", "NAM", "ZMB"],
    "BEN": ["TGO", "BFA", "NER", "NGA"],
    "BWA": ["ZAF", "NAM", "ZMB", "ZWE"],
    "BFA": ["MLI", "NER", "BEN", "TGO", "GHA", "CIV"],
    "BDI": ["RWA", "TZA", "COD"],
    "CMR": ["NGA", "TCD", "CAF", "COG", "GAB", "GNQ"],
    "CPV": ["SEN", "GMB", "MRT"],
    "CAF": ["TCD", "SDN", "SSD", "COD", "COG", "CMR"],
    "COM": ["MDG", "MOZ", "TZA"],
    "COG": ["GAB", "CMR", "CAF", "COD", "AGO"],
    "COD": ["COG", "CAF", "SSD", "UGA", "RWA", "BDI", "TZA", "ZMB", "AGO"],
    "CIV": ["LBR", "GIN", "MLI", "BFA", "GHA"],
    "DJI": ["ERI", "ETH", "SOM"],
    "EGY": ["LBY", "SDN"],
    "ERI": ["SDN", "ETH", "DJI"],
    "SWZ": ["ZAF", "MOZ"],
    "ETH": ["ERI", "DJI", "SOM", "KEN", "SSD", "SDN"],
    "GAB": ["GNQ", "CMR", "COG"],
    "GMB": ["SEN"],
    "GHA": ["CIV", "BFA", "TGO"],
    "GIN": ["GNB", "SEN", "MLI", "CIV", "LBR", "SLE"],
    "GNB": ["SEN", "GIN"],
    "GNQ": ["CMR", "GAB"],
    "KEN": ["ETH", "SOM", "TZA", "UGA", "SSD"],
    "LSO": ["ZAF"],
    "LBR": ["SLE", "GIN", "CIV"],
    "LBY": ["TUN", "DZA", "NER", "TCD", "SDN", "EGY"],
    "MDG": ["MOZ", "COM", "MUS"],
    "MWI": ["TZA", "MOZ", "ZMB"],
    "MLI": ["DZA", "NER", "BFA", "CIV", "GIN", "SEN", "MRT"],
    "MRT": ["DZA", "MLI", "SEN"],
    "MUS": ["MDG", "SYC", "COM"],
    "MAR": ["DZA", "MRT", "TUN"],
    "MOZ": ["TZA", "MWI", "ZMB", "ZWE", "ZAF", "SWZ"],
    "NAM": ["AGO", "ZMB", "BWA", "ZAF"],
    "NER": ["DZA", "LBY", "TCD", "NGA", "BEN", "BFA", "MLI"],
    "NGA": ["BEN", "NER", "TCD", "CMR"],
    "RWA": ["UGA", "TZA", "BDI", "COD"],
    "STP": ["GAB", "GNQ", "CMR"],
    "SEN": ["MRT", "MLI", "GIN", "GNB", "GMB"],
    "SYC": ["MUS", "MDG", "KEN"],
    "SLE": ["GIN", "LBR"],
    "SOM": ["DJI", "ETH", "KEN"],
    "ZAF": ["NAM", "BWA", "ZWE", "MOZ", "SWZ", "LSO"],
    "SSD": ["SDN", "ETH", "KEN", "UGA", "COD", "CAF"],
    "SDN": ["EGY", "LBY", "TCD", "CAF", "SSD", "ETH", "ERI"],
    "TZA": ["KEN", "UGA", "RWA", "BDI", "COD", "ZMB", "MWI", "MOZ"],
    "TCD": ["LBY", "SDN", "CAF", "CMR", "NGA", "NER"],
    "TGO": ["GHA", "BFA", "BEN"],
    "TUN": ["DZA", "LBY"],
    "UGA": ["KEN", "SSD", "COD", "RWA", "TZA"],
    "ZMB": ["COD", "TZA", "MWI", "MOZ", "ZWE", "BWA", "NAM", "AGO"],
    "ZWE": ["ZMB", "MOZ", "ZAF", "BWA"],
}

# Pays sans frontière terrestre africaine (ou presque) : voisins = pays proches
VOISINS_PROCHES = {"CPV", "COM", "MDG", "MUS", "STP", "SYC", "MAR"}


def voisins(code: str) -> list[str]:
    """Renvoie la liste des voisins d'un pays (liste vide si inconnu)."""
    return VOISINS.get(code, [])


def libelle_voisins(code: str) -> str:
    """« Pays voisins » ou « Pays proches » selon le cas, pour l'écran."""
    return "Pays proches" if code in VOISINS_PROCHES else "Pays voisins"
