"""V4.4.0 screens: the project kind in the form, an own production's page (no client, own budget card, revenue), the books card with entities and starting funds,
and the Settings card, driven like a person in a browser. Usage: python3 tools/own_ui_test.py"""
import asyncio, os, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc_layout_check as lc


async def run():
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="oui_"); port = lc.free_port()
    srv = subprocess.Popen([sys.executable, os.path.abspath(lc.__file__), "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"; fails = []

    def check(n, c, i=""):
        print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:300]))
        if not c: fails.append(n)
    try:
        for _ in range(200):
            try: urllib.request.urlopen(base + "/api/state", timeout=2); break
            except Exception: time.sleep(0.2)
        lc.seed(base, tmp)
        async with async_playwright() as p:
            br = await p.chromium.launch()
            langs = os.environ.get("LANGS", "en,pt,fr,es").split(",")
            for lang in langs:
                pg = await (await br.new_context(viewport={"width": 1366, "height": 800}, locale="en-GB")).new_page()
                errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
                await pg.goto(base + f"/?embed=1&lang={lang}&view=board"); await pg.wait_for_timeout(1800)
                tag = " (" + lang + ")"
                await pg.evaluate("void propForm(null)"); await pg.wait_for_timeout(500)
                check("the form asks for the kind of project" + tag, await pg.locator("#pf_biz").count() == 1)
                check("a client project shows the client fields" + tag, await pg.locator("#pf_own").is_visible())
                ref1 = await pg.input_value("#pf_ref")
                await pg.select_option("#pf_biz", "own"); await pg.wait_for_timeout(300)
                check("an own production hides client, tax number, contact and proposal" + tag, not await pg.locator("#pf_own").is_visible() and not await pg.locator("#pf_otax").is_visible() and not await pg.locator("#pf_prop").is_visible())
                ref2 = await pg.input_value("#pf_ref")
                check("the reference changes to the own production code" + tag, "OWN" in ref2 and ref2 != ref1, (ref1, ref2))
                check("it has four stages to start from" + tag, await pg.locator("#pf_stage option").count() == 4)
                await pg.fill("#pf_addr", "Spec ad " + lang); await pg.fill("#pf_price", "1500")
                await pg.click("#pf_save"); await pg.wait_for_timeout(1500)
                page = await pg.inner_text("#procPage")
                check("the project page opens for the own production" + tag, "OWN" in page and "Spec ad" in page, page[:200])
                check("no client card text and no fee and payments card" + tag, "Fee and payments" not in page and "Valor e pagamentos" not in page, page[:300])
                check("the own production card shows the budget" + tag, "1500" in __import__("re").sub(r"[ .,\u00a0\u202f]", "", page), page[:400])
                n = await pg.locator("#procPage .stepper .step, #procPage .stepper > *").count()
                check("the steps are the four of an own production" + tag, n >= 4, n)
                await pg.evaluate("openProc(curProp, 'entrega')"); await pg.wait_for_timeout(900)
                check("the last step has the revenue card" + tag, await pg.locator("#rv_amt").count() == 1)
                await pg.fill("#rv_src", "YouTube"); await pg.fill("#rv_amt", "250")
                await pg.click("#rv_amt >> xpath=ancestor::div[contains(@class,'card')]//button[contains(@onclick,'revAdd')]"); await pg.wait_for_timeout(1200)
                page = await pg.inner_text("#procPage")
                check("the revenue shows with its source and counts as earned back" + tag, "YouTube" in page and "250" in page, page[:500])
                # the type can change back and forth
                await pg.evaluate("void propForm(propData.property)"); await pg.wait_for_timeout(500)
                check("the edit form keeps the kind" + tag, await pg.input_value("#pf_biz") == "own")
                await pg.click("#pf_no"); await pg.wait_for_timeout(300)
                # books
                await pg.evaluate("show('profit')"); await pg.wait_for_timeout(2500)
                books = await pg.inner_text("#booksBox")
                check("the profit page has the books card with the entity" + tag, len(books) > 40, books[:200])
                first = lang == langs[0]                       # the entity steps change the data, so they run once; the other languages only read the screens
                if first: check("no funds line without starting funds" + tag, await pg.locator("#booksBox .money").count() == 1, await pg.locator("#booksBox .money").count())
                check("the own productions are listed with money put in" + tag, "OWN" in books, books[:600])
                if first:
                    await pg.evaluate("entNew()"); await pg.wait_for_timeout(400)
                    await pg.fill("#en_name", "Eiger Unip"); await pg.fill("#en_funds", "20000")
                    await pg.evaluate("document.getElementById('en_start').value = new Date(Date.now()).toLocaleDateString('en-GB').replace(/\\//g, '.')")
                    await pg.click("#enOk"); await pg.wait_for_timeout(1800)
                    books = await pg.inner_text("#booksBox")
                    check("a new company entity opens with its funds line" + tag, "20" in books and await pg.locator("#booksBox .money").count() == 2, books[:500])
                    check("the money movements form is there once there are funds" + tag, await pg.locator("#mv_amt").count() == 1)
                    await pg.fill("#mv_amt", "5000"); await pg.click("#booksBox button[onclick^=moveAdd]"); await pg.wait_for_timeout(1200)
                    books = await pg.inner_text("#booksBox")
                    check("a capital movement is listed" + tag, "5" in books and await pg.locator("#booksBox table.list tbody tr").count() >= 1, books[:500])
                await pg.evaluate("show('settings')"); await pg.wait_for_timeout(1200)
                ent = await pg.evaluate("document.getElementById('entBox') ? document.getElementById('entBox').innerText : ''")
                check("Settings lists the entities" + tag, ent.count("\n") >= 1, ent[:300])
                check("no script errors" + tag, not errs, errs[:2])
                await pg.close()
            await br.close()
    finally:
        srv.terminate()
    print("\n" + ("all ok" if not fails else "%d FAILED: %s" % (len(fails), "; ".join(fails))))
    sys.exit(1 if fails else 0)

asyncio.run(run())
