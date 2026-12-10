"""Layout guard. Run before every release:  python3 tools/layout_audit.py
Starts the program on a copy with sample data, opens every tab and sub tab at six screen sizes and reports
wrapped buttons, labels, headers and dates, clipped buttons, overlapping neighbours, sideways page scrolling and
blocks that stick out of their card. A clean run prints OK. Needs: pip install playwright, and a library at /tmp/lib
(optional, built by the test scripts) to fill the Archive with invoices."""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 5097
SIZES = [(1024, 700), (1100, 700), (1280, 720), (1366, 768), (1600, 900), (1920, 1080)]
JS = r"""() => {
const out = [], vis = e => e.offsetParent !== null && e.getBoundingClientRect().width > 0;
const Z = parseFloat(getComputedStyle(document.body).zoom) || 1;
const lineH = e => { const cs = getComputedStyle(e); return (parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.25) * Z; };
const lines = e => { const r = document.createRange(); r.selectNodeContents(e); const tops = new Set([...r.getClientRects()].filter(q => q.width > 0).map(q => Math.round(q.top / 4))); return tops.size; };
const inner = e => { const cs = getComputedStyle(e); return e.getBoundingClientRect().height - (parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom) + parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth)) * Z; };
document.querySelectorAll("button,a.btn,a.ghost,th,td,.badge,.subnav button,nav button,label").forEach(e => {
  if (!vis(e)) return; const t = e.textContent.trim(); if (!t) return;
  if (e.tagName === "LABEL" && e.querySelector("input,select")) return;
  if (e.tagName === "TD" && e.querySelector("input,select,button,div,textarea,span")) return;
  if (e.tagName === "TD" && !/^[\d\-\/.,: A-Za-z€$]{1,14}$/.test(t)) return;       // only short values (dates, amounts, numbers) must never break
  if (lines(e) > 1) out.push("WRAP " + e.tagName + " '" + t.slice(0, 40) + "'");
  if (e.tagName === "BUTTON" && e.scrollWidth > e.clientWidth + 2) out.push("CLIP '" + t.slice(0, 40) + "'");
});
// siblings that overlap inside action rows and form rows
document.querySelectorAll(".actions,.row,.subnav,nav").forEach(c => { const kids = [...c.children].filter(vis); for (let i = 0; i < kids.length; i++) for (let j = i + 1; j < kids.length; j++) {
  const a = kids[i].getBoundingClientRect(), b = kids[j].getBoundingClientRect(); const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
  if (ox > 3 && oy > 3) out.push("OVERLAP in ." + c.className.split(" ")[0] + " '" + kids[i].textContent.trim().slice(0, 20) + "' / '" + kids[j].textContent.trim().slice(0, 20) + "'"); } });
// blocks that stick out of their card
document.querySelectorAll(".card").forEach(c => { if (!vis(c)) return; const r = c.getBoundingClientRect(); const cs = getComputedStyle(c);
  c.querySelectorAll("input,select,button,table").forEach(x => { if (!vis(x)) return; let a = x.parentElement, scroll = false; while (a && a !== c) { const ov = getComputedStyle(a).overflowX; if (ov === "auto" || ov === "scroll" || ov === "hidden") { scroll = true; break; } a = a.parentElement; } if (scroll) return; const q = x.getBoundingClientRect(); if (q.right > r.right + 2) out.push("OUTSIDE card: " + (x.id || x.tagName) + " by " + Math.round(q.right - r.right) + "px"); }); });
if (document.documentElement.scrollWidth > innerWidth + 2) out.push("PAGE SIDEWAYS SCROLL " + document.documentElement.scrollWidth + " > " + innerWidth);
return [...new Set(out)]; }"""

def main():
    tmp = tempfile.mkdtemp(prefix="layout_")
    app = os.path.join(tmp, "app"); shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", ".git", "update"))
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, PORT))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % PORT
    def post(u, b):
        r = urllib.request.Request(base + u, json.dumps(b).encode(), {"Content-Type": "application/json"}); return json.load(urllib.request.urlopen(r))
    try:
        for _ in range(40):
            try: urllib.request.urlopen(base + "/api/version"); break
            except Exception: time.sleep(0.3)
        post("/api/settings", {"setup_done": True, "reg_country": "PT", "issuer_region": "EU", "tax_id": "PT509999999", "company_legal": "Eiger Visuals Lda", "iban": "PT50000201231234567890154"})
        for n, c in (("Restaurante Muito Grande Com Nome Muito Comprido Lda", "Lisboa"), ("Chez Rosa Sàrl", "Genève")):
            post("/api/clients", {"name": n, "uid": "509999999", "city": c, "country": "PT", "lang": "en", "street": "Rua", "pcode": "1", "house_num": "1"})
        post("/api/project", {"title": "Hotel film with a rather long project title", "client": "Chez Rosa Sàrl", "status": "Open"})
        if os.path.isdir("/tmp/lib"):
            post("/api/iaimport/scan", {"path": "/tmp/lib"}); post("/api/iaimport/run", {"company_id": 1}); time.sleep(4)
        bad = 0
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(); pg.on("dialog", lambda d: d.accept()); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.set_viewport_size({"width": 1366, "height": 768}); pg.goto(base + "/"); pg.wait_for_timeout(1500)
            tabs = [t.get_attribute("data-tab") + (":" + (t.get_attribute("data-type") or "")) for t in pg.query_selector_all("nav button[data-tab]") if t.is_visible()]
            for w, h in SIZES:
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(300)
                for t in tabs:
                    tab, _, typ = t.partition(":"); sel = 'nav button[data-tab="%s"]%s' % (tab, '[data-type="%s"]' % typ if typ else "")
                    pg.click(sel); pg.wait_for_timeout(450)
                    subs = [x.get_attribute("id") for x in pg.query_selector_all("#tab-%s .subnav button" % tab)]
                    for sid in [None] + subs:
                        if sid: pg.click("#" + sid); pg.wait_for_timeout(350)
                        r = pg.evaluate(JS)
                        if r: bad += 1; print("%dx%d %s %s -> %s" % (w, h, t, sid or "", "; ".join(r[:6])))
            if errs: bad += 1; print("JS ERRORS", errs)
        print("OK, no layout problems" if not bad else "%d problem screens" % bad); return 1 if bad else 0
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    sys.exit(main())
