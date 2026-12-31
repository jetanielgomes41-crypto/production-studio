"""Layout check of the Projects and Archive screens (the archive engine shown in Production Studio's window).
Opens every screen of the archive, inside its frame size and as Production Studio shows it (embed mode), at six
screen sizes, and fails when something is not neat (same rules as Property Investor's layout check):
- the page is wider than the window, a button, tab, chip or label wraps or is cut, a choice list is too narrow,
  two boxes overlap, something sticks out, a wide empty band on the right.
Seeds real-looking projects, invoices, receipts and Inbox files first. Runs in the build; a problem stops it.
Usage: python3 tools/arc_layout_check.py [--shots folder] [--sizes 1366x768,1920x1080]"""
import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SIZES = {
    "small-1024x640": (1024, 640),
    "laptop-1280x720": (1280, 720),
    "laptop-1366x768": (1366, 768),
    "laptop-1536x864": (1536, 864),
    "fullhd-1920x1080": (1920, 1080),
    "qhd-2560x1440": (2560, 1440),
    "touch-1024x768": (1024, 768),
}
# the frame starts under Production Studio's own bar
BAR = 56

CHECK_JS = r"""
() => {
  const out = [];
  const W = document.documentElement.clientWidth;
  const vis = el => { if (!el || !el.getBoundingClientRect) return false; const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && !el.closest("#toast") && !el.closest(".tsug"); };
  const name = el => (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "")) +
    ` "${(el.innerText || el.value || el.placeholder || "").trim().replace(/\s+/g, " ").slice(0, 34)}"`;
  const modalOn = getComputedStyle(document.getElementById("modal")).display !== "none";
  const scope = modalOn ? document.getElementById("modal") : (document.querySelector(".view.on") || document.body);
  const inScope = el => scope.contains(el) || (!modalOn && el.closest("header, nav"));
  const all = sel => [...document.querySelectorAll(sel)].filter(el => vis(el) && inScope(el));
  // 1. the whole page wider than the window
  if (document.documentElement.scrollWidth > W + 1) out.push(`page wider than window: ${document.documentElement.scrollWidth} > ${W}`);
  // 2. one-line things that wrap or are cut
  const lines = el => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let wrapped = false;
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (!n.textContent.trim() || !vis(n.parentElement)) continue;
      const rng = document.createRange(); rng.selectNodeContents(n);
      const rects = [...rng.getClientRects()].filter(r => r.width > 1);
      const lh = parseFloat(getComputedStyle(n.parentElement).lineHeight) || parseFloat(getComputedStyle(n.parentElement).fontSize) * 1.3;
      if (rects.length > 1 && Math.max(...rects.map(r => r.top)) - Math.min(...rects.map(r => r.top)) > lh * 0.6) wrapped = true;
    }
    return wrapped;
  };
  for (const el of all("nav button, button, .btn, .chip, .ms, .state, .tag, th, .money label, .money b, .kbd, .step .sl")) {
    if (el.closest(".pickrow") || el.closest(".qth") || el.closest("#v-archive .chips") || el.classList.contains("pickrow")) continue;   // list rows of names and rows of the left menu may take two lines
    if (lines(el)) out.push(`wraps: ${name(el)}`);
    const s = getComputedStyle(el);
    if (el.scrollWidth > el.clientWidth + 2 && s.overflow !== "visible") out.push(`text cut: ${name(el)}`);
  }
  // 2b. field labels above inputs in a row of fields: two lines push the field below out of line
  for (const el of all(".grid2 > div > label, .grid3 > div > label")) if (lines(el)) out.push(`label wraps: ${name(el)}`);
  // 2c. a choice list too narrow for the choice it shows
  const cv = document.createElement("canvas").getContext("2d");
  for (const el of all("select")) {
    const o = el.options[el.selectedIndex]; if (!o) continue;
    const s = getComputedStyle(el); cv.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
    const need = cv.measureText(o.text).width + parseFloat(s.paddingLeft) + 22;
    if (need > el.clientWidth + 2) out.push(`select cut: ${name(el)} needs ${Math.round(need)} has ${el.clientWidth}`);
  }
  // 2d. a word split over two lines in a narrow cell
  for (const el of all("td, .kv > span, .person b")) {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      for (const m of n.textContent.matchAll(/[^\s\-\/]{3,}/g)) {
        const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
        const tops = new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top)));
        if (tops.size > 1) { out.push(`word split: "${m[0].slice(0, 20)}" in ${name(el)}`); break; }
      }
    }
  }
  // 3. sticks out of the window
  for (const el of all(".card, button, input, select, textarea, table, h1, h2, .money > div, .modalbox, #modalBox")) {
    const r = el.getBoundingClientRect();
    const sc = el.closest(".tablewrap, .qstrip, .stepper, .pages");
    if ((r.right > W + 1 || r.left < -1) && !(sc && sc.scrollWidth > sc.clientWidth)) out.push(`outside window: ${name(el)} right=${Math.round(r.right)} > ${W}`);
  }
  // 4. sticks out of its own box
  for (const box of all(".card, #modalBox, .money > div")) {
    const b = box.getBoundingClientRect();
    for (const el of box.querySelectorAll("button, input, select, textarea, .chip, b, table")) {
      if (!vis(el) || el.closest(".tablewrap") || el.closest(".pages")) continue;
      const r = el.getBoundingClientRect();
      if (r.right > b.right + 1 || r.left < b.left - 1) out.push(`outside its box: ${name(el)} in ${name(box)}`);
    }
  }
  // 5. neighbours that overlap
  const sel = ".card, button, .btn, input, select, textarea, label, h1, h2, h3, table, .money > div, .chip";
  const parents = new Set(all(sel).map(e => e.parentElement));
  for (const p of parents) {
    const kids = [...p.children].filter(e => e.matches(sel) && vis(e) && !["fixed", "absolute"].includes(getComputedStyle(e).position));
    for (let i = 0; i < kids.length; i++) for (let j = i + 1; j < kids.length; j++) {
      const a = kids[i].getBoundingClientRect(), b = kids[j].getBoundingClientRect();
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 2 && oy > 2) out.push(`overlap: ${name(kids[i])} / ${name(kids[j])}`);
    }
  }
  // 5b. a row that must stay on one line and does not fit: the top bar, the steps of a process, card titles, button rows
  for (const el of all("nav, .stepper, .phead, .chead, .actions, .money, .qhead, .qfoot")) {
    if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).flexWrap !== "wrap") out.push(`row does not fit: ${name(el)} ${el.scrollWidth} > ${el.clientWidth}`);
  }
  // 6. the page does not use the width it has: a wide empty band on the right of the cards
  if (!modalOn) {
    const cards = all(".card").filter(c => !c.closest("#modal"));
    if (cards.length) {
      const right = Math.max(...cards.map(c => c.getBoundingClientRect().right));
      const view = (document.querySelector(".view.on") || document.body).getBoundingClientRect();
      const empty = view.right - right;
      if (empty > Math.max(220, view.width * 0.22)) out.push(`unused width: ${Math.round(empty)}px empty on the right of the page`);
    }
  }
  return [...new Set(out)];
}
"""


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arc_words_audit import BAD  # noqa: E402
TEXT_JS = """() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const e = n.parentElement; if (!e || !n.textContent.trim()) continue; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width && r.height && s.display !== 'none' && s.visibility !== 'hidden' && !e.closest('datalist,script,style')) out.push(n.textContent.trim()); }
  document.querySelectorAll('input[placeholder],textarea[placeholder]').forEach(i => { if (i.offsetParent) out.push(i.placeholder); });
  document.querySelectorAll('select').forEach(sl => { if (sl.offsetParent) [...sl.options].forEach(o => out.push(o.text)); });
  return out; }"""


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def serve_copy(tmp, port):
    """Second process: the archive engine with its own data, archive and inbox folders."""
    os.environ.update(PS_HOME=os.path.join(tmp, "home"), PS_RES=HERE, PS_ARCHIVE=os.path.join(tmp, "archive"), PS_INBOX=os.path.join(tmp, "inbox"))
    for d in ("home", "archive", "inbox"):
        os.makedirs(os.path.join(tmp, d), exist_ok=True)
    sys.path.insert(0, HERE)
    import arc_core
    s = arc_core.get_settings()
    s.update(online_lookup=False, ui_lang="pt", folder_lang="pt", setup_done=True, company_done=True, backup_reminder=False, starter_done=True,
             uses_mediator=False, impic_quarter_alert=False, company={"name": "Eiger Visuals Unipessoal Lda", "nipc": "509999999"})
    arc_core.save_settings(s)
    import arc_app
    arc_app.serve(port)


