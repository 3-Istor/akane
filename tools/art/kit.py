import re
INK="#0f1830"
SW=3.5
def mirror(d,W=200):
    toks=re.findall(r'[A-Za-z]|-?\d*\.?\d+',d)
    out=[];cmd=None;i=0;idx=0
    for t in toks:
        if re.match(r'[A-Za-z]',t):
            cmd=t;idx=0;out.append(t);continue
        v=float(t)
        U=cmd.upper()
        if U in 'MLCQST':
            if idx%2==0: v=(W-v) if cmd.isupper() else -v
        elif U=='H': v=(W-v) if cmd.isupper() else -v
        out.append(('%g'%v));idx+=1
    return ' '.join(out)
def shift(d,dx,dy):
    toks=re.findall(r'[A-Za-z]|-?\d*\.?\d+',d)
    out=[];cmd=None;idx=0
    for t in toks:
        if re.match(r'[A-Za-z]',t):
            cmd=t;idx=0;out.append(t);continue
        v=float(t);U=cmd.upper()
        if cmd.isupper():
            if U in 'MLCQST': v+= dx if idx%2==0 else dy
            elif U=='H': v+=dx
            elif U=='V': v+=dy
        out.append('%g'%v);idx+=1
    return ' '.join(out)
LIGHT=None   # dict(lx,ly,col,op,k)
POSE={}
def bbox(d):
    toks=re.findall(r'[A-Za-z]|-?\d*\.?\d+',d);xs=[];ys=[];cmd=None;idx=0
    for t in toks:
        if re.match(r'[A-Za-z]',t): cmd=t;idx=0;continue
        v=float(t)
        if cmd.isupper():
            U=cmd.upper()
            if U in 'MLCQST': (xs if idx%2==0 else ys).append(v)
            elif U=='H': xs.append(v)
            elif U=='V': ys.append(v)
        idx+=1
    return min(xs),min(ys),max(xs),max(ys)
def clamp_inner(inner,b,m=6):
    x0,y0,x1,y1=b[0]-m,b[1]-m,b[2]+m,b[3]+m
    cx=lambda v:max(x0,min(x1,v)); cy=lambda v:max(y0,min(y1,v))
    def prect(mm):
        a=mm.group(0)
        g=lambda n:float(re.search(' '+n+r'="([-\d.]+)"',a).group(1))
        try: X,Y,W,H=g("x"),g("y"),g("width"),g("height")
        except Exception: return a
        nx,ny=cx(X),cy(Y); nw=cx(X+W)-nx; nh=cy(Y+H)-ny
        a=re.sub(r' x="[-\d.]+"',f' x="{nx:g}"',a,1); a=re.sub(r' y="[-\d.]+"',f' y="{ny:g}"',a,1)
        a=re.sub(r' width="[-\d.]+"',f' width="{max(nw,0):g}"',a,1); a=re.sub(r' height="[-\d.]+"',f' height="{max(nh,0):g}"',a,1)
        return a
    inner=re.sub(r'<rect [^>]*>',prect,inner)
    def ppath(mm):
        d=mm.group(1)
        if re.search(r'[a-zCQSTA]',d): return mm.group(0)
        toks=re.findall(r'[A-Za-z]|-?\d*\.?\d+',d);out=[];cmd=None;idx=0
        for t in toks:
            if re.match(r'[A-Za-z]',t): cmd=t;idx=0;out.append(t);continue
            v=float(t)
            if cmd in 'ML': v=cx(v) if idx%2==0 else cy(v)
            elif cmd=='H': v=cx(v)
            elif cmd=='V': v=cy(v)
            out.append('%g'%v);idx+=1
        return f'<path d="{" ".join(out)}"'
    return re.sub(r'<path d="([^"]*)"',ppath,inner)
def rim(d):
    if not LIGHT: return ""
    L=LIGHT; k=L.get("k",4.5); x0,y0,x1,y1=bbox(d); m=k+3
    return f'<path d="M{x0-m:g} {y0-m:g} H{x1+m:g} V{y1+m:g} H{x0-m:g} Z {shift(d,-L["lx"]*k,-L["ly"]*k)}" fill-rule="evenodd" fill="{L["col"]}" opacity="{L["op"]}"/>'
def part(p,n,d,fill,inner="",sw=SW,sd=None):
    s=f'<path d="{d}" fill="{fill}"/>'
    if LIGHT and n not in ("pocket","pocket2"): inner=inner+rim(d)
    if inner:
        inner=clamp_inner(inner,bbox(d))
        cid=f"{p}-{n}"
        s+=f'<clipPath id="{cid}"><path d="{d}"/></clipPath><g clip-path="url(#{cid})">{inner}</g>'
    s+=f'<path d="{sd or d}" fill="none" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'
    return s
def openleg(p,n,d,fill,inner):
    o=d.rstrip(" Z")
    return part(p,n,o+" Z",fill,inner,sd=o)
def eye(cx,cy,rx,ry,col="#1a1426"):
    return (f'<g class="bl"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}"/>'
            f'<circle cx="{cx-rx*.32:.1f}" cy="{cy-ry*.36:.1f}" r="{rx*.42:.1f}" fill="#fff"/>'
            f'<circle cx="{cx+rx*.36:.1f}" cy="{cy+ry*.42:.1f}" r="{rx*.17:.1f}" fill="#fff"/></g>')
def ln(d,c=INK,w=3,extra=""):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{extra}/>'
SHDX=0
def shadow(cx=100,cy=232,rx=68,ry=7):
    return f'<ellipse cx="{cx+SHDX}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{INK}" opacity=".16"/>'

