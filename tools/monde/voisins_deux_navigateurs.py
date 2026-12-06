"""Le monde, les voisins: two browsers (Brian and Aiko) see each other walk in the village, an emote pops, Aiko opens
her house and Brian visits it, then Aiko travels discreetly and vanishes for him. Screenshots in /tmp/shots-monde4/.

    cd backend && SQLITE_PATH=/tmp/akane-m4.db .venv/bin/python scripts/dev_server.py --seed --session-done \
        --monde-debug --second-user --port 8109
    cd frontend && BACKEND_HOST=http://127.0.0.1:8109 npx vite --port 5199
    python3 tools/monde/voisins_deux_navigateurs.py   (Python with Playwright, system Chrome)

Aiko is the browser carrying the cookie akane_dev_user=aiko (dev_server.py --second-user)."""
import sqlite3, sys, time
from playwright.sync_api import sync_playwright, expect
DB = '/tmp/akane-m4.db'
URL = 'http://localhost:5199'
OUT = '/tmp/shots-monde4/'

def uid(sub):
    c = sqlite3.connect(DB)
    return c.execute("select id from users where sub=?", (sub,)).fetchone()[0]

def place(sub, zone, x, y):
    c = sqlite3.connect(DB)
    c.execute("update world_players set zone=?, x=?, y=? where user_id=?", (zone, x, y, uid(sub)))
    c.commit()

def jsfetch(page, method, path, body=None):
    return page.evaluate("([m,p,b])=>fetch(p,{method:m,headers:{'content-type':'application/json'},body:b?JSON.stringify(b):undefined}).then(async r=>({status:r.status, body: await r.json().catch(()=>null)}))", [method, path, body])

def ready(page):
    page.goto(URL + '/#/monde')
    page.wait_for_selector('.monde[aria-busy="false"]', timeout=40000)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    opts = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='fr-FR')
    cb = b.new_context(**opts)
    ca = b.new_context(**opts)
    ca.add_cookies([{'name': 'akane_dev_user', 'value': 'aiko', 'url': URL}])
    brian, aiko = cb.new_page(), ca.new_page()
    # First visits make their rows, then both stand in the village, a few tiles apart.
    ready(brian); ready(aiko)
    place('dev-brian', 'village', 20, 12)
    place('dev-aiko', 'village', 23, 13)
    for pg in (brian, aiko):
        pg.reload()
        pg.wait_for_selector('.monde[aria-busy="false"]', timeout=40000)
    # Brian sees Aiko arrive.
    brian.wait_for_function("()=>document.querySelector('.monde__voisins-n')?.textContent==='1'", timeout=15000)
    aiko.wait_for_function("()=>document.querySelector('.monde__voisins-n')?.textContent==='1'", timeout=15000)
    time.sleep(1.2)
    brian.screenshot(path=OUT + 'deux-voyageurs-brian.png')
    # Aiko walks three tiles left: Brian sees her hop over after the next poll.
    aiko.locator('.monde__canvas').focus()
    for _ in range(3):
        aiko.keyboard.press('ArrowLeft'); time.sleep(0.45)
    time.sleep(2.5)
    pos = jsfetch(brian, 'GET', '/api/monde/presence?zone=village')['body']['travellers'][0]
    print('Brian sees Aiko at', pos['x'], pos['y'])
    assert (pos['x'], pos['y']) != (23, 13), 'Aiko did not move for Brian'
    time.sleep(4.5)
    brian.screenshot(path=OUT + 'deux-voyageurs-apres-marche.png')
    # An emote from Aiko, by the neighbours' sheet.
    aiko.get_by_role('button', name='Les voisins (1 ici)').click()
    aiko.wait_for_selector('.monde-neighbours')
    aiko.screenshot(path=OUT + 'voisins-feuille.png')
    aiko.get_by_role('button', name='Saluer de la patte').click()
    time.sleep(0.4)
    aiko.screenshot(path=OUT + 'emote-aiko-soi.png')
    for k in range(6):
        brian.wait_for_timeout(800)
        brian.screenshot(path=OUT + f'emote-vue-par-brian-{k}.png')
    # Aiko opens her house (a desk, a chair, a lantern).
    for item in ('tsukue', 'isu-aka', 'chouchin', 'teeburu'):
        jsfetch(aiko, 'POST', '/api/monde/debug/items', {'item': item})
    pieces = jsfetch(aiko, 'GET', '/api/monde')['body']['house']['pieces']
    want = {'tsukue': (2, 2), 'isu-aka': (2, 3), 'chouchin': (1, 0), 'teeburu': (6, 5)}
    layout = []
    for pc in pieces:
        if pc['item'] in want:
            x, y = want.pop(pc['item'])
            layout.append({'id': pc['id'], 'x': x, 'y': y, 'rot': 0})
    print('house', jsfetch(aiko, 'PUT', '/api/monde/house', {'pieces': layout})['status'])
    aiko.get_by_role('button', name='Les voisins (1 ici)').click()
    aiko.get_by_role('switch', name='Ouvrir ma maison aux visites').click()
    aiko.wait_for_function("()=>document.querySelector('#monde-house-public')?.getAttribute('aria-checked')==='true'")
    aiko.keyboard.press('Escape')
    time.sleep(5)
    # Brian touches... opens the neighbours' sheet and visits.
    brian.get_by_role('button', name='Les voisins (1 ici)').click()
    brian.wait_for_selector('.monde-neighbours')
    brian.get_by_role('button', name='Visiter sa maison').click()
    brian.wait_for_function("()=>document.querySelector('.monde__title-fr')?.textContent.startsWith('Chez')", timeout=15000)
    brian.wait_for_selector('.monde[aria-busy="false"]', timeout=30000)
    time.sleep(2.5)
    brian.screenshot(path=OUT + 'visite-maison-aiko.png')
    # Visits are read only: no "Ranger"; the way out leads back to the village.
    assert brian.get_by_role('button', name='Ranger').count() == 0
    brian.get_by_role('button', name='Sortir de chez Aiko').click()
    brian.wait_for_function("()=>!document.querySelector('.monde__title-fr')?.textContent.startsWith('Chez')", timeout=15000)
    # Discreet: Aiko vanishes for Brian.
    aiko.get_by_role('button', name='Les voisins (1 ici)').click()
    aiko.get_by_role('switch', name='Voyager discrètement').click()
    aiko.wait_for_function("()=>document.querySelector('#monde-discreet')?.getAttribute('aria-checked')==='true'")
    time.sleep(1)
    print('presence while hidden', len(jsfetch(brian, 'GET', '/api/monde/presence?zone=village')['body']['travellers']))
    b.close()
print('ok')
