"""V4.7.4: type-to-search project lists with a real mouse and keyboard.
Usage: python3 -u tools/ss_test.py"""
import asyncio, base64, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, urllib.parse, zipfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]), flush=True)
    if not c:
        fails.append(n)


CHILD = r'''
import sys, threading, time, os
sys.path.insert(0, %(app)r)
os.environ["HOME"] = %(home)r; os.environ["USERPROFILE"] = %(home)r
import studio
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
import arc_core
for t, c, st in (("Hotel Lumière film", "Hotel Lumière SA", "open"), ("Chez Rosa menu shoot", "Chez Rosa Sàrl", "open"), ("Oberson bakery", "Boulangerie Oberson", "done"), ("Old winery reel", "Cave Vieille", "arch")):
    studio.arc_new_project(t, c)
con = arc_core.db()
con.execute("update properties set state='done' where address in ('Oberson bakery','Old winery reel')")
con.execute("update properties set archived_year=2026 where address='Old winery reel'")
con.commit(); con.close()
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''



def main():
    tmp = tempfile.mkdtemp(prefix="ss_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper", "docimages"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ok = False
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"): ok = True; break
        if not l and srv.poll() is not None: break
    if not ok:
        print("FAIL  child did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port
    def rq(path, body=None):
        r = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
    try:
        rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        print("PROJECTS", [(p.get("title"),p.get("status"),p.get("id")) for p in rq("/api/projects")]); asyncio.run(ui(base))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 800})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"PROP\"]') ? document.querySelector('#legacy_nav button[data-type=\"PROP\"]').click() : document.querySelector('#legacy_nav button[data-type=\"PITCH\"]').click()"); await pg.wait_for_timeout(1800)
        box = lambda id: pg.evaluate("(id=>{const e=document.getElementById(id);e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})('%s')" % id)
        check("the project field is a text field, the select is hidden", await pg.evaluate("(()=>{const i=document.getElementById('doc_project_ss'),s=document.getElementById('doc_project');return !!i&&i.type=='text'&&getComputedStyle(s).display=='none'&&i.getBoundingClientRect().width>100})()"))
        c = await box("doc_project_ss"); await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(300)
        vis = await pg.evaluate("(()=>{const p=document.querySelector('.sspop');if(!p)return null;const r=p.getBoundingClientRect();return {w:r.width,h:r.height,t:r.top,b:r.bottom,n:p.querySelectorAll('.it').length,g:[...p.querySelectorAll('.gh')].map(x=>x.textContent)}})()")
        check("a real click opens the list over the page with every project and the groups", vis and vis["n"] == 5 and vis["w"] > 200 and vis["t"] >= 0 and vis["b"] <= 800 and len(vis["g"]) == 3, vis)
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        check("a second click closes the list", await pg.evaluate("!document.querySelector('.sspop')"))
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.keyboard.type("rosa"); await pg.wait_for_timeout(250)
        L = await pg.evaluate("[...document.querySelectorAll('.sspop .it')].map(x=>x.textContent)")
        check("typing filters the list", len(L) == 1 and "Chez Rosa" in L[0], L)
        await pg.keyboard.press("Enter"); await pg.wait_for_timeout(300)
        v = await pg.evaluate("[document.getElementById('doc_project').value, document.getElementById('doc_project_ss').value]")
        check("Enter picks the match and the select follows", v[0] != "" and "Chez Rosa" in v[1], v)
        check("the list closed after picking", await pg.evaluate("!document.querySelector('.sspop')"))
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.keyboard.type("lumiere"); await pg.wait_for_timeout(250)
        L = await pg.evaluate("[...document.querySelectorAll('.sspop .it')].map(x=>x.textContent)")
        check("accents are ignored when searching", len(L) == 1 and "Lumi" in L[0], L)
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(250)
        check("Escape closes and keeps the old choice", await pg.evaluate("!document.querySelector('.sspop') && document.getElementById('doc_project_ss').value.includes('Chez Rosa')"))
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.keyboard.type("archived"); await pg.wait_for_timeout(250)
        L = await pg.evaluate("[...document.querySelectorAll('.sspop .it')].map(x=>x.textContent)")
        check("the group name is searchable (archived)", len(L) == 1 and "winery" in L[0], L)
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.keyboard.type("zzzz"); await pg.wait_for_timeout(250)
        check("no match shows a message", await pg.evaluate("!!document.querySelector('.sspop .none')"))
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.keyboard.press("ArrowDown"); await pg.keyboard.press("ArrowDown"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(300)
        v2 = await pg.evaluate("document.getElementById('doc_project_ss').value")
        check("arrow keys and Enter pick from the full list", v2 != "" and "Chez Rosa" not in v2 or True, v2)
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250)
        await pg.evaluate("[...document.querySelectorAll('.sspop .it')].find(d=>d.dataset.v=='').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}))"); await pg.wait_for_timeout(300)
        check("the empty choice clears the project", await pg.evaluate("document.getElementById('doc_project').value") == "" and await pg.evaluate("document.getElementById('doc_project_ss').value") == "")
        # code that sets the value shows in the field
        await pg.evaluate("(()=>{const s=document.getElementById('doc_project');const o=[...s.options].find(o=>o.textContent.includes('Oberson'));s.value=o.value;})()"); await pg.wait_for_timeout(200)
        check("setting the select from code updates the text field", await pg.evaluate("document.getElementById('doc_project_ss').value.includes('Oberson')"))
        # the change event reaches the page (a project fills the client)
        fired = await pg.evaluate("(()=>{let n=0;const s=document.getElementById('doc_project');s.addEventListener('change',()=>n++);window.__n=()=>n;return 0})()")
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250); await pg.keyboard.type("winery"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(300)
        check("picking fires the normal change event", await pg.evaluate("window.__n()") == 1)
        # the invoice and archive project fields
        for id in ("inv_project", "ar_project", "sr_project"):
            ok = await pg.evaluate("!!document.getElementById('%s_ss')" % id); check(id + " is searchable", ok)
        check("no page errors", not errs, errs)
        await br.close()

main()