# ---------------- KON ----------------
KO=dict(O="#e2632f",OS="#b84a24",C="#fff4e2",CS="#ecd5b5",D="#3a2219",IE="#8e3a22",B="#f2937a")
def kon_ears(p,ear,inner_ear,tip,tuft,k):
    out=""
    for side,(e,ie,tp,tf) in (("l",(ear,inner_ear,tip,tuft)),("r",tuple(mirror(x) for x in (ear,inner_ear,tip,tuft)))):
        inn=f'<path d="{tp}" fill="{k["D"]}"/><path d="{ie}" fill="{k["IE"]}"/><path d="{tf}" fill="{k["C"]}"/>'
        if side=="r": inn=f'<path d="M100 0 H200 V120 H100 Z" fill="{k["OS"]}" opacity=".35"/>'+inn
        g=part(p,"ear"+side,e,k["O"],inn)
        out+= (f'<g class="ea" style="transform-origin:30% 100%">{g}</g>' if side=="r" else g)
    return out
def kon_face(p,head,cream,extra_shade,eyes,eyerx,eyery,nose_y,k,lid=True,kuma=False,brow=True,mark_y=64,blush_y=118,blush_dx=32,statue=False):
    k=k
    inn=(f'<path d="{cream}" fill="{k["C"]}"/>'
         f'<path d="{extra_shade}" fill="{k["OS"]}"/>'
         f'<ellipse cx="100" cy="{nose_y+30}" rx="52" ry="14" fill="{k["CS"]}"/>'
         f'<path d="M100 {mark_y-8} C104 {mark_y-3} 106 {mark_y} 104 {mark_y+4} C103 {mark_y+6} 101 {mark_y+7} 100 {mark_y+7} C99 {mark_y+7} 97 {mark_y+6} 96 {mark_y+4} C94 {mark_y} 96 {mark_y-3} 100 {mark_y-8} Z" fill="#c63a22"/>'
         f'<circle cx="100" cy="{mark_y-12}" r="1.6" fill="#c63a22"/>')
    s=part(p,"head",head,k["O"],inn)
    (lx,ly),(rx_,ry_)=eyes
    if statue:
        s+=ln(f"M{lx-8} {ly} Q{lx} {ly+5} {lx+8} {ly-2}",w=3)+ln(f"M{rx_+8} {ly} Q{rx_} {ly+5} {rx_-8} {ly-2}",w=3)
        lid=False;brow=False
    else:
        s+=f'<ellipse cx="{100-blush_dx}" cy="{blush_y}" rx="8" ry="4.2" fill="{k["B"]}" opacity=".75"/><ellipse cx="{100+blush_dx}" cy="{blush_y}" rx="8" ry="4.2" fill="{k["B"]}" opacity=".75"/>'
        em=POSE.get("eyes","open")
        if em=="open": s+=eye(lx,ly,eyerx,eyery)+eye(rx_,ry_,eyerx,eyery)
        elif em=="happy":
            s+=ln(f"M{lx-8} {ly+3} Q{lx} {ly-9} {lx+8} {ly+3}",w=3.8)+ln(f"M{rx_-8} {ly+3} Q{rx_} {ly-9} {rx_+8} {ly+3}",w=3.8); lid=False
        elif em=="calm":
            s+=ln(f"M{lx-8} {ly} Q{lx} {ly+7} {lx+8} {ly}",w=3.6)+ln(f"M{rx_-8} {ly} Q{rx_} {ly+7} {rx_+8} {ly}",w=3.6); lid=False
        elif em=="look":
            s+=eye(lx+2,ly-1,eyerx,eyery)+eye(rx_+2,ry_-1,eyerx,eyery)
    if lid:
        for cx,sg in ((lx,-1),(rx_,1)):
            s+=ln(f"M{cx-eyerx-1.5} {ly-eyery*.35} Q{cx} {ly-eyery-4} {cx+eyerx+1.5} {ly-eyery*.45}",w=3)
            ox=cx+sg*(eyerx+1.5)
            s+=ln(f"M{ox} {ly-eyery*.4} l{sg*3.5} -3",w=2.6)
    if kuma:
        for cx,sg in ((lx,-1),(rx_,1)):
            ox=cx+sg*(eyerx+3)
            s+=f'<path d="M{ox-sg*1} {ly-3} C{ox+sg*5} {ly-6} {ox+sg*9} {ly-11} {ox+sg*11} {ly-17} C{ox+sg*7} {ly-13} {ox+sg*3} {ly-9} {ox-sg*1} {ly-3} Z" fill="#c63a22" stroke="#c63a22" stroke-width="1.5" stroke-linejoin="round"/>'
    if brow and POSE.get("brow")=="up":
        s+=ln(f"M{lx-8} {ly-eyery-9} Q{lx-1} {ly-eyery-17} {lx+7} {ly-eyery-13}",c=k["D"],w=3.2)
        s+=ln(f"M{rx_+8} {ly-eyery-10} Q{rx_} {ly-eyery-14} {rx_-7} {ly-eyery-11}",c=k["D"],w=3.2)
    elif brow:
        s+=ln(f"M{lx-7} {ly-eyery-9} Q{lx} {ly-eyery-13} {lx+7} {ly-eyery-10}",c=k["D"],w=3.2)
        s+=ln(f"M{rx_+7} {ly-eyery-9} Q{rx_} {ly-eyery-13} {rx_-7} {ly-eyery-10}",c=k["D"],w=3.2)
    n=nose_y
    s+=f'<path d="M93.5 {n} Q100 {n-3.5} 106.5 {n} Q104.5 {n+6} 100 {n+7} Q95.5 {n+6} 93.5 {n} Z" fill="{INK}"/><ellipse cx="97.5" cy="{n}" rx="2" ry="1" fill="#fff" opacity=".8"/>'
    if POSE.get("mouth")=="open":
        s+=ln(f"M100 {n+7} V{n+9}",w=2.5)+f'<path d="M91 {n+9} Q100 {n+24} 109 {n+9} Q100 {n+13} 91 {n+9} Z" fill="#9c3426" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/><path d="M95 {n+15} Q100 {n+21} 105 {n+15} Q100 {n+17} 95 {n+15} Z" fill="#ef8a7a"/>'
    else:
        s+=ln(f"M100 {n+7} V{n+10} M93 {n+10} Q96.5 {n+14} 100 {n+10} Q103.5 {n+14} 107 {n+10}",w=2.5)
    for dx,dy in ((-14,2),(-17,6),(-12,7)):
        s+=f'<circle cx="{100+dx}" cy="{n+dy}" r="1.1" fill="{k["D"]}" opacity=".55"/><circle cx="{100-dx}" cy="{n+dy}" r="1.1" fill="{k["D"]}" opacity=".55"/>'
    return s
