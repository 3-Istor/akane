"""Home-made stickers (frontend/src/art/sticker-<id>.svg, drawn by tools/art/stickers.py) and
the fixed reactions of the village. No GIF service, no external call: an id outside these lists
is refused. The browser keeps the same lists in frontend/src/lib/stickers.js."""

STICKERS = [
    # Kon
    "kon-wave", "kon-tea", "kon-stamp",
    # the companions of the stories
    "ken-eat", "yuki-clap", "obaachan-ladle", "gensan-lantern",
    # the seven new characters
    "mike-book", "shika-bow", "kero-shamisen", "tsuru-brush", "saru-onsen", "rai-bento", "kuma-fish",
    # words
    "word-ganbatte", "word-sugoi", "word-otsukare", "word-arigatou", "word-ohayou", "word-oyasumi", "word-hatena",
]

# Three word stickers and three emoji (the browser draws them).
REACTIONS = ["ganbatte", "sugoi", "otsukare", "clap", "party", "sakura"]


def is_sticker(value: str | None) -> bool:
    return value in STICKERS
