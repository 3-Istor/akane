import os
BOARDS = os.environ.get('AKANE_BOARDS', '/tmp/akane-boards')
os.makedirs(BOARDS, exist_ok=True)
from kit import *
from page import page
import math, kit
from page import grain
def poly(pts,fill,stroke=True,sw=3,extra=""):
    d="M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in pts)+" Z"
    st=f' stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{st}{extra}/>'
def leaf(x,y,s,rot,col):
    pts=[]
    for i in range(10):
        a=math.radians(-90+i*36); r=s if i%2==0 else s*.45
        if i in (4,6): r=s*.8 if i%2==0 else r
        pts.append((x+r*math.cos(a),y+r*math.sin(a)))
    return f'<g transform="rotate({rot} {x} {y})">'+poly(pts,col,sw=1.8)+f'<path d="M{x} {y} L{x} {y+s*.9}" stroke="{INK}" stroke-width="1.6"/></g>'
W,H=1180,820
o=[]
o.append('<defs><linearGradient id="sky1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eee2cf"/><stop offset=".62" stop-color="#f6cfa6"/><stop offset="1" stop-color="#f4b98a"/></linearGradient></defs>')
o.append(f'<rect width="{W}" height="{H}" fill="url(#sky1)"/><defs>{grain("gsk")}</defs><rect width="{W}" height="560" fill="url(#gsk)" opacity=".2"/>')
# sun + rings
o.append('<circle cx="830" cy="410" r="104" fill="#f2a066"/><circle cx="830" cy="410" r="128" fill="none" stroke="#f3b585" stroke-width="4"/><circle cx="830" cy="410" r="156" fill="none" stroke="#f5c49a" stroke-width="3"/>')
# light shafts
o.append('<g opacity=".16" fill="#fff6e6"><path d="M830 410 L380 0 L470 0 Z"/><path d="M830 410 L640 0 L700 0 Z"/><path d="M830 410 L1180 120 L1180 200 Z"/><path d="M830 410 L260 300 L250 360 Z"/></g>')
# birds
o.append(ln("M910 170 q8 -7 16 0 q8 -7 16 0 M960 140 q6 -5 12 0 q6 -5 12 0",w=2.6))
# far mountains
o.append('<path d="M0 420 L90 360 L170 392 L290 318 L400 380 L470 350 L560 396 L680 330 L780 382 L900 336 L1010 380 L1100 344 L1180 372 V560 H0 Z" fill="#cdbfc4"/>')
o.append('<g class="mi mi2"><path d="M-40 430 H500 a14 14 0 0 1 0 28 H-40 Z M620 418 H1240 V446 H620 a14 14 0 0 1 0 -28 Z" fill="#f7e8d6" opacity=".85"/></g>')
o.append('<path d="M0 470 L120 420 L240 446 L330 408 L450 452 L600 430 L760 456 L880 420 L1020 452 L1180 428 V600 H0 Z" fill="#a9a3b8"/>')
# distant hall with tile lines
hall='<path d="M98 432 Q190 404 282 432 L268 414 Q190 396 112 414 Z" fill="#7f7c98" stroke="#5f5c78" stroke-width="2"/>'
hall+="".join(f'<path d="M{x} {415-abs(x-190)*-0.0+ (abs(x-190)/78)**2*4:.1f} v14" stroke="#5f5c78" stroke-width="1.6"/>' for x in range(122,262,7))
hall+='<rect x="126" y="432" width="128" height="26" fill="#8f8ca6"/><path d="M140 432 v26 M170 432 v26 M210 432 v26 M240 432 v26" stroke="#6f6c88" stroke-width="2"/><path d="M178 400 l12 -12 l12 12" fill="none" stroke="#5f5c78" stroke-width="2"/>'
o.append(hall)
o.append('<g class="mi"><path d="M-20 482 H760 a16 16 0 0 1 0 32 H-20 Z M840 470 H1220 V500 H840 a15 15 0 0 1 0 -30 Z" fill="#f7e8d6" opacity=".8"/></g>')
# senbon torii receding
def torii(cx,base,s,col,shade,top="#2a2a3a",sw=3,plaque=False,rimc=None):
    g=""
    def X(v): return cx+v*s
    def Y(v): return base-v*s
    # pillars
    for px in (-112,100):
        g+=poly([(X(px),Y(372)),(X(px+26),Y(372)),(X(px+26),Y(0)),(X(px),Y(0))],col,sw=sw)
        g+=poly([(X(px),Y(372)),(X(px+9),Y(372)),(X(px+9),Y(0)),(X(px),Y(0))],shade,stroke=False)
        if rimc: g+=poly([(X(px+18),Y(370)),(X(px+24.5),Y(370)),(X(px+24.5),Y(27)),(X(px+18),Y(27))],rimc,stroke=False)
        g+=poly([(X(px-3),Y(26)),(X(px+29),Y(26)),(X(px+29),Y(0)),(X(px-3),Y(0))],top,sw=sw)
        if rimc: g+=poly([(X(px+22),Y(25)),(X(px+28),Y(25)),(X(px+28),Y(1)),(X(px+22),Y(1))],"#5a5468",stroke=False)
    g+=poly([(X(-160),Y(320)),(X(160),Y(320)),(X(160),Y(302)),(X(-160),Y(302))],col,sw=sw)
    g+=poly([(X(-160),Y(320)),(X(160),Y(320)),(X(160),Y(314)),(X(-160),Y(314))],shade,stroke=False)
    if rimc: g+=poly([(X(20),Y(319)),(X(159),Y(319)),(X(159),Y(316)),(X(20),Y(316))],rimc,stroke=False)+poly([(X(154),Y(318)),(X(159),Y(318)),(X(159),Y(303)),(X(154),Y(303))],rimc,stroke=False)
    g+=poly([(X(-136),Y(400)),(X(136),Y(400)),(X(136),Y(384)),(X(-136),Y(384))],col,sw=sw)
    kas=f'M{X(-214)} {Y(436)} Q{cx} {Y(414)} {X(214)} {Y(436)} L{X(204)} {Y(414)} Q{cx} {Y(396)} {X(-204)} {Y(414)} Z'
    g+=f'<path d="{kas}" fill="{col}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>'
    if rimc: g+=f'<path d="M{X(40)} {Y(418.5)} Q{X(140)} {Y(422)} {X(206)} {Y(431)} L{X(204)} {Y(424)} Q{X(140)} {Y(415)} {X(40)} {Y(412)} Z" fill="{rimc}"/>'+poly([(X(20),Y(399)),(X(135),Y(399)),(X(135),Y(394)),(X(20),Y(394))],rimc,stroke=False)
    kt=f'M{X(-220)} {Y(446)} Q{cx} {Y(424)} {X(220)} {Y(446)} L{X(214)} {Y(434)} Q{cx} {Y(412)} {X(-214)} {Y(434)} Z'
    g+=f'<path d="{kt}" fill="{top}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>'
    g+=poly([(X(-18),Y(384)),(X(18),Y(384)),(X(18),Y(320)),(X(-18),Y(320))],"#1d2a4a" if plaque else col,sw=sw)
    if plaque:
        g+=f'<rect x="{X(-13)}" y="{Y(379)}" width="{26*s}" height="{54*s}" fill="none" stroke="#e8b23a" stroke-width="2"/>'
        g+=f'<text x="{cx}" y="{Y(356)}" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="{20*s}" fill="#e8b23a">稲</text><text x="{cx}" y="{Y(331)}" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="{20*s}" fill="#e8b23a">荷</text>'
    return g