def kon_body(p,body,chest,leg,haunch,k,bib=None,sock_y=221):
    sh=(f'<path d="M118 150 C142 170 148 210 138 244 H210 V140 Z" fill="{k["OS"]}"/>'
        f'<ellipse cx="100" cy="146" rx="40" ry="13" fill="{k["OS"]}"/>'
        f'<path d="{chest}" fill="{k["C"]}"/>'
        f'<path d="M110 160 C122 176 118 196 106 206 L104 198 C112 186 114 172 110 160 Z" fill="{k["CS"]}"/>'
        f'<ellipse cx="100" cy="146" rx="28" ry="9" fill="{k["CS"]}"/>')
    s=part(p,"hl",haunch,k["O"])
    s+=part(p,"hr",mirror(haunch),k["O"],f'<rect x="100" y="150" width="100" height="100" fill="{k["OS"]}" opacity=".7"/>')
    s+=part(p,"body",body,k["O"],sh)
    if bib: s+=bib
    if POSE.get("paws",True): s+=paws(p,leg,k["O"],k["OS"],k["D"],sock_y)
    else:
        for c in (74,126): s+=f'<ellipse cx="{c}" cy="229" rx="15" ry="6.5" fill="{k["D"]}" stroke="{INK}" stroke-width="3"/>'
    return s
def paws(p,leg,O,OS,D,sy):
    o=leg.rstrip(" Z")
    out=f'<path d="{o} Z" fill="{O}"/><path d="{mirror(o)} Z" fill="{O}"/>'
    out+=f'<path d="{mirror(o)} Z" fill="{OS}" opacity=".45"/>'
    out+=ln("M100 213 V226",c=OS,w=2.6)
    xs=[float(v) for v in o.split("V")[0].replace("M"," ").replace("C"," ").split()[0::2]]
    x0=min(xs); x1=max(xs)
    cx=(x0+x1)/2; rx=(x1-x0)/2+1.5
    out+=ln(f"M{x0+.5} {sy-16} Q{x0-1} {sy-6} {x0} {sy-2}",c=OS,w=2.6)+ln(f"M{200-x0-.5} {sy-16} Q{200-x0+1} {sy-6} {200-x0} {sy-2}",c=OS,w=2.6)
    for c in (cx,200-cx):
        out+=f'<path d="M{c-rx} 233 C{c-rx-1} {sy-8} {c+rx+1} {sy-8} {c+rx} 233 Z" fill="{D}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
        out+=ln(f"M{c-3} 232 v-4 M{c+3} 232 v-4",c="#8a6a58" if D!="#fbefd9" else "#c9b08e",w=1.8)
    return out
def kon_tail(p,d,tipregion,k,tufts=""):
    inn=(f'<path d="M100 250 H215 V188 C190 216 146 224 108 208 Z" fill="{k["OS"]}"/>'
         f'<path d="{tipregion}" fill="{k["C"]}"/>')
    return f'<g class="tl" style="transform-origin:8% 92%">{part(p,"tail",d,k["O"],inn)}{tufts}</g>'

def kon(p,variant="A",shadow_on=True,k=KO,statue=False,pose=None):
    global POSE
    POSE=pose or {}
    r=_kon(p,variant,shadow_on,k,statue)
    POSE={}
    return r
