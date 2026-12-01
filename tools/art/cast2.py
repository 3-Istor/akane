"""The seven new characters of the cast, drawn in kit.py's style for the avatars.

Each one sits in the 200x240 space like Kon and Ken: big head in the upper part,
small body, both front paws raised in front of the chest (where the avatar's
held accessory goes), and ONE neck cloth whose fills are the sentinels BND and
BNDS. avatars.py turns those into the classes `bandana` and `bandana-shade`.
"""
import kit
from kit import INK, part, eye, ln, shadow, mirror

BND = "BND"    # neck cloth, main fill (sentinel)
BNDS = "BNDS"  # neck cloth, fold (sentinel)
PAPER = "#f3ead8"
PAW_Y = 186    # the raised front paws, centred at 100 +- 17


# ---------------- shared pieces ----------------
def eyes(ey, dx=20, rx=8, ry=9.5, col="#1a1426", lash=True):
    """Kit's eyes with the upper lid line and, for most, a small outer flick."""
    lx, rx_ = 100 - dx, 100 + dx
    s = eye(lx, ey, rx, ry, col) + eye(rx_, ey, rx, ry, col)
    for cx, sg in ((lx, -1), (rx_, 1)):
        s += ln(f"M{cx-sg*(rx+1.5)} {ey-ry*.45} Q{cx} {ey-ry-4} {cx+sg*(rx+1.5)} {ey-ry*.35}", w=3)
        if lash:
            ox = cx + sg * (rx + 1.5)
            s += ln(f"M{ox} {ey-ry*.4} l{sg*3.5} -3", w=2.6)
    return s


def blush(y, dx=34, c="#f2937a", op=".7"):
    return (f'<ellipse cx="{100-dx}" cy="{y}" rx="8" ry="4.2" fill="{c}" opacity="{op}"/>'
            f'<ellipse cx="{100+dx}" cy="{y}" rx="8" ry="4.2" fill="{c}" opacity="{op}"/>')


def nose(y, w=9, c=INK):
    return (f'<path d="M{100-w} {y} Q100 {y-5} {100+w} {y} Q{100+w*.78} {y+8} 100 {y+9} Q{100-w*.78} {y+8} {100-w} {y} Z" fill="{c}"/>'
            f'<ellipse cx="{100-w*.45:.1f}" cy="{y}" rx="2.4" ry="1.1" fill="#fff" opacity=".8"/>')


def mouth(y, w=7):
    return ln(f"M100 {y} V{y+3} M{100-w} {y+3} Q{100-w/2} {y+7} 100 {y+3} Q{100+w/2} {y+7} {100+w} {y+3}", w=2.5)


def smile_open(y, w=9):
    return (f'<path d="M{100-w} {y} Q100 {y+14} {100+w} {y} Q100 {y+4} {100-w} {y} Z" fill="#9c3426" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M{100-w*.55} {y+5} Q100 {y+11} {100+w*.55} {y+5} Q100 {y+7} {100-w*.55} {y+5} Z" fill="#ef8a7a"/>')


def raised_paws(fill, shade, tip=None, y=PAW_Y, rx=10, ry=9, toes=None):
    """Both front paws held up in front of the chest (left lit, right in shade)."""
    s = ""
    for cx, f, sg in ((83, fill, -1), (117, shade, 1)):
        s += f'<ellipse cx="{cx}" cy="{y}" rx="{rx}" ry="{ry}" fill="{f}" stroke="{INK}" stroke-width="3"/>'
        if tip:
            s += f'<path d="M{cx-rx+2.5} {y+3} Q{cx} {y+ry+3} {cx+rx-2.5} {y+3} Q{cx} {y+6} {cx-rx+2.5} {y+3} Z" fill="{tip}"/>'
        s += ln(f"M{cx-3} {y+ry-1} v-3.5 M{cx+3} {y+ry-1} v-3.5", c=toes or "#8a6a58", w=1.8)
    return s


def floor_feet(fill, shade=None, xs=(76, 124), y=230, rx=15, ry=6.5):
    return (f'<ellipse cx="{xs[0]}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="{xs[1]}" cy="{y}" rx="{rx}" ry="{ry}" fill="{shade or fill}" stroke="{INK}" stroke-width="3"/>')


