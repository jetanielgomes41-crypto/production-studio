"""Uses every button on every Projects and Archive screen like a person would, one click per fresh screen, and reports:
script errors, failed requests (HTTP 4xx and 5xx), and clicks that did nothing at all (no window, no toast, no change on the page).
Destructive buttons are left out. Usage: python3 tools/click_audit.py [screen-name ...]   (exit 1 when something is found)"""
import asyncio, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc_layout_check as lc

SKIP = re.compile(r"(delet|remov|discard|apag|supprim|elimin|reset|repor|empty|esvaz|vider|purge|cancel the project|cancelar o projeto|install|restart|reinici|back up|copia de seg|sauvegard|send to the acc|enviar ao contab|zip|excel|export|exportar|open the folder|show in folder|abrir a pasta|mostrar na pasta|open archive|print|imprimir|^×$|^x$|close|fechar|cancel|cancelar|annuler|decline|rejeit|recus)", re.I)
BTN_JS = r"""() => {
const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
const root = document.getElementById("modal") && getComputedStyle(document.getElementById("modal")).display !== "none" ? document.getElementById("modalBox") : document.body;
const out = []; let i = 0;
[...root.querySelectorAll("button, a.btn, [role=button]")].filter(vis).forEach(b => { b.setAttribute("data-ca", i); out.push({i, label: (b.innerText || b.title || "").trim().replace(/\s+/g, " ").slice(0, 50), dis: !!b.disabled}); i++; });
return out; }"""
STATE_JS = r"""() => { const m = document.getElementById("modal"); const t = document.getElementById("toast");
return JSON.stringify({modal: !!m && getComputedStyle(m).display !== "none", toast: !!t && getComputedStyle(t).display !== "none" && (t.innerText || "").length > 0, view: window.curView || "", len: document.body.innerText.length, html: document.body.innerHTML.length, pv: !!document.getElementById("pvModal") && getComputedStyle(document.getElementById("pvModal")).display === "flex"}); }"""

async def main():
    from playwright.async_api import async_playwright
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    tmp = tempfile.mkdtemp(prefix="click_audit_"); port = lc.free_port()
    srv = subprocess.Popen([sys.executable, lc.__file__, "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"; found = {}; total = 0
    try:
        for _ in range(200):
            try: urllib.request.urlopen(base + "/api/state", timeout=2); break
            except Exception: time.sleep(0.2)
        ids = lc.seed(base, tmp)
        async with async_playwright() as p:
            br = await p.chromium.launch(); ctx = await br.new_context(viewport={"width": 1440, "height": 900}, locale="en-GB"); pg = await ctx.new_page()
            errs = []; bad = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.on("response", lambda r: bad.append(f"{r.status} {r.request.method} {r.url.split('/', 3)[-1][:70]}") if r.status >= 400 and "/preview/" not in r.url and "favicon" not in r.url else None)
            pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
            async def fresh(js):
                await pg.goto(base + "/?embed=1&lang=en&view=board"); await pg.wait_for_timeout(700)
                await pg.evaluate("window.IDS = " + json.dumps(ids))
                if "propData" in js or "projFiles" in js:
                    await pg.evaluate("void (() => { openProc(IDS.p1, 'expenses'); })()"); await pg.wait_for_timeout(900)
                try: await pg.evaluate("void (() => { " + js + " })()")
                except Exception as e: errs.append("setup: " + str(e)[:80])
                await pg.wait_for_timeout(600)
            for label, js in lc.SCREENS:
                if only and label not in only: continue
                await fresh(js)
                btns = await pg.evaluate(BTN_JS); print("screen", label, len(btns), flush=True)
                for b in btns:
                    if b["dis"] or not b["label"] or SKIP.search(b["label"]): continue
                    total += 1
                    errs.clear(); bad.clear()
                    await fresh(js)
                    cur = await pg.evaluate(BTN_JS)
                    if len(cur) != len(btns) or not any(c["label"] == b["label"] for c in cur): await pg.wait_for_timeout(800); cur = await pg.evaluate(BTN_JS)
                    tgt = next((c for c in cur if c["label"] == b["label"]), None)
                    if not tgt: continue
                    before = json.loads(await pg.evaluate(STATE_JS))
                    try: await pg.locator(f'[data-ca="{tgt["i"]}"]').first.click(timeout=3000)
                    except Exception as e: found.setdefault(f"{label} | {b['label']}", []).append("could not be clicked: " + str(e).split("\n")[0][:90]); continue
                    await pg.wait_for_timeout(500)
                    after = json.loads(await pg.evaluate(STATE_JS))
                    probs = []
                    if errs: probs.append("script error: " + errs[0])
                    if bad: probs.append("request failed: " + bad[0])
                    if before == after and not errs: probs.append("nothing happened")
                    if probs:
                        found.setdefault(f"{label} | {b['label']}", []).extend(probs); print(f"{label} | {b['label']} -> {'; '.join(probs)}", flush=True)
            await br.close()
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
    for k, v in found.items(): print(k, "->", "; ".join(v))
    print(f"\nclick audit: {total} buttons clicked, {len(found)} with a problem")
    sys.exit(1 if found else 0)
asyncio.run(main())