o.append('<path d="M500 600 L540 470 L580 470 L620 600 Z" fill="#c9bfae"/>')
o.append(torii(560,470,.24,"#e2a083","#d18d70","#8a8296",sw=1.5))
o.append(torii(560,500,.34,"#de8a68","#c97556","#6f6a80",sw=2))
o.append(torii(560,540,.48,"#d77452","#c0603f","#4f4c62",sw=2.4))
o.append('<g class="mi"><path d="M380 536 H760 a12 12 0 0 1 0 24 H380 a12 12 0 0 1 0 -24 Z" fill="#f7e8d6" opacity=".75"/></g>')
o.append('<g fill="#fff2d6" opacity=".3"><path d="M830 410 L150 440 L170 560 Z"/><path d="M830 410 L420 520 L470 600 Z" opacity=".7"/></g>')
# cedars
def cedar(x,base,hgt,wid,lit,dark):
    g=""
    n=5
    for i in range(n):
        yb=base-i*hgt/n*0.82; yt=yb-hgt/n*1.35; w=wid*(1-i/n*0.75)
        g+=poly([(x-w,yb),(x,yt),(x+w,yb)],dark,sw=2.6)
        g+=poly([(x,yt),(x+w,yb),(x+w*.15,yb)],lit,stroke=False)
    g+=f'<rect x="{x-6}" y="{base}" width="12" height="40" fill="#4a3426" stroke="{INK}" stroke-width="2.4"/>'
    return g