def kerchief(p, y=146, w=36, drop=38, knot=True):
    """A triangular neck cloth tied at the side, folds on the shaded side."""
    tri = f"M{100-w*.8:g} {y+8} Q100 {y+20} {100+w*.8:g} {y+8} L104 {y+drop} Q100 {y+drop+4} 96 {y+drop} Z"
    s = part(p, "kc", tri, BND,
             f'<path d="M100 {y} H{100+w} L104 {y+drop+6} H100 Z" fill="{BNDS}"/>'
             + ln(f"M{100-w*.6:g} {y+17} L99 {y+drop-6}", c=PAPER, w=1.6, extra=' stroke-dasharray="3 4"'))
    band = f"M{100-w} {y} Q100 {y+16} {100+w} {y} L{100+w-1} {y+9} Q100 {y+26} {100-w+1} {y+9} Z"
    s += part(p, "kb", band, BND, f'<path d="M100 {y-4} H{100+w+6} V{y+30} H100 Z" fill="{BNDS}"/>')
    if knot:
        kx, ky = 100 + w - 6, y + 9
        s += part(p, "kk1", f"M{kx} {ky} L{kx+16} {ky+4} L{kx+11} {ky+15} Z", BNDS, sw=3)
        s += part(p, "kk2", f"M{kx} {ky} L{kx+6} {ky+20} L{kx-4} {ky+17} Z", BNDS, sw=3)
        s += f'<ellipse cx="{kx}" cy="{ky}" rx="5" ry="4.5" fill="{BND}" stroke="{INK}" stroke-width="3"/>'
    return s


def scarf(p, y=150, w=30, tail=True):
    """A wrapped scarf with one tail falling on the right."""
    band = f"M{100-w} {y} Q100 {y+12} {100+w} {y} L{100+w} {y+12} Q100 {y+26} {100-w} {y+12} Z"
    s = ""
    if tail:
        t = f"M{100+w*.45:g} {y+14} L{100+w*.75:g} {y+46} L{100+w*.3:g} {y+48} L{100+w*.1:g} {y+16} Z"
        s += part(p, "st", t, BND, f'<path d="M{100+w*.45:g} {y} H200 V{y+60} H{100+w*.5:g} Z" fill="{BNDS}"/>'
                  + ln(f"M{100+w*.32:g} {y+44} l{w*.4:g} -1.5", c=PAPER, w=1.6, extra=' stroke-dasharray="2.5 3"'))
    s += part(p, "sb", band, BND, f'<path d="M{100+w*.35:g} {y-4} H200 V{y+30} H{100+w*.35:g} Z" fill="{BNDS}"/>'
              + ln(f"M{100-w+4} {y+7} Q100 {y+19} {100+w-4} {y+7}", c=PAPER, w=1.6, extra=' stroke-dasharray="3 4"'))
    return s


def bib(p, y=150, w=30, drop=34):
    d = f"M{100-w} {y} Q100 {y+16} {100+w} {y} L{100+w*.75:g} {y+drop} Q100 {y+drop+12} {100-w*.75:g} {y+drop} Z"
    return part(p, "bib", d, BND,
                f'<path d="M102 {y-4} H{100+w+4} V{y+drop+14} H102 Z" fill="{BNDS}"/>'
                + ln(f"M{100-w+6} {y+8} Q100 {y+22} {100+w-6} {y+8}", c=PAPER, w=1.8, extra=' stroke-dasharray="3 4"'))