def _kon(p,variant,shadow_on,k,statue):
    if variant=="A":
        tail=kon_tail(p,"M112 226 C140 234 178 220 186 186 C194 152 178 118 160 100 C150 92 140 96 144 106 C152 126 154 150 140 168 C130 180 118 186 108 190 Z",
                      "M120 40 H210 V136 C192 124 170 122 148 130 Z",k,
                      ln("M168 152 q7 5 8 13 M160 178 q7 3 10 10",c=k["OS"],w=2.4))
        body=kon_body(p,"M56 230 C50 200 54 160 74 138 C88 126 112 126 126 138 C146 160 150 200 144 230 Z",
                      "M72 132 C88 142 112 142 128 132 C134 162 126 194 112 206 L106 200 L100 208 L94 200 L88 206 C74 194 66 162 72 132 Z",
                      "M79 190 C79 208 78 220 78 230 C84 235 92 235 96 230 C96 220 96 206 97 192",
                      "M50 230 C42 212 52 188 74 190 C88 192 92 214 88 230 Z",k)
        ears=kon_ears(p,"M58 76 C52 54 50 32 54 12 C70 22 84 36 92 54 Z","M64 66 C60 50 60 36 60 26 C70 34 80 44 86 56 Z",
                      "M30 -10 H100 V30 C80 28 60 32 30 42 Z","M64 64 C66 56 70 52 76 51 C73 57 71 61 64 64 Z",k)
        head="M92 47 L97 40 L101 46 C126 46 144 60 150 80 L166 96 L150 100 L160 112 L140 114 C130 130 116 138 100 138 C84 138 70 130 60 114 L40 112 L50 100 L34 96 L50 80 C56 60 72 47 92 47 Z"
        face=kon_face(p,head,"M10 97 C40 97 64 101 80 112 C88 118 94 116 100 107 C106 116 112 118 120 112 C136 101 160 97 190 97 V160 H10 Z",
                      "M138 54 C150 66 156 82 152 97 L200 97 V40 Z",((80,100),(120,100)),7.5,9.5,120,k)
    elif variant=="B":
        tail=kon_tail(p,"M118 228 C160 236 198 206 194 160 C190 118 164 84 136 88 C126 90 128 100 136 104 C156 116 162 146 148 168 C138 184 124 192 110 196 Z",
                      "M110 0 H215 V130 C192 112 168 108 144 118 Z",k,
                      ln("M176 150 q6 6 6 14 M168 184 q6 3 8 9",c=k["OS"],w=2.4))
        body=kon_body(p,"M68 232 C60 204 68 150 100 142 C132 150 140 204 132 232 Z",
                      "M82 148 C94 156 106 156 118 148 C122 172 114 194 106 202 L100 196 L94 202 C86 194 78 172 82 148 Z",
                      "M81 200 C81 214 80 224 80 231 C86 235 92 235 96 231 V202",
                      "M56 231 C50 216 58 198 76 200 C88 202 90 218 88 231 Z",k,sock_y=220)
        ears=kon_ears(p,"M46 80 C40 60 42 38 50 22 C66 30 80 42 88 50 Z","M54 68 C50 54 52 42 55 34 C64 40 72 46 78 52 Z",
                      "M30 -10 H100 V36 C80 32 60 36 30 46 Z","M56 66 C58 58 62 54 68 54 C64 60 62 64 56 66 Z",k)
        head="M100 40 C140 40 164 64 164 96 C164 104 162 110 170 116 C160 118 156 122 152 128 C142 144 122 152 100 152 C78 152 58 144 48 128 C44 122 40 118 30 116 C38 110 36 104 36 96 C36 64 60 40 100 40 Z"
        face=kon_face(p,head,"M10 106 C40 100 64 104 80 118 C88 124 94 122 100 112 C106 122 112 124 120 118 C136 104 160 100 190 106 V170 H10 Z",
                      "M140 48 C158 62 166 82 164 100 L200 100 V30 Z",((76,104),(124,104)),10,11.5,124,k,mark_y=60,blush_y=126,blush_dx=38)
    else:
        tail=kon_tail(p,"M120 226 C152 228 176 206 172 178 C170 160 178 142 194 132 C190 116 168 110 156 122 C142 136 148 160 142 178 C136 194 122 200 108 204 Z",
                      "M140 60 H215 V146 C192 136 172 132 150 140 Z",k,
                      ln("M160 172 q6 4 6 12",c=k["OS"],w=2.4))
        bib=(f'<path d="M70 148 Q100 164 130 148 L122 182 Q100 194 78 182 Z" fill="#c63a22" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
             +ln("M76 156 Q100 170 124 156",c="#f3ead8",w=1.8,extra=' stroke-dasharray="3 4"')
             +f'<path d="M100 168 C104 173 105 176 103 179 C102 181 101 181 100 181 C99 181 98 181 97 179 C95 176 96 173 100 168 Z" fill="#f3ead8"/>')
        body=kon_body(p,"M62 230 C56 204 60 160 80 140 C92 130 108 130 120 140 C140 160 144 204 138 230 Z",
                      "M80 140 C92 150 108 150 120 140 C124 170 114 196 106 204 L100 198 L94 204 C86 196 76 170 80 140 Z",
                      "M81 192 C81 208 80 220 80 230 C86 235 93 235 97 230 C97 220 97 208 98 194",
                      "M56 230 C50 214 58 194 76 196 C88 198 92 216 88 230 Z",k,bib=bib)
        ears=kon_ears(p,"M60 80 C55 54 54 28 58 4 C74 16 88 34 94 56 Z","M66 70 C62 52 62 34 63 18 C72 28 80 40 86 56 Z",
                      "M40 -10 H100 V24 C80 22 60 26 40 34 Z","M66 68 C68 60 72 56 78 55 C75 61 73 65 66 68 Z",k)
        head="M100 50 C124 50 140 62 146 80 L162 92 L148 98 C142 116 122 138 100 146 C78 138 58 116 52 98 L38 92 L54 80 C60 62 76 50 100 50 Z"
        face=kon_face(p,head,"M10 96 C36 94 56 98 72 108 C84 116 92 112 100 98 C108 112 116 116 128 108 C144 98 164 94 190 96 V160 H10 Z",
                      "M136 56 C148 70 152 86 148 98 L200 98 V40 Z",((81,101),(119,101)),6.5,8,126,k,kuma=not statue,mark_y=68,blush_y=118,blush_dx=30,statue=statue)
    t=POSE.get("tilt",0); hc=POSE.get("hdcls","hd")
    tailg=tail.replace('class="tl"',f'class="{POSE.get("tailcls","tl")}"')
    return f'<g>{shadow() if shadow_on else ""}{tailg}<g class="br">{body}<g transform="rotate({t} 100 132)"><g class="{hc}" style="transform-origin:50% 90%">{ears}{face}</g></g>{POSE.get("front","")}</g></g>'