def call(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def pdf(path, lines):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(path)
    y = 800
    for ln in lines:
        c.drawString(60, y, ln)
        y -= 18
    c.save()


def seed(base, tmp):
    """Two projects with long names, an expense and an income invoice, a payment receipt, and Inbox files of each kind."""
    y = date.today().year
    ids = {}
    st = call(base, "/api/state")
    ref = (st.get("next_refs") or {}).get("flip") or f"EV-PROJ-{y}-001"
    r = call(base, "/api/properties", {"ref": ref, "address": "Filme institucional do hotel com um título bastante comprido", "owner_name": "Hotel Restaurante Muito Grande Com Nome Comprido Lda",
                                       "owner_tax": "509999990", "place": "Genève", "price": "18500", "currency": "CHF", "shoot_from": f"{y}-12-22", "shoot_to": f"{y}-12-23",
                                       "delivery_date": f"{y + 1}-01-15", "stage": "preproducao", "business": "flip", "client_contact": "Marie Dupont, marie@hotel.ch"})
    ids["p1"] = r["saved_id"]
    st = call(base, "/api/state")
    ref = (st.get("next_refs") or {}).get("flip")
    r = call(base, "/api/properties", {"ref": ref, "address": "Campanha de verão", "owner_name": "Chez Rosa Sàrl", "price": "4200", "stage": "posproducao", "business": "flip"})
    ids["p2"] = r["saved_id"]
    # V3.1: a payment plan, shoot days with crew (one booked on both projects the same day) and deliverables
    call(base, "/api/properties/%d/plan" % ids["p1"], {"preset": "50_50"})
    call(base, "/api/properties/%d/days" % ids["p1"], {"day": f"{y}-12-22", "location": "Genève, bord du lac avec um nome de local muito comprido", "call_time": "07:00",
                                                      "crew": [{"name": "Lisbon Camera Rental Lda", "role": "FX3 kit"}, {"name": "Ana Costa", "role": "Gaffer"}]})
    call(base, "/api/properties/%d/days" % ids["p2"], {"day": f"{y}-12-22", "crew": [{"name": "Ana Costa", "role": "Gaffer"}]})
    call(base, "/api/properties/%d/deliverables" % ids["p1"], {"name": "Filme institucional 90 s com versões para redes sociais", "version": "V3", "rounds_used": 3, "rounds_incl": 2})
    inbox = os.path.join(tmp, "inbox")
    pdf(os.path.join(inbox, "fatura-aluguer-material.pdf"), ["Lisbon Camera Rental Lda", "NIF 514123456", "Fatura FT 2026/877", f"Data: 18/12/{y}", "Aluguer de material", "Total a pagar: 615,00 EUR", "IVA 23%: 115,00"])
    pdf(os.path.join(inbox, "callsheet-dia-1.pdf"), ["CALL SHEET", "Project: " + ref, "Crew call 07:00", "Location: Genève"])
    pdf(os.path.join(inbox, "transferencia-rental.pdf"), ["Comprovativo de transferencia", f"Data: 19/12/{y}", "Nome do beneficiario: LISBON CAMERA RENTAL LDA", "Montante: 615,00 EUR"])
    pdf(os.path.join(inbox, "release-ana-costa.pdf"), ["MODEL RELEASE", "I, Ana Costa, grant the right to use my image", f"Signed 22/12/{y}"])
    pdf(os.path.join(inbox, "fatura-galp.pdf"), ["Galp Energia SA", "NIF 504499777", "Fatura FT 2026/41", f"Data: 12/12/{y}", "Total a pagar: 61,50 EUR"])
    for _ in range(60):
        try:
            if not call(base, "/api/inbox?force=1").get("pending"):
                break
        except Exception:
            pass
        time.sleep(0.5)
    return ids


SCREENS = [
    ("board", "show('board')"), ("closed", "boardClosed = true; show('board')"), ("board-again", "boardClosed = false; show('board')"),
    ("project", "openProc(IDS.p1)"), ("project-stage2", "openProc(IDS.p1, 'confirmado')"), ("project-expenses", "openProc(IDS.p1, 'expenses')"),
    ("project-photos", "openProc(IDS.p1, 'photos')"), ("project-contracts", "openProc(IDS.p1, 'contracts')"), ("project2", "openProc(IDS.p2)"),
    ("project-days", "openProc(IDS.p1, 'days')"), ("day-form", "dayForm(IDS.p1, (propData.days[0] || {}).id)"), ("project-deliv", "closeModal(); openProc(IDS.p1, 'deliv')"),
    ("deliv-form", "delivForm(IDS.p1, (propData.deliverables[0] || {}).id)"), ("plan-edit", "closeModal(); void (async () => { await openProc(IDS.p1, 'expenses'); await new Promise(r => setTimeout(r, 500)); planEdit(IDS.p1); })()"),
    ("calendar", "closeModal(); show('calendar')"), ("calendar-week", "CAL.mode = 'week'; renderCalendar()"), ("calendar-month", "CAL.mode = 'month'; renderCalendar()"),
    ("calendar-day", "calDayClick(new Date().toISOString().slice(0, 10))"), ("calendar-list", "CAL.mode = 'list'; renderCalendar()"),
    ("calendar-menu", "CAL.mode = 'month'; renderCalendar().then(() => { const d = document.querySelector('.calday'); const r = d.getBoundingClientRect(); d.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: r.left + 40, clientY: r.top + 40})); })"),
    ("old-start", "closeModal(); oldStart()"),
    ("old-review", "closeModal(); oldReview([{id: 0, name: '2025-10 Hotel Beau-Rivage brand film with a long folder name', title: 'Hotel Beau-Rivage brand film', client: 'Hotel Beau-Rivage SA', client_tax: 'CHE-123.456.789', ref: '', proposal_ref: 'EV-PROP-2025-0031', stage: 'closed', ptype: 'multi', fee: 12000, currency: 'CHF', shoot_days: ['2025-11-18', '2026-02-11'], delivery: '2026-03-15', terms: [[50, 'signing'], [50, 'delivery']], n_docs: 3, n_inv: 2, n_photos: 40, footage_n: 120, footage_size: 91268055040, skipped_known: 2, doc_list: [{name: 'Docs/agreement.pdf', type: 'contrato'}], inv_list: []}])"),
    ("form-project", "closeModal(); propForm(propData.property)"), ("form-new", "closeModal(); propForm(null)"), ("requests", "closeModal(); docRequests(IDS.p1)"),
    ("make-doc", "closeModal(); makeDocPick(IDS.p1)"),
    ("files-new", "closeModal(); void (async () => { await openProc(IDS.p1, 'expenses'); await projFiles(IDS.p1, '', 'new'); })()"),
    ("doc-edit-cost", "closeModal(); dmEdit((propData.invoices || [])[0] || {id: 0, kind: 'expense', property_id: IDS.p1}, async () => {})"),
    ("doc-edit-doc", "closeModal(); dmEdit({id: 0, family: 'property', doc_type: 'prop_other', property_id: IDS.p1, party_name: 'Hotel Restaurante Muito Grande Com Nome Comprido Lda', note: 'x'}, async () => {})"),
    ("doc-classify", "closeModal(); dmClassify({id: 0, doc_type: 'prop_other', number: 'a very long original file name of a scanned document.pdf'}, async () => {})"),
    ("doc-full-cost", "closeModal(); dmFull((propData.invoices || [])[0] || {id: 0, family: 'invoice', kind: 'expense', property_id: IDS.p1}, async () => {})"),
    ("doc-full-project", "closeModal(); dmFull({id: 0, family: 'property', doc_type: 'prop_other', property_id: IDS.p1, party_name: 'Hotel Restaurante Muito Grande Com Nome Comprido Lda', note: 'x'}, async () => {}); $('dfM').value = 'project'; $('dfM').onchange()"),
    ("doc-full-party", "closeModal(); dmFull({id: 0, family: 'partydoc', doc_type: 'prop_other', party_name: 'Chez Rosa'}, async () => {}); $('dfM').value = 'party'; $('dfM').onchange()"),
    ("doc-full-payment", "closeModal(); dmFull({id: 0, family: 'payment', kind: 'expense', total: '615.00'}, async () => {}); $('dfM').value = 'payment'; $('dfM').onchange()"),
    ("files-all", "closeModal(); void (async () => { await openProc(IDS.p1, 'expenses'); await projFiles(IDS.p1, '', 'all'); })()"),
    ("doc-move", "closeModal(); dmMove({id: 0, property_id: IDS.p1}, async () => {})"),
    ("queue", "closeModal(); show('queue')"),
    ("queue-each-1", "void (async () => { show('queue'); await new Promise(r => setTimeout(r, 600)); const fs = queueFiles(''); qSel = new Set(); qCur = fs[0]; renderQueue(); })()"),
    ("queue-each-2", "void (async () => { const fs = queueFiles(''); qSel = new Set(); qCur = fs[1]; renderQueue(); })()"),
    ("queue-each-3", "void (async () => { const fs = queueFiles(''); qSel = new Set(); qCur = fs[2]; renderQueue(); })()"),
    ("queue-each-4", "void (async () => { const fs = queueFiles(''); qSel = new Set(); qCur = fs[3]; renderQueue(); })()"),
    ("queue-batch", "void (async () => { const fs = queueFiles('').filter(fn => !rows[fn].item.reading); qSel = new Set(fs); renderQueue(); })()"),
    ("queue-strip", "void (async () => { qView = 'strip'; qSel = new Set(); renderQueue(); })()"),
    ("queue-full", "void (async () => { qView = 'list'; qFocusSet(true); })()"),
    ("documents", "qFocusSet(false, true); show('archive')"), ("documents-thumbs", "docView('thumbs'); show('archive')"), ("documents-select", "docView('list'); show('archive'); setTimeout(() => { docSel = new Set(docs.slice(0, 2).map(d => d.id)); renderDocSel(); }, 500)"),
    ("removed-window", "docSel = new Set(); closeModal(); removedList(0)"), ("invoices", "closeModal(); show('invoices')"),
    ("parties", "show('parties')"), ("contracts", "show('contracts')"),
    ("leads", "closeModal(); show('leads')"), ("money", "closeModal(); show('money')"), ("profit", "closeModal(); show('profit')"), ("studio", "closeModal(); show('studio')"),
    ("lead-form", "show('leads'); leadForm()"), ("settings-procs", "show('settings'); setTabGo('procs')"), ("settings-files", "show('settings'); setTabGo('files')"),
]


async def run(shots, sizes):
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="arc_layout_")
    port = free_port()
    srv = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    problems = {}
    try:
        for _ in range(200):
            try:
                urllib.request.urlopen(base + "/api/state", timeout=2)
                break
            except Exception:
                time.sleep(0.2)
        ids = seed(base, tmp)
        async with async_playwright() as p:
            br = await p.chromium.launch()
            for size, (w, h) in sizes.items():
                ctx = await br.new_context(viewport={"width": w, "height": h - BAR}, locale="pt-PT", has_touch=size.startswith("touch"))
                pg = await ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
                await pg.goto(base + "/?embed=1&lang=pt&view=board")
                await pg.wait_for_timeout(2500)
                await pg.evaluate("window.IDS = " + json.dumps(ids))
                for label, js in SCREENS:
                    try:
                        await pg.evaluate("void (() => { " + js + " })()")
                    except Exception as e:
                        errs.append(str(e)[:120])
                    await pg.wait_for_timeout(1300)
                    found = await pg.evaluate(CHECK_JS)
                    found += [f"script error: {e}" for e in errs]
                    if True:
                        import re as _re
                        txt = await pg.evaluate(TEXT_JS)
                        found += [f"untranslated text on screen: {x[:60]}" for x in dict.fromkeys(txt) if _re.fullmatch(r"[a-z][a-z0-9]*(_[a-z0-9]+)+", x.strip())]
                    if size == list(sizes)[0]:          # words of the property business left on screen
                        found += [f"property word on screen: {x[:100]}" for x in dict.fromkeys(txt) if _re.search(BAD, x, _re.I) and not _re.search(r"EV-PROJ", x)]
                    errs.clear()
                    if found:
                        problems[f"{size} | {label}"] = found
                    if shots:
                        await pg.screenshot(path=os.path.join(shots, f"{size}__{label}.png"))
                await ctx.close()
            await br.close()
    finally:
        srv.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def main():
    if "--serve" in sys.argv:
        i = sys.argv.index("--serve")
        serve_copy(sys.argv[i + 1], int(sys.argv[i + 2]))
        return
    shots = None
    if "--shots" in sys.argv:
        shots = sys.argv[sys.argv.index("--shots") + 1]
        os.makedirs(shots, exist_ok=True)
    sizes = SIZES
    if "--sizes" in sys.argv:
        want = sys.argv[sys.argv.index("--sizes") + 1].split(",")
        sizes = {k: v for k, v in SIZES.items() if any(k.endswith(x) for x in want)}
    problems = asyncio.run(run(shots, sizes))
    if problems:
        for where, items in problems.items():
            print(f"\n{where}")
            for it in items:
                print("   ", it)
        print(f"\nArchive layout check: {sum(map(len, problems.values()))} problems on {len(problems)} screens")
        sys.exit(1)
    print(f"Archive layout check: every screen neat at {len(sizes)} screen sizes")


if __name__ == "__main__":
    main()
