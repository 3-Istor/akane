"""Avatar cosmetics: characters, bandana colours, accessories and backgrounds.

Each entry is `{id, label_fr, unlock}`: `unlock` is None for the starter set,
otherwise the key of the one achievement (services/achievements.py) that
unlocks it. Cosmetics are only ever unlocked by learning achievements.
"""


def _c(id_: str, label_fr: str, unlock: str | None = None, **extra) -> dict:
    return {"id": id_, "label_fr": label_fr, "unlock": unlock, **extra}


CHARACTERS = [
    _c("kon", "Kon"),
    _c("ken", "Ken"),
    _c("yuki", "Yuki"),
    _c("obaachan", "La grand-mère", "conteur-obaachan"),
    _c("gensan", "Gen-san", "conteur-gensan"),
    _c("mike", "Mike", "premiere-histoire"),
    _c("shika", "Shika", "solides-100"),
    _c("kero", "Kero", "lectures-50"),
    _c("tsuru", "Tsuru", "solides-500"),
    _c("saru", "Saru", "histoires-10"),
    _c("rai", "Rai", "semaines-4"),
    _c("kuma", "Kuma", "semaines-12"),
]

BANDANAS = [
    _c("vermillon", "Vermillon", hex="#c63a22"),
    _c("indigo", "Indigo", hex="#1d2a4a"),
    _c("matcha", "Matcha", hex="#7a9a3a"),
    _c("sakura", "Sakura", "placement", hex="#e8a0b4"),
    _c("kaki", "Kaki", "solides-50", hex="#e0752d"),
    _c("fuji", "Glycine", "piege-vaincu", hex="#8a6bb0"),
    _c("sumi", "Encre", "lectures-100", hex="#2b2b33"),
    _c("kin", "Or", "solides-1000", hex="#c9a13b"),
]

ACCESSORIES = [
    _c("hachimaki", "Hachimaki", "premiere-seance"),
    _c("mugiwara", "Chapeau de paille", "conteur-ken"),
    _c("bonnet", "Bonnet d'hiver", "neige"),
    _c("sakura", "Fleur de cerisier", "solides-250"),
    _c("sensu", "Éventail", "lectures-10"),
    _c("higasa", "Ombrelle", "leve-tot"),
    _c("megane", "Lunettes rondes", "solides-10"),
    _c("momiji", "Couronne d'érable", "histoires-toutes"),
    _c("kitsune", "Masque de kitsune", "nouvel-an"),
    _c("chochin", "Lanterne", "semaines-1"),
    _c("chawan", "Tasse de thé", "conteur-yuki"),
    _c("ramen", "Bol de ramen", "semaines-4"),
]

BACKGROUNDS = [
    _c("sanctuaire", "Le sanctuaire, selon la saison et l'heure"),
    _c("printemps", "Le sanctuaire au printemps", "solides-250"),
    _c("ete", "Le sanctuaire en été", "conteur-ken"),
    _c("automne", "Le sanctuaire en automne", "histoires-toutes"),
    _c("hiver", "Le sanctuaire en hiver", "neige"),
    _c("nuit", "Le sanctuaire la nuit", "oiseau-de-nuit"),
    _c("cuisine", "La cuisine", "conteur-obaachan"),
]

# Kind (as sent to the browser in `unlocks`) -> entries, in display order.
KINDS = {
    "character": CHARACTERS,
    "bandana": BANDANAS,
    "accessory": ACCESSORIES,
    "background": BACKGROUNDS,
}

DEFAULTS = {"character": "kon", "bandana": "vermillon", "accessory": None, "background": "sanctuaire"}


def find(kind: str, id_: str) -> dict | None:
    return next((c for c in KINDS[kind] if c["id"] == id_), None)


def is_unlocked(entry: dict, unlocked_keys: set[str]) -> bool:
    return entry["unlock"] is None or entry["unlock"] in unlocked_keys


def unlocked_by(key: str) -> list[dict]:
    """What an achievement unlocks: [{kind, id, label_fr}] in KINDS order."""
    return [
        {"kind": kind, "id": c["id"], "label_fr": c["label_fr"]}
        for kind, entries in KINDS.items()
        for c in entries
        if c["unlock"] == key
    ]
