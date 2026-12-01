import os
BOARDS = os.environ.get('AKANE_BOARDS', '/tmp/akane-boards')
os.makedirs(BOARDS, exist_ok=True)
import kit
from kit import *
from page import page, grain_overlay
kit.LIGHT=dict(lx=-.7,ly=-.7,col="#fff8ea",op=.38,k=4)
kit.SHDX=6
K=KO
def star(x,y,r,c,cls="spk",delay=0):
    d=f"M{x} {y-r} Q{x+r*.18} {y-r*.18} {x+r} {y} Q{x+r*.18} {y+r*.18} {x} {y+r} Q{x-r*.18} {y+r*.18} {x-r} {y} Q{x-r*.18} {y-r*.18} {x} {y-r} Z"
    return f'<g class="{cls}" style="animation-delay:{delay}s"><path d="{d}" fill="{c}" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/></g>'
# 1 correct
def correct(p="r1"):
    k=kon(p,"A",False,pose=dict(eyes="happy",mouth="open",tailcls="tlf"))
    return (f'<ellipse cx="126" cy="262" rx="70" ry="7" fill="{INK}" opacity=".16"/>'
            +star(40,70,13,"#e8b23a")+star(206,52,10,"#c63a22",delay=.35)+star(214,150,8,"#e8b23a",delay=.7)+star(30,160,7,"#c63a22",delay=1)
            +f'<g class="hop"><g transform="translate(20 30)">{k}</g></g>')
# 2 again
def again(p="r2"):
    k=kon(p,"A",False,pose=dict(eyes="look",brow="up",tilt=-9,hdcls="tilt"))
    petal='<g class="sw" style="transform-origin:50% 0%"><path d="M198 66 Q210 58 216 70 Q206 80 198 66 Z" fill="#f2b8b0" stroke="#0f1830" stroke-width="2"/></g>'
    bub=f'<path d="M168 40 Q168 22 190 22 H216 Q232 22 232 38 Q232 54 216 54 H196 L184 64 L186 54 Q168 54 168 40 Z" fill="#fffaf0" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'+ln("M184 38 q8 -8 16 0 q8 -8 16 0",c="#c63a22",w=3)
    return f'<ellipse cx="126" cy="262" rx="70" ry="7" fill="{INK}" opacity=".16"/>{bub}<g transform="translate(20 30)">{k}</g>'
# 3 stamp
def stamp(p="r3"):
    D=K["D"]
    stampg=(f'<g class="stp">'
        f'<ellipse cx="100" cy="146" rx="13" ry="8" fill="#8a5a3c" stroke="{INK}" stroke-width="2.8"/>'
        f'<path d="M90 150 H110 L113 178 H87 Z" fill="#a06c48" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'+ln("M93 158 H107",c="#7a4e30",w=1.8)+
        f'<rect x="78" y="176" width="44" height="18" rx="3" fill="#c63a22" stroke="{INK}" stroke-width="2.8"/><rect x="80" y="178" width="20" height="5" fill="#ec6a3e"/>'
        f'<ellipse cx="82" cy="164" rx="10" ry="9" fill="{K["O"]}" stroke="{INK}" stroke-width="3"/><ellipse cx="80" cy="168" rx="6" ry="4.5" fill="{D}"/>'
        f'<ellipse cx="118" cy="164" rx="10" ry="9" fill="{K["O"]}" stroke="{INK}" stroke-width="3"/><ellipse cx="120" cy="168" rx="6" ry="4.5" fill="{D}"/></g>')
    k=kon(p,"A",False,pose=dict(eyes="happy",paws=False,front=stampg))
    card=(f'<path d="M58 238 L194 232 L198 272 L62 278 Z" fill="#fffaf0" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
          +ln("M74 262 H112 M74 270 H100",c="#c9bda3",w=2)
          +f'<g class="ink"><rect x="122" y="240" width="30" height="30" rx="3" fill="none" stroke="#c63a22" stroke-width="2.6" transform="rotate(-3 137 255)"/>'
          +f'<text x="137" y="264" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="22" fill="#c63a22">覚</text></g>')
    return f'<ellipse cx="126" cy="262" rx="70" ry="7" fill="{INK}" opacity=".16"/><g transform="translate(20 22)">{k}</g>{card}'
