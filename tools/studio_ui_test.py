"""V3.11.0 screens: Leads, Money, Reports, Crew and gear, and the project cards (acceptance, template, time, mileage, delivery steps),
driven like a person in a browser. Usage: python3 tools/studio_ui_test.py"""
import asyncio, json, os, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc_layout_check as lc


async def run():
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="sui_"); port = lc.free_port()
    srv = subprocess.Popen([sys.executable, os.path.abspath(lc.__file__), "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"; fails = []

    def check(n, c, i=""):
        print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:300]))
        if not c: fails.append(n)
    try:
        for _ in range(200):
            try: urllib.request.urlopen(base + "/api/state", timeout=2); break
            except Exception: time.sleep(0.2)
        ids = lc.seed(base, tmp); p1 = ids["p1"]
        async with async_playwright() as p:
            br = await p.chromium.launch()
            for lang in ("en", "pt", "fr", "es"):
                pg = await (await br.new_context(viewport={"width": 1366, "height": 760}, locale="en-GB")).new_page()
                errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
                await pg.goto(base + f"/?embed=1&lang={lang}&view=board"); await pg.wait_for_timeout(1800)
                for v, sel in (("leads", "#leadsPage"), ("money", "#moneyPage"), ("profit", "#profitPage"), ("studio", "#studioPage")):
                    await pg.evaluate(f"show('{v}')"); txt = ""
                    for _ in range(40):                      # the view may wait for exchange rates: give it up to 20 s
                        await pg.wait_for_timeout(500)
                        txt = await pg.evaluate(f"document.querySelector('{sel}').innerText")
                        if len(txt) > 40: break
                    check(f"[{lang}] {v} view draws", len(txt) > 40 and "undefined" not in txt and "sx_" not in txt, txt[:200])
                if lang == "en":
                    await pg.evaluate("show('money')"); await pg.wait_for_timeout(1500)
                    check("the Money page starts with what waits on others", "waiting on others" in (await pg.evaluate("document.querySelector('#moneyPage').innerText")).lower())
                check(f"[{lang}] no script errors on the new views", not errs, errs[:2])
                if lang != "en": await pg.close(); continue
                # leads: add, log an email, draft, link
                await pg.evaluate("show('leads')"); await pg.wait_for_timeout(500)
                await pg.evaluate("leadForm()"); await pg.wait_for_timeout(300)
                await pg.fill("#ldC", "Hotel Test Palace"); await pg.click("#ldSave") if await pg.query_selector("#ldSave") else None
                await pg.wait_for_timeout(900)
                check("a new lead is saved and listed", "Hotel Test Palace" in await pg.evaluate("document.querySelector('#leadsPage').innerText"))
                # project page: cards for the proposal stage
                await pg.evaluate(f"openProc({p1}, 'proposta')"); await pg.wait_for_timeout(1200)
                body = await pg.evaluate("document.getElementById('procPage').innerText.toLowerCase()")
                check("the proposal stage shows the acceptance card", "acceptance" in body, body[:200] + " ..LEN " + str(len(body)))
                check("the proposal stage shows the template card", "template" in body.lower(), body[:200] + " ..LEN " + str(len(body)))
                await pg.click("#acGo"); await pg.wait_for_timeout(1500)
                pj = json.loads(urllib.request.urlopen(base + "/api/properties/%d" % p1).read())
                check("accepting a project already in pre-production keeps its stage and writes the date", pj["property"]["stage"] == "preproducao" and pj["studio"]["acceptance"]["accepted_at"], pj["property"]["stage"])
                r3 = json.loads(urllib.request.urlopen(urllib.request.Request(base + "/api/properties", json.dumps({"ref": "EV-PROJ-2026-777", "address": "Fresh proposal", "owner_name": "Hotel Nova", "price": "1000", "stage": "proposta", "business": "flip"}).encode(), {"Content-Type": "application/json"})).read())
                p3 = r3["saved_id"]; await pg.evaluate("loadState()"); await pg.evaluate(f"openProc({p3}, 'proposta')"); await pg.wait_for_timeout(1200)
                await pg.click("#acGo"); await pg.wait_for_timeout(1500)
                pj3 = json.loads(urllib.request.urlopen(base + "/api/properties/%d" % p3).read())
                check("accepting a proposal in the proposal stage confirms the project", pj3["property"]["stage"] == "confirmado", pj3["property"]["stage"])
                await pg.evaluate(f"openProc({p1}, 'rodagem')"); await pg.wait_for_timeout(1200)
                await pg.evaluate(f"openProc({p1}, 'rodagem')"); await pg.wait_for_timeout(1200)
                await pg.fill("#tmH", "2,5"); await pg.fill("#tmK", "edit"); await pg.click("#tmAdd"); await pg.wait_for_timeout(1200)
                await pg.fill("#trF", "Geneva"); await pg.fill("#trT", "Sion"); await pg.fill("#trK", "160"); await pg.check("#trR"); await pg.click("#trAdd"); await pg.wait_for_timeout(1200)
                pj = json.loads(urllib.request.urlopen(base + "/api/properties/%d" % p1).read())
                check("2,5 hours typed in the card are stored as 2.5", abs(pj["studio"]["time"]["hours"] - 2.5) < 0.01 if isinstance(pj["studio"].get("time"), dict) else False, pj["studio"].get("time"))
                check("a round trip of 160 km counts 320 km", pj["studio"]["trips"]["km"] == 320, pj["studio"]["trips"])
                body = await pg.evaluate("document.getElementById('procPage').innerText.toLowerCase()")
                check("the shoot stage shows time and mileage cards", "time" in body and "mileage" in body, body[:400])
                await pg.evaluate(f"openProc({p1}, 'posproducao')"); await pg.wait_for_timeout(1200)
                body = await pg.evaluate("document.getElementById('procPage').innerText.toLowerCase()")
                await pg.click("text=Sent today"); await pg.wait_for_timeout(1200)
                dl = json.loads(urllib.request.urlopen(base + "/api/properties/%d" % p1).read())
                check("Sent today stamps the delivery date", any(d.get("delivered") for d in dl.get("deliverables", [])), dl.get("deliverables"))
                check("a deliverable has a Sent today button", "sent today" in body, body[:500])
                await pg.close()
            await br.close()
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    return not fails

sys.exit(0 if asyncio.run(run()) else 1)
