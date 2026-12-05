"""The sentences of a story for the reader: their segment ranges and their translation.

The ranges are cut exactly as tools/voice/akane_voice.py split_story cuts the audio (after 。！？ with the terminators and
closing quotes that follow, and at each line break), so sentence n of the reader is file n of /audio/stories/<slug>/.
Lines pair with the translation's lines; within a line, a sentence gets its own translation when the line's
translation holds as many sentences, else the whole line's translation, marked `whole` so the reader says so."""
import re

TERMINATORS = "。！？"
CLOSERS = "」』）)”’"
# A sentence of the translation ends with . ! ? … and the closing quote that may follow ("! »", "!”"), also at the
# end of the line ("J'ai faim. »"); never after a title ("M. Gen", "Mr. Tanaka").
END = re.compile(
    r"(?<!\bM)(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bMrs)(?<!\bMme)(?<!\bMlle)"
    r"[.!?…]+(?:[\s\u00a0\u202f]*[»”’)])?(?:\s+|$)"
)


def split_translation(line: str) -> list[str]:
    parts, start = [], 0
    for m in END.finditer(line):
        parts.append(line[start:m.end()].strip())
        start = m.end()
    parts.append(line[start:].strip())
    return [p for p in parts if p]


def split_story(segments: list) -> list[dict]:
    """[{seg_start, seg_end, line}] with inclusive segment indexes and the line number (from 0)."""
    chars: list[tuple[str, int]] = []
    for idx, seg in enumerate(segments or []):
        if isinstance(seg, dict):
            for ch in seg.get("t", ""):
                chars.append((ch, idx))
    out: list[dict] = []
    cur: list[tuple[str, int]] = []
    line = 0
    line_used = False

    def emit():
        nonlocal cur, line_used
        real = [(c, k) for c, k in cur if not c.isspace()]
        if real:
            out.append({"seg_start": real[0][1], "seg_end": real[-1][1], "line": line})
            line_used = True
        cur = []

    i, n = 0, len(chars)
    while i < n:
        ch, idx = chars[i]
        i += 1
        if ch == "\n":
            emit()
            if line_used:
                line += 1
                line_used = False
            continue
        cur.append((ch, idx))
        if ch in TERMINATORS:
            while i < n and chars[i][0] in TERMINATORS + CLOSERS:
                cur.append(chars[i])
                i += 1
            emit()
    emit()
    return out


def translated_sentences(segments: list, translation: str | None) -> list[dict]:
    """[{start, end, tr, whole}]: tr is None when the translation's lines do not match the story's lines; whole is
    True when tr is the translation of the whole line, shared with the line's other sentences."""
    sentences = split_story(segments)
    lines = [x.strip() for x in (translation or "").split("\n") if x.strip()]
    count = (sentences[-1]["line"] + 1) if sentences else 0
    paired = count == len(lines)
    by_line: dict[int, list[dict]] = {}
    for s in sentences:
        by_line.setdefault(s["line"], []).append(s)
    out = []
    for s in sentences:
        tr, whole = None, False
        if paired:
            line = lines[s["line"]]
            parts = split_translation(line)
            siblings = by_line[s["line"]]
            if len(parts) == len(siblings):
                tr = parts[siblings.index(s)]
            else:
                tr, whole = line, len(siblings) > 1
        out.append({"start": s["seg_start"], "end": s["seg_end"], "tr": tr, "whole": whole})
    return out