o.append(cedar(60,560,420,92,"#4f7556","#2f4a3a")+cedar(170,600,330,74,"#4f7556","#2f4a3a")+cedar(1110,560,430,96,"#4f7556","#2f4a3a")+cedar(1010,600,300,70,"#4f7556","#2f4a3a"))
# ground beside steps
o.append('<path d="M0 590 Q300 576 440 600 L110 820 H0 Z" fill="#8aa06a" stroke="#0f1830" stroke-width="3"/><path d="M1180 590 Q820 576 680 600 L1010 820 H1180 Z" fill="#7d9460" stroke="#0f1830" stroke-width="3"/>')
o.append('<path d="M0 640 Q200 626 360 650 L280 700 Q120 690 0 704 Z" fill="#7d9460"/><path d="M1180 640 Q980 626 800 650 L870 700 Q1040 690 1180 704 Z" fill="#6c8452"/>')
o.append("".join(ln(f"M{x} {y} l-3 -9 M{x+5} {y} l1 -11 M{x+10} {y} l4 -8",c="#5a7444",w=2.2) for x,y in ((40,620),(150,680),(250,640),(960,640),(1060,700),(1120,620),(30,760),(1100,780))))
# steps
hs=[24,28,32,38,44,54]
y=600
def hw(yy): return 150+(yy-600)/220*300
st=""
for h in hs:
    y0,y1=y,y+h; ym=y0+h*.34
    st+=poly([(560-hw(y0),y0),(560+hw(y0),y0),(560+hw(ym),ym),(560-hw(ym),ym)],"#d3cab9",sw=2.6)
    st+=poly([(560-hw(ym),ym),(560+hw(ym),ym),(560+hw(y1),y1),(560-hw(y1),y1)],"#a39b8c",sw=2.6)
    st+="".join(f'<circle cx="{560+ (i*37%int(2*hw(ym)))-hw(ym)+10:.0f}" cy="{ym+h*.35+ (i%3)*4:.0f}" r="1.6" fill="#857d70"/>' for i in range(3,30,4))
    y=y1