# ---------------- MIKE, calico bookseller cat ----------------
def mike(p="mi", shadow_on=True):
    W, WS, OR, ORS, BK, PK = "#fbf3e4", "#e2d4bc", "#e3893d", "#b9682a", "#2e2b36", "#f2b8b0"
    s = shadow(rx=72) if shadow_on else ""
    # a little stack of books beside her
    bk = (part(p, "bk1", "M8 216 H58 V232 H8 Z", "#2a3a63", '<path d="M8 216 H58 V219 H8 Z" fill="#3d5288"/>', sw=3)
          + part(p, "bk2", "M14 202 H54 V216 H14 Z", "#7fa35a", f'<path d="M48 202 H54 V216 H48 Z" fill="{PAPER}"/>', sw=3)
          + part(p, "bk3", "M12 190 L48 186 L50 200 L14 204 Z", "#c9a46e", '<path d="M18 192 L30 191 L31 199 L19 200 Z" fill="#f3ead8"/>', sw=3))
    s += bk
    tail = "M134 222 C164 228 186 210 184 184 C182 162 168 150 156 154 C148 157 150 166 157 168 C168 172 168 194 152 202 C146 206 138 208 130 208 Z"
    s += '<g class="tl" style="transform-origin:8% 90%">' + part(p, "tail", tail, W,
          f'<path d="M150 140 H200 V178 C188 172 176 170 166 172 C160 162 154 156 150 152 Z" fill="{BK}"/>'
          f'<path d="M160 190 C172 192 186 196 200 196 V214 C186 214 172 208 158 202 Z" fill="{OR}"/>') + '</g>'
    hl = "M44 231 C38 212 50 190 72 192 C86 194 90 214 86 231 Z"
    b = part(p, "hl", hl, W, f'<path d="M30 196 C48 192 66 198 74 214 L80 240 H30 Z" fill="{OR}"/>')
    b += part(p, "hr", mirror(hl), W, f'<rect x="100" y="150" width="100" height="100" fill="{WS}"/>')
    sh = (f'<path d="M116 150 C140 168 150 210 140 244 H210 V140 Z" fill="{WS}"/>'
          f'<path d="M126 160 C146 170 154 196 150 214 C140 206 132 190 128 176 Z" fill="{BK}"/>'
          f'<path d="M40 176 C54 166 68 172 70 190 C70 204 58 214 44 212 Z" fill="{OR}"/>')
    b += part(p, "body", "M56 232 C50 200 58 154 100 144 C142 154 150 200 144 232 Z", W, sh)
    b += floor_feet(W, WS)
    b += kerchief(p, y=146, w=34, drop=36)
    b += raised_paws(W, WS, toes="#c9b08e")
    ear = "M44 98 C44 76 46 54 52 32 C68 40 82 52 92 64 Z"
    ie = "M53 86 C53 70 55 56 58 44 C68 50 76 57 83 65 Z"
    h = part(p, "el", ear, OR, f'<path d="{ie}" fill="{PK}"/><path d="M20 20 H60 V100 H20 Z" fill="{ORS}" opacity=".35"/>')
    h += part(p, "er", mirror(ear), BK, f'<path d="{mirror(ie)}" fill="#8a5a5a"/>')
    head = "M100 58 C138 58 160 80 162 106 C163 118 160 128 166 136 C156 138 150 144 142 148 C130 153 116 155 100 155 C84 155 70 153 58 148 C50 144 44 138 34 136 C40 128 37 118 38 106 C40 80 62 58 100 58 Z"
    inn = (f'<path d="M142 66 C158 80 164 100 160 118 L200 118 V40 Z" fill="{WS}"/>'
           f'<path d="M20 40 H96 C94 62 86 76 72 84 C58 92 46 100 20 112 Z" fill="{OR}"/>'
           f'<path d="M20 40 H70 C66 56 52 70 20 84 Z" fill="{ORS}" opacity=".4"/>'
           f'<path d="M114 40 H190 V100 C172 96 156 88 146 78 C134 66 120 60 114 40 Z" fill="{BK}"/>'
           f'<ellipse cx="100" cy="154" rx="54" ry="11" fill="{WS}"/>')
    h += part(p, "head", head, W, inn)
    h += ln("M56 126 L36 121 M57 133 L37 135", c="#8a7a66", w=2) + ln("M144 126 L164 121 M143 133 L163 135", c="#8a7a66", w=2)
    h += blush(130, 36)
    h += eyes(108, 20, 8, 9.5, col="#22301f")
    h += f'<path d="M94.5 124 Q100 121 105.5 124 L100 129 Z" fill="#e98f86" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    h += ln("M100 129 V132 M94 133 Q97 136.5 100 132 Q103 136.5 106 133", w=2.3)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- SHIKA, Nara deer ----------------
