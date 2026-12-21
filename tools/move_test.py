"""Move to another computer: exports a program that holds data with Windows paths, imports the package into a second, empty
copy with Mac style folders, and checks that files, settings and every stored path arrived. Usage: python3 tools/move_test.py"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, time, urllib.request, zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(name, cond, info=""):
    print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)))
    if not cond:
        fails.append(name)


def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def make_app(tag):
    tmp = tempfile.mkdtemp(prefix="move_" + tag + "_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    return tmp, app


def serve(app):
    port = free_port()
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, port))
    p = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    for _ in range(80):
        try:
            urllib.request.urlopen(base + "/api/version", timeout=2); return p, base
        except Exception:
            time.sleep(0.3)
    raise SystemExit("server did not start")


def call(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


def wait(base):
    for _ in range(200):
        j = call(base, "/api/move/status")
        if j.get("status") != "working":
            return j
        time.sleep(0.2)
    return {"status": "timeout"}


def main():
    ta, a = make_app("a")
    tb, b = make_app("b")
    os.makedirs(os.path.join(a, "data"), exist_ok=True)
    arch = os.path.join(a, "archive")
    os.makedirs(os.path.join(arch, "Suppliers", "Lens Rental"), exist_ok=True)
    os.makedirs(os.path.join(arch, "_archive"), exist_ok=True)
    open(os.path.join(arch, "Suppliers", "Lens Rental", "inv.pdf"), "wb").write(b"%PDF-1.4 test")
    con = sqlite3.connect(os.path.join(arch, "_archive", "archive.db"))
    con.execute("CREATE TABLE properties(id INTEGER PRIMARY KEY, ref TEXT, folder TEXT, footage TEXT, note TEXT)")
    con.execute("INSERT INTO properties(ref, folder, footage, note) VALUES('P1', ?, ?, 'plain text')", (os.path.join(arch, "Projects", "P1"), "D:\\Footage\\Ramada\\day1.mov"))
    con.execute("INSERT INTO properties(ref, folder, footage, note) VALUES('P2', '', 'e:/Raw/Hotel/a.mov', 'x')")
    con.commit(); con.close()
    json.dump({"clients": ["x"], "footage": "D:\\Footage\\Ramada", "where": os.path.join(arch, "Suppliers"), "n": 3, "text": "D: is a drive"},
              open(os.path.join(a, "data", "media_test.json"), "w"))
    json.dump([{"id": 1, "name": "Hotel Test", "uid": "509999999"}], open(os.path.join(a, "data", "clients.json"), "w"))
    pa, base_a = serve(a)
    try:
        est = call(base_a, "/api/move/estimate")
        check("size estimate answers", est.get("archive", 0) > 0 and "home" in est, est)
        r = call(base_a, "/api/move/export", {"folder": os.path.join(ta, "out"), "files": True})
        check("export starts", r.get("ok"), r)
        j = wait(base_a)
        check("export finishes", j.get("status") == "done", j)
        pkg = j.get("path", "")
        z = zipfile.ZipFile(pkg)
        names = z.namelist()
        man = json.loads(z.read("manifest.json"))
        check("package has the manifest, data, archive database and files", "manifest.json" in names and "home/data/clients.json" in names and "archive/_archive/archive.db" in names and "archive/Suppliers/Lens Rental/inv.pdf" in names, names[:12])
        bases = [e["base"] for e in man["external"]]
        check("footage drives outside the archive are listed", "D:" in bases and "E:" in bases, bases)
        r = call(base_a, "/api/move/export", {"folder": os.path.join(ta, "out2"), "files": False})
        j2 = wait(base_a)
        names2 = zipfile.ZipFile(j2["path"]).namelist()
        check("a package without files holds the database but not the files", "archive/_archive/archive.db" in names2 and "archive/Suppliers/Lens Rental/inv.pdf" not in names2, names2[:10])
    finally:
        pa.terminate()
    pb, base_b = serve(b)
    try:
        bad = call(base_b, "/api/move/inspect", {"path": os.path.join(ta, "nothing.zip")})
        check("a missing file is refused", bool(bad.get("error")), bad)
        nz = os.path.join(tb, "not.zip"); open(nz, "w").write("hello")
        check("a file that is not a package is refused", bool(call(base_b, "/api/move/inspect", {"path": nz}).get("error")))
        info = call(base_b, "/api/move/inspect", {"path": pkg})
        check("the package is read", info.get("ok") and info["manifest"]["version"] and info["files"] > 3, info)
        mac = os.path.join(tb, "Users", "jett", "Documents", "Production Studio")
        tg = {"archive": os.path.join(mac, "Archive"), "inbox": os.path.join(mac, "Inbox"), "exports": os.path.join(mac, "Exports")}
        r = call(base_b, "/api/move/import", {"path": pkg, "targets": tg, "media": [{"from": "D:", "to": "/Volumes/EV-ARCH-01"}, {"from": "E:", "to": ""}]})
        check("import starts", r.get("ok"), r)
        j = wait(base_b)
        check("import finishes without failures", j.get("status") == "done" and not j.get("failed"), j)
        check("the archive file arrived", os.path.isfile(os.path.join(tg["archive"], "Suppliers", "Lens Rental", "inv.pdf")))
        d = os.path.join(b, "data")
        check("clients arrived", json.load(open(os.path.join(d, "clients.json")))[0]["name"] == "Hotel Test")
        mt = json.load(open(os.path.join(d, "media_test.json")))
        check("a drive path in the data now points to the new drive", mt["footage"] == "/Volumes/EV-ARCH-01/Footage/Ramada", mt["footage"])
        check("an archive path in the data points to the new archive folder", mt["where"] == os.path.join(tg["archive"], "Suppliers"), mt["where"])
        check("plain text and numbers are left alone", mt["text"] == "D: is a drive" and mt["n"] == 3)
        c = sqlite3.connect(os.path.join(tg["archive"], "_archive", "archive.db"))
        rows = c.execute("SELECT ref, folder, footage, note FROM properties ORDER BY id").fetchall(); c.close()
        check("database: footage path is rewritten to the new drive with Mac separators", rows[0][2] == "/Volumes/EV-ARCH-01/Footage/Ramada/day1.mov", rows)
        check("database: project folder is under the new archive folder", rows[0][1] == os.path.join(tg["archive"], "Projects", "P1"), rows[0][1])
        check("database: a drive left empty stays as it was", rows[1][2] == "e:/Raw/Hotel/a.mov" and rows[1][3] == "x", rows[1])
        st = json.load(open(os.path.join(d, "storage.json")))
        check("the program is told where the new folders are", st.get("archive_dir") == tg["archive"] and st.get("inbox_dir") == tg["inbox"], st)
        # second import onto a computer that already holds data: the old data is kept aside
        r = call(base_b, "/api/move/import", {"path": pkg, "targets": tg, "media": []})
        j = wait(base_b)
        check("a second import keeps the earlier data aside", j.get("status") == "done" and os.path.isdir(os.path.join(b, "_before_move")), j)
        # the zip may not write outside the chosen folders
        evil = os.path.join(tb, "evil.zip")
        with zipfile.ZipFile(evil, "w") as z:
            z.writestr("manifest.json", json.dumps({"program": "Production Studio", "version": "3.3.0", "system": "linux", "roots": {}, "files_included": True}))
            z.writestr("archive/../../escaped.txt", "x")
        call(base_b, "/api/move/import", {"path": evil, "targets": tg, "media": []})
        j = wait(base_b)
        check("a package cannot write outside the chosen folders", not os.path.exists(os.path.join(tb, "escaped.txt")) and not os.path.exists(os.path.join(os.path.dirname(tg["archive"]), "escaped.txt")), j)
    finally:
        pb.terminate()
    print("all move flows passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