o.append(st)
# moss on step edges
o.append("".join(f'<path d="M{x} {yy} q6 -8 12 0 q5 -6 10 0 Z" fill="#6f8f4e" stroke="{INK}" stroke-width="1.8"/>' for x,yy in ((300,690),(818,690),(222,746),(880,746),(424,624),(684,624))))
# cast shadows (light from back right)
o.append('<g fill="#2a3a6a" opacity=".24"><path d="M448 600 L474 600 L300 820 L236 820 Z"/><path d="M658 600 L684 600 L520 820 L458 820 Z"/><path d="M440 600 L680 600 L640 618 L410 618 Z" opacity=".5"/></g>')
o.append('<path d="M560 600 L710 600 L1010 820 L760 820 Z" fill="#ffd08a" opacity=".14"/>')
# main torii
o.append(torii(560,604,1.0,"#c63a22","#9e2c18",plaque=True,rimc="#ec6a3e"))
# shimenawa + shide
o.append(ln("M474 318 Q560 352 646 318",w=13)+ln("M474 318 Q560 352 646 318",c="#d9c08a",w=8)+"".join(ln(f"M{x} {324+12*(1-((x-560)/86)**2):.0f} l6 4",c="#a88c55",w=2) for x in range(484,640,10)))
def shide(x,y):
    pts=[(x,y),(x+9,y),(x+9,y+9),(x+16,y+9),(x+16,y+19),(x+8,y+19),(x+8,y+29),(x+15,y+29),(x+15,y+39),(x+6,y+39),(x+6,y+31),(x-1,y+31),(x-1,y+21),(x+1,y+21),(x+1,y+11),(x,y+11)]
    return f'<g class="sw" style="transform-origin:30% 0%">'+poly(pts,"#fffaf0",sw=2)+'</g>'
o.append(shide(506,330)+shide(553,338)+shide(600,330))
# stone lanterns
def toro(cx,b,lit):
    S,SS="#b3ab9e","#8f877a"
    g=""
    def r(x0,y0,x1,y1,c=S): return poly([(cx+x0,b-y1),(cx+x1,b-y1),(cx+x1,b-y0),(cx+x0,b-y0)],c,sw=2.8)
    def sh(x0,y0,x1,y1): return poly([(cx+x0,b-y1),(cx+x1,b-y1),(cx+x1,b-y0),(cx+x0,b-y0)],SS,stroke=False)
    g+=r(-32,0,32,14)+sh(-30,1,-12,13)+r(-22,14,22,26)+sh(-21,15,-8,25)+r(-10,26,10,98)+sh(-9,27,-2,97)
    g+=r(-30,98,30,108)+r(-22,108,22,142)+sh(-21,109,-10,141)
    def hl(x0,y0,x1,y1): return poly([(cx+x0,b-y1),(cx+x1,b-y1),(cx+x1,b-y0),(cx+x0,b-y0)],"#ecd2ae",stroke=False)
    g+=hl(25,2,30.5,12)+hl(17,16,20.5,24)+hl(5,28,8.5,96)+hl(17,110,20.5,140)
    g+=r(-10,113,10,136,"#2a2a3a")
    if lit: g+=f'<rect class="gl" x="{cx-8}" y="{b-134}" width="16" height="19" fill="#f2b33a"/><g class="gl"><circle cx="{cx}" cy="{b-124}" r="26" fill="#f7c35a" opacity=".25"/></g>'
    g+=f'<path d="M{cx-46} {b-142} Q{cx} {b-152} {cx+46} {b-142} L{cx+54} {b-150} L{cx+22} {b-166} Q{cx} {b-172} {cx-22} {b-166} L{cx-54} {b-150} Z" fill="{S}" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
    g+=f'<path d="M{cx-46} {b-142} Q{cx} {b-152} {cx+46} {b-142} L{cx+40} {b-148} Q{cx} {b-156} {cx-40} {b-148} Z" fill="{SS}"/>'
    g+=f'<path d="M{cx} {b-186} C{cx+7} {b-178} {cx+8} {b-172} {cx} {b-168} C{cx-8} {b-172} {cx-7} {b-178} {cx} {b-186} Z" fill="{S}" stroke="{INK}" stroke-width="2.6"/>'
    g+="".join(f'<circle cx="{cx+dx}" cy="{b-dy}" r="2.2" fill="#8aa06a"/>' for dx,dy in ((-6,40),(4,70),(-14,8),(18,120),(-26,104)))
    return g