def shika(p="sh", shadow_on=True):
    F, FS, CR, CRS, SP, HO, AN, ANS, IE = "#c98d52", "#a36a37", "#f8ead2", "#e4cfae", "#fff6e6", "#3a2a22", "#efe0c0", "#cdb894", "#f2c4a8"
    s = shadow(rx=66) if shadow_on else ""
    s += '<g class="tl" style="transform-origin:0% 100%">' + part(p, "tail", "M136 214 C146 206 156 206 160 214 C158 222 148 226 138 224 Z", F, f'<path d="M140 218 C148 214 154 214 158 218 V230 H140 Z" fill="{SP}"/>', sw=3) + '</g>'
    hl = "M46 231 C40 212 52 190 74 192 C88 194 92 214 88 231 Z"
    spots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SP}"/>' for x, y, r in ((52, 204, 3.2), (62, 198, 2.6), (58, 214, 2.8), (70, 208, 2.2)))
    b = part(p, "hl", hl, F, spots)
    b += part(p, "hr", mirror(hl), F, f'<rect x="100" y="150" width="100" height="100" fill="{FS}"/>' + "".join(f'<circle cx="{200-x}" cy="{y}" r="{r}" fill="{SP}" opacity=".85"/>' for x, y, r in ((52, 204, 3.2), (62, 198, 2.6), (58, 214, 2.8))))
    sh = (f'<path d="M118 150 C142 170 150 210 140 244 H210 V140 Z" fill="{FS}"/>'
          f'<path d="M80 162 C90 170 110 170 120 162 C126 184 118 206 100 214 C82 206 74 184 80 162 Z" fill="{CR}"/>'
          + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SP}"/>' for x, y, r in ((62, 170, 3), (70, 180, 2.4), (60, 186, 2.6), (138, 172, 2.6), (132, 184, 2.2), (140, 190, 2.4))))
    b += part(p, "body", "M58 232 C52 200 60 154 100 144 C140 154 148 200 142 232 Z", F, sh)
    b += floor_feet(HO, HO, rx=13, ry=6)
    b += bib(p, y=150, w=28, drop=30)
    b += raised_paws(F, FS, tip=HO)
    # antlers (young buck), behind the head
    ant = "M86 66 C84 54 80 44 74 34 C72 30 76 27 79 31 C82 36 85 42 87 48 C88 41 90 36 93 33 C95 31 98 33 97 36 C94 44 93 54 94 64 Z"
    h = part(p, "al", ant, AN, f'<path d="M86 30 H100 V70 H90 Z" fill="{ANS}"/>', sw=3)
    h += part(p, "ar", mirror(ant), AN, f'<path d="M100 30 H120 V70 H100 Z" fill="{ANS}"/>', sw=3)
    ear = "M56 92 C40 92 22 84 12 70 C28 62 48 68 62 82 Z"
    ie = "M54 88 C40 87 28 81 21 73 C33 70 46 74 56 83 Z"
    h += part(p, "el", ear, F, f'<path d="{ie}" fill="{IE}"/>')
    h += part(p, "er", mirror(ear), F, f'<path d="M100 40 H200 V120 H100 Z" fill="{FS}" opacity=".5"/><path d="{mirror(ie)}" fill="{IE}"/>')
    head = "M100 56 C132 56 152 78 152 104 C152 122 148 134 138 144 C128 155 114 160 100 160 C86 160 72 155 62 144 C52 134 48 122 48 104 C48 78 68 56 100 56 Z"
    inn = (f'<path d="M138 64 C154 80 156 102 150 120 L200 120 V40 Z" fill="{FS}"/>'
           f'<ellipse cx="100" cy="140" rx="30" ry="22" fill="{CR}"/>'
           f'<path d="M118 124 C130 132 132 150 118 162 H200 V120 Z" fill="{CRS}"/>'
           f'<ellipse cx="80" cy="91" rx="7" ry="3.2" fill="{CR}"/><ellipse cx="120" cy="91" rx="7" ry="3.2" fill="{CR}"/>')
    h += part(p, "head", head, F, inn)
    h += blush(124, 34)
    h += eyes(106, 20, 8, 10)
    h += ln("M70 112 l-5 2 M130 112 l5 2", w=2.4)
    h += (f'<ellipse cx="100" cy="134" rx="10" ry="7" fill="{INK}"/><ellipse cx="96" cy="132" rx="3" ry="1.4" fill="#fff" opacity=".8"/>')
    h += ln("M100 141 V145 M92 146 Q96 150 100 145 Q104 150 108 146", w=2.4)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- KERO, shamisen frog ----------------
