import os
BOARDS = os.environ.get('AKANE_BOARDS', '/tmp/akane-boards')
os.makedirs(BOARDS, exist_ok=True)
import kit
from kit import *
from page import page, grain as pgrain
def R(x,y,w,h,f,sw=2.8,rx=0,extra=""):
    st=f' stroke="{INK}" stroke-width="{sw}"' if sw else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}"{st} stroke-linejoin="round"{extra}/>'
def P(d,f,sw=2.8,extra=""):
    st=f' stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"' if sw else ""
    return f'<path d="{d}" fill="{f}"{st}{extra}/>'
def T(x,y,t,size=14,fill=INK,w=800,anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Shippori Mincho, serif" font-weight="{w}" font-size="{size}" fill="{fill}">{t}</text>'
def grain(x0,x1,y,c="#6e4a34",n=3,step=9):
    return "".join(ln(f"M{x0+ (i*53)%(x1-x0-60)} {y+i*step} q30 -3 60 0",c=c,w=1.6) for i in range(n))
o=[]
# wall
o.append(R(0,0,1180,820,"#efe3cf",0))
o.append(P("M34 56 H1146 V520 H34 Z","#efe3cf",0))
# plaster texture specks
o.append(f'<defs>{pgrain("gw")}<radialGradient id="stove" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffa53a" stop-opacity=".8"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient></defs><rect x="34" y="56" width="1112" height="384" fill="url(#gw)" opacity=".22"/>')
o.append("".join(f'<circle cx="{(i*97)%1100+40}" cy="{(i*61)%440+70}" r="1.3" fill="#ddcfb4"/>' for i in range(70)))
# wainscot
o.append(R(34,440,1112,80,"#a06c48"))
o.append("".join(ln(f"M{x} 440 V520",w=2.2) for x in range(90,1146,56)))
o.append("".join(ln(f"M{x+10} {452+(x%3)*14} q8 10 0 22",c="#8a5a3c",w=1.6) for x in range(40,1146,56)))
o.append(R(34,432,1112,10,"#7a4e30"))
# window light on wall / floor
o.append('<path d="M430 120 L620 300 L620 600 L430 420 Z" fill="#fff6dc" opacity=".35"/>')
# window
o.append(R(66,98,368,326,"#7a4e30",3))
o.append(R(84,114,332,292,"#f5d2a8",2.4))
o.append(P("M84 260 Q150 230 230 250 Q320 226 416 246 V406 H84 Z","#cdb9a6",0))
# roofs
def roof(x,y,w,h,c):
    g=P(f"M{x} {y+h} L{x+18} {y} H{x+w-18} L{x+w} {y+h} Z",c,2.2)
    g+="".join(f'<path d="M{xx} {y+h} a6 6 0 0 1 12 0" fill="none" stroke="#3f4560" stroke-width="1.6"/>' for xx in range(x+4,x+w-10,12))
    g+="".join(ln(f"M{xx} {y+3} V{y+h-2}",c="#3f4560",w=1.3) for xx in range(x+24,x+w-20,10))
    return g+R(x+10,y+h,w-20,20,"#e9dcc2",2.2)
o.append(roof(240,296,170,34,"#5f6680")+roof(96,318,150,30,"#6d7390")+roof(300,350,120,26,"#4f5670"))
o.append(R(84,380,332,26,"#9fb27e",0))
# persimmon branch
o.append(ln("M416 150 Q360 170 330 210 Q310 240 280 250 M360 172 Q350 140 320 130",w=8)+ln("M416 150 Q360 170 330 210 Q310 240 280 250 M360 172 Q350 140 320 130",c="#5a3a28",w=4.5))
for x,y in ((330,226),(296,262),(318,146),(352,196),(280,232)):
    o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#e8742e" stroke="{INK}" stroke-width="2.4"/><circle cx="{x-3}" cy="{y-3}" r="3" fill="#f7a35a"/><path d="M{x-6} {y-10} l6 3 l6 -3 l-6 -3 Z" fill="#4f7556" stroke="{INK}" stroke-width="1.6"/>')
o.append(P("M300 120 q14 -10 24 2 q-12 8 -24 -2 Z","#6f8f4e",2)+P("M376 140 q10 -14 24 -6 q-10 12 -24 6 Z","#6f8f4e",2))
# shoji left panel
o.append(R(84,114,160,292,"#fbf4e4",2.6))
o.append("".join(ln(f"M{x} 114 V406",c="#8a5f3c",w=2.4) for x in (124,164,204)))
o.append("".join(ln(f"M84 {y} H244",c="#8a5f3c",w=2.4) for y in (172,230,288,346)))
o.append(R(240,110,10,300,"#7a4e30",2.4))
o.append(R(58,418,384,14,"#8a5a3c",2.8))
# negi pot on sill
o.append(P("M110 418 L114 396 H146 L150 418 Z","#c4673a")+"".join(ln(f"M{x} 396 Q{x+d} 360 {x+d*2} 340",c="#0f1830",w=5)+ln(f"M{x} 396 Q{x+d} 360 {x+d*2} 340",c="#7fa35a",w=2.6) for x,d in ((122,-4),(130,2),(138,6))))
# utensil rail
o.append(ln("M470 118 H668",w=7)+ln("M470 118 H668",c="#8a5a3c",w=3.5))
ut=""
ut+=f'<g class="sw" style="transform-origin:50% 0%">{ln("M500 118 V222",w=6)}{ln("M500 118 V222",c="#c9a46e",w=3)}{P("M484 220 Q484 246 500 246 Q516 246 516 220 Z","#c9a46e")}</g>'
zaru="".join(ln(f"M{548+i*8} 156 V{196}",c="#b08a52",w=1.4) for i in range(6))+"".join(ln(f"M538 {162+i*8} H{588}",c="#b08a52",w=1.4) for i in range(5))
ut+=f'<g class="sw" style="transform-origin:50% 0%;animation-delay:-1.2s">{ln("M566 118 V140",w=2.4)}<circle cx="566" cy="176" r="30" fill="#e3c697" stroke="{INK}" stroke-width="2.8"/><clipPath id="zr"><circle cx="566" cy="176" r="26"/></clipPath><g clip-path="url(#zr)">{zaru}</g><circle cx="566" cy="176" r="26" fill="none" stroke="#a57a48" stroke-width="2"/></g>'
ut+=f'<g class="sw" style="transform-origin:50% 0%;animation-delay:-2.1s">{ln("M630 118 V128",w=2.4)}{P("M626 128 H634 V176 Q644 182 644 200 Q644 222 630 222 Q616 222 616 200 Q616 182 626 176 Z","#dcb57d")}</g>'
o.append(ut)
# calendar
cal=f'<rect x="494" y="268" width="176" height="150" fill="#3a2a22" opacity=".14"/>'+R(486,262,176,150,"#fffaf0",2.8)+R(486,262,176,26,"#c63a22",2.8)+T(574,282,"十二月",15,"#fffaf0")
cal+=f'<circle cx="574" cy="256" r="4" fill="{INK}"/>'
days="月火水木金土日"
for i,dname in enumerate(days):
    x=500+i*22.5
    cal+=T(x+8,308,dname,11,"#5b5648",700)
    for r in range(3):
        y=316+r*30
        cal+=R(x,y,17,24,"none",1.2,2,' stroke-opacity=".35"')
done_last=[0,1,3,4,5]
for i in done_last:
    x=500+i*22.5+8.5; y=376+12
    cal+=f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#c63a22" stroke-width="2.6"/>'
for i in range(7):
    x=500+i*22.5+8.5
    for r in (0,1):
        if (i+r)%4!=3: cal+=f'<circle cx="{x}" cy="{316+r*30+12}" r="7" fill="#c63a22" opacity=".28"/>'
o.append(cal)
# shelves
sh=""
for y in (196,306,416):
    sh+=f'<path d="M704 {y+12} H1056 L1062 {y+24} H710 Z" fill="#3a2a22" opacity=".14"/>'
    sh+=R(696,y,352,12,"#a06c48",2.8)+grain(700,1040,y+4,"#7a4e30",1)
    sh+=P(f"M712 {y+12} V{y+34} L734 {y+12} Z","#8a5a3c",2.4)+P(f"M1032 {y+12} V{y+34} L1010 {y+12} Z","#8a5a3c",2.4)
# shelf 1
sh+=P("M716 196 Q706 160 726 140 H794 Q814 160 804 196 Z","#8a5a3c")+P("M716 172 Q760 186 806 170 L806 178 Q760 194 714 180 Z","#e9dcc2",0)
sh+=P("M724 142 Q760 126 796 142 L800 132 Q760 114 720 132 Z","#fbf4e4",2.4)+ln("M722 140 Q760 150 798 140",c="#c63a22",w=2.4)
sh+=R(746,150,28,22,"#fffaf0",2)+T(760,167,"梅",15,"#c63a22")
sh+=R(824,128,44,68,"#2a3a63",2.8,4)+R(824,122,44,12,"#1d2a4a",2.8,3)+R(832,146,28,34,"#fffaf0",2)+T(846,169,"茶",17)
sh+=R(858,128,10,68,"#1d2a4a",0)
for i,y in enumerate((186,172,158)):
    sh+=P(f"M884 {y} Q884 {y+12} 920 {y+12} Q956 {y+12} 956 {y} Z","#fffaf0",2.4)+ln(f"M888 {y+3} H952",c="#2a3a63",w=2.2)
sh+=P("M984 196 V150 Q984 140 994 136 V122 H1008 V136 Q1018 140 1018 150 V196 Z","#3a2a22")+R(992,114,18,10,"#c63a22",2.4,2)+R(989,154,24,26,"#fffaf0",2)+T(1001,172,"醤",13)
# shelf 2
sh+=P("M716 306 L722 246 H794 L800 306 Z","#c49a62")+ln("M719 262 H797 M717 292 H799",c="#5a3a28",w=4)+R(740,268,36,20,"#fffaf0",2)+T(758,283,"味噌",12)
sh+=P("M824 306 Q818 270 836 258 H864 Q882 270 876 306 Z","#fffaf0")+ln("M822 280 H878",c="#2a3a63",w=4)+T(850,300,"塩",15,"#2a3a63")
sh+=R(898,250,54,56,"#d9e6e0",2.8,8,' fill-opacity=".85"')+"".join(f'<ellipse cx="{906+(i*13)%40}" cy="{262+(i*7)%38}" rx="6" ry="4" fill="#8a5a3c" stroke="{INK}" stroke-width="1.4"/>' for i in range(9))+R(896,244,58,10,"#a06c48",2.4,3)
for i,(c,h) in enumerate((("#c63a22",54),("#2a3a63",48),("#7fa35a",58),("#e8b23a",44),("#5b5648",50))):
    sh+=R(972+i*14,306-h,14,h,c,2.4)
# shelf 3
sh+=P("M716 416 Q712 370 728 356 Q740 346 760 352 Q780 346 792 356 Q808 370 804 416 Z","#efe3cf")+ln("M738 356 Q760 364 782 356",w=2)+T(760,398,"米",22,"#c63a22")
sh+=P("M846 416 Q834 392 846 376 H906 Q918 392 906 416 Z","#4f6b52")+P("M906 384 L928 374 L926 382 L906 394 Z","#4f6b52",2.4)+P("M846 384 Q832 384 832 396 Q832 406 846 406","none",3.2)+R(866,366,20,10,"#4f6b52",2.4,3)+f'<circle cx="876" cy="364" r="4" fill="#e9dcc2" stroke="{INK}" stroke-width="2"/>'
sh+=R(950,370,40,46,"#b8b0a2",2.8,4)+R(996,380,40,36,"#c63a22",2.8,4)+ln("M950 384 H990 M996 392 H1036",w=2)
# chili string
sh+=ln("M1040 208 V300",c="#8a5a3c",w=2)+"".join(P(f"M{1040+(-6 if i%2 else 6)} {214+i*14} q{(-8 if i%2 else 8)} 4 {(-6 if i%2 else 6)} 14 q{(4 if i%2 else -4)} -6 {(6 if i%2 else -6)} -14 Z","#c63a22",1.8) for i in range(6))
o.append(sh)
# tatami floor
o.append(P("M0 520 H1180 V820 H0 Z","#cbbf86",0))
o.append("".join(ln(f"M0 {y} H1180",c="#b7aa70",w=1.4) for y in range(528,820,9)))
VPX,VPY=590,240
def at(x,y0,y1):
    return VPX+(x-VPX)*(y1-VPY)/(y0-VPY)
for x in (250,930):
    o.append(P(f"M{x-6} 520 L{x+6} 520 L{at(x+6,520,820):.0f} 820 L{at(x-6,520,820):.0f} 820 Z","#1d2a4a",2))
o.append(P("M0 612 H1180 V624 H0 Z","#1d2a4a",2)+"".join(f'<circle cx="{x}" cy="618" r="1.8" fill="#c9cfe0"/>' for x in range(10,1180,24)))
o.append(R(0,516,1180,8,"#5a3a28",2.4))
# light patch on floor
o.append('<path d="M430 524 L640 524 L860 820 L560 820 Z" fill="#fff6dc" opacity=".28"/>')
# zabuton for Kon
o.append(P("M780 660 L960 650 L1010 720 L800 734 Z","#2a3a63",3)+P("M800 734 L1010 720 L1010 730 L800 744 Z","#1d2a4a",3)+ln("M840 684 L940 678",c="#c63a22",w=2.2,extra=' stroke-dasharray="4 5"'))
# grandmother
kit.LIGHT=dict(lx=-1,ly=-.35,col="#ffe2a2",op=.8,k=5)
o.append(f'<g transform="translate(180 352) scale(1.45)"><g class="d2">{baachan("ob",False,ladle=True)}</g></g>')
# kon
o.append(f'<ellipse cx="912" cy="704" rx="86" ry="9" fill="{INK}" opacity=".2"/><g transform="translate(788 463) scale(1.02)"><g class="d1">{kon("kk","A",False)}</g></g>')
kit.LIGHT=None
# table
o.append('<ellipse cx="640" cy="770" rx="300" ry="28" fill="#3a2a22" opacity=".2"/>')
o.append(P("M300 660 Q300 720 600 726 Q900 720 900 660 L900 684 Q900 744 600 750 Q300 744 300 684 Z","#7a4e30",3))
o.append(ln("M360 718 V800 M840 718 V800",w=14)+ln("M360 722 V798 M840 722 V798",c="#7a4e30",w=8))
o.append(f'<ellipse cx="600" cy="660" rx="300" ry="66" fill="#a8703f" stroke="{INK}" stroke-width="3"/>')
o.append('<path d="M330 640 Q420 604 560 598 L520 640 Q420 646 330 660 Z" fill="#fff3d6" opacity=".22"/>')
o.append("".join(ln(f"M{600-r*1.6} {660+d} Q600 {660-r*.36+d} {600+r*1.6} {660+d}",c="#8a5a30",w=1.6) for r,d in ((70,-6),(110,10),(150,22),(46,30))))
o.append('<ellipse cx="470" cy="652" rx="150" ry="40" fill="#fff3d0" opacity=".26"/><path d="M300 662 Q300 690 360 704" fill="none" stroke="#ffe2a2" stroke-width="3" opacity=".8"/>')
o.append('<ellipse cx="600" cy="636" rx="230" ry="86" fill="url(#stove)"/>')
# burner + donabe
o.append(R(528,624,144,30,"#9aa0ad",3,6)+R(540,632,30,14,"#5b5648",2,3)+f'<circle cx="650" cy="639" r="6" fill="#c63a22" stroke="{INK}" stroke-width="2"/>')
o.append(P("M560 626 l6 -10 l6 10 Z M594 626 l6 -12 l6 12 Z M628 626 l6 -10 l6 10 Z","#4a78b8",1.6))
o.append(P("M560 626 l6 -10 l6 10 Z M594 626 l6 -12 l6 12 Z M628 626 l6 -10 l6 10 Z","#ffb347",0,' opacity=".45" transform="translate(0 -3) scale(1 1)"'))
o.append(P("M526 590 Q522 628 600 630 Q678 628 674 590 Z","#3e2f2a",3)+P("M530 600 Q600 614 670 600 L668 608 Q600 622 532 608 Z","#e9dcc2",0)+"".join(f'<circle cx="{540+i*13}" cy="{618-abs(i-5)*1.2}" r="1.5" fill="#e9dcc2"/>' for i in range(11)))
o.append(P("M540 618 Q600 632 660 618 Q640 628 600 629 Q560 628 540 618 Z","#ff9a3a",0,' opacity=".55"'))
o.append(P("M514 592 Q514 586 522 586 H678 Q686 586 686 592 Q686 598 678 598 H522 Q514 598 514 592 Z","#3e2f2a",2.8))
o.append(P("M530 588 Q540 540 600 536 Q660 540 670 588 Z","#e9dcc2")+P("M640 548 Q666 560 670 588 H648 Q646 566 640 548 Z","#cbbd9f",0)+P("M530 588 Q540 540 600 536 Q660 540 670 588 Z","none"))
o.append(P("M533 584 Q542 546 590 538 Q552 552 542 584 Z","#fff6dc",0,' opacity=".8"'))
o.append(f'<ellipse cx="600" cy="534" rx="12" ry="7" fill="#3e2f2a" stroke="{INK}" stroke-width="2.6"/><circle cx="628" cy="556" r="3" fill="{INK}"/>')
o.append("".join(f'<path class="st {c}" d="M{x} 520 q-12 -16 0 -32 q12 -16 0 -32 q-8 -10 0 -22" fill="none" stroke="#fffaf0" stroke-width="7" stroke-linecap="round" opacity=".95"/>' for x,c in ((580,""),(610,"st2"),(640,"st3"))))
# bowls on table
def bowl(cx,cy,fill,inner):
    return P(f"M{cx-30} {cy} Q{cx-28} {cy+26} {cx} {cy+28} Q{cx+28} {cy+26} {cx+30} {cy} Z",fill)+f'<ellipse cx="{cx}" cy="{cy}" rx="30" ry="7" fill="{inner}" stroke="{INK}" stroke-width="2.6"/>'+ln(f"M{cx-26} {cy+8} Q{cx} {cy+14} {cx+26} {cy+8}",c="#2a3a63",w=2.2)
o.append(bowl(440,670,"#fffaf0","#fbf7ef")+"".join(f'<ellipse cx="{430+i*8}" cy="{669+(i%2)*2}" rx="3" ry="2" fill="#fff" stroke="#cfc6b6" stroke-width="1"/>' for i in range(4)))
o.append(bowl(768,666,"#fffaf0","#fbf7ef")+"".join(f'<ellipse cx="{758+i*8}" cy="{665+(i%2)*2}" rx="3" ry="2" fill="#fff" stroke="#cfc6b6" stroke-width="1"/>' for i in range(4)))
o.append(R(800,692,12,6,"#c63a22",1.8,2)+ln("M790 700 L860 686 M792 706 L862 692",w=5)+ln("M790 700 L860 686 M792 706 L862 692",c="#c9a46e",w=2.6))
# pickles plate
o.append(f'<ellipse cx="600" cy="694" rx="44" ry="11" fill="#2a3a63" stroke="{INK}" stroke-width="2.6"/>'+"".join(f'<ellipse cx="{582+i*12}" cy="{690+(i%2)*3}" rx="7" ry="5" fill="#f0cf4a" stroke="{INK}" stroke-width="1.8"/>' for i in range(4)))
# recipe card
o.append(f'<g transform="rotate(-8 400 712)">{R(352,690,96,56,"#fffaf0",2.6,3)}{T(400,712,"寄せ鍋",15)}{ln("M364 724 H436 M364 734 H420",c="#9a917f",w=2)}<text x="400" y="700" text-anchor="middle" font-family="Zen Kaku Gothic New, sans-serif" font-size="7" fill="#5b5648">よせなべ</text></g>')
o.append('<g fill="#1d2a4a"><path d="M700 56 H1146 V520 L1146 300 Q1000 120 700 56 Z" opacity=".07"/><path d="M900 56 H1146 V260 Q1060 120 900 56 Z" opacity=".07"/><path d="M1146 520 V790 H860 Q1040 700 1146 520 Z" opacity=".1"/><path d="M34 790 V650 Q90 740 220 790 Z" opacity=".08"/></g>')
# foreground frame
o.append(R(0,790,1180,30,"#5a3a28",3)+grain(10,1170,798,"#7a4e30",2,8))
o.append(R(0,0,34,820,"#5a3a28",3)+R(1146,0,34,820,"#5a3a28",3))
o.append(R(0,0,1180,56,"#5a3a28",3)+grain(40,1140,16,"#7a4e30",3,12))
# mikan basket
o.append(P("M1020 820 Q1010 770 1040 760 H1150 Q1180 770 1170 820 Z","#c9a46e",3)+"".join(ln(f"M{x} 762 Q{x-4} 790 {x} 820",c="#a57a48",w=1.8) for x in range(1050,1160,14)))
for x,y in ((1060,752),(1090,746),(1122,752),(1150,756),(1076,730),(1108,728)):
    o.append(f'<circle cx="{x}" cy="{y}" r="17" fill="#f0902a" stroke="{INK}" stroke-width="2.6"/><circle cx="{x-5}" cy="{y-5}" r="4" fill="#f7b45a"/><circle cx="{x}" cy="{y-16}" r="2.4" fill="#4f7556"/>')
svg=f'<svg role="img" aria-label="La cuisine de la grand-mère : fenêtre ouverte sur les toits et un plaqueminier, étagères de pots étiquetés, louche et passoire suspendues, calendrier avec cinq jours tamponnés, la tanuki grand-mère louche à la main et Kon sur son coussin autour d\'une marmite fumante" width="1180" height="820" viewBox="0 0 1180 820" style="position: absolute; inset: 0; display: block">{"".join(o)}</svg>'
body=f'''<div style="width: 1180px; height: 820px; position: relative; overflow: hidden; background: #efe3cf; color: #1b1b1f; font-family: 'Zen Kaku Gothic New', sans-serif">
{svg}
<div style="position: absolute; top: 76px; right: 52px; background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 6px; box-shadow: 5px 5px 0 #0f1830; padding: 14px 8px; writing-mode: vertical-rl; font-family: 'Shippori Mincho', serif; font-size: 24px; font-weight: 800; letter-spacing: 0.1em">おばあちゃんの台所</div>
<div style="position: absolute; left: 56px; top: 74px; max-width: 300px; background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 12px; box-shadow: 5px 5px 0 #0f1830; padding: 12px 16px; display: flex; flex-direction: column; gap: 2px">
<span style="font-weight: 900; font-size: 16px">Le week-end, une recette</span>
<span style="font-size: 13px; color: #3f3b30; line-height: 1.45">La marmite fume tant que la recette n'est pas finie. Au mur, la semaine : 5 jours sur 7, c'est gagné.</span>
</div>
</div>'''
open(os.path.join(BOARDS, 'Cuisine.dc.html'),'w').write(page("Scène : la cuisine de la grand-mère",body))