o.append('<g fill="#2a3a6a" opacity=".22"><path d="M222 640 L282 640 L110 676 L40 676 Z"/><path d="M943 632 L1007 632 L800 668 L726 668 Z"/><path d="M318 640 L402 640 L250 668 L176 668 Z"/></g>')
o.append(toro(250,640,False)+toro(975,632,True))
# ema rack
ema='<path d="M70 652 V556 M190 652 V556" stroke="#0f1830" stroke-width="11"/><path d="M70 650 V558 M190 650 V558" stroke="#6b4a2e" stroke-width="6"/>'
ema+=poly([(58,566),(202,566),(202,556),(58,556)],"#8a5f3c",sw=2.6)+poly([(62,600),(198,600),(198,594),(62,594)],"#8a5f3c",sw=2.2)
for i,x in enumerate(range(76,196,22)):
    yy=572 if i%2==0 else 604
    ema+=poly([(x,yy),(x+18,yy),(x+18,yy+16),(x+9,yy+21),(x,yy+16)],"#e3c697",sw=2)
    ema+=f'<path d="M{x+5} {yy+9} h8" stroke="#c63a22" stroke-width="2"/>'
o.append(ema)
# stone fox statue on pedestal (left)
SK=dict(O="#b3ab9e",OS="#8f877a",C="#cfc8bb",CS="#b8b0a2",D="#7d766b",IE="#8f877a",B="#000")
o.append(poly([(318,640),(402,640),(402,586),(318,586)],"#a39b8c",sw=2.8)+poly([(312,592),(408,592),(408,580),(312,580)],"#b8b0a2",sw=2.8))
kit.LIGHT=dict(lx=-1,ly=-.25,col="#f3dcc0",op=.8,k=5)
statue=kon("st","C",False,SK,True).replace('class="tl"','').replace('class="br"','').replace('class="ea"','').replace('class="hd"','')
o.append(f'<g transform="translate(415 452) scale(-.55 .55)">{statue}</g>')
# offering plate + inari-zushi
o.append('<ellipse cx="640" cy="792" rx="44" ry="11" fill="#0f1830" opacity=".14"/><ellipse cx="640" cy="784" rx="42" ry="11" fill="#fffaf0" stroke="#0f1830" stroke-width="2.8"/><ellipse cx="640" cy="783" rx="30" ry="6" fill="none" stroke="#2a3a63" stroke-width="2"/>')
for x in (620,648):
    o.append(f'<path d="M{x-14} 784 Q{x-14} 768 {x} 766 Q{x+16} 766 {x+16} 782 Q{x} 790 {x-14} 784 Z" fill="#d99a4a" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/><path d="M{x-6} 772 q6 -3 12 0" stroke="#b37632" stroke-width="2" fill="none"/>')
# kon
o.append('<path d="M880 796 Q800 782 650 786 Q600 790 610 798 Q700 808 880 802 Z" fill="#2a3a6a" opacity=".26"/>')
kit.LIGHT=dict(lx=-1,ly=-.3,col="#ffcf86",op=.85,k=5.5)
o.append(f'<g transform="translate(938 530) scale(-1.13 1.13)"><g class="d1">{kon("kn","A",False)}</g></g>')
kit.LIGHT=None
# foreground maple branch
br='<path d="M1180 40 Q1060 60 980 110 Q930 140 880 150 M1040 76 Q1010 30 960 20 M990 106 Q980 160 940 190" fill="none" stroke="#0f1830" stroke-width="11" stroke-linecap="round"/><path d="M1180 40 Q1060 60 980 110 Q930 140 880 150 M1040 76 Q1010 30 960 20 M990 106 Q980 160 940 190" fill="none" stroke="#5a3a28" stroke-width="6" stroke-linecap="round"/>'
cols=["#c63a22","#e2632f","#d9532a","#b8301c","#e98a3a"]
lv=[(880,150,20,10),(900,170,18,-20),(860,138,16,30),(960,20,20,0),(940,40,18,40),(975,14,16,-30),(940,190,20,15),(925,206,17,-10),(960,200,15,40),(1060,70,22,-5),(1100,52,18,20),(1020,96,18,30),(1140,44,20,-15),(1005,60,16,10)]
br+="".join(leaf(x,y,s,r,cols[i%5]) for i,(x,y,s,r) in enumerate(lv))
o.append(br)
# falling leaves
for i,(x,yy,dl,du) in enumerate(((330,250,0,11),(770,96,-4,13),(1080,250,-7,10),(250,90,-2,14))):
    o.append(f'<g transform="translate({x} {yy})"><g class="lf" style="animation-delay:{dl}s;animation-duration:{du}s">{leaf(0,0,12,0,cols[i])}</g></g>')