def kero(p="ke", shadow_on=True):
    G, GS, BE, BES, SPT = "#86b553", "#628f3a", "#f0ebbd", "#d6cf96", "#6c9a40"
    WD, WDS = "#6b3f22", "#4e2c17"
    s = shadow(rx=70) if shadow_on else ""
    # shamisen leaning behind, on the left
    s += ln("M30 206 L16 46", w=9) + ln("M30 206 L16 46", c=WD, w=5)
    s += part(p, "peg", "M10 50 L22 48 L18 20 C16 16 12 16 11 20 Z", WD, f'<path d="M16 16 H24 V52 H16 Z" fill="{WDS}"/>', sw=2.6)
    s += ln("M8 28 L24 26 M9 38 L25 36", w=4.6) + ln("M8 28 L24 26 M9 38 L25 36", c="#e9dcc2", w=2)
    s += part(p, "do", "M12 186 L48 180 L54 222 L18 228 Z", "#efe3c8", f'<path d="M36 176 H60 V230 H36 Z" fill="#d9c8a6"/>', sw=3)
    s += ln("M16 186 L50 181 M14 192 L50 186", c=WD, w=1.4)
    s += ln("M22 62 L30 200 M19 62 L27 200", c="#fffaf0", w=1)
    hl = "M40 231 C32 210 48 188 72 192 C88 194 92 214 88 231 Z"
    b = part(p, "hl", hl, G, f'<circle cx="56" cy="206" r="4" fill="{SPT}"/><circle cx="68" cy="200" r="2.6" fill="{SPT}"/>')
    b += part(p, "hr", mirror(hl), G, f'<rect x="100" y="150" width="100" height="100" fill="{GS}"/>')
    sh = (f'<path d="M118 150 C142 170 152 210 142 244 H210 V140 Z" fill="{GS}"/>'
          f'<path d="M72 168 C82 160 118 160 128 168 C136 190 126 220 100 222 C74 220 64 190 72 168 Z" fill="{BE}"/>'
          f'<path d="M116 166 C130 180 130 210 110 222 H140 V160 Z" fill="{BES}"/>')
    b += part(p, "body", "M54 232 C46 200 56 152 100 146 C144 152 154 200 146 232 Z", G, sh)
    # webbed feet with three toes
    for cx, f in ((74, G), (126, GS)):
        b += f'<path d="M{cx-17} 233 C{cx-18} 224 {cx-8} 222 {cx} 224 C{cx+8} 222 {cx+18} 224 {cx+17} 233 Z" fill="{f}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
        b += "".join(f'<circle cx="{cx+dx}" cy="232" r="3.4" fill="{f}" stroke="{INK}" stroke-width="2.4"/>' for dx in (-13, 0, 13))
    b += bib(p, y=150, w=32, drop=30)
    for cx, f in ((83, G), (117, GS)):
        b += f'<ellipse cx="{cx}" cy="{PAW_Y}" rx="10" ry="8.5" fill="{f}" stroke="{INK}" stroke-width="3"/>'
        b += "".join(f'<circle cx="{cx+dx}" cy="{PAW_Y+dy}" r="2.6" fill="{f}" stroke="{INK}" stroke-width="2"/>' for dx, dy in ((-7, 6), (0, 8.5), (7, 6)))
    head = ("M44 98 C38 78 52 58 72 58 C84 58 92 64 96 72 C99 71 101 71 104 72 C108 64 116 58 128 58 C148 58 162 78 156 98 "
            "C164 106 168 116 166 128 C162 148 136 158 100 158 C64 158 38 148 34 128 C32 116 36 106 44 98 Z")
    inn = (f'<path d="M140 64 C160 78 168 104 164 124 L200 124 V40 Z" fill="{GS}"/>'
           f'<path d="M20 130 C50 142 150 142 180 130 V170 H20 Z" fill="{BE}"/>'
           f'<path d="M130 136 C150 136 166 132 180 128 V170 H120 Z" fill="{BES}"/>'
           f'<circle cx="88" cy="100" r="3" fill="{SPT}"/><circle cx="114" cy="98" r="2.4" fill="{SPT}"/><circle cx="54" cy="112" r="3.2" fill="{SPT}"/><circle cx="148" cy="114" r="2.6" fill="{SPT}"/>')
    h = part(p, "head", head, G, inn)
    for cx in (72, 128):
        h += f'<circle cx="{cx}" cy="80" r="13.5" fill="#fff8ea" stroke="{INK}" stroke-width="2.6"/>'
    h += eye(72, 81, 7.5, 9) + eye(128, 81, 7.5, 9)
    h += ln("M61 70 Q72 60 83 68", w=3) + ln("M139 70 Q128 60 117 68", w=3)
    h += blush(120, 42)
    h += f'<circle cx="95" cy="108" r="1.8" fill="{INK}"/><circle cx="105" cy="108" r="1.8" fill="{INK}"/>'
    h += ln("M70 120 Q100 136 130 120", w=3) + ln("M67 118 l4 3 M133 118 l-4 3", w=2.6)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- TSURU, calligrapher crane ----------------