# ---------------- KEN (shiba) ----------------
def ken(p,shadow_on=True,neck=None,front=None):
    O,OS,C,CS,IE,D="#d98b3a","#ad6627","#fbefd9","#e6d0ae","#f0c49a","#5a3418"
    s=shadow() if shadow_on else ""
    tail_d="M132 214 C162 218 186 198 180 170 C174 146 140 146 138 168 C137 182 152 188 160 178 C154 194 140 198 128 196 Z"
    s+=f'<g class="tl" style="transform-origin:10% 80%">'+part(p,"tail",tail_d,O,f'<path d="M120 200 C150 206 172 196 184 176 V240 H120 Z" fill="{C}"/><path d="M150 150 C176 150 186 170 184 186 L200 186 V140 Z" fill="{OS}"/>')+'</g>'
    sh=(f'<path d="M120 150 C144 170 152 214 140 244 H210 V140 Z" fill="{OS}"/><ellipse cx="100" cy="160" rx="40" ry="12" fill="{OS}"/>'
        f'<path d="M78 164 C90 172 110 172 122 164 C128 184 120 204 100 212 C80 204 72 184 78 164 Z" fill="{C}"/>'
        f'<path d="M114 168 C122 186 116 204 102 211 C112 200 116 186 114 168 Z" fill="{CS}"/><ellipse cx="100" cy="165" rx="24" ry="7" fill="{CS}"/>')
    hl="M42 231 C36 212 48 188 72 190 C86 192 90 214 86 231 Z"
    b=part(p,"hl",hl,O)+part(p,"hr",mirror(hl),O,f'<rect x="100" y="150" width="100" height="100" fill="{OS}"/>')
    b+=part(p,"body","M54 232 C48 200 56 150 100 140 C144 150 152 200 146 232 Z",O,sh)
    leg="M76 190 C75 210 74 222 74 231 C81 236 91 236 95 231 C95 220 95 206 96 192"
    if neck: b+=neck
    b+=paws(p,leg,O,OS,C,220) if front is None else front
    ear="M50 88 C46 68 48 50 56 36 C70 42 82 52 90 62 Z"; ie="M58 78 C56 64 57 54 60 46 C68 52 76 58 82 64 Z"
    h=part(p,"el",ear,O,f'<path d="{ie}" fill="{IE}"/>')+f'<g class="ea" style="transform-origin:30% 100%">'+part(p,"er",mirror(ear),O,f'<path d="M100 0 H200 V120 H100 Z" fill="{OS}" opacity=".4"/><path d="{mirror(ie)}" fill="{IE}"/>')+'</g>'
    head="M100 52 C136 52 158 72 160 100 C162 116 156 128 146 136 C134 146 118 150 100 150 C82 150 66 146 54 136 C44 128 38 116 40 100 C42 72 64 52 100 52 Z"
    inn=(f'<path d="M10 112 C40 104 62 108 76 118 C86 124 92 124 100 116 C108 124 114 124 124 118 C138 108 160 104 190 112 V170 H10 Z" fill="{C}"/>'
         f'<path d="M140 62 C156 76 162 96 158 112 L200 112 V40 Z" fill="{OS}"/>'
         f'<ellipse cx="100" cy="152" rx="56" ry="12" fill="{CS}"/>'
         f'<rect x="20" y="64" width="160" height="16" fill="#fffaf0"/>'
         f'<rect x="20" y="76" width="160" height="4" fill="#e6dccb"/>'
         +ln("M20 64 H180 M20 80 H180",w=2.6)+
         f'<text x="100" y="77.5" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="12.5" fill="#c63a22">必勝</text>')
    h+=part(p,"head",head,O,inn)
    h+='<path d="M157 66 C164 64 168 68 168 72 C168 77 164 80 157 79 Z" fill="#fffaf0" stroke="#0f1830" stroke-width="2.6" stroke-linejoin="round"/>'
    h+='<path d="M166 70 L188 58 L184 69 L192 74 Z" fill="#fffaf0" stroke="#0f1830" stroke-width="2.6" stroke-linejoin="round"/><path d="M166 75 L186 86 L174 89 Z" fill="#fffaf0" stroke="#0f1830" stroke-width="2.6" stroke-linejoin="round"/>'
    h+=f'<ellipse cx="80" cy="89" rx="6.5" ry="4" fill="{C}"/><ellipse cx="120" cy="89" rx="6.5" ry="4" fill="{C}"/>'
    h+=ln("M72 86 L87 90",c=D,w=3.4)+ln("M128 86 L113 90",c=D,w=3.4)
    h+=f'<ellipse cx="66" cy="124" rx="8" ry="4.2" fill="#f2937a" opacity=".7"/><ellipse cx="134" cy="124" rx="8" ry="4.2" fill="#f2937a" opacity=".7"/>'
    h+=eye(80,105,8,9)+eye(120,105,8,9)
    h+=ln("M71 101 Q80 92 89 100",w=3)+ln("M129 101 Q120 92 111 100",w=3)
    h+=f'<path d="M91 118 Q100 113 109 118 Q107 126 100 127 Q93 126 91 118 Z" fill="{INK}"/><ellipse cx="96" cy="118" rx="2.4" ry="1.1" fill="#fff" opacity=".8"/>'
    h+=f'<path d="M91 132 Q100 146 109 132 Q100 136 91 132 Z" fill="#9c3426" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/><path d="M95 137 Q100 144 105 137 Q100 139 95 137 Z" fill="#ef8a7a"/>'
    h+=ln("M100 127 V132 M90 131 Q95 135 100 132 Q105 135 110 131",w=2.5)
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'

