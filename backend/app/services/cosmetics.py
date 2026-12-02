"""Avatar cosmetics: characters, bandana colours, accessories and backgrounds.

Each entry is `{id, label_fr, label_en, unlock}`: `unlock` is None for the starter set,
otherwise the key of the one achievement (services/achievements.py) that
unlocks it. Cosmetics are only ever unlocked by learning achievements.
"""


def _c(id_: str, label_fr: str, label_en: str, unlock: str | None = None, **extra) -> dict:
    return {"id": id_, "label_fr": label_fr, "label_en": label_en, "unlock": unlock, **extra}


CHARACTERS = [
    _c("kon", "Kon", "Kon"),
    _c("ken", "Ken", "Ken"),
    _c("yuki", "Yuki", "Yuki"),
    _c("obaachan", "La grand-mère", "Grandma", "conteur-obaachan"),
    _c("gensan", "Gen-san", "Gen-san", "conteur-gensan"),
    _c("mike", "Mike", "Mike", "premiere-histoire"),
    _c("shika", "Shika", "Shika", "solides-100"),
    _c("kero", "Kero", "Kero", "lectures-50"),
    _c("tsuru", "Tsuru", "Tsuru", "solides-500"),
    _c("saru", "Saru", "Saru", "histoires-10"),
    _c("rai", "Rai", "Rai", "semaines-4"),
    _c("kuma", "Kuma", "Kuma", "semaines-12"),
]

BANDANAS = [
    _c("vermillon", "Vermillon", "Vermilion", hex="#c63a22"),
    _c("indigo", "Indigo", "Indigo", hex="#1d2a4a"),
    _c("matcha", "Matcha", "Matcha", hex="#7a9a3a"),
    _c("sakura", "Sakura", "Sakura", "placement", hex="#e8a0b4"),
    _c("kaki", "Kaki", "Persimmon", "solides-50", hex="#e0752d"),
    _c("fuji", "Glycine", "Wisteria", "piege-vaincu", hex="#8a6bb0"),
    _c("sumi", "Encre", "Ink", "lectures-100", hex="#2b2b33"),
    _c("kin", "Or", "Gold", "solides-1000", hex="#c9a13b"),
]

ACCESSORIES = [
    _c("hachimaki", "Hachimaki", "Hachimaki", "premiere-seance"),
    _c("mugiwara", "Chapeau de paille", "Straw hat", "conteur-ken"),
    _c("bonnet", "Bonnet d'hiver", "Winter hat", "neige"),
    _c("sakura", "Fleur de cerisier", "Cherry blossom", "solides-250"),
    _c("sensu", "Éventail", "Folding fan", "lectures-10"),
    _c("higasa", "Ombrelle", "Parasol", "leve-tot"),
    _c("megane", "Lunettes rondes", "Round glasses", "solides-10"),
    _c("momiji", "Couronne d'érable", "Maple crown", "histoires-toutes"),
    _c("kitsune", "Masque de kitsune", "Kitsune mask", "nouvel-an"),
    _c("chochin", "Lanterne", "Lantern", "semaines-1"),
    _c("chawan", "Tasse de thé", "Cup of tea", "conteur-yuki"),
    _c("ramen", "Bol de ramen", "Bowl of ramen", "semaines-4"),
]

BACKGROUNDS = [
    _c("sanctuaire", "Le sanctuaire, selon la saison et l'heure", "The shrine, by season and time of day"),
    _c("printemps", "Le sanctuaire au printemps", "The shrine in spring", "solides-250"),
    _c("ete", "Le sanctuaire en été", "The shrine in summer", "conteur-ken"),
    _c("automne", "Le sanctuaire en automne", "The shrine in autumn", "histoires-toutes"),
    _c("hiver", "Le sanctuaire en hiver", "The shrine in winter", "neige"),
    _c("nuit", "Le sanctuaire la nuit", "The shrine at night", "oiseau-de-nuit"),
    _c("cuisine", "La cuisine", "The kitchen", "conteur-obaachan"),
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


def label(entry: dict, lang: str = "fr") -> str:
    """The entry's label in `lang`; the API sends it in `label_fr` whatever the language."""
    return entry["label_en"] if lang == "en" else entry["label_fr"]


def unlocked_by(key: str, lang: str = "fr") -> list[dict]:
    """What an achievement unlocks: [{kind, id, label_fr}] in KINDS order, labels in `lang`."""
    return [
        {"kind": kind, "id": c["id"], "label_fr": label(c, lang)}
        for kind, entries in KINDS.items()
        for c in entries
        if c["unlock"] == key
    ]