def tsuru(p="ts", shadow_on=True):
    W, WS, BK, BKS, RED, BE, BES = "#fbf8f1", "#dcd6c8", "#2a2832", "#1a1920", "#d23a2a", "#b9b58a", "#8f8b62"
    s = shadow(rx=64) if shadow_on else ""
    # the brush (fude) tucked behind, on the left
    s += ln("M48 210 L24 112", w=8) + ln("M48 210 L24 112", c="#c9a46e", w=4.4)
    s += ln("M43 190 l4 -1 M36 160 l4 -1", c="#8a6a3c", w=1.8)
    s += f'<path d="M20 114 C16 100 18 88 22 80 C28 88 32 100 30 112 Z" fill="#1b1b1f" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'
    s += f'<path d="M19 112 L31 110 L32 116 L21 118 Z" fill="#e9dcc2" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
    # tail feathers (black bustle) on the right
    tail = "M132 196 C158 192 182 206 188 230 C172 230 154 228 140 224 Z"
    s += '<g class="tl" style="transform-origin:0% 50%">' + part(p, "tail", tail, BK, ln("M146 206 Q164 210 176 224 M140 214 Q156 218 166 228", c="#4a4856", w=2)) + '</g>'
    body = "M54 226 C46 196 62 164 100 160 C138 164 154 196 146 226 C132 234 68 234 54 226 Z"
    b = part(p, "body", body, W, f'<path d="M118 164 C142 178 150 206 140 236 H210 V150 Z" fill="{WS}"/>')
    wing = "M56 176 C44 192 46 214 62 224 C70 216 74 204 74 190 Z"
    b += part(p, "wl", wing, W, ln("M52 204 q6 2 12 -2 M54 216 q5 1 10 -3", c=WS, w=2))
    b += part(p, "wr", mirror(wing), WS, ln("M148 204 q-6 2 -12 -2 M146 216 q-5 1 -10 -3", c="#c4bdac", w=2))
    for cx in (84, 116):
        b += f'<path d="M{cx-12} 233 L{cx} 226 L{cx+12} 233 M{cx} 226 V234" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    neck = "M84 140 C84 150 82 160 80 170 H120 C118 160 116 150 116 140 Z"
    b += part(p, "neck", neck, BK, f'<path d="M106 136 H130 V176 H108 Z" fill="{BKS}"/>')
    b += scarf(p, y=150, w=26)
    for cx, f in ((83, W), (117, WS)):
        b += f'<path d="M{cx-10} {PAW_Y-6} C{cx-12} {PAW_Y+6} {cx-4} {PAW_Y+12} {cx+2} {PAW_Y+10} C{cx+10} {PAW_Y+8} {cx+12} {PAW_Y-2} {cx+8} {PAW_Y-8} C{cx+2} {PAW_Y-12} {cx-6} {PAW_Y-11} {cx-10} {PAW_Y-6} Z" fill="{f}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
        b += ln(f"M{cx-4} {PAW_Y+10} l-2 -5 M{cx+2} {PAW_Y+10} l0 -5 M{cx+7} {PAW_Y+6} l1 -5", c=BK, w=2.4)
    head = "M100 58 C132 58 152 82 152 108 C152 132 132 150 100 150 C68 150 48 132 48 108 C48 82 68 58 100 58 Z"
    inn = (f'<path d="M136 66 C152 82 156 104 150 122 L200 122 V40 Z" fill="{WS}"/>'
           f'<ellipse cx="100" cy="62" rx="18" ry="11" fill="{RED}"/><ellipse cx="96" cy="60" rx="6" ry="3" fill="#e8634e"/>'
           f'<path d="M80 136 C90 142 110 142 120 136 C118 146 110 152 100 152 C90 152 82 146 80 136 Z" fill="{BK}"/>')
    h = part(p, "head", head, W, inn)
    h += blush(116, 34)
    h += eyes(102, 20, 7.5, 9)
    h += f'<path d="M92 118 Q100 112 108 118 L101 146 Q100 148 99 146 Z" fill="{BE}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'
    h += f'<path d="M100 117 L108 118 L101 146 Z" fill="{BES}"/>'
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- SARU, onsen macaque ----------------
def saru(p="sa", shadow_on=True):
    F, FS, FL, FA, FAS, IE = "#a88b70", "#836850", "#cdb79c", "#ec8f7a", "#cf7360", "#e9a08f"
    s = shadow(rx=68) if shadow_on else ""
    hl = "M44 231 C38 212 50 190 72 192 C86 194 90 214 86 231 Z"
    b = part(p, "hl", hl, F, ln("M54 206 l6 4 M50 216 l6 3", c=FS, w=2))
    b += part(p, "hr", mirror(hl), F, f'<rect x="100" y="150" width="100" height="100" fill="{FS}"/>')
    sh = (f'<path d="M118 150 C142 170 150 210 140 244 H210 V140 Z" fill="{FS}"/>'
          f'<path d="M78 164 C90 172 110 172 122 164 C128 184 120 206 100 214 C80 206 72 184 78 164 Z" fill="{FL}"/>')
    b += part(p, "body", "M56 232 C50 200 58 152 100 144 C142 152 150 200 144 232 Z", F, sh)
    b += floor_feet(FA, FAS)
    b += kerchief(p, y=146, w=34, drop=36)
    b += raised_paws(FA, FAS, toes="#a8584a")
    h = ""
    for side, cx in (("l", 42), ("r", 158)):
        d = f"M{cx} 94 C{cx-14} 94 {cx-18} 106 {cx-16} 114 C{cx-14} 124 {cx-2} 126 {cx+6} 120 Z" if side == "l" else f"M{cx} 94 C{cx+14} 94 {cx+18} 106 {cx+16} 114 C{cx+14} 124 {cx+2} 126 {cx-6} 120 Z"
        h += part(p, "e" + side, d, FA if side == "l" else FAS, f'<ellipse cx="{cx + (-6 if side == "l" else 6)}" cy="110" rx="5" ry="7" fill="{FAS}"/>')
    head = "M100 54 C136 54 160 78 160 108 C160 136 136 156 100 156 C64 156 40 136 40 108 C40 78 64 54 100 54 Z"
    inn = (f'<path d="M142 64 C158 80 164 104 158 124 L200 124 V40 Z" fill="{FS}"/>'
           f'<path d="M100 84 C112 72 138 74 142 96 C146 118 132 142 100 148 C68 142 54 118 58 96 C62 74 88 72 100 84 Z" fill="{FA}"/>'
           f'<path d="M126 82 C140 90 144 110 136 128 C128 140 116 146 104 148 C120 136 130 116 126 82 Z" fill="{FAS}"/>'
           + ln("M48 96 l-6 -2 M48 106 l-7 0 M152 96 l6 -2 M152 106 l7 0", c=FS, w=2))
    h += part(p, "head", head, F, inn)
    # towel folded on the head, like in the hot spring
    tw = "M68 64 C78 50 122 50 132 64 L130 74 C118 68 82 68 70 74 Z"
    h += part(p, "towel", tw, "#fffaf0", f'<path d="M100 40 H140 V80 H100 Z" fill="#e8dfcf"/>' + ln("M70 66 C84 60 116 60 130 66", c="#2a3a63", w=2.2) + ln("M72 71 C86 65 114 65 128 71", c="#2a3a63", w=1.6), sw=3)
    h += blush(124, 30, c="#c95a48", op=".55")
    h += eyes(106, 18, 7, 8.5)
    h += ln("M76 94 Q82 90 90 93 M124 94 Q118 90 110 93", c="#a8584a", w=2.6)
    h += f'<ellipse cx="96.5" cy="122" rx="2" ry="2.6" fill="{INK}"/><ellipse cx="103.5" cy="122" rx="2" ry="2.6" fill="{INK}"/>'
    h += ln("M90 132 Q100 140 110 132", w=2.6)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- RAI, red panda bento courier ----------------