# 4 done
def done(p="r4"):
    D=K["D"]
    cup=(f'<path d="M84 162 H116 L113 196 Q100 200 87 196 Z" fill="#e9dcc2" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
         f'<path d="M85 172 Q92 166 100 172 Q108 178 115.5 172 L115 180 Q108 186 100 180 Q92 174 85 180 Z" fill="#2a3a63"/>'
         f'<path d="M104 164 H114 L111 194 H104 Z" fill="#cbbd9f" opacity=".7"/>'
         f'<ellipse cx="100" cy="162" rx="16" ry="4" fill="#7fa35a" stroke="{INK}" stroke-width="2.4"/>'
         f'<path class="st" d="M94 154 q-6 -8 0 -16 q6 -8 0 -16" fill="none" stroke="#fffaf0" stroke-width="3.6" stroke-linecap="round"/>'
         f'<path class="st st2" d="M106 154 q-6 -8 0 -16 q6 -8 0 -16" fill="none" stroke="#fffaf0" stroke-width="3.6" stroke-linecap="round"/>'
         f'<ellipse cx="82" cy="184" rx="9" ry="8" fill="{K["O"]}" stroke="{INK}" stroke-width="3"/><ellipse cx="80" cy="188" rx="5.5" ry="4" fill="{D}"/>'
         f'<ellipse cx="118" cy="184" rx="9" ry="8" fill="{K["O"]}" stroke="{INK}" stroke-width="3"/><ellipse cx="120" cy="188" rx="5.5" ry="4" fill="{D}"/>')
    k=kon(p,"A",False,pose=dict(eyes="calm",paws=False,front=cup))
    return f'<ellipse cx="126" cy="262" rx="70" ry="7" fill="{INK}" opacity=".16"/><g transform="translate(20 30)">{k}</g>'
REACT=[("Bonne réponse","やった！","Un petit saut, des étincelles, la queue qui s'emballe.",correct,"#f3c9a4","« Bien » ou « Facile »","1,6 s, une fois"),
("À revoir","だいじょうぶ","Tête penchée, sourcils levés : « ça va aller ». Aucun son d'échec.",again,"#c9d6c0","« À revoir »","3 s, en boucle douce"),
("Mot solide","ポン！","Il appose lui-même le tampon 覚 sur la carte. Le moment rare.",stamp,"#f2b8a6","stabilité de 21 j ou plus","2,4 s, une fois"),
("Session finie","おつかれさま","Un thé fumant, les yeux fermés de contentement. Le décor passe au soir.",done,"#cfd3e6","fin de la session","en boucle, écran de fin")]
if __name__=="__main__":
    cards=""
    for i,(lab,jp,txt,fn,disc,trig,dur) in enumerate(REACT):
        cards+=f'''<div style="background: #f3ead8; color: #1b1b1f; border: 2.5px solid #0f1830; border-radius: 18px; box-shadow: 6px 6px 0 #0f1830; padding: 18px 14px 18px; display: flex; flex-direction: column; align-items: center; gap: 12px; min-width: 0">
<span style="font-size: 14px; font-weight: 700; color: #4a4638">{lab}</span>
<svg role="img" aria-label="Kon : {lab.lower()}" width="100%" height="300" viewBox="16 26 220 252" style="display: block"><circle cx="124" cy="150" r="98" fill="{disc}"/><path d="M16 262 H236" stroke="#c9bda3" stroke-width="2"/><g class="d{i}">{fn()}</g></svg>
<span style="font-family: 'Shippori Mincho', serif; font-size: 26px; font-weight: 800">{jp}</span>
<span style="font-size: 13.5px; color: #3f3b30; text-align: center; line-height: 1.5">{txt}</span>
<div style="margin-top: 6px; width: 100%; padding-top: 12px; border-top: 1.5px dashed #c9bda3; display: flex; flex-direction: column; gap: 6px; font-size: 13px; line-height: 1.4">
<div style="display: flex; gap: 8px"><span style="font-weight: 700; width: 86px; flex-shrink: 0">Quand</span><span style="color: #3f3b30">{trig}</span></div>
<div style="display: flex; gap: 8px"><span style="font-weight: 700; width: 86px; flex-shrink: 0">Durée</span><span style="color: #3f3b30">{dur}</span></div>
</div>
</div>'''
    body=f'''<div style="position: relative; z-index: 0; width: 1180px; height: 820px; box-sizing: border-box; background: #1d2a4a; color: #f3ead8; font-family: 'Zen Kaku Gothic New', sans-serif; padding: 34px 40px; display: flex; flex-direction: column; justify-content: center; gap: 30px">
<div style="display: flex; align-items: baseline; gap: 16px">
<span style="font-family: 'Shippori Mincho', serif; font-size: 34px; font-weight: 800">コンの気持ち</span>
<span style="font-size: 16px; color: #c9cfe0">Kon réagit à ce que tu fais. Jamais de reproche, jamais de larmes.</span>
</div>
<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 22px; align-items: start">{cards}</div>
</div>'''
    open(os.path.join(BOARDS, 'ReactionsV2.dc.html'),'w').write(page("Kon : réactions v2",body))
