"""Clicks every non-destructive button on every top tab of the Production Studio shell (Setup, the 7 document tabs, Billing, Invoice Archive, Taxes, Media, Settings),
and reports script errors, failed requests (HTTP 4xx/5xx) and clicks that changed nothing. Usage: python3 tools/shell_click_audit.py"""
import asyncio, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILD = r'''
import sys, threading, time, os
sys.path.insert(0, %(app)r)
os.environ["HOME"] = %(home)r; os.environ["USERPROFILE"] = %(home)r
import studio
studio.serve(%(port)d)
'''
SKIP = re.compile(r"(delet|remov|discard|apag|supprim|reset|repor|empty|purge|install|restart|back up|backup|zip|export|folder|print|close|cancel|quit|sair|exit|update|logo|choose|browse|pick|import|upload|open|download|generate|gerar|gérer|générer|send|enviar)", re.I)
BTN = r"""() => { const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
const tab = document.querySelector("section.tab.on"); if (!tab) return [];
return [...tab.querySelectorAll("button, a.btn")].filter(vis).map((b, i) => { b.setAttribute("data-sa", i); return {i, label: (b.innerText || b.title || "").trim().replace(/\s+/g, " ").slice(0, 40), dis: !!b.disabled}; }); }"""
ST = r"""() => JSON.stringify({h: document.body.innerHTML.length, t: document.body.innerText.length, tab: (document.querySelector("section.tab.on") || {}).id, m: [...document.querySelectorAll(".modal,.overlay,#toast,.toast")].filter(e => e.offsetParent !== null).length}) """

async def main():
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="sca_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(os.path.join(home, "Downloads"))
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_sa.py"), "w").write(CHILD % {"app": app, "home": home, "port": port})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_sa.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"; found = {}; total = 0
    try:
        for _ in range(150):
            try: urllib.request.urlopen(base + "/api/state", timeout=2); break
            except Exception: time.sleep(0.4)
        import json as _j
        urllib.request.urlopen(urllib.request.Request(base + "/api/settings", _j.dumps({"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"}).encode(), {"Content-Type": "application/json"}, method="POST"), timeout=20)
        async with async_playwright() as p:
            br = await p.chromium.launch(); pg = await (await br.new_context(viewport={"width": 1440, "height": 900})).new_page()
            errs = []; bad = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            pg.on("response", lambda r: bad.append(f"{r.status} {r.request.method} {r.url.split('/', 3)[-1][:60]}") if r.status >= 400 and "favicon" not in r.url and "logo.png" not in r.url else None)
            pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
            tabs = ["projects", "setup", "doc:PROP", "doc:CLSHT", "doc:SHTLST", "doc:PRPT", "doc:RLS", "doc:LSA", "doc:AUD", "new", "inbox", "taxes", "media", "settings"]
            for tb in tabs:
                async def go():
                    await pg.goto(base + "/"); await pg.wait_for_timeout(1500)
                    k, _, ty = tb.partition(":")
                    sel = f'#legacy_nav button[data-tab="{k}"]' + (f'[data-type="{ty}"]' if ty else "")
                    await pg.evaluate('s => document.querySelector(s).click()', sel); await pg.wait_for_timeout(900)
                await go()
                btns = await pg.evaluate(BTN); print("tab", tb, len(btns), flush=True)
                for b in btns:
                    if b["dis"] or not b["label"] or SKIP.search(b["label"]): continue
                    total += 1; errs.clear(); bad.clear()
                    await go()
                    cur = await pg.evaluate(BTN); t = next((c for c in cur if c["label"] == b["label"]), None)
                    if not t: continue
                    before = await pg.evaluate(ST)
                    try: await pg.locator(f'[data-sa="{t["i"]}"]').first.click(timeout=2500)
                    except Exception as e: found[f"{tb} | {b['label']}"] = ["could not be clicked"]; continue
                    await pg.wait_for_timeout(500)
                    after = await pg.evaluate(ST); pr = []
                    if errs: pr.append("script error: " + errs[0])
                    if bad: pr.append("request failed: " + bad[0])
                    if before == after and not errs: pr.append("nothing happened")
                    if pr: found[f"{tb} | {b['label']}"] = pr; print(f"{tb} | {b['label']} -> {'; '.join(pr)}", flush=True)
            await br.close()
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nshell click audit: {total} buttons clicked, {len(found)} with a problem")
    sys.exit(1 if found else 0)
asyncio.run(main())