def rai(p="ra", shadow_on=True):
    R, RS, W, WS, D, DS, RG = "#c8582a", "#9c4220", "#fff4e2", "#ead8bd", "#3a2219", "#2a170f", "#e7a05e"
    IND = "#2a3a63"
    s = shadow(rx=72) if shadow_on else ""
    # ringed tail, curling up on the right
    tail = "M132 222 C166 230 192 206 190 174 C188 146 170 130 154 136 C144 140 146 152 154 154 C166 158 170 178 160 194 C152 204 140 208 128 208 Z"
    rings = "".join(f'<path d="{d}" fill="{RG}"/>' for d in (
        "M150 120 L200 120 L200 146 C186 140 170 140 160 150 Z",
        "M162 176 C176 176 190 172 200 168 V186 C188 192 174 194 160 192 Z",
        "M134 200 C146 204 160 210 170 222 L150 240 H128 Z"))
    s += '<g class="tl" style="transform-origin:5% 90%">' + part(p, "tail", tail, R, rings + f'<path d="M180 120 H210 V240 H180 Z" fill="{RS}" opacity=".5"/>') + '</g>'
    # the bento in its furoshiki, on her back, peeking over the left shoulder
    s += part(p, "box", "M30 154 C30 146 36 142 44 142 H70 C78 142 82 148 82 154 V184 H30 Z", IND,
              "".join(f'<circle cx="{x}" cy="{y}" r="1.6" fill="{PAPER}"/>' for x in range(36, 82, 9) for y in range(150, 184, 9) if (x + y) % 2 == 0)
              + f'<path d="M30 168 H82 V188 H30 Z" fill="#1d2a4a" opacity=".5"/>')
    s += part(p, "knot", "M42 144 C36 132 38 122 46 120 C52 124 52 134 50 144 Z", IND, sw=3)
    s += part(p, "knot2", "M52 144 C58 132 64 126 70 128 C70 136 64 142 56 146 Z", IND, sw=3)
    hl = "M44 231 C38 212 50 190 72 192 C86 194 90 214 86 231 Z"
    b = part(p, "hl", hl, R)
    b += part(p, "hr", mirror(hl), R, f'<rect x="100" y="150" width="100" height="100" fill="{RS}"/>')
    sh = (f'<path d="M118 150 C142 170 150 210 140 244 H210 V140 Z" fill="{RS}"/>'
          f'<path d="M78 166 C90 174 110 174 122 166 C128 188 120 214 100 222 C80 214 72 188 78 166 Z" fill="{D}"/>')
    b += part(p, "body", "M56 232 C50 200 58 152 100 144 C142 152 150 200 144 232 Z", R, sh)
    b += floor_feet(D, DS)
    b += kerchief(p, y=146, w=34, drop=36)
    b += raised_paws(D, DS, toes="#6b4a3a")
    ear = "M48 94 C40 76 44 58 56 48 C70 48 82 58 88 70 Z"
    ie = "M54 84 C50 72 52 62 58 56 C66 58 74 64 80 72 Z"
    h = part(p, "el", ear, W, f'<path d="{ie}" fill="{D}"/>')
    h += part(p, "er", mirror(ear), WS, f'<path d="{mirror(ie)}" fill="{DS}"/>')
    head = "M100 56 C138 56 160 80 160 106 C160 116 164 124 170 130 C160 132 154 138 146 144 C134 152 118 156 100 156 C82 156 66 152 54 144 C46 138 40 132 30 130 C36 124 40 116 40 106 C40 80 62 56 100 56 Z"
    inn = (f'<path d="M140 62 C156 76 162 96 158 112 L200 112 V40 Z" fill="{RS}"/>'
           f'<path d="M24 116 C40 110 56 114 62 126 C58 140 42 142 24 134 Z" fill="{W}"/>'
           f'<path d="M176 116 C160 110 144 114 138 126 C142 140 158 142 176 134 Z" fill="{WS}"/>'
           f'<path d="M70 124 C80 116 92 118 100 126 C108 118 120 116 130 124 C134 140 120 154 100 154 C80 154 66 140 70 124 Z" fill="{W}"/>'
           f'<path d="M118 120 C128 122 134 132 128 144 C122 152 112 154 104 154 C116 146 122 134 118 120 Z" fill="{WS}"/>'
           f'<ellipse cx="80" cy="86" rx="8.5" ry="5.5" fill="{W}"/><ellipse cx="120" cy="86" rx="8.5" ry="5.5" fill="{W}"/>'
           f'<path d="M74 110 C70 118 68 126 70 134 L76 132 C76 124 78 118 82 112 Z" fill="{RS}"/>'
           f'<path d="M126 110 C130 118 132 126 130 134 L124 132 C124 124 122 118 118 112 Z" fill="{RS}"/>')
    h += part(p, "head", head, R, inn)
    h += blush(128, 38)
    h += eyes(104, 20, 8, 9.5)
    h += nose(128, 7.5)
    h += mouth(137, 6)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


