"""`make monde-check`: the world's checks with the warnings, for an author (docs/monde/guide-auteur.md).

    cd backend && .venv/bin/python -m app.content.monde_check

Errors (the same as the content sync's, which stop a release): an unknown word, a word not declared in the quest's
`words` or `new_words`, more than 2 new words, a word of the `monde` pack used without being a new word, a segment
that is neither a word nor glossed, kanji without a reading, an unknown object, sign, place, zone or inhabitant, a
condition that can never be true, a step without exit (no right option at some hour, fewer objects on the board
than wanted, an object given that nothing brings, a zone one cannot reach). Warnings (to read, never blocking): a
line out of its speaker's register, a word of Akane written without its slug. Then the lines to have reviewed.
"""
import sys
from pathlib import Path

from app.content.schema import ContentError

CONTENT = Path(__file__).resolve().parents[2] / "content"


def vocab(words, packs) -> tuple[dict, set[str]]:
    """Every word slug -> (jp, reading), Akane's and the packs', and the `monde` pack's slugs."""
    out = {w.slug: (w.jp, w.reading) for w in words}
    monde = set()
    for p in packs:
        for w in p.new_words():
            out[w.slug] = (w.jp, w.reading)
        if p.slug == "monde":
            monde = set(p.slugs())
    return out, monde


def main(argv=None) -> int:
    from app.content import monde
    from app.content.packs import load_packs
    from app.content.schema import load_words

    argv = sys.argv[1:] if argv is None else argv
    words = load_words(CONTENT / "words")
    packs = load_packs(CONTENT / "packs", {w.slug for w in words}, {w.freq_rank for w in words})
    known, pack = vocab(words, packs)
    try:
        world = monde.load(CONTENT / "monde", known, pack)
    except ContentError as e:
        print("monde-check: errors\n  " + str(e).replace("\n", "\n  "))
        return 1
    warns = monde.warnings(world, known)
    for w in warns:
        print(f"warning: {w}")
    lines = monde.all_lines(world)
    print(f"monde-check: ok, {len(world.zones)} zones, {len(world.npcs)} inhabitants, {len(world.items)} objects, "
          f"{len(world.quests)} quests, {len(lines)} lines, {len(warns)} warnings")
    if "--lines" in argv:
        for where, line in lines:
            print(f"{where}\t{line.who}\t{''.join(s.t for s in line.seg)}\t{line.fr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
