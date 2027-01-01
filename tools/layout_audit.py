"""Layout guard, modelled on Property Investor's layout_check. Run before every release:  python3 tools/layout_audit.py [--shots folder] [--sizes 1366x768,1920x1080]

Starts the program on a copy with sample data (clients, a project, files in the Inbox), opens every group and every sub tab
through the real navigation (#gnav and #sbar) at six screen sizes and fails when something is not neat:
- the page is wider than the window
- a button, tab, chip, status word or table header wraps onto two lines, or its text is cut
- a choice list (select) is too narrow for the choice shown in it
- a word is split over two lines in a table cell
- something sticks out of the window or out of its own box
- two boxes, buttons or fields overlap
- a row that must stay on one line does not fit
- a wide empty band on the right of a page on a wide screen
Also checks the page script for syntax errors (node) and reports script errors seen while clicking.
Needs: pip install playwright (and node for the script check). A library at /tmp/lib (optional) fills the Archive with invoices."""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 5097
SIZES = {"small-1024x640": (1024, 640), "laptop-1280x720": (1280, 720), "laptop-1366x768": (1366, 768), "laptop-1536x864": (1536, 864),
         "fullhd-1920x1080": (1920, 1080), "qhd-2560x1440": (2560, 1440)}
CHECK_JS = r"""() => {
const out = [];
const Z = parseFloat(getComputedStyle(document.body).zoom) || 1;
const W = document.documentElement.clientWidth / Z;
const vis = el => { if (!el || !el.getBoundingClientRect) return false; const r = el.getBoundingClientRect(), s = getComputedStyle(el);
  return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && !el.closest("#drop_ov") && !el.closest("#pa_mdl") && !el.closest("#legacy_nav") && !el.closest("datalist"); };
const name = el => (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "")) +
  ` "${(el.innerText || el.value || el.placeholder || "").trim().replace(/\s+/g, " ").slice(0, 34)}"`;
const all = sel => [...document.querySelectorAll(sel)].filter(vis);
const scrolls = el => { let a = el.parentElement; while (a && a !== document.body) { const ov = getComputedStyle(a).overflowX; if ((ov === "auto" || ov === "scroll") && a.scrollWidth > a.clientWidth + 1) return true; a = a.parentElement; } return false; };
const R = el => { const r = el.getBoundingClientRect(); return {left: r.left / Z, right: r.right / Z, top: r.top / Z, bottom: r.bottom / Z, width: r.width / Z, height: r.height / Z}; };
if (document.documentElement.scrollWidth > document.documentElement.clientWidth + 2) out.push("page wider than window: " + document.documentElement.scrollWidth + " > " + document.documentElement.clientWidth);
const lines = el => { const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let wrapped = false;
  for (let n = walker.nextNode(); n; n = walker.nextNode()) { if (!n.textContent.trim() || !vis(n.parentElement)) continue;
    const rng = document.createRange(); rng.selectNodeContents(n); const rects = [...rng.getClientRects()].filter(r => r.width > 1);
    const cs = getComputedStyle(n.parentElement), lh = (parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.3) * Z;
    if (rects.length > 1 && Math.max(...rects.map(r => r.top)) - Math.min(...rects.map(r => r.top)) > lh * 0.6) wrapped = true; }
  return wrapped; };
for (const el of all("#gnav button, #sbar button, button, a.btn, .chip, .badge, .bdg, th, .steps button b")) {
  if (el.closest(".qth") || el.closest("#ib_rows") ) continue;
  if (lines(el)) out.push("wraps: " + name(el));
  const s = getComputedStyle(el); if (el.tagName === "BUTTON" && el.scrollWidth > el.clientWidth + 2 && s.overflow !== "visible") out.push("text cut: " + name(el)); }
for (const el of all(".row > div > label, .frow label")) if (lines(el)) out.push("label wraps: " + name(el));
const cv = document.createElement("canvas").getContext("2d");
for (const el of all("select")) { const o = el.options[el.selectedIndex]; if (!o) continue; const s = getComputedStyle(el); cv.font = s.fontWeight + " " + s.fontSize + " " + s.fontFamily;
  const need = cv.measureText(o.text).width + parseFloat(s.paddingLeft) + 22; if (need > el.clientWidth + 2) out.push("select cut: " + name(el) + " needs " + Math.round(need) + " has " + el.clientWidth); }
for (const el of all("td")) { if (el.closest("#ib_rows")) continue; const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) { let hit = false; for (const m of n.textContent.matchAll(/[^\s\-\/]{3,}/g)) {
    const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length); const tops = new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top)));
    if (tops.size > 1) { out.push("word split: '" + m[0].slice(0, 20) + "' in " + name(el)); hit = true; break; } } if (hit) break; } }
for (const el of all(".card, button, input, select, textarea, table, h1, h2")) { const r = R(el);
  if ((r.right > W + 1 || r.left < -1) && !scrolls(el)) out.push("outside window: " + name(el) + " right=" + Math.round(r.right) + " > " + Math.round(W)); }
for (const box of all(".card")) { const b = R(box);
  for (const el of box.querySelectorAll("button, input, select, textarea, .chip, table")) { if (!vis(el)) continue; let a = el.parentElement, scroll = false;
    while (a && a !== box) { const ov = getComputedStyle(a).overflowX; if ((ov === "auto" || ov === "scroll") && a.scrollWidth > a.clientWidth) { scroll = true; break; } a = a.parentElement; }
    if (scroll) continue; const r = R(el); if (r.right > b.right + 1 || r.left < b.left - 1) out.push("outside its box: " + name(el) + " in " + name(box)); } }
const sel = ".card, button, .btn, input, select, textarea, h1, h2, h3, table, .chip";
const parents = new Set(all(sel).map(e => e.parentElement));
for (const p of parents) { const kids = [...p.children].filter(e => e.matches(sel) && vis(e) && !["fixed", "absolute", "sticky"].includes(getComputedStyle(e).position));
  for (let i = 0; i < kids.length; i++) for (let j = i + 1; j < kids.length; j++) { const a = R(kids[i]), b = R(kids[j]);
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 2 && oy > 2) out.push("overlap: " + name(kids[i]) + " / " + name(kids[j])); } }
for (const el of all("#gnav, #sbar, .ibtop, .ibfile .actions, .frow")) { if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).flexWrap !== "wrap") out.push("row does not fit: " + name(el) + " " + el.scrollWidth + " > " + el.clientWidth); }
const cards = all(".card").filter(c => !c.closest("#pa_mdl"));
const main = document.querySelector("main"); const mainR = main ? R(main) : null;
if (cards.length && mainR && !document.body.classList.contains("ibfull") && !document.querySelector("#tab-new.on")) { const right = Math.max(...cards.map(c => R(c).right)); const empty = mainR.right - right;
  if (empty > Math.max(220, mainR.width * 0.22)) out.push("unused width: " + Math.round(empty) + "px empty on the right of the page"); }
{ // same field shown twice on one screen
  const seen = {};
  for (const l of all("label")) {
    const f = l.closest("div"); if (!f || !f.querySelector("input,select,textarea")) continue;
    const k = (l.innerText || "").trim().toLowerCase().replace(/\s+/g, " ");
    if (k.length < 3 || /^(yes|no)$/.test(k)) continue;
    if (k === "account holder" || l.closest("#doc_secs,.secrow,.sec,[data-repeat]")) continue; // two different accounts; repeated section rows
    (seen[k] = seen[k] || []).push(l);
  }
  for (const k in seen) if (new Set(seen[k].map(x => x.closest(".card") || x)).size > 1) out.push("same field twice on one screen: " + k + " (x" + seen[k].length + ")");
  const heads = {};
  for (const h of all("h2,h3")) { const k = (h.innerText || "").trim().toLowerCase(); if (k) heads[k] = (heads[k] || 0) + 1; }
  for (const k in heads) if (heads[k] > 1) out.push("same heading twice on one screen: " + k);
}
{ const b = document.getElementById("ib_bulk"), n = +((document.getElementById("ib_nsel") || {}).textContent || 0), f = document.getElementById("ib_info");
  if (b && b.offsetParent && f && f.offsetParent) out.push("Inbox shows the single form and the several-documents panel at once (fields repeated)");
  if (b && b.offsetParent && n < 2) out.push("Inbox several-documents panel is open for fewer than two files"); }
for (const el of all("input[type=date]")) out.push("native date box ignores the date format: " + name(el));
if (!window.__iso_ok) { const walker = document.createTreeWalker(document.querySelector("main") || document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) { const m = n.textContent.match(/(^|[^\d-])\d{4}-\d{2}-\d{2}(?!\d)/); if (m && vis(n.parentElement) && !n.parentElement.closest("script,style,option,datalist,.hint2,.pagemsg,.fname")) out.push("date shown as yyyy-mm-dd: " + n.textContent.trim().slice(0, 50)); } }
const nativeVal = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").get;
for (const el of all("input")) if (/^\\d{4}-\\d{2}-\\d{2}$/.test(nativeVal.call(el) || "") && el.type !== "hidden") out.push("date field shows yyyy-mm-dd: " + name(el));
return [...new Set(out)]; }"""