# foreground grass bottom left
def sasa(x,y,l,a,c):
    import math
    r=math.radians(a); ex,ey=x+l*math.cos(r),y+l*math.sin(r); nx,ny=-math.sin(r)*l*.16,math.cos(r)*l*.16
    mx,my=(x+ex)/2,(y+ey)/2
    return f'<path d="M{x:.0f} {y:.0f} Q{mx+nx:.0f} {my+ny:.0f} {ex:.0f} {ey:.0f} Q{mx-nx:.0f} {my-ny:.0f} {x:.0f} {y:.0f} Z" fill="{c}" stroke="#0f1830" stroke-width="2.6" stroke-linejoin="round"/><path d="M{x:.0f} {y:.0f} L{ex*.9+x*.1:.0f} {ey*.9+y*.1:.0f}" stroke="#1f3326" stroke-width="1.6"/>'
o.append('<path d="M-10 830 Q30 760 60 700" stroke="#0f1830" stroke-width="9" fill="none"/><path d="M-10 830 Q30 760 60 700" stroke="#6f8f4e" stroke-width="4.5" fill="none"/>'+sasa(40,740,110,-60,"#2f4a3a")+sasa(52,720,120,-20,"#3f5e48")+sasa(20,790,120,-5,"#2f4a3a")+sasa(58,706,90,-95,"#3f5e48")+sasa(30,770,96,-40,"#4f7556"))
svg=f'<svg role="img" aria-label="Le sanctuaire au lever du soleil : grand torii vermillon, torii plus petits qui montent dans la brume, lanternes de pierre, renard de pierre au bavoir rouge, plaques ema, et Kon assis sur les marches près d\'une offrande d\'inari-zushi" width="1180" height="820" viewBox="0 0 1180 820" style="position: absolute; inset: 0; display: block">{"".join(o)}</svg>'
body=f'''<div style="width: 1180px; height: 820px; position: relative; overflow: hidden; background: #f3ead8; color: #1b1b1f; font-family: 'Zen Kaku Gothic New', sans-serif">
{svg}
<div style="position: absolute; top: 28px; left: 30px; background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 6px; box-shadow: 5px 5px 0 #0f1830; padding: 16px 10px; writing-mode: vertical-rl; font-family: 'Shippori Mincho', serif; font-size: 30px; font-weight: 800; letter-spacing: 0.12em">朝の稲荷</div>
<div style="position: absolute; left: 140px; bottom: 26px; max-width: 360px; background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 12px; box-shadow: 5px 5px 0 #0f1830; padding: 12px 16px; display: flex; flex-direction: column; gap: 2px">
<span style="font-weight: 900; font-size: 16px">Matin au sanctuaire</span>
<span style="font-size: 13px; color: #3f3b30; line-height: 1.45">Le décor des révisions. Chaque jour fait dans la semaine allume une lanterne.</span>
</div>
</div>'''
open(os.path.join(BOARDS, 'Sanctuaire.dc.html'),'w').write(page("Scène : le sanctuaire au lever du soleil",body))