# ---------------- YUKI (rabbit) ----------------
def yuki(p,shadow_on=True,bowl=True):
    W,WS,P,E="#fbf7ef","#dcd3c3","#f2b8b0","#3a1f2a"
    s=shadow(rx=56) if shadow_on else ""
    ear_l="M74 86 C62 62 60 28 70 8 C84 2 92 30 94 78 Z"
    ear_r="M106 78 C106 54 110 38 120 30 C134 20 156 26 164 42 C152 42 138 44 128 52 C122 60 122 70 124 82 Z"
    h=f'<g class="tw" style="transform-origin:60% 100%">'+part(p,"el",ear_l,W,f'<path d="M75 72 C69 54 69 32 73 16 C81 14 85 36 87 68 Z" fill="{P}"/>')+'</g>'
    h+=part(p,"er",ear_r,W,f'<path d="M115 70 C115 52 118 42 126 36 C136 30 148 31 154 36 C142 37 132 41 125 48 C120 56 119 63 119 72 Z" fill="{P}"/><path d="M100 0 H200 V40 H100 Z" fill="{WS}" opacity=".6"/>')
    head="M100 70 C132 70 152 92 152 118 C152 132 148 138 154 144 C146 146 140 150 134 152 C124 156 112 157 100 157 C88 157 76 156 66 152 C60 150 54 146 46 144 C52 138 48 132 48 118 C48 92 68 70 100 70 Z"
    inn=f'<path d="M30 140 C70 160 130 160 170 130 V180 H30 Z" fill="{WS}"/><path d="M138 80 C152 96 154 116 148 130 L200 130 V60 Z" fill="{WS}"/>'
    h+=part(p,"head",head,W,inn)
    # kanzashi snowflake
    sf="".join(f'<path d="M128 86 l{dx} {dy}" stroke="#2a3a63" stroke-width="2.4" stroke-linecap="round"/>' for dx,dy in ((0,-7),(0,7),(6,-3.5),(-6,3.5),(6,3.5),(-6,-3.5)))
    h+=sf+'<circle cx="128" cy="86" r="2.2" fill="#c63a22"/>'
    h+=f'<ellipse cx="68" cy="132" rx="8" ry="4.2" fill="{P}" opacity=".9"/><ellipse cx="132" cy="132" rx="8" ry="4.2" fill="{P}" opacity=".9"/>'
    h+=eye(82,117,7,8.5,E)+eye(118,117,7,8.5,E)
    h+=ln("M73.5 114 Q82 106 90.5 112",w=3)+ln("M73.5 114 l-3.5 -2",w=2.4)+ln("M126.5 114 Q118 106 109.5 112",w=3)+ln("M126.5 114 l3.5 -2",w=2.4)
    h+=ln("M76 101 Q82 98 88 100",c="#b5a892",w=2.8)+ln("M124 101 Q118 98 112 100",c="#b5a892",w=2.8)
    h+=f'<path d="M95.5 128 Q100 125.5 104.5 128 L100 132.5 Z" fill="#e98f86" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    h+=ln("M100 132.5 V135.5 M95 136 Q97.5 139 100 135.5 Q102.5 139 105 136",w=2.2)
    sh=f'<path d="M118 150 C140 168 146 206 136 244 H210 V140 Z" fill="{WS}"/><ellipse cx="100" cy="158" rx="36" ry="10" fill="{WS}"/>'
    b=part(p,"body","M64 232 C56 198 68 158 100 152 C132 158 144 198 136 232 Z",W,sh)
    b+=part(p,"scarf","M64 152 Q100 172 136 152 L136 164 Q100 184 64 164 Z","#7fa35a",'<path d="M100 150 H200 V200 H100 Z" fill="#5f8243"/>'+"".join(f'<circle cx="{x}" cy="{163+((x-64)/72*2-1)**2*-6+6:.1f}" r="1.5" fill="#f3ead8"/>' for x in range(72,132,10)))
    b+=part(p,"knot","M120 164 L134 182 L124 184 Z","#7fa35a")
    b+=f'<ellipse cx="82" cy="230" rx="15" ry="6.5" fill="{W}" stroke="{INK}" stroke-width="3"/><ellipse cx="118" cy="230" rx="15" ry="6.5" fill="{WS}" stroke="{INK}" stroke-width="3"/>'
    if not bowl:
        b+=f'<ellipse cx="84" cy="186" rx="8" ry="7" fill="{W}" stroke="{INK}" stroke-width="3"/><ellipse cx="116" cy="186" rx="8" ry="7" fill="{WS}" stroke="{INK}" stroke-width="3"/>'
        return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'
    bowl="M78 178 H122 C122 196 113 205 100 205 C87 205 78 196 78 178 Z"
    b+=part(p,"bowl",bowl,"#2f4a3a",'<path d="M78 186 Q86 192 92 186 Q98 196 104 188 Q112 194 122 186 V176 H78 Z" fill="#4f6b52"/><path d="M110 180 H124 V210 H110 Z" fill="#1f3326" opacity=".6"/>')
    b+=f'<ellipse cx="100" cy="178" rx="22" ry="4.5" fill="#a3c46e" stroke="{INK}" stroke-width="2.6"/>'
    b+=f'<path class="st" d="M94 170 q-5 -7 0 -14 q5 -7 0 -14" fill="none" stroke="#fffaf0" stroke-width="3" stroke-linecap="round"/><path class="st st2" d="M106 170 q-5 -7 0 -14" fill="none" stroke="#fffaf0" stroke-width="3" stroke-linecap="round"/>'
    b+=f'<ellipse cx="77" cy="189" rx="8" ry="7" fill="{W}" stroke="{INK}" stroke-width="3"/><ellipse cx="123" cy="189" rx="8" ry="7" fill="{WS}" stroke="{INK}" stroke-width="3"/>'
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'

