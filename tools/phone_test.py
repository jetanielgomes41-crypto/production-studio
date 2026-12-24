"""Shoots to and from the phone (Eiger Monitor): the shoot pack over the local network, the results, the report, and the clip matching, through the real window.
Usage: python3 tools/phone_test.py"""
import asyncio, io, json, os, shutil, struct, subprocess, sys, tempfile, time, urllib.request, urllib.error, zipfile
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
import arc_layout_check as lc
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c: fails.append(n)


CHILD = r'''
import sys, threading, time
sys.path.insert(0, %(app)r)
import studio
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0051", "3000", "EUR")
print("READY", pid, flush=True)
time.sleep(9999)
'''


def rq(url, body=None, raw=None):
    r = urllib.request.Request(url, data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, e.read()


def clip(path, start, sec):
    """A tiny MOV with only its header: enough to say when it was recorded."""
    cr = int((start - datetime(1904, 1, 1)).total_seconds())
    mv = b"\0\0\0\0" + struct.pack(">IIII", cr, cr, 1000, int(sec * 1000)) + b"\0" * 80
    mv = struct.pack(">I", len(mv) + 8) + b"mvhd" + mv
    open(path, "wb").write(struct.pack(">I", 16) + b"ftypqt  \0\0\0\0" + struct.pack(">I", 1008) + b"mdat" + b"\0" * 1000 + struct.pack(">I", len(mv) + 8) + b"moov" + mv)


def results(pack, takes_at):
    """What the app sends back: the same shoot with takes in it."""
    from PIL import Image
    z = zipfile.ZipFile(io.BytesIO(pack)); w = json.loads(z.read("shoot.json")); w["type"] = "eiger-wrap"
    for i, s in enumerate(w["shots"]):
        s["takes"], s["done"] = [], False
        for k, (t, sec, good) in enumerate(takes_at.get(i, []), 1):
            s["takes"].append({"k": k, "start": t.isoformat(timespec="seconds"), "sec": sec, "good": good, "flag": "Focus moved" if not good else "", "still": "%s_%d.jpg" % (s["id"], k)}); s["done"] = True
    im = io.BytesIO(); Image.effect_noise((960, 540), 60).convert("RGB").save(im, "JPEG")
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as q:
        q.writestr("wrap.json", json.dumps(w)); q.writestr("markers.edl", "TITLE: x\n")
        from reportlab.pdfgen import canvas
        p = io.BytesIO(); c = canvas.Canvas(p); c.drawString(60, 800, "report"); c.save(); q.writestr("report.pdf", p.getvalue())
        for s in w["shots"]:
            for t in s["takes"]: q.writestr("stills/" + t["still"], im.getvalue() + bytes([len(s["n"]) % 250, t["k"]]))
        q.writestr("stills/../../evil.jpg", im.getvalue()); q.writestr("stills/evil.sh", b"no")
    return o.getvalue()


async def run():
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="ph_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns(".git", "data", "documents", "invoices", "archive", "inbox", "exports", "__pycache__"))
    port = lc.free_port(); base = "http://127.0.0.1:%d" % port
    log = open(os.path.join(tmp, "log.txt"), "w")
    pr = subprocess.Popen([sys.executable, "-c", CHILD % {"app": app, "port": port}], stdout=subprocess.PIPE, stderr=log, text=True, env=dict(os.environ, LOCALAPPDATA=tmp, HOME=tmp))
    try:
        while True:
            l = pr.stdout.readline()
            if not l: raise SystemExit("the program did not start: " + open(log.name).read()[-1500:])
            if l.startswith("READY"): pid = int(l.split()[1]); break
        for _ in range(60):
            try: rq(base + "/api/state"); break
            except Exception: time.sleep(0.3)
        r = rq(base + "/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"}); check("the program is set up", r[0] == 200, r)
        async with async_playwright() as p:
            exe = os.environ.get("CHROME"); br = await p.chromium.launch(**({"executable_path": exe} if exe else {}))
            pg = await (await br.new_context(viewport={"width": 1366, "height": 820}, locale="en-GB")).new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); alerts = []
            pg.on("dialog", lambda d: (alerts.append(d.message), asyncio.ensure_future(d.accept())))
            await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
            await pg.evaluate("goTo({tab:'doc',type:'SHTLST'})"); await pg.wait_for_timeout(1500); await pg.wait_for_timeout(500)
            check("the shotlist shows both phone buttons", await pg.is_visible("#ph_send") and await pg.is_visible("#ph_recv"))
            await pg.evaluate("""(pid) => { const d = document.getElementById('doc_project'); d.value = 'a' + pid; d.dispatchEvent(new Event('change')); }""", pid); await pg.wait_for_timeout(600)
            await pg.click("#ph_send"); await pg.wait_for_timeout(500)
            check("an empty shotlist says what is missing", any("at least one shot" in a for a in alerts), alerts)
            await pg.evaluate("""() => { form.map.production_title && form.map.production_title.set('Brand film'); form.map.cam_fps.set('25p'); form.map.cam_format.set('16:9');
              const r = form.get().rows; r[0] = Object.assign({}, r[0], {scene:'1', shot:'1', location:'Lobby', notes:'Guest arrives'}); r[1] = Object.assign({}, r[1], {scene:'1', shot:'2', location:'Kitchen', notes:'Chef hands', cam:'50p 9:16'}); r[2] = Object.assign({}, r[2], {scene:'2', shot:'1', location:'Terrace', notes:'Sunset'});
              form.map.rows.set(r.slice(0, 4)); }""")
            num = await pg.input_value("#doc_number")
            await pg.click("#ph_send"); await pg.wait_for_selector("#ph_box img, #ph_box .err", timeout=20000); await pg.wait_for_timeout(400)
            if os.environ.get("SHOTS"): await pg.screenshot(path=os.environ["SHOTS"] + "/send.png")
            url = await pg.evaluate("PH.codes.length ? PH.codes[0].url : ''")
            check("a code with a local address is shown", "/p/" in url, url)
            import zxingcpp, base64
            from PIL import Image
            png = await pg.locator("#ph_box img").screenshot(); got = zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))
            check("a phone can read the code on the screen", got and got[0].text == url, got)
            st, pack = rq(url); z = zipfile.ZipFile(io.BytesIO(pack)); j = json.loads(z.read("shoot.json"))
            check("the phone gets three shots", st == 200 and [s["n"] for s in j["shots"]] == ["1.1  Guest arrives", "1.2  Chef hands", "2.1  Sunset"], [s["n"] for s in j["shots"]])
            check("a shot can have its own camera setting", (j["shots"][1]["fps"], j["shots"][1]["f"]) == (50, "9:16") and j["shots"][0]["fps"] == 25, j["shots"])
            check("client and log go along", j["client"] == "Hotel Bellevue SA" and j["log"] == "flog2c", (j["client"], j["log"]))
            check("a wrong secret gets nothing", rq(url[:-2] + "zz")[0] == 404); check("this code cannot post results", rq(url.replace("/p/", "/r/"), raw=b"x")[0] == 404)
            await pg.wait_for_timeout(1700); check("the window says the phone has it", "has the shoot" in await pg.inner_text("#ph_box"))
            await pg.click("#ph_x"); await pg.wait_for_timeout(500)
            try: gone = rq(url)[0] == 404
            except Exception: gone = True
            check("closing the window closes the connection", gone)
            await pg.click("#ph_send"); await pg.wait_for_selector("#ph_box img"); j2 = json.loads(zipfile.ZipFile(io.BytesIO(rq(await pg.evaluate("PH.codes[0].url"))[1])).read("shoot.json")); await pg.click("#ph_x")
            check("sending again keeps every shot the same", (j2["id"], [s["id"] for s in j2["shots"]]) == (j["id"], [s["id"] for s in j["shots"]]))
            # results
            t0 = datetime(2026, 12, 20, 10, 0, 0)
            tk = {0: [(t0, 12, False), (t0 + timedelta(minutes=2), 15, True)], 1: [(t0 + timedelta(minutes=9), 20, True)]}
            wrap = results(pack, tk)
            await pg.click("#ph_recv"); await pg.wait_for_selector("#ph_box img"); u2 = await pg.evaluate("PH.codes[0].url")
            check("rubbish is refused", rq(u2, raw=b"not a zip")[0] == 400); await pg.wait_for_timeout(1300)
            check("the window says why", "does not come from" in await pg.inner_text("#ph_box"), await pg.inner_text("#ph_box"))
            st, _ = rq(u2, raw=wrap); check("the results are taken", st == 200, st)
            await pg.wait_for_selector("#ph_rep", timeout=8000); tx = await pg.inner_text("#ph_box")
            if os.environ.get("SHOTS"): await pg.screenshot(path=os.environ["SHOTS"] + "/results.png")
            check("filmed, takes, stills and missing are told", "2 / 3" in tx and "Sunset" in tx and "Stills: 3" in tx, tx)
            check("nothing was written outside its folder", not [f for r, _, fs in os.walk(tmp) for f in fs if f in ("evil.jpg", "evil.sh") and "stills" not in r])
            r = json.loads(rq(base + "/api/phone/open", {"data": __import__("base64").b64encode(wrap).decode()})[1]); check("the same file opens by hand too, into the same project", r.get("result", {}).get("project_id") == "a%d" % pid, r)
            # clips: camera clock is one hour and 3 seconds off, with a stray clip
            fd = os.path.join(tmp, "card"); os.makedirs(fd)
            off = timedelta(hours=1, seconds=3)
            for n, (t, s) in {"DSCF0001.MOV": (t0, 12), "DSCF0002.MOV": (t0 + timedelta(minutes=2), 15.5), "DSCF0003.MOV": (t0 + timedelta(minutes=5), 4), "DSCF0004.MOV": (t0 + timedelta(minutes=9), 40)}.items(): clip(os.path.join(fd, n), t - off, s)
            code = "import sys;sys.path.insert(0,%r);import studio,json;print('OUT'+json.dumps(studio.phone_match(%r,%r)))" % (app, j["id"], fd)
            o = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, LOCALAPPDATA=tmp, HOME=tmp)); m = [l for l in o.stdout.splitlines() if l.startswith("OUT")]
            m = json.loads(m[0][3:]) if m else {}; check("three clips found their takes", m.get("matched") == 3, o.stderr[-600:] or m)
            f = [os.path.join(r_, x) for r_, _, fs in os.walk(tmp) for x in fs if x.endswith("Resolve clips.csv")]
            csv_ = open(f[0], encoding="utf-8").read() if f else ""
            check("the right names in the Resolve file, the stray clip left out", "DSCF0004.MOV,1.2  Chef hands,1,2,1" in csv_ and "0003" not in csv_ and "Good take" in csv_, csv_)
            # a shoot that began as just monitoring, filmed by the phone: found by name, whatever the time in the file says
            j2 = {"format": 1, "type": "eiger-wrap", "id": "free1", "project": "Shoot 2026-12-24 18.22", "open": True, "free": True, "shots": [{"id": "s1", "n": "Shot 1", "fps": 0, "f": "16:9", "done": True, "takes": [{"k": 1, "start": t0.isoformat(timespec="seconds"), "sec": 40, "good": True, "flag": "", "still": "", "file": "Shoot - Shot 1 - take 1.mp4", "mb": 90, "copied": True, "moved": True}, {"k": 2, "start": (t0 + timedelta(minutes=3)).isoformat(timespec="seconds"), "sec": 20, "good": False, "flag": "", "still": ""}]}]}
            b2 = io.BytesIO(); z2 = zipfile.ZipFile(b2, "w"); z2.writestr("wrap.json", json.dumps(j2)); z2.close(); fd2 = os.path.join(tmp, "phonecard"); os.makedirs(fd2); clip(os.path.join(fd2, "Shoot - Shot 1 - take 1.mp4"), t0 + timedelta(seconds=40), 40); clip(os.path.join(fd2, "DSCF0009.MOV"), t0 + timedelta(minutes=3), 20)
            open(os.path.join(tmp, "free.zip"), "wb").write(b2.getvalue())
            code = "import sys;sys.path.insert(0,%r);import studio,json;r=studio.phone_results(open(%r,'rb').read());print('OUT'+json.dumps([studio.phone_match('free1',%r),studio.phone_report_form('free1')['sections'][0]['table'],r],default=str))" % (app, os.path.join(tmp, "free.zip"), fd2)
            o = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, LOCALAPPDATA=tmp, HOME=tmp), timeout=60); m = [x for x in o.stdout.splitlines() if x.startswith("OUT")]; m = json.loads(m[0][3:]) if m else []
            check("a shoot begun without a plan comes in, its own clip by name and the camera clip by time", bool(m) and m[0]["matched"] == 2 and "Shot 1 | 1 | 2 | 0:40" in m[1], o.stderr[-600:] or m)
            # report
            await pg.click("#ph_rep"); await pg.wait_for_timeout(2500)
            f = await pg.evaluate("({t: curType, s: JSON.stringify(form.get().sections || ''), p: form.get().project_title, a: document.getElementById('doc_project').value})")
            check("the report starts with the takes in it", f["t"] == "PRPT" and "Guest arrives" in f["s"] and "Sunset" in f["s"] and f["a"] == "a%d" % pid, f)
            if os.environ.get("SHOTS"): await pg.screenshot(path=os.environ["SHOTS"] + "/report.png")
            for lang in ("pt", "fr", "es"):      # nothing in the new window is left in English
                d = json.load(open(os.path.join(HERE, "languages", lang + ".json"), encoding="utf-8"))["strings"]
                check("[%s] translated" % lang, d.get("Send to phone") and d.get("The phone has the shoot."))
            check("no script errors", not errs, errs[:3])
            await br.close()
    finally:
        pr.terminate(); log.close(); print(open(log.name).read()[-1500:] if fails else ""); shutil.rmtree(tmp, ignore_errors=True)
    print("%d problems" % len(fails)); sys.exit(1 if fails else 0)


if __name__ == "__main__":
    asyncio.run(run())