# ---------------- KUMA, Hokkaido fisher bear ----------------
def kuma(p="ku", shadow_on=True):
    F, FS, M, MS, IE = "#7b5236", "#5d3c25", "#dcb88e", "#c09a70", "#c99a72"
    s = shadow(rx=74) if shadow_on else ""
    # the fishing rod over the left shoulder, a little fish on the line
    s += ln("M52 214 L16 26", w=7.5) + ln("M52 214 L16 26", c="#c9a46e", w=4)
    s += ln("M46 184 l4 -1 M38 142 l4 -1 M30 100 l4 -1 M23 62 l4 -1", c="#8a6a3c", w=1.8)
    s += ln("M16 26 Q10 46 12 64", c=INK, w=1.4)
    fish = "M12 64 C20 66 24 74 22 84 C20 92 14 96 10 96 C6 92 4 84 6 76 C6 70 8 66 12 64 Z"
    s += part(p, "fish", fish, "#9db4c8", f'<path d="M14 60 H30 V100 H14 Z" fill="#7f97ae"/>', sw=2.6)
    s += f'<path d="M10 95 L4 104 L16 103 Z" fill="#9db4c8" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/><circle cx="12" cy="72" r="1.8" fill="{INK}"/>'
    hl = "M38 231 C32 210 46 186 70 188 C86 190 90 212 86 231 Z"
    b = part(p, "hl", hl, F)
    b += part(p, "hr", mirror(hl), F, f'<rect x="100" y="150" width="100" height="100" fill="{FS}"/>')
    sh = (f'<path d="M120 150 C146 172 156 212 146 244 H210 V140 Z" fill="{FS}"/>'
          f'<path d="M74 166 C88 174 112 174 126 166 C132 190 124 214 100 222 C76 214 68 190 74 166 Z" fill="#94684a"/>')
    b += part(p, "body", "M46 232 C40 198 54 152 100 144 C146 152 160 198 154 232 Z", F, sh)
    for cx, f in ((74, F), (126, FS)):
        b += f'<ellipse cx="{cx}" cy="230" rx="17" ry="7" fill="{f}" stroke="{INK}" stroke-width="3"/><ellipse cx="{cx}" cy="231" rx="8" ry="3.4" fill="{MS}"/>'
    b += kerchief(p, y=148, w=38, drop=36)
    b += raised_paws(F, FS, tip=MS, rx=11, ry=9.5)
    h = ""
    for side, cx in (("l", 56), ("r", 144)):
        d = f"M{cx-17} 70 C{cx-17} 58 {cx-8} 50 {cx} 50 C{cx+8} 50 {cx+17} 58 {cx+17} 70 C{cx+17} 82 {cx+8} 88 {cx} 88 C{cx-8} 88 {cx-17} 82 {cx-17} 70 Z"
        h += part(p, "e" + side, d, F if side == "l" else FS, f'<circle cx="{cx}" cy="70" r="8.5" fill="{IE}"/>')
    head = "M100 56 C140 56 164 82 164 112 C164 140 138 158 100 158 C62 158 36 140 36 112 C36 82 60 56 100 56 Z"
    inn = (f'<path d="M144 66 C162 84 168 108 162 128 L200 128 V40 Z" fill="{FS}"/>'
           f'<ellipse cx="100" cy="134" rx="28" ry="20" fill="{M}"/>'
           f'<path d="M116 120 C130 128 132 146 118 156 H160 V110 Z" fill="{MS}"/>')
    h += part(p, "head", head, F, inn)
    h += blush(126, 42)
    h += eyes(106, 22, 7, 8.5)
    h += ln("M70 90 Q78 86 86 89 M130 90 Q122 86 114 89", c="#3a2219", w=3.4)
    h += nose(122, 10)
    h += ln("M100 131 V135 M91 136 Q95.5 141 100 135 Q104.5 141 109 136", w=2.5)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'


NEW = {"mike": mike, "shika": shika, "kero": kero, "tsuru": tsuru, "saru": saru, "rai": rai, "kuma": kuma}
