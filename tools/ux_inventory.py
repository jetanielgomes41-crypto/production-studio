"""What is on every Projects/Archive screen: buttons, repeated labels, small touch targets, rows with no right-click, buttons that do the same.
Usage: python3 tools/ux_inventory.py [--touch]   (prints a report; used to find what to simplify, not a pass/fail test)"""
import asyncio, json, os, shutil, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc_layout_check as lc

INV_JS = r"""() => {
const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
const root = document.getElementById("modal") && getComputedStyle(document.getElementById("modal")).display !== "none" ? document.getElementById("modalBox") : document.body;
const btns = [...root.querySelectorAll("button, a.btn, .chip[onclick], [role=button]")].filter(vis);
const label = b => (b.innerText || b.title || b.value || "").trim().replace(/\s+/g, " ").slice(0, 40);
const counts = {}; btns.forEach(b => { const l = label(b); if (l) counts[l] = (counts[l] || 0) + 1; });
const small = btns.filter(b => { const r = b.getBoundingClientRect(); return r.height < 30 || r.width < 30; }).map(label).filter(Boolean);
const rows = [...root.querySelectorAll("tr[onclick], tr.r, .task, .card[onclick]")].filter(vis);
const noCtx = rows.filter(r => !r.getAttribute("oncontextmenu") && !r.closest("[oncontextmenu]")).length;
const inputs = [...root.querySelectorAll("input:not([type=hidden]), select, textarea")].filter(vis);
const smallIn = inputs.filter(i => i.type !== "checkbox" && i.getBoundingClientRect().height < 30).length;
const ck = inputs.filter(i => (i.type === "checkbox" || i.type === "radio") && i.getBoundingClientRect().width < 18).length;
return {n: btns.length, labels: Object.entries(counts).sort((a, b) => b[1] - a[1]), small: [...new Set(small)].slice(0, 12), rowsNoCtx: noCtx, rows: rows.length, smallInputs: smallIn, tinyChecks: ck};
}"""


async def run(touch):
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="ux_")
    port = lc.free_port()
    srv = subprocess.Popen([sys.executable, os.path.abspath(lc.__file__), "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    out = []
    try:
        for _ in range(200):
            try: urllib.request.urlopen(base + "/api/state", timeout=2); break
            except Exception: time.sleep(0.2)
        ids = lc.seed(base, tmp)
        async with async_playwright() as p:
            br = await p.chromium.launch()
            ctx = await br.new_context(viewport={"width": 1366, "height": 768} if not touch else {"width": 820, "height": 1180}, locale="en-GB", has_touch=touch, is_mobile=False)
            pg = await ctx.new_page(); pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
            await pg.goto(base + "/?embed=1&lang=en&view=board"); await pg.wait_for_timeout(2500)
            await pg.evaluate("window.IDS = " + json.dumps(ids))
            for label, js in lc.SCREENS:
                try: await pg.evaluate("void (() => { " + js + " })()")
                except Exception as e: pass
                await pg.wait_for_timeout(1000)
                r = await pg.evaluate(INV_JS); r["screen"] = label; out.append(r)
            await br.close()
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
    return out


def main():
    touch = "--touch" in sys.argv
    res = asyncio.run(run(touch))
    for r in res:
        rep = [l + (" x%d" % c if c > 1 else "") for l, c in r["labels"]]
        print("\n== %s | %d buttons, %d/%d rows without right-click, small: %s, small inputs %d, tiny checks %d" % (r["screen"], r["n"], r["rowsNoCtx"], r["rows"], ", ".join(r["small"]) or "-", r["smallInputs"], r["tinyChecks"]))
        print("   " + " | ".join(rep))


if __name__ == "__main__":
    main()
