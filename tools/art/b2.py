import os
BOARDS = os.environ.get('AKANE_BOARDS', '/tmp/akane-boards')
os.makedirs(BOARDS, exist_ok=True)
import kit
from kit import *
from page import page, grain, grain_overlay
kit.LIGHT=dict(lx=-.7,ly=-.7,col='#fff8ea',op=.38,k=4)
kit.SHDX=8
cast=[("コン","Kon","Renard d'Inari, la mascotte","Marque vermillon discrète au front, pattes brunes, bout de queue blanc. Il ne parle pas : « コン ! ».",lambda p,s=True:kon(p,"A",s)),
("ケン","Ken","Shiba inu, étudiant","Bandeau 必勝, « victoire assurée ». Les taches crème du shiba lui font des sourcils.",ken),
("ユキ","Yuki","Lapine blanche, son amie","Bol de matcha, foulard vert thé, épingle en flocon : 雪 veut dire neige.",yuki),
("おばあちゃん","Obaachan","Tanuki, la grand-mère","Tablier kappōgi, spatule à riz en poche, lunettes rondes, chignon et épingle rouge.",baachan),
("源さん","Gen-san","Hibou, lanternier d'Edo","Tenugui indigo à pois, lanterne marquée 源, paupières lourdes de vieux maître.",gen)]
# floor planks
planks=""
for i,y in enumerate((412,432,454)):
    planks+=f'<path d="M0 {y} H1100" stroke="#0f1830" stroke-width="2.5"/>'
for y,off in ((412,0),(432,90),(454,40)):
    for x in range(off,1100,230):
        planks+=f'<path d="M{x} {y} V{y+ (20 if y<432 else 22 if y<454 else 40)}" stroke="#0f1830" stroke-width="2"/>'
        planks+=f'<path d="M{x+30} {y+8} q40 -5 80 0 M{x+60} {y+14} q30 -4 60 0" stroke="#8a5f3c" stroke-width="1.6" fill="none"/>'
chars=""
for i,(jp,ro,role,det,fn) in enumerate(cast):
    x=0+i*212
    chars+=f'<g transform="translate({x} 136) scale(1.2)"><g class="d{i}">{fn("c"+str(i))}</g></g>'
stage=f'''<svg role="img" aria-label="Les cinq personnages côte à côte, à la même échelle : Kon, Ken, Yuki, la grand-mère tanuki et Gen-san" width="1100" height="480" viewBox="0 0 1100 480" style="display: block">
<defs>{grain("gs")}</defs><rect width="1100" height="480" fill="#e9dcc2"/><rect width="1100" height="412" fill="url(#gs)" opacity=".25"/>
<circle cx="170" cy="230" r="160" fill="#f3c9a4"/><circle cx="170" cy="230" r="178" fill="none" stroke="#e7b68f" stroke-width="3"/>
<g fill="none" stroke="#d6c6a6" stroke-width="3">{"".join(f'<path d="M{x} 412 a26 26 0 0 1 52 0 M{x+8} 412 a18 18 0 0 1 36 0 M{x+16} 412 a10 10 0 0 1 20 0"/>' for x in range(0,1100,52))}</g>
<path d="M640 70 q14 -14 28 0 q12 -10 24 0 h40 M820 120 q10 -10 20 0 q9 -8 18 0 h26" fill="none" stroke="#d6c6a6" stroke-width="4" stroke-linecap="round"/>
<rect x="0" y="412" width="1100" height="68" fill="#b98457"/><rect x="0" y="412" width="1100" height="8" fill="#a37045"/>{planks}
{chars}
</svg>'''
plates=""
for i,(jp,ro,role,det,fn) in enumerate(cast):
    plates+=f'''<div style="display: flex; flex-direction: column; gap: 6px; min-width: 0; padding: 14px 14px 16px; background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 14px; box-shadow: 4px 4px 0 #0f1830">
<div style="display: flex; align-items: center; gap: 10px"><svg aria-hidden="true" width="40" height="48" viewBox="0 0 200 240" style="flex-shrink: 0; background: #f3ead8; border-radius: 8px">{fn("i"+str(i),False)}</svg>
<div style="display: flex; flex-direction: column; min-width: 0"><span style="font-family: 'Shippori Mincho', serif; font-size: 20px; font-weight: 800; line-height: 1.15; white-space: nowrap">{jp}</span><span style="font-size: 13px; color: #5b5648">{ro}</span></div></div>
<span style="font-size: 14px; font-weight: 700">{role}</span>
<span style="font-size: 13px; color: #3f3b30; line-height: 1.45">{det}</span></div>'''
body=f'''<div style="position: relative; z-index: 0; width: 1180px; height: 820px; box-sizing: border-box; background: #f3ead8; color: #1b1b1f; font-family: 'Zen Kaku Gothic New', sans-serif; padding: 30px 40px 36px; display: flex; flex-direction: column; gap: 18px">
{grain_overlay(1180,820)}
<div style="display: flex; align-items: baseline; gap: 18px">
<span style="font-family: 'Shippori Mincho', serif; font-size: 34px; font-weight: 800">仲間たち</span>
<span style="font-size: 16px; color: #4a4638">La distribution au même trait : une grille de proportions, cinq silhouettes qu'on reconnaît de loin.</span>
</div>
<div style="border: 2.5px solid #0f1830; border-radius: 18px; box-shadow: 6px 6px 0 #0f1830; overflow: hidden; flex-shrink: 0">{stage}</div>
<div style="display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 16px">{plates}</div>
</div>'''
open(os.path.join(BOARDS, 'Distribution.dc.html'),'w').write(page("La distribution d'Akane",body))
