import re, os, kit
from kit import *
from glyph import text_path
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend", "src", "art")
KF={
"breathe":("br","transform-box:fill-box;transform-origin:50% 100%;animation:{k} 3.8s ease-in-out infinite","0%,100%{transform:scale(1,1)}50%{transform:scale(1.012,1.022)}"),
"blink":("bl","transform-box:fill-box;transform-origin:50% 50%;animation:{k} 5.2s infinite","0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.08)}"),
"tail":("tl","transform-box:fill-box;animation:{k} 3.4s ease-in-out infinite","0%,100%{transform:rotate(-3deg)}50%{transform:rotate(4deg)}"),
"tail-fast":("tlf","transform-box:fill-box;animation:{k} .55s ease-in-out infinite","0%,100%{transform:rotate(-3deg)}50%{transform:rotate(4deg)}"),
"ear":("ea","transform-box:fill-box;animation:{k} 7s infinite","0%,84%,100%{transform:rotate(0)}88%{transform:rotate(-9deg)}93%{transform:rotate(3deg)}"),
"ear-twitch":("tw","transform-box:fill-box;animation:{k} 5.5s infinite","0%,84%,100%{transform:rotate(0)}88%{transform:rotate(-9deg)}93%{transform:rotate(3deg)}"),
"steam":("st","animation:{k} 2.8s ease-out infinite","0%{opacity:0;transform:translateY(6px)}35%{opacity:.95}100%{opacity:0;transform:translateY(-22px)}"),
"sway":("sw","transform-box:fill-box;animation:{k} 3.6s ease-in-out infinite","0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3deg)}"),
"glow":("gl","animation:{k} 3s ease-in-out infinite","0%,100%{opacity:.82}50%{opacity:1}"),
"mist":("mi","animation:{k} 14s ease-in-out infinite","0%,100%{transform:translateX(-14px)}50%{transform:translateX(14px)}"),
"leaf":("lf","animation:{k} 11s linear infinite","0%{transform:translate(0,-40px) rotate(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translate(-90px,560px) rotate(300deg);opacity:0}"),
"hop":("hop","animation:{k} 1.6s ease-out infinite","0%,100%{transform:translateY(0)}28%{transform:translateY(-26px)}44%{transform:translateY(0)}54%{transform:translateY(-7px)}64%{transform:translateY(0)}"),
"sparkle":("spk","transform-box:fill-box;transform-origin:center;animation:{k} 1.6s ease-out infinite","0%,100%{opacity:0;transform:scale(.3)}40%{opacity:1;transform:scale(1)}70%{opacity:0;transform:scale(1.25)}"),
"tilt":("tilt","transform-box:fill-box;animation:{k} 3s ease-in-out infinite","0%,100%{transform:rotate(0)}50%{transform:rotate(-5deg)}"),
"stamp":("stp","animation:{k} 2.4s ease-in-out infinite","0%,30%{transform:translateY(-12px)}46%{transform:translateY(8px)}58%,100%{transform:translateY(0)}"),
"ink":("ink","transform-box:fill-box;transform-origin:center;animation:{k} 2.4s ease-in-out infinite","0%,44%{opacity:0;transform:scale(.7)}54%,100%{opacity:1;transform:scale(1)}"),
}
SHORT={v[0]:k for k,v in KF.items()}
def texts(svg):
    def rep(m):
        a=m.group(1); t=m.group(2)
        g=lambda n,d=None:(re.search(n+r'="([^"]*)"',a) or [None,d])[1]
        return text_path(t,float(g("x")),float(g("y")),float(g("font-size")),g("text-anchor","start"),g("fill","#0f1830"))
    return re.sub(r'<text([^>]*)>([^<]*)</text>',rep,svg)
