from fontTools.ttLib import TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
_c=TTCollection("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
F=None
for f in _c.fonts:
    if "JP" in f["name"].getDebugName(1): F=f;break
GS=F.getGlyphSet(); CM=F.getBestCmap(); UPM=F["head"].unitsPerEm
def text_path(t,x,y,size,anchor="middle",fill="#0f1830"):
    s=size/UPM
    widths=[GS[CM[ord(ch)]].width*s for ch in t]
    tw=sum(widths)
    cx= x-tw/2 if anchor=="middle" else x
    pen=SVGPathPen(GS,lambda v: f"{v:.1f}".rstrip('0').rstrip('.'))
    for ch,w in zip(t,widths):
        tp=TransformPen(pen,(s,0,0,-s,cx,y))
        GS[CM[ord(ch)]].draw(tp); cx+=w
    return f'<path d="{pen.getCommands()}" fill="{fill}"/>'