# ---------------- OBAACHAN (tanuki) ----------------
def baachan(p,shadow_on=True,ladle=False,neck=None,front=None):
    F,FS,M,Cr,CrS="#9a8068","#77614d","#3e342c","#efe3cf","#d9c8ad"
    s=shadow(rx=74) if shadow_on else ""
    tail="M64 224 C30 230 8 210 14 186 C20 166 46 168 54 184 C60 198 62 210 76 214 Z"
    s+='<g class="tl" style="transform-origin:90% 85%">'+part(p,"tail",tail,F,f'<path d="M14 210 L44 178" stroke="{M}" stroke-width="9"/><path d="M28 222 L56 192" stroke="{M}" stroke-width="8"/><circle cx="16" cy="184" r="13" fill="{M}"/><path d="M0 230 H80 V240 H0 Z" fill="{FS}"/>')+'</g>'
    sh=f'<path d="M120 160 C150 176 160 214 150 244 H210 V150 Z" fill="{FS}"/><ellipse cx="100" cy="166" rx="48" ry="12" fill="{FS}"/>'
    b=part(p,"body","M40 232 C32 200 50 164 100 160 C150 164 168 200 160 232 Z",F,sh)
    apron="M62 170 Q100 182 138 170 L148 230 Q100 238 52 230 Z"
    b+=part(p,"apron",apron,"#fffaf0",f'<path d="M118 168 L150 168 L160 240 H122 Z" fill="#e8dfcf"/><path d="M40 222 H160 V226 H40 Z" fill="#c63a22"/>')
    b+=part(p,"pocket","M84 200 H116 V214 Q100 220 84 214 Z","#f3ead8",sw=2.6)
    b+=f'<path d="M104 202 L110 186" stroke="#a57a48" stroke-width="3.2" stroke-linecap="round"/><ellipse cx="111.5" cy="181" rx="5.5" ry="7.5" fill="#dcb57d" stroke="{INK}" stroke-width="2.6" transform="rotate(20 111.5 181)"/>'
    b+=part(p,"pocket2","M84 200 H116 V214 Q100 220 84 214 Z","#f3ead8",sw=2.6)
    b+=f'<ellipse cx="76" cy="232" rx="15" ry="6" fill="{M}" stroke="{INK}" stroke-width="3"/><ellipse cx="124" cy="232" rx="15" ry="6" fill="{M}" stroke="{INK}" stroke-width="3"/>'
    arm="M50 184 C42 198 46 214 60 216 C70 214 72 202 66 190 Z"
    if neck: b+=neck
    if front is not None: b+=front
    else:
        b+=part(p,"al",arm,F,f'<path d="M30 206 H80 V230 H30 Z" fill="{M}"/>')
        if ladle:
            b+=ln("M158 192 L190 112",w=7)+ln("M158 192 L190 112",c="#c9a46e",w=3.6)+f'<path d="M178 112 Q176 92 194 90 Q210 92 208 110 Z" fill="#c9a46e" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
            b+=part(p,"ar","M150 184 C160 172 172 172 174 186 C174 196 164 202 154 198 Z",F,f'<path d="M150 160 H200 V188 H150 Z" fill="{M}" opacity="0"/><path d="M160 170 H190 V200 H160 Z" fill="{FS}"/>')
        else:
            b+=part(p,"ar",mirror(arm),F,f'<path d="M120 206 H170 V230 H120 Z" fill="{M}"/><path d="M130 180 H170 V206 H130 Z" fill="{FS}"/>')
    h=f'<circle cx="100" cy="70" r="15" fill="#ece6dc" stroke="{INK}" stroke-width="3"/>'+ln("M90 66 Q100 58 110 66 M88 74 Q100 66 112 74",c="#c4bcae",w=2)
    h+=ln("M80 64 L122 78",c="#c63a22",w=3.6)+f'<circle cx="80" cy="64" r="3.6" fill="#c63a22" stroke="{INK}" stroke-width="2"/>'
    for cx in (54,146):
        h+=f'<circle cx="{cx}" cy="94" r="16" fill="{F}" stroke="{INK}" stroke-width="3.5"/><circle cx="{cx}" cy="96" r="8" fill="{M}"/>'
    head="M100 80 C140 80 166 102 166 128 C166 138 170 146 174 152 C166 152 160 156 154 160 C140 168 122 172 100 172 C78 172 60 168 46 160 C40 156 34 152 26 152 C30 146 34 138 34 128 C34 102 60 80 100 80 Z"
    inn=(f'<path d="M140 88 C160 100 168 120 164 136 L200 136 V60 Z" fill="{FS}"/>'
         f'<path d="M94 80 C96 96 104 96 106 80 Z" fill="{FS}"/>'
         f'<path d="M20 150 C50 140 70 148 84 154 C94 158 106 158 116 154 C130 148 150 140 180 150 V190 H20 Z" fill="{Cr}"/>'
         f'<path d="M30 166 C70 180 130 180 170 166 V190 H30 Z" fill="{CrS}"/>'
         f'<path d="M40 128 C50 110 76 110 88 126 C94 132 106 132 112 126 C124 110 150 110 160 128 C160 146 140 154 124 146 C112 140 108 146 100 146 C92 146 88 140 76 146 C60 154 40 146 40 128 Z" fill="{M}"/>')
    h+=part(p,"head",head,F,inn)
    h+=ln("M60 108 Q71 101 82 110",c="#f1ece4",w=4.2)+ln("M140 108 Q129 101 118 110",c="#f1ece4",w=4.2)
    h+=f'<circle cx="72" cy="130" r="15" fill="#fff8ea"/><circle cx="128" cy="130" r="15" fill="#fff8ea"/>'
    h+=eye(72,131,6.2,7.4)+eye(128,131,6.2,7.4)
    pass
    h+=f'<circle cx="72" cy="130" r="15" fill="none" stroke="#7a4f22" stroke-width="2.8"/><circle cx="128" cy="130" r="15" fill="none" stroke="#7a4f22" stroke-width="2.8"/>'
    h+=ln("M87 128 Q100 122 113 128",c="#7a4f22",w=2.6)+ln("M57 127 L40 122 M143 127 L160 122",c="#7a4f22",w=2.6)
    h+=ln("M64 121 Q68 118 72 118",c="#fff",w=2.2)+ln("M120 121 Q124 118 128 118",c="#fff",w=2.2)
    h+=f'<ellipse cx="54" cy="156" rx="8" ry="4.2" fill="#f2937a" opacity=".7"/><ellipse cx="146" cy="156" rx="8" ry="4.2" fill="#f2937a" opacity=".7"/>'
    h+=f'<path d="M92 148 Q100 143 108 148 Q106 155 100 156 Q94 155 92 148 Z" fill="{INK}"/><ellipse cx="97" cy="148" rx="2.2" ry="1" fill="#fff" opacity=".8"/>'
    h+=ln("M100 156 V158",w=2.5)+f'<path d="M92 159 Q100 170 108 159 Q100 162 92 159 Z" fill="#9c3426" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
    return f'<g>{s}<g class="br">{b}<g class="hd">{h}</g></g></g>'

