"""Touch: press and hold opens the same menu as a right-click, menu stays on screen, coarse pointer sizes, no raw keys in the calendar menu.
Usage: python3 tools/touch_test.py"""
import asyncio, json, os, shutil, subprocess, sys, tempfile, time, urllib.request
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:300]))
    if not c: fails.append(n)
CHILD = r'''
import sys, threading, time
sys.path.insert(0, %(app)r)
import studio
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0051", "3000", "EUR")
print("READY", flush=True)
time.sleep(600)
'''
async def run(port):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        ctx = await br.new_context(viewport={"width": 1024, "height": 768}, has_touch=True, locale="en-GB")
        pg = await ctx.new_page()
        await pg.goto(f"http://127.0.0.1:{port}/?embed=1&lang=en&view=calendar")
        await pg.wait_for_selector(".calday", timeout=20000)
        el = await pg.query_selector(".calday")
        check("a row with a menu exists", el is not None)
        box = await el.bounding_box()
        x, y = box["x"] + 12, box["y"] + 8
        await pg.evaluate("""([x,y]) => { const e = document.elementFromPoint(x,y); const t = new Touch({identifier:1, target:e, clientX:x, clientY:y});
          e.dispatchEvent(new TouchEvent('touchstart', {bubbles:true, cancelable:true, touches:[t], targetTouches:[t], changedTouches:[t]})); }""", [x, y])
        await pg.wait_for_timeout(300)
        check("no menu before half a second", not await pg.evaluate("() => { const m = document.getElementById('ctxm'); return !!m && m.style.display === 'block'; }"))
        await pg.wait_for_timeout(500)
        shown = await pg.evaluate("() => { const m = document.getElementById('ctxm'); return !!m && m.style.display === 'block'; }")
        check("press and hold opens the menu", shown)
        txt = (await pg.evaluate("() => document.getElementById('ctxm') ? document.getElementById('ctxm').innerText : ''")).lower()
        check("menu has no raw translation key", "cal_add" not in txt and "_" not in txt.replace(" ", ""), txt)
        r = await pg.evaluate("() => { const r = document.getElementById('ctxm').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, innerWidth, innerHeight]; }")
        check("menu inside the screen", r[0] >= 0 and r[1] >= 0 and r[2] <= r[4] and r[3] <= r[5], r)
        bh = await pg.evaluate("() => { const b = document.querySelector('#ctxm button'); return b ? b.getBoundingClientRect().height : 0; }")
        check("touch menu items are at least 44 px", bh >= 44, bh)
        await pg.evaluate("() => document.dispatchEvent(new TouchEvent('touchend', {bubbles:true, cancelable:true}))")
        # moving the finger cancels
        await pg.keyboard.press("Escape")
        await pg.evaluate("() => { document.getElementById('ctxm').style.display = 'none'; }")
        await pg.evaluate("""([x,y]) => { const e = document.elementFromPoint(x,y); const t = new Touch({identifier:2, target:e, clientX:x, clientY:y});
          e.dispatchEvent(new TouchEvent('touchstart', {bubbles:true, cancelable:true, touches:[t], targetTouches:[t], changedTouches:[t]}));
          const t2 = new Touch({identifier:2, target:e, clientX:x, clientY:y + 40});
          document.dispatchEvent(new TouchEvent('touchmove', {bubbles:true, cancelable:true, touches:[t2], targetTouches:[t2], changedTouches:[t2]})); }""", [x, y])
        await pg.wait_for_timeout(900)
        check("moving the finger does not open the menu", not await pg.evaluate("() => { const m = document.getElementById('ctxm'); return !!m && m.style.display === 'block'; }"))
        h = await pg.evaluate("() => Math.min(...[...document.querySelectorAll('input[type=text],select')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height))")
        check("fields are at least 40 px high on touch", h >= 40, h)
        await br.close()
def main():
    tmp = tempfile.mkdtemp(); app = os.path.join(tmp, "app"); shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "*.zip"))
    port = 5300 + os.getpid() % 500
    code = CHILD % {"app": app, "port": port}
    ch = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=app)
    try:
        for line in ch.stdout:
            if line.startswith("READY"): break
        arcp = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/arc").read())["port"]
        asyncio.run(run(arcp))
    finally:
        ch.kill(); shutil.rmtree(tmp, ignore_errors=True)
    print("all ok" if not fails else "FAILED: " + ", ".join(fails)); sys.exit(1 if fails else 0)
main()
