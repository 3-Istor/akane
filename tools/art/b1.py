import os
BOARDS = os.environ.get('AKANE_BOARDS', '/tmp/akane-boards')
os.makedirs(BOARDS, exist_ok=True)
import kit
from kit import *
from page import page, grain, grain_overlay
kit.LIGHT=dict(lx=-.7,ly=-.7,col='#fff8ea',op=.38,k=4)
kit.SHDX=8
cards=[("A","Le gardien d'Inari",[("Proportions","tête 45 %, corps trapu, pattes chaussées de brun"),("Visage","joues en pointes de fourrure, yeux en amande vifs"),("Queue","enroulée contre le corps, bout blanc")]),
("B","Le petit rond",[("Proportions","tête 55 %, très rond, plus enfantin"),("Visage","grands yeux ronds, double reflet"),("Queue","plume géante dressée derrière lui")]),
("C","Le messager",[("Proportions","oreilles hautes, visage en V, plus élancé"),("Visage","traits rouges des masques de renard d'Inari"),("Queue","levée en S, bavoir rouge des statues")])]
def stage(v,i):
    clouds=ln("M40 120 q12 -12 24 0 q10 -9 20 0 h24",c="#2c3c66",w=4)+ln("M262 82 q10 -10 20 0 q8 -7 16 0 h18",c="#2c3c66",w=4)
    seig="".join(f'<path d="M{x-18} 400 a18 18 0 0 1 36 0" fill="none" stroke="#3a4b7a" stroke-width="3"/>' for x in range(0,360,36))
    return f'''<svg role="img" aria-label="Kon, variante {v}" width="100%" height="390" viewBox="0 0 340 390" preserveAspectRatio="xMidYMax meet" style="display: block; background: #1d2a4a">
<circle cx="170" cy="196" r="134" fill="#f3ead8"/><circle cx="170" cy="196" r="146" fill="none" stroke="#2c3c66" stroke-width="3"/>{clouds}
<rect x="0" y="338" width="340" height="54" fill="#2a3a63"/>{seig}<path d="M0 338 H340" stroke="#0f1830" stroke-width="3"/>
<g class="d{i}" transform="translate(48 88) scale(1.21)">{kon("k"+v,v)}</g></svg>'''
def thumbs(v):
    return (f'<svg role="img" aria-label="Kon {v} à 48 pixels" width="40" height="48" viewBox="0 0 200 240" style="background: #f3ead8; border-radius: 6px">{kon("s"+v,v,False)}</svg>'
            f'<svg role="img" aria-label="Silhouette de Kon {v} à 48 pixels" class="sil" width="40" height="48" viewBox="0 0 200 240">{kon("t"+v,v,False)}</svg>'
            f'<svg aria-hidden="true" width="24" height="29" viewBox="0 0 200 240" style="background: #f3ead8; border-radius: 4px">{kon("u"+v,v,False)}</svg>')
html=''
for i,(v,name,rows) in enumerate(cards):
    lis="".join(f'<li style="display: flex; gap: 8px"><span style="font-weight: 700; flex-shrink: 0; width: 98px">{a}</span><span style="color: #3f3b30">{b}</span></li>' for a,b in rows)
    html+=f'''<div style="background: #fffaf0; border: 2.5px solid #0f1830; border-radius: 18px; box-shadow: 6px 6px 0 #0f1830; overflow: hidden; display: flex; flex-direction: column; min-width: 0">
{stage(v,i)}
<div style="padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 12px; border-top: 2.5px solid #0f1830">
<div style="display: flex; align-items: center; gap: 12px"><span style="width: 36px; height: 36px; flex-shrink: 0; background: #c63a22; color: #fffaf0; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-family: 'Shippori Mincho', serif; font-size: 22px; font-weight: 800; transform: rotate(-4deg)">{v}</span><span style="font-family: 'Shippori Mincho', serif; font-size: 23px; font-weight: 800">{name}</span></div>
<ul style="margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; font-size: 14px; line-height: 1.4">{lis}</ul>
<div style="display: flex; align-items: flex-end; gap: 10px; padding-top: 10px; border-top: 1.5px dashed #c9bda3"><span style="font-size: 13px; color: #5b5648; margin-right: auto">Lisible en icône</span>{thumbs(v)}</div>
</div></div>'''
body=f'''<div style="position: relative; z-index: 0; width: 1180px; height: 820px; box-sizing: border-box; background: #f3ead8; color: #1b1b1f; font-family: 'Zen Kaku Gothic New', sans-serif; padding: 30px 40px 36px; display: flex; flex-direction: column; gap: 20px">
{grain_overlay(1180,820)}
<div style="display: flex; align-items: baseline; gap: 18px">
<span style="font-family: 'Shippori Mincho', serif; font-size: 34px; font-weight: 800">コン、三つの案</span>
<span style="font-size: 16px; color: #4a4638">Trois pistes pour Kon : même palette, même trait, des choix différents de proportions, de visage et de queue.</span>
</div>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 26px; flex-grow: 1; min-height: 0">
{html}
</div>
</div>'''
open(os.path.join(BOARDS, 'KonVariantes.dc.html'),'w').write(page("Kon : trois variantes",body))