# ---------------- GEN-SAN (owl) ----------------
def gen(p,shadow_on=True,lantern=True,neck=None,front=None):
    B,BS,BL,BLS,DS,IND="#9a6b45","#74502f","#dcbb92","#c49f74","#f3e3c4","#2a3a63"
    s=shadow(rx=64) if shadow_on else ""
    tuft="M60 72 L44 30 L86 56 Z"
    s+=part(p,"tl",tuft,B,f'<path d="M30 20 H70 V44 H30 Z" fill="{BS}"/>')+part(p,"tr",mirror(tuft),B,f'<path d="M130 20 H170 V60 H130 Z" fill="{BS}"/>')
    egg="M100 44 C146 44 166 98 166 150 C166 200 138 232 100 232 C62 232 34 200 34 150 C34 98 54 44 100 44 Z"
    chev="".join(ln(f"M{x-6} {y} l6 5 l6 -5",c=BLS,w=2.2) for y in range(150,222,12) for x in range(76+(6 if (y//12)%2 else 0),130,14))
    dots="".join(f'<circle cx="{x}" cy="{y}" r="1.4" fill="#f3ead8"/>' for x in range(36,168,8) for y in (66,73) if (x//8+y)%2==0)
    inn=(f'<path d="M62 150 C62 126 138 126 138 150 C138 196 124 228 100 228 C76 228 62 196 62 150 Z" fill="{BL}"/>{chev}'
         f'<path d="M146 70 C172 120 170 200 120 244 H210 V60 Z" fill="{BS}" opacity=".85"/>'
         f'<rect x="20" y="60" width="160" height="18" fill="{IND}"/>{dots}'+ln("M20 60 H180 M20 78 H180",w=2.6))
    body=part(p,"egg",egg,B,inn)
    body+=f'<path d="M164 64 C172 60 178 64 176 70 C174 76 168 76 164 74 Z" fill="{IND}" stroke="{INK}" stroke-width="2.6"/><path d="M174 68 L190 60 L188 70 Z M174 72 L188 82 L178 84 Z" fill="{IND}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'
    disc="M100 88 C112 74 146 72 150 102 C154 130 130 142 100 134 C70 142 46 130 50 102 C54 72 88 74 100 88 Z"
    body+=part(p,"disc",disc,DS,f'<path d="M150 90 C150 130 120 146 90 140 L200 160 Z" fill="#e2cda8"/>',sw=3)
    body+=ln("M56 96 l-5 -2 M54 110 l-6 0 M58 124 l-5 3 M144 96 l5 -2 M146 110 l6 0 M142 124 l5 3",c=BLS,w=2.2)
    for cx in (77,123):
        body+=f'<circle cx="{cx}" cy="106" r="15" fill="#e8a23a" stroke="{INK}" stroke-width="2.8"/>'
        body+=eye(cx,107,8,8.5)
        body+=f'<path d="M{cx-15.5} 103 Q{cx} 86 {cx+15.5} 103 Q{cx} 97 {cx-15.5} 103 Z" fill="{BLS}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'
    body+=ln("M62 86 Q72 80 88 86",w=3.6)+ln("M138 86 Q128 80 112 86",w=3.6)
    body+=f'<path d="M93 116 Q100 111 107 116 L100 130 Z" fill="#e8a23a" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/><path d="M100 116 L100 130 L107 116 Z" fill="#c4802a"/>'
    body+=f'<ellipse cx="62" cy="128" rx="7" ry="3.6" fill="#f2937a" opacity=".6"/><ellipse cx="138" cy="128" rx="7" ry="3.6" fill="#f2937a" opacity=".6"/>'
    if neck: body+=neck
    wl="M40 134 C26 156 28 194 48 210 C52 204 56 200 56 192 C60 196 62 188 62 180 C64 164 62 148 56 138 Z"
    body+=part(p,"wl",wl,BS,ln("M40 180 q6 4 12 2 M38 196 q6 3 12 1",c="#5c3f25",w=2.2))
    wr=mirror(wl)
    body+=part(p,"wr",wr,BS,ln("M160 180 q-6 4 -12 2 M162 196 q-6 3 -12 1",c="#5c3f25",w=2.2))
    body+=f'<g fill="#e8a23a" stroke="{INK}" stroke-width="2.6">'+"".join(f'<ellipse cx="{x}" cy="230" rx="4" ry="5"/>' for x in (80,88,96,104,112,120))+'</g>'
    if front: body+=front
    if lantern:
        L=ln("M160 186 L176 188",w=2.4)+f'<g class="sw" style="transform-origin:50% 0%">'+ln("M176 188 V198",w=2.4)
        L+=f'<rect x="168" y="196" width="16" height="5" rx="1.5" fill="{INK}"/>'
        L+=f'<ellipse class="gl" cx="176" cy="216" rx="14" ry="17" fill="#c63a22" stroke="{INK}" stroke-width="2.8"/>'
        L+=ln("M163 210 Q176 213 189 210 M162 222 Q176 225 190 222",c="#8f2716",w=1.6)
        L+=f'<text x="176" y="221" text-anchor="middle" font-family="Shippori Mincho, serif" font-weight="800" font-size="13" fill="#f3ead8">源</text>'
        L+=f'<rect x="168" y="231" width="16" height="5" rx="1.5" fill="{INK}"/></g>'
        body+=L
    return f'<g>{s}<g class="br">{body}</g></g>'