def build(name,short,inner,vb,label,anims=None,keep=(),css_extra=""):
    """anims: animation classes to keep (None keeps all); keep: class names written as they are, unprefixed."""
    inner=texts(inner)
    inner=re.sub(r'class="st st2"','class="st" style="animation-delay:-1.3s"',inner)
    inner=re.sub(r'class="st st3"','class="st" style="animation-delay:-.6s"',inner)
    inner=re.sub(r'class="mi mi2"','class="mi" style="animation-duration:19s;animation-direction:reverse"',inner)
    pre=f"akane-{short}-"
    ids=set(re.findall(r'id="([^"]+)"',inner))
    for i in sorted(ids,key=len,reverse=True):
        inner=inner.replace(f'id="{i}"',f'id="{pre}{i}"').replace(f'url(#{i})',f'url(#{pre}{i})')
    used=[];extra=[]
    def crep(m):
        out=[]
        for c in m.group(1).split():
            if c=="st2": out.append(pre+"steam");extra.append(("st2",-1.3));continue
            if c=="st3": out.append(pre+"steam");extra.append(("st3",-.6));continue
            if c=="mi2": continue
            if c in keep: out.append(c); continue
            if c in SHORT and (anims is None or c in anims):
                out.append(pre+SHORT[c]); used.append(SHORT[c])
        return f'class="{" ".join(out)}"' if out else ""
    inner=re.sub(r'class="([^"]*)"',crep,inner)
    # steam delays as inline style
    inner=re.sub(r'class="('+pre+r'steam) '+pre+r'steam"',r'class="\1"',inner)
    inner=re.sub(r'(\d+\.\d{2,})',lambda m:('%.1f'%float(m.group(1))).rstrip('0').rstrip('.'),inner)
    inner=inner.replace(' style=""','').replace('<g >','<g>')
    used=sorted(set(used))
    css="".join(f'@keyframes {pre}{u}{{{KF[u][2]}}}.{pre}{u}{{{KF[u][1].format(k=pre+u)}}}' for u in used)
    if used: css+="@media (prefers-reduced-motion:reduce){"+",".join("."+pre+u for u in used)+"{animation:none}}"
    css+=css_extra
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="{label}"><style>{css}</style>{inner}</svg>\n'
    open(os.path.join(OUT,name),"w").write(svg)
    return name,used
results=[]
kit.LIGHT=dict(lx=-.7,ly=-.7,col="#fff8ea",op=.38,k=4); kit.SHDX=6
CH=[("kon-a.svg","kon",lambda:kon("c","A"),"Kon, jeune renard vermillon d'Inari"),
("ken.svg","ken",lambda:ken("c"),"Ken, shiba inu étudiant au bandeau 必勝"),
("yuki.svg","yuki",lambda:yuki("c"),"Yuki, lapine blanche avec un bol de matcha"),
("obaachan.svg","obaachan",lambda:baachan("c"),"Obaachan, grand-mère tanuki en tablier"),
("gensan.svg","gensan",lambda:gen("c"),"Gen-san, hibou lanternier d'Edo")]
for f,s,fn,l in CH: results.append(build(f,s,fn(),"-4 -2 208 246",l))
import b5
RE=[("kon-correct.svg","kon-correct",b5.correct,"Kon saute de joie"),("kon-again.svg","kon-again",b5.again,"Kon penche la tête, encourageant"),
("kon-stamp.svg","kon-stamp",b5.stamp,"Kon appose le tampon 覚"),("kon-done.svg","kon-done",b5.done,"Kon boit un thé fumant")]
for f,s,fn,l in RE:
    kit.LIGHT=dict(lx=-.7,ly=-.7,col="#fff8ea",op=.38,k=4); kit.SHDX=6
    results.append(build(f,s,fn("c"),"10 16 232 266",l))
import b3
results.append(build("scene-matin.svg","matin","".join(b3.o),"0 0 1180 820","Le sanctuaire au lever du soleil, Kon assis sur les marches"))
for f,u in results: print(f,os.path.getsize(os.path.join(OUT,f)),u)
