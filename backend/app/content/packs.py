"""Themed word packs (`content/packs/*.json`), such as the survival kit of the expedition (Labo flag `survival`).

A pack: `{slug, title_fr, title_en, groups: [{id, name_fr, name_en, jp}], words: [...]}`. Each word is either
a new word (the fields of `words/*.json` plus `group`, `in_game?`, `first_night?`), loaded by the sync as an
item of kind "pack" so that it stays out of the daily new words and the placement test, or a reference to an
existing word, `{ref, group, in_game?, first_night?}`. `in_game` marks a word shown as such in the game's
Japanese interface (only when sure). The app reads the packs from the files, like the JLPT bank."""
import json
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from app.content.schema import ContentError, WordIn, _check_slug, _errors_of, _Strict

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "content" / "packs"
KIND = "pack"


class PackGroup(_Strict):
    id: str
    name_fr: str
    name_en: str
    jp: str


class PackWord(WordIn):
    group: str
    in_game: bool = False
    first_night: bool = False


class PackRef(_Strict):
    ref: str
    group: str
    in_game: bool = False
    first_night: bool = False


class Pack(_Strict):
    slug: str
    title_fr: str
    title_en: str
    groups: list[PackGroup]
    words: list[PackWord | PackRef]

    def slugs(self) -> list[str]:
        return [w.ref if isinstance(w, PackRef) else w.slug for w in self.words]

    def new_words(self) -> list[PackWord]:
        return [w for w in self.words if isinstance(w, PackWord)]


def pack_tags(pack: Pack, word: PackWord) -> list[str]:
    tags = [*word.tags, f"pack-{pack.slug}", f"{pack.slug}-{word.group}"]
    return tags + (["in-game-ui"] if word.in_game else [])


def item_data(pack: Pack, word: PackWord) -> dict:
    """The `items` row of a new pack word."""
    data = word.model_dump(exclude={"group", "in_game", "first_night"})
    return {**data, "tags": pack_tags(pack, word), "kind": KIND}


def load_packs(directory: Path, word_slugs: set[str], word_ranks: set[int] | None = None) -> list[Pack]:
    """Validate every pack: known groups, references to existing words, new slugs and ranks that no word
    or other pack uses."""
    packs: list[Pack] = []
    errors: list[str] = []
    seen_slugs = set(word_slugs)
    seen_ranks = set(word_ranks or ())
    for path in sorted(Path(directory).glob("*.json")) if Path(directory).is_dir() else []:
        try:
            pack = Pack.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except ValueError as e:
            detail = _errors_of(e) if isinstance(e, ValidationError) else str(e)
            errors.append(f"{path.name}: {detail}")
            continue
        try:
            _check_slug(pack.slug)
        except ValueError as e:
            errors.append(f"{path.name}: {e}")
        groups = {g.id for g in pack.groups}
        in_pack: set[str] = set()
        for w in pack.words:
            label = w.ref if isinstance(w, PackRef) else w.slug
            if w.group not in groups:
                errors.append(f"{path.name} [{label}]: unknown group {w.group!r}")
            if label in in_pack:
                errors.append(f"{path.name} [{label}]: twice in the pack")
            in_pack.add(label)
            if isinstance(w, PackRef):
                if w.ref not in word_slugs:
                    errors.append(f"{path.name} [{label}]: no such word")
                continue
            if w.slug in seen_slugs:
                errors.append(f"{path.name} [{label}]: slug already used by a word")
            if w.freq_rank in seen_ranks:
                errors.append(f"{path.name} [{label}]: freq_rank {w.freq_rank} already used")
            seen_slugs.add(w.slug)
            seen_ranks.add(w.freq_rank)
        packs.append(pack)
    if errors:
        raise ContentError("\n".join(errors))
    return packs


@lru_cache
def pack_by_slug(slug: str) -> Pack | None:
    """A pack as the app reads it (validated by the sync at each release)."""
    path = DEFAULT_DIR / f"{slug}.json"
    if not path.is_file():
        return None
    return Pack.model_validate(json.loads(path.read_text(encoding="utf-8")))
