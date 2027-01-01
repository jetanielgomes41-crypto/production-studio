"""V4.7.14: maker's mark (splash, rail mark, About, licences) and motion (Off, Subtle, Full), real mouse and real timing.
Usage: python3 -u tools/motion_test.py"""
import asyncio, json, os, shutil, socket, subprocess, sys, tempfile, urllib.request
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
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="mo_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    while True:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            break
        if not l and srv.poll() is not None:
            print("FAIL  child did not start"); sys.exit(1)
    base = "http://127.0.0.1:%d" % port
    try:
        urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps({"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "other_invoicing": True,
                                                                                         "iban": "PT50000201231234567890154", "tax_id": "509999999"}).encode(), {"Content-Type": "application/json"}))
        asyncio.run(ui(base))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base):
    import re
    from playwright.async_api import async_playwright
    ver = re.search(r'^VERSION = "(.*)"', open(os.path.join(HERE, "studio.py"), encoding="utf-8").read(), re.M).group(1)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        ctx = await br.new_context(viewport={"width": 1366, "height": 850})
        pg = await ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        reqs = []; pg.on("request", lambda r: reqs.append(r.url))
        G = lambda js: pg.evaluate(js)
        vis = lambda sel: pg.evaluate("(s=>{const e=document.querySelector(s);return !!e&&e.getBoundingClientRect().width>0&&getComputedStyle(e).display!=='none'})(%s)" % json.dumps(sel))

        async def click(sel):
            c = await pg.evaluate("(s=>{const e=document.querySelector(s);if(!e)return null;e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return r.width?[r.x+r.width/2,r.y+r.height/2]:null})(%s)" % json.dumps(sel))
            if not c:
                return False
            await pg.mouse.click(c[0], c[1]); return True

        async def top(name):
            c = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#gnav button')].find(x=>x.textContent.trim().toLowerCase().startsWith(n));const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%s)" % json.dumps(name.lower()))
            await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(1200)

        async def rail(label):
            c = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#sbar button')].find(x=>x.textContent.trim()===n);const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%s)" % json.dumps(label))
            await pg.mouse.click(c[0], c[1])

        # 1. test runs start with motion off, and nothing moves
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        check("a browser under test starts with motion Off", await G("document.documentElement.dataset.motion") == "Off")
        check("no splash in Off", not await vis("#splash"))
        check("no animation on the open tab in Off", await G("getComputedStyle(document.querySelector('.tab.on')).animationName") == "none")
        check("the empty projects list shows the ridge drawing", await G("document.querySelectorAll('#pj_rows .emptyart').length") >= 1)
        check("the default motion setting is Subtle", (await G("fetch('/api/settings').then(r=>r.json())")).get("motion") == "Subtle")

        # 2. Subtle: fades, no drawing on the splash
        pg2 = await ctx.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e)))
        await pg2.goto(base + "/?motion=Subtle", wait_until="commit")
        await pg2.wait_for_selector("#splash", state="attached")
        sp = (await pg2.inner_text("#splash")).lower()
        check("Subtle shows the splash with the name and the maker", "production studio" in sp and "by eiger visuals" in sp, sp)
        check("Subtle does not draw the ridge", await pg2.evaluate("getComputedStyle(document.querySelector('#splash .rg')).animationName") == "none")
        await pg2.wait_for_timeout(2500)
        check("the splash leaves once the program has loaded", not await pg2.evaluate("(()=>{const s=document.getElementById('splash');return getComputedStyle(s).display!=='none'})()"))
        got = await pg2.evaluate("[document.documentElement.dataset.motion,[...document.querySelectorAll('.tab.on')].map(e=>e.id+':'+getComputedStyle(e).animationName)]")
        check("Subtle fades the open tab in", got[0] == "Subtle" and all(x.endswith(":mfade") or x.endswith(":mfade2") for x in got[1]) and got[1], got)
        await pg2.close()

        # 3. Full
        await pg.goto(base + "/?motion=Full", wait_until="commit")
        await pg.wait_for_selector("#splash", state="attached")
        check("Full draws the ridge on the splash", await pg.evaluate("getComputedStyle(document.querySelector('#splash .rg')).animationName") == "mdraw")
        await pg.wait_for_timeout(3000)
        check("Full: motion attribute is Full and the splash is gone", await G("document.documentElement.dataset.motion") == "Full" and not await G("getComputedStyle(document.getElementById('splash')).display!=='none'"))

        # 4. rail marker slides
        await top("documents")
        check("the rail marker exists and sits on the active item", await vis("#rail_mk") and await G("(()=>{const m=document.getElementById('rail_mk'),b=document.querySelector('#sbar button.on');return Math.abs(m.offsetTop-b.offsetTop)<2})()"))
        before = await G("document.getElementById('rail_mk').offsetTop")
        await G("window.__seen=[];(function s(){const m=document.getElementById('rail_mk');if(m)window.__seen.push(Math.round(parseFloat(getComputedStyle(m).top)));window.__t=setTimeout(s,16)})()")
        await rail("Release"); await pg.wait_for_timeout(700)
        seen = await G("window.__seen"); await G("clearTimeout(window.__t)")
        final = await G("(()=>{const m=document.getElementById('rail_mk'),b=document.querySelector('#sbar button.on');return [Math.round(parseFloat(getComputedStyle(m).top)),b.offsetTop,b.textContent.trim()]})()")
        mid = [x for x in set(seen) if min(before, final[1]) < x < max(before, final[1])]
        check("the marker ends on the clicked item", abs(final[0] - final[1]) <= 1 and final[2] == "Release", (final, before))
        check("the marker slides through in-between positions", len(mid) >= 2, (before, final, sorted(set(seen))[:12]))

        # 5. the mark on the rail, About, licences
        rm = await pg.inner_text("#rail_mark")
        check("the rail carries the program name, the maker and the version", "Production Studio" in rm and "by EIGER VISUALS" in rm and ("V" + ver) in rm, rm)
        check("clicking the mark opens About", await click("#rail_mark") and (await pg.wait_for_timeout(1200)) is None and await vis("#ab_name"))
        check("About shows the name, version and maker", "Production Studio" in await pg.inner_text("#ab_name") and ver in await pg.inner_text("#ab_by") and "EIGER VISUALS" in await pg.inner_text("#ab_by"), await pg.inner_text("#ab_by"))
        check("About shows the legal name from Settings and a copyright line", "Eiger Visuals" in await pg.inner_text("#ab_legal") and "\u00a9" in await pg.inner_text("#ab_copy"), await pg.inner_text("#ab_copy"))
        check("About does not show source code or a repository link", "github" not in (await pg.inner_text(".abt")).lower())
        check("Licences opens the third-party list", await click("#ab_lic") and (await pg.wait_for_timeout(500)) is None and "Flask" in await pg.inner_text("#lic_txt"))
        await click("#ab_lic"); await pg.wait_for_timeout(300)
        check("Licences closes again", not await vis("#lic_txt"))

        # 6. the setting
        await pg.evaluate("openSettingsView('main')"); await pg.wait_for_timeout(1200)
        opts = await G("[...document.querySelectorAll('#su_motion option')].map(o=>o.value)")
        check("Settings has a Motion choice with three levels", opts == ["Off", "Subtle", "Full"], opts)
        r = await G("fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({motion:'Bogus'})}).then(r=>r.json())")
        check("a wrong motion value falls back to Subtle", r.get("motion") == "Subtle", r.get("motion"))
        stored = await G("(async()=>{settings = await J('/api/settings',{motion:'Full'}); applyMotion(); return [settings.motion, localStorage.getItem('ps_motion')]})()")
        check("saving Full keeps it and remembers it for the next start", stored == ["Full", "Full"], stored)

        # 7. busy button, climb, no double request
        await pg.evaluate("document.querySelector('#sbar button')&&0")
        await top("documents"); await rail("Proposal"); await pg.wait_for_timeout(900)
        async def slow(route):
            await asyncio.sleep(1.1); await route.continue_()
        await pg.route("**/api/docpreview/**", slow); n0 = len([u for u in reqs if "/api/docpreview/" in u])
        await click("#doc_prev"); await pg.wait_for_timeout(250)
        check("Preview shows it is working", await G("document.getElementById('doc_prev').classList.contains('working')"))
        check("Full shows the ridge climb while waiting", await G("(()=>{const c=document.querySelector('#doc_msg .climb');return !!c&&getComputedStyle(c).display!=='none'})()"))
        await click("#doc_prev"); await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(2500)
        n1 = len([u for u in reqs if "/api/docpreview/" in u]) - n0
        check("a second click while working sends nothing", n1 == 1, n1)
        check("the button is free again afterwards", not await G("document.getElementById('doc_prev').classList.contains('working')"))
        await pg.unroute("**/api/docpreview/**")
        if await vis("#dp_modal"):
            check("the preview opens with the iris", await G("document.getElementById('dp_if').classList.contains('iris')"))
            await click("#dp_x"); await pg.wait_for_timeout(300)

        # 8. warning: one shake and the peak icon
        await G("(()=>{const e=document.getElementById('doc_msg');e.className='msg err';e.textContent='Enter the conversion rate'})()"); await pg.wait_for_timeout(120)
        check("an error message shakes once", await G("document.getElementById('doc_msg').classList.contains('mshk')") and await G("getComputedStyle(document.getElementById('doc_msg')).animationName") == "mshake")
        check("Full puts the peak warning icon on errors", await G("getComputedStyle(document.getElementById('doc_msg'),'::before').content") not in ("none", "normal", ""))
        await G("(()=>{const e=document.getElementById('doc_msg');e.className='msg';e.textContent='Saved.'})()"); await pg.wait_for_timeout(100)
        check("a normal message fades in, no shake", await G("document.getElementById('doc_msg').classList.contains('mshow') && !document.getElementById('doc_msg').classList.contains('mshk')"))

        # 9. the loading line
        async def slow2(route):
            await asyncio.sleep(0.9); await route.continue_()
        await pg.route("**/api/version", slow2)
        await G("(()=>{window.__f=fetch('/api/version').then(r=>r.json());return 1})()"); await pg.wait_for_timeout(500)
        check("the red line shows while something loads", await vis("#topline"))
        await G("window.__f"); await pg.wait_for_timeout(300)
        check("the red line goes away when it is done", not await vis("#topline"))
        await pg.unroute("**/api/version")

        # 10. OS says reduce motion: the program follows, even when Full is stored
        for reduce, want in (("reduce", "Off"), ("no-preference", "Full")):
            c2 = await br.new_context(viewport={"width": 1200, "height": 800}, reduced_motion=reduce)
            await c2.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>false});try{localStorage.setItem('ps_motion','Full')}catch(e){}")
            q = await c2.new_page(); await q.goto(base + "/"); await q.wait_for_timeout(1500)
            got = await q.evaluate("document.documentElement.dataset.motion")
            check("system reduce-motion '%s' gives %s" % (reduce, want), got == want, got)
            await c2.close()

        # 11. exe properties come from stamp.py
        v = open(os.path.join(HERE, "version_info.txt"), encoding="utf-8").read()
        check("the exe names EIGER VISUALS as the company and carries a copyright", "'CompanyName', 'EIGER VISUALS'" in v and "LegalCopyright" in v and "by EIGER VISUALS" in v)
        check("no page errors", not errs, errs[:3])
        await br.close()


if __name__ == "__main__":
    main()
