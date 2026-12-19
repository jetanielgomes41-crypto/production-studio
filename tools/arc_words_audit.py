"""Words audit of the archive screens: opens every screen of the archive (projects, a project and each of its tabs,
the project form, Inbox with each kind of file, Documents, Invoices, Clients and suppliers, Contracts, Settings) in
Portuguese and English and lists any visible text that still speaks of the property business the engine came from
(property, deed, CPCV, IMT, tenant, mediator...). Usage: python3 tools/arc_words_audit.py http://127.0.0.1:PORT"""
import asyncio, re, sys
from playwright.async_api import async_playwright

BAD = r"im[óo]ve(l|is)|propert(y|ies)|\bdeed|escritura|\bcpcv\b|\bimt\b|\bimi\b|caderneta|certid[ãa]o permanente|inquilin|\btenant|senhorio|landlord|mediador|mediator|arrend|\bseller\b|vendedor|\bbuyer\b|comprador|\bimpic\b|alojamento local|\bsiba\b|matricial|\bartigo\b|\bfra[cç][ãa]o\b|tipologia|typology|empreit|\bobra\b|licenciamento|\bprocess(o|os|es)?\b|investid|invested|revenda|resale|\bowner|propriet[áa]ri"
SCREENS = [
    ("board", "show('board')"), ("closed", "boardClosed = true; show('board')"),
    ("proc", "openProc(1)"), ("proc-expenses", "openProc(1, 'expenses')"), ("proc-photos", "openProc(1, 'photos')"), ("proc-contracts", "openProc(1, 'contracts')"),
    ("proc-form", "openProc(1); setTimeout(() => propForm(propData.property), 700)"), ("new-form", "show('board'); propForm(null)"),
    ("requests", "openProc(1); setTimeout(() => docRequests(1), 700)"),
    ("queue", "show('queue')"), ("documents", "show('archive')"), ("invoices", "show('invoices')"), ("parties", "show('parties')"),
    ("contracts", "show('contracts')"), ("settings", "show('settings')"), ("export", "show('export')"),
]


async def run(base):
    found = {}
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for lang in ("en", "pt"):
            pg = await (await br.new_context(viewport={"width": 1366, "height": 768})).new_page()
            await pg.goto(f"{base}/?embed=1&lang={lang}&view=board"); await pg.wait_for_timeout(2500)
            shots = list(SCREENS)
            names = await pg.evaluate("queueFiles('')")
            shots += [("queue:" + n, f"show('queue'); qSel = new Set(); qCur = {n!r}; renderQueue()") for n in names[:12]]
            for name, js in shots:
                try:
                    await pg.evaluate("closeModal && closeModal()")
                except Exception:
                    pass
                try:
                    await pg.evaluate("void (() => { " + js + " })()"); await pg.wait_for_timeout(1300)
                except Exception as e:
                    found.setdefault(lang + " " + name, []).append("ERROR " + str(e)[:80]); continue
                txt = await pg.evaluate("""() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                  for (let n = w.nextNode(); n; n = w.nextNode()) { const e = n.parentElement; if (!e || !n.textContent.trim()) continue; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                    if (r.width && r.height && s.display !== 'none' && s.visibility !== 'hidden' && !e.closest('datalist,script,style')) out.push(n.textContent.trim()); }
                  document.querySelectorAll('input[placeholder],textarea[placeholder]').forEach(i => { if (i.offsetParent) out.push(i.placeholder); });
                  document.querySelectorAll('select').forEach(sl => { if (sl.offsetParent) [...sl.options].forEach(o => out.push(o.text)); });
                  return out; }""")
                for t in txt:
                    if re.search(BAD, t, re.I) and not re.search(r"EV-PROJ|Production Studio", t):
                        found.setdefault(lang + " " + name, []).append(t[:140])
            await pg.close()
        await br.close()
    n = 0
    for k, v in found.items():
        v = list(dict.fromkeys(v))
        n += len(v)
        print("==", k); [print("   ", x) for x in v[:40]]
    print(f"{n} texts to change" if n else "OK, no property words on screen")
    return n

if __name__ == "__main__":
    sys.exit(1 if asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5301")) else 0)
