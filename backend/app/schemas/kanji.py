from typing import Literal

from pydantic import BaseModel

# Fields named `meaning` carry the text in the language of the request.


class KanjiBrief(BaseModel):
    char: str
    meaning: str
    strokes: int
    met: bool  # a word that uses it is in the learner's reviews
    solid: bool  # one of those words is retained (solid)


class KanjiListOut(BaseModel):
    kanji: list[KanjiBrief]


class ComponentOut(BaseModel):
    char: str
    meaning: str  # the hand-written keyword
    original: str | None  # the full form of a variant (氵 is 水)
    phonetic: bool  # KanjiVG marks it as the element that gives the sound
    page: str | None  # the kanji of Akane with its own page (the component, or its full form), if any
    lesson: bool = False  # l'atelier des composants has a lesson on it (switch `atelier` on)


class KanjiWordOut(BaseModel):
    slug: str
    jp: str
    reading: str
    meaning: str
    status: Literal["solid", "learning", "ear"] | None  # None: not in the reviews yet; ear: known by ear, kanji to learn


class MemberOut(BaseModel):
    char: str
    on: list[str]
    meaning: str
    match: Literal["same", "near", "other"]  # its on reading is the family's, the family's but for a dakuten, or another
    in_akane: bool
    met: bool


class FamilyOut(BaseModel):
    phonetic: str
    phonetic_meaning: str
    role: Literal["member", "head"]  # the kanji has this phonetic element, or is it
    reading: str
    same: int
    near: int
    near_readings: list[str]
    total: int
    members: list[MemberOut]


class GuessOut(BaseModel):
    family: str  # the phonetic element whose family the learner knows
    known: list[str]  # members already met, as clues
    choices: list[str]


class KanjiOut(BaseModel):
    char: str
    meaning: str
    on: list[str]
    kun: list[str]
    strokes: list[str]  # SVG paths in order, in a 109 x 109 box (KanjiVG)
    components: list[ComponentOut]
    words: list[KanjiWordOut]
    families: list[FamilyOut]
    met: bool
    guess: GuessOut | None  # Kon asks the reading first: a new kanji of a family already met (switch `kanji`)
    origin: "KanjiOriginOut | None" = None  # Pourquoi ce kanji ? (origins.json), None when the source has nothing sure


# Pourquoi ce kanji, pourquoi ce mot (backend/content/kanji/origins.json): history from Wiktionary, never a mnemonic.
class OriginPartOut(BaseModel):
    char: str
    role: Literal["meaning", "sound", "form"]
    meaning: str


class KanjiOriginOut(BaseModel):
    type: Literal["pictogram", "ideogram", "compound", "phono_semantic", "loan"]
    parts: list[OriginPartOut]
    text: str
    variant: str | None  # the older form the explanation is about (晝 for 昼)
    src: str  # the Wiktionary page


class WordOriginOut(BaseModel):
    slug: str
    literal: str | None  # 先生: "né avant"
    text: str
    src: str


class OriginIndexOut(BaseModel):
    words: list[str]  # the slugs of the words with an explanation
KanjiOut.model_rebuild()