def main():
    args = sys.argv[1:]; shots = None; sizes = dict(SIZES)
    if "--shots" in args: shots = args[args.index("--shots") + 1]; os.makedirs(shots, exist_ok=True)
    if "--sizes" in args:
        want = args[args.index("--sizes") + 1].split(","); sizes = {k: v for k, v in SIZES.items() if any(k.endswith(x) for x in want)}
    bad = 0
    # 1. the page script must parse
    if shutil.which("node"):
        src = open(os.path.join(HERE, "templates", "index.html"), encoding="utf-8").read()
        _pc = os.path.join(tempfile.gettempdir(), "_page_check.js"); open(_pc, "w", encoding="utf-8").write("\n".join(re.findall(r"<script>(.*?)</script>", src, re.S)))
        r = subprocess.run(["node", "--check", _pc], capture_output=True, text=True)
        if r.returncode: print("PAGE SCRIPT SYNTAX ERROR\n" + r.stderr[:600]); return 1
        print("page script OK")
    tmp = tempfile.mkdtemp(prefix="layout_")
    app = os.path.join(tmp, "app"); shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", ".git", "update"))
    os.makedirs(os.path.join(app, "inbox"), exist_ok=True)
    try:
        from reportlab.pdfgen import canvas
        for fn, lines in (("fatura-galp.pdf", ["Galp Energia SA", "NIF: 504499777", "Fatura FT 2026/41", "Data: 12/03/2026", "Total a pagar: 61,50 EUR", "Cliente: Eiger Visuals Lda NIF 509999999"]),
                          ("transferencia.pdf", ["Comprovativo de transferencia bancaria", "Ordenante: Eiger Visuals Lda", "Data: 20/03/2026", "Montante: 61,50 EUR"]),
                          ("orcamento.pdf", ["Orcamento", "Cliente: Estudio Alfa Lda", "Proposta de producao de video", "Total: 4500,00 EUR"]),
                          ("scan-sem-texto.pdf", [])):
            c = canvas.Canvas(os.path.join(app, "inbox", fn)); y = 800
            for l in lines: c.drawString(60, y, l); y -= 18
            c.save()
    except Exception as e:
        print("note: no sample files (reportlab missing)", e)
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, PORT))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % PORT
    def post(u, b):
        r = urllib.request.Request(base + u, json.dumps(b).encode(), {"Content-Type": "application/json"}); return json.load(urllib.request.urlopen(r))
    try:
        for _ in range(40):
            try: urllib.request.urlopen(base + "/api/version"); break
            except Exception: time.sleep(0.3)
        reg = args[args.index("--region") + 1] if "--region" in args else "PT"
        base_s = {"setup_done": True, "reg_country": reg, "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY"}
        if reg == "CH": base_s.update(issuer_region="CH", tax_id="CHE-123.456.789", swiss_iban="CH9300762011623852957", iban="CH9300762011623852957", creditor_pcode="1212", creditor_city="Lancy", creditor_street="Rue de Lausanne", creditor_country="CH")
        elif reg == "US": base_s.update(issuer_region="OTHER", tax_id="123456789", iban="GB29NWBK60161331926819")
        else: base_s.update(issuer_region="EU", tax_id="PT509999999", iban="PT50000201231234567890154", bills_swiss=True, swiss_iban="CH9300762011623852957", creditor_pcode="2040", creditor_city="Rio Maior")
        r0 = post("/api/settings", base_s)
        if r0.get("error"): print("settings refused:", r0["error"])
        for n, c in (("Restaurante Muito Grande Com Nome Muito Comprido Lda", "Lisboa"), ("Chez Rosa Sàrl", "Genève")):
            post("/api/clients", {"name": n, "uid": "509999999", "city": c, "country": "PT", "lang": "en", "street": "Rua", "pcode": "1", "house_num": "1"})
        post("/api/project", {"title": "Hotel film with a rather long project title", "client": "Chez Rosa Sàrl", "status": "Open"})
        if os.path.isdir("/tmp/lib"):
            post("/api/iaimport/scan", {"path": "/tmp/lib"}); post("/api/iaimport/run", {"company_id": 1}); time.sleep(4)
        screens = 0
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(); pg.on("dialog", lambda d: d.accept()); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            # V3.0.3: the window about old copies of earlier versions is checked in flow_test; here it would cover the screens
            pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const st=document.createElement('style');st.textContent='#cln_modal{display:none!important}';document.head.appendChild(st)})")
            pg.on("response", lambda r: errs.append("HTTP %d %s" % (r.status, r.url[-60:])) if r.status >= 400 and "logo" not in r.url and "/preview/" not in r.url else None)
            pg.set_viewport_size({"width": 1366, "height": 768}); pg.goto(base + "/"); pg.wait_for_timeout(2500)
            for sname, (w, h) in sizes.items():
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(400)
                ng = len(pg.query_selector_all("#gnav button"))
                for gi in range(ng):
                    pg.query_selector_all("#gnav button")[gi].evaluate("e=>e.click()"); pg.wait_for_timeout(700)
                    nsub = len(pg.query_selector_all("#sbar button"))
                    plan = [None] + list(range(nsub))
                    for si in plan:
                        if si is not None:
                            btns = pg.query_selector_all("#sbar button")
                            if si >= len(btns): break
                            btns[si].evaluate("e=>e.click()"); pg.wait_for_timeout(600)
                        label = (pg.query_selector_all("#gnav button")[gi].inner_text().split("\n")[0]) + ("/" + pg.query_selector_all("#sbar button")[si].inner_text().strip() if si is not None and si < len(pg.query_selector_all("#sbar button")) else "")
                        # in the Inbox also look at a selected file and at the enlarged view
                        variants = [None]          # Projects and Archive run in a frame with their own check (tools/arc_layout_check.py)
                        for var in variants:
                            if var == "row":
                                if not pg.evaluate("document.querySelectorAll('#sr_rows tr .act').length"): continue
                                pg.evaluate("document.querySelector('#sr_rows tr .act').closest('tr').children[1].click()"); pg.wait_for_timeout(1800)
                            if var in ("sel", "big"):
                                pg.evaluate("document.querySelector('#ia_inbox.big') && document.querySelector('#ib_big').click()")
                                pg.wait_for_timeout(300)
                                n = pg.evaluate("document.querySelectorAll('#ib_rows .qth').length")
                                if not n: continue
                                pg.evaluate("document.querySelectorAll('#ib_rows .qth')[%d].click()" % min(1, n - 1)); pg.wait_for_timeout(900)
                            if var == "big": pg.evaluate("document.querySelector('#ib_big').click()"); pg.wait_for_timeout(500)
                            if var == "multi":
                                pg.evaluate("document.querySelector('#ia_inbox.big') && document.querySelector('#ib_big').click()")
                                if pg.evaluate("INB.files.length") < 2: continue
                                pg.evaluate("INB.multi = true; INB.tick = new Set(INB.files.slice(0,4).map(f=>f.name)); ibDrawRows()"); pg.wait_for_timeout(900)
                            if var is None and sname.endswith("1366x768"):
                                for k in range(3):
                                    try:
                                        hs = [x for x in pg.query_selector_all("input.dateinp") if x.is_visible()]
                                        if k >= len(hs): break
                                        h = hs[k]; h.evaluate("e=>{e.focus();e.select()}"); pg.keyboard.type("18122027", delay=10)
                                        res = h.evaluate("e=>[Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').get.call(e), e.value]")
                                        if res != ["18.12.2027", "2027-12-18"]: bad += 1; print("%s date box %d does not take typed digits: %s" % (label, k, res))
                                        pg.keyboard.press("Tab"); pg.wait_for_timeout(900)
                                    except Exception as ex: bad += 1; print("%s date box %d could not be typed in: %s" % (label, k, str(ex)[:80]))
                            r = pg.evaluate(CHECK_JS); screens += 1
                            if shots: pg.screenshot(path=os.path.join(shots, "%s_%s_%s.png" % (sname.split("-")[1], re.sub(r"\W+", "_", label), var or "base")))
                            if r: bad += 1; print("%s %s%s -> %s" % (sname, label, ("[" + var + "]") if var else "", "; ".join(r[:7])))
                            if var == "row":
                                pg.evaluate("[...document.querySelectorAll('#ar_info button')].find(b=>b.classList.contains('btn'))?.click()"); pg.wait_for_timeout(500)
                                r2 = pg.evaluate(CHECK_JS); screens += 1
                                if r2: bad += 1; print("%s %s[edit] -> %s" % (sname, label, "; ".join(r2[:7])))
                                pg.evaluate("[...document.querySelectorAll('.arpvh button')].find(b=>b.textContent==='Full screen')?.click()"); pg.wait_for_timeout(1500)
                                r3 = pg.evaluate(CHECK_JS); screens += 1
                                if shots: pg.screenshot(path=os.path.join(shots, "%s_fullscreen.png" % sname.split("-")[1]))
                                if r3: bad += 1; print("%s %s[fullscreen] -> %s" % (sname, label, "; ".join(r3[:7])))
                                pg.evaluate("arClose()")
                            if var == "big": pg.evaluate("document.querySelector('#ib_big') && document.querySelector('#ib_big').click()"); pg.wait_for_timeout(300)
                            if var == "multi": pg.evaluate("INB.tick = new Set(); ibDrawRows()"); pg.wait_for_timeout(300)
            checks = [("DD/MM/YYYY", "05/03/2026", "2026-03-05"), ("MM/DD/YYYY", "05/03/2026", "2026-05-03"), ("DD.MM.YYYY", "5.3.26", "2026-03-05"), ("YYYY-MM-DD", "2026-03-05", "2026-03-05"), ("DD/MM/YYYY", "31/02/2026", None)]
            for fmt, typed, want in checks:
                got = pg.evaluate("([f,t])=>{const o=settings.date_format;settings.date_format=f;const r=parseD(t);settings.date_format=o;return r}", [fmt, typed])
                if got != want: bad += 1; print("date parse %s %s -> %s (wanted %s)" % (fmt, typed, got, want))
            # typing digits only must build the date by itself, in every format (as in Property Investor)
            pg.evaluate("goTo({tab: 'new'})"); pg.wait_for_timeout(600); pg.evaluate("billSection(1)"); pg.wait_for_timeout(300)       # Billing: its date box (in the Document and lines section)
            for fmt, keys, want_txt, want_iso in (("DD/MM/YYYY", "05032026", "05/03/2026", "2026-03-05"), ("DD/MM/YYYY", "4122026", "04/12/2026", "2026-12-04"), ("MM/DD/YYYY", "12252026", "12/25/2026", "2026-12-25"),
                                                  ("DD.MM.YYYY", "18122026", "18.12.2026", "2026-12-18"), ("YYYY-MM-DD", "20261218", "2026-12-18", "2026-12-18")):
                pg.evaluate("f=>{settings.date_format=f;dateRefresh()}", fmt); pg.evaluate("document.querySelector('#date').value = ''"); pg.click("#date"); pg.keyboard.type(keys, delay=15)
                got = pg.evaluate("[Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').get.call(document.querySelector('#date')), document.querySelector('#date').value]")
                if got != [want_txt, want_iso]: bad += 1; print("typing %s in %s gave %s (wanted %s)" % (keys, fmt, got, [want_txt, want_iso]))
            pg.evaluate("f=>{settings.date_format=f;dateRefresh()}", "DD.MM.YYYY")
            if errs: bad += 1; print("SCRIPT/HTTP ERRORS", sorted(set(errs))[:8])
        print("%d screens checked" % screens)
        print("OK, no layout problems" if not bad else "%d problem screens" % bad); return 1 if bad else 0
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
