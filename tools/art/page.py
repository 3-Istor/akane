FONTS='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@500;700;800&family=Zen+Kaku+Gothic+New:wght@400;500;700;900&display=swap">'
CSS='''body{margin:0}
@keyframes br{0%,100%{transform:scale(1,1)}50%{transform:scale(1.012,1.022)}}
@keyframes bl{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.08)}}
@keyframes tl{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(4deg)}}
@keyframes ea{0%,84%,100%{transform:rotate(0)}88%{transform:rotate(-9deg)}93%{transform:rotate(3deg)}}
@keyframes st{0%{opacity:0;transform:translateY(6px)}35%{opacity:.95}100%{opacity:0;transform:translateY(-22px)}}
@keyframes sw{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3deg)}}
@keyframes gl{0%,100%{opacity:.82}50%{opacity:1}}
@keyframes mi{0%,100%{transform:translateX(-14px)}50%{transform:translateX(14px)}}
@keyframes lf{0%{transform:translate(0,-40px) rotate(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translate(-90px,560px) rotate(300deg);opacity:0}}
.br{transform-box:fill-box;transform-origin:50% 100%;animation:br 3.8s ease-in-out infinite}
.bl{transform-box:fill-box;transform-origin:50% 50%;animation:bl 5.2s infinite}
.tl{transform-box:fill-box;animation:tl 3.4s ease-in-out infinite}
.ea,.tw{transform-box:fill-box;animation:ea 7s infinite}.tw{animation-duration:5.5s}
.st{animation:st 2.8s ease-out infinite}.st2{animation-delay:1.3s}.st3{animation-delay:.6s}
.sw{transform-box:fill-box;animation:sw 3.6s ease-in-out infinite}.gl{animation:gl 3s ease-in-out infinite}
.mi{animation:mi 14s ease-in-out infinite}.mi2{animation-duration:19s;animation-direction:reverse}
.lf{animation:lf 11s linear infinite}
.d1 .bl,.d1 .br{animation-delay:-1.7s}.d2 .bl,.d2 .br{animation-delay:-3.1s}.d3 .bl,.d3 .br{animation-delay:-.9s}.d4 .bl,.d4 .br{animation-delay:-2.4s}
@keyframes hop{0%,100%{transform:translateY(0)}28%{transform:translateY(-26px)}44%{transform:translateY(0)}54%{transform:translateY(-7px)}64%{transform:translateY(0)}}
@keyframes spk{0%,100%{opacity:0;transform:scale(.3)}40%{opacity:1;transform:scale(1)}70%{opacity:0;transform:scale(1.25)}}
@keyframes tilt{0%,100%{transform:rotate(0)}50%{transform:rotate(-5deg)}}
@keyframes stp{0%,30%{transform:translateY(-12px)}46%{transform:translateY(8px)}58%,100%{transform:translateY(0)}}
@keyframes ink{0%,44%{opacity:0;transform:scale(.7)}54%,100%{opacity:1;transform:scale(1)}}
.hop{animation:hop 1.6s ease-out infinite}.tlf{transform-box:fill-box;animation:tl .55s ease-in-out infinite}
.spk{transform-box:fill-box;transform-origin:center;animation:spk 1.6s ease-out infinite}
.tilt{transform-box:fill-box;animation:tilt 3s ease-in-out infinite}.stp{animation:stp 2.4s ease-in-out infinite}
.ink{transform-box:fill-box;transform-origin:center;animation:ink 2.4s ease-in-out infinite}
.sil *{fill:#0f1830!important;stroke:#0f1830!important;opacity:1!important}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}'''
def page(title,body,w=1180,h=820):
    return f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>
{CSS}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''

def grain(pid="gr",op=".2"):
    return (f'<pattern id="{pid}" width="13" height="11" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="2" r=".7" fill="#8a7a5a"/>'
            f'<circle cx="7.5" cy="7" r=".6" fill="#8a7a5a"/><circle cx="10.5" cy="1.5" r=".5" fill="#8a7a5a"/><circle cx="4" cy="9" r=".45" fill="#8a7a5a"/></pattern>')
def grain_overlay(w,h,pid="gr",op=".22"):
    return f'<svg aria-hidden="true" width="{w}" height="{h}" style="position: absolute; inset: 0; z-index: -1; pointer-events: none"><defs>{grain(pid)}</defs><rect width="{w}" height="{h}" fill="url(#{pid})" opacity="{op}"/></svg>'
