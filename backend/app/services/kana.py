"""Normalising typed kana and judging a typed reading against the expected one."""
import re
import unicodedata

CORRECT = "correct"
CLOSE = "close"
WRONG = "wrong"

MAX_LEN = 40

# Vowel of the last mora of a hiragana syllable (small ゃゅょ give theirs).
_ROWS = {
    "a": "あかさたなはまやらわがざだばぱぁゃゎ",
    "i": "いきしちにひみりぎじぢびぴぃ",
    "u": "うくすつぬふむゆるぐずづぶぷぅゅゔ",
    "e": "えけせてねへめれげぜでべぺぇ",
    "o": "おこそとのほもよろをごぞどぼぽぉょ",
}
_VOWEL = {c: v for v, chars in _ROWS.items() for c in chars}
_VOWEL_KANA = {"a": "あ", "i": "い", "u": "う", "e": "え", "o": "お"}


def to_hiragana(text: str) -> str:
    """Katakana ァ..ヶ to hiragana; ー and everything else unchanged."""
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def _spell_long_marks(text: str) -> str:
    """ー becomes the vowel it lengthens (らーめん -> らあめん), as on the screen."""
    out: list[str] = []
    for c in text:
        if c == "ー" and out and out[-1] in _VOWEL:
            out.append(_VOWEL_KANA[_VOWEL[out[-1]]])
            continue
        out.append(c)
    return "".join(out)


_FINAL_N = re.compile(r"n{1,2}$")
_LATIN = re.compile(r"[a-z]")


def normalize(text: str) -> str:
    """A final n or nn the IME has not turned into ん yet becomes ん (ほn -> ほん)."""
    plain = "".join(unicodedata.normalize("NFKC", text).split()).lower()
    plain = _FINAL_N.sub("ん", plain)
    return _spell_long_marks(to_hiragana(plain))[:MAX_LEN]


def levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _without_long_vowels(text: str) -> str:
    """Delete ー, a vowel repeating the previous one (ああ, おお), う after the
    o-row (こう) and い after the e-row (せい)."""
    out: list[str] = []
    for c in text:
        if c == "ー":
            continue
        prev = _VOWEL.get(out[-1]) if out else None
        if prev and (
            c == _VOWEL_KANA[prev] or (c == "う" and prev == "o") or (c == "い" and prev == "e")
        ):
            continue
        out.append(c)
    return "".join(out)


def _final_n_only(a: str, b: str) -> bool:
    if a + "ん" == b or b + "ん" == a:
        return True
    return bool(a and b) and a[:-1] == b[:-1] and {a[-1], b[-1]} == {"ん", "ぬ"}


def verdict(typed_normalized: str, reading: str) -> str:
    """typed_normalized comes from normalize(); reading is the item's reading."""
    expected = normalize(reading)
    typed = typed_normalized
    if typed == expected:
        return CORRECT
    # Leftover romaji is not a reading: never "close".
    if not typed or _LATIN.search(typed):
        return WRONG
    # A one-kana word would make any one-kana answer "close": not for those.
    if len(expected) >= 2 and levenshtein(typed, expected) == 1:
        return CLOSE
    # Long vowels are forgiven, however many (ときょ for とうきょう), like on the screen.
    if _without_long_vowels(typed) == _without_long_vowels(expected):
        return CLOSE
    if typed.replace("っ", "") == expected.replace("っ", ""):
        return CLOSE
    if _final_n_only(typed, expected):
        return CLOSE
    return WRONG


_SMALL_TO_BIG = str.maketrans("ゃゅょぁぃぅぇぉ", "やゆよあいうえお")


def _without_dakuten(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if c not in "\u3099\u309a")


def diagnose(typed_normalized: str, reading: str) -> str | None:
    """Why a wrong or close answer is off, as a code the screen turns into a hint
    (never the reading itself). None when there is nothing useful to say."""
    expected = normalize(reading)
    typed = typed_normalized
    if typed == expected:
        return None
    if _LATIN.search(typed):
        return "romaji"
    if _without_long_vowels(typed) == _without_long_vowels(expected):
        return "long_vowel"
    if typed.replace("っ", "") == expected.replace("っ", ""):
        return "small_tsu"
    if _without_dakuten(typed) == _without_dakuten(expected):
        return "dakuten"
    if typed.translate(_SMALL_TO_BIG) == expected.translate(_SMALL_TO_BIG):
        return "small_kana"
    if _final_n_only(typed, expected):
        return "final_n"
    if typed and len(expected) >= 2 and levenshtein(typed, expected) == 1:
        return "one_kana"
    return None
