"""Media file manager API: path safety, move and copy between drives with checks, bulk duplicate handling that refuses differing content.
Usage: python3 tools/media_fs_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


def dirs_named(root, part):
    out = []
    for r, ds, _ in os.walk(root):
        for d in ds:
            if part in d:
                out.append(os.path.join(r, d))
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="mfs_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time
sys.path.insert(0, %r)
import studio
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
studio.arc_new_project("Hotel film", "Chez Rosa Sarl")
while True: time.sleep(1)
""" % (app, port))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
    base = "http://127.0.0.1:%d" % port
    for _ in range(150):
        try:
            urllib.request.urlopen(base + "/api/version", timeout=2); break
        except Exception:
            time.sleep(0.3)

    def post(path, body=None):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body or {}).encode(), {"Content-Type": "application/json"}), timeout=30).read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())

    def job():
        for _ in range(150):
            j = json.loads(urllib.request.urlopen(base + "/api/media/job", timeout=10).read())
            if j.get("status") != "working":
                return j
            time.sleep(0.3)
        return {}

    A, B = os.path.join(tmp, "A"), os.path.join(tmp, "B")
    for d in (os.path.join(A, "x", "deep"), os.path.join(B, "y")):
        os.makedirs(d)
    same = os.urandom(1200000)
    open(os.path.join(A, "x", "deep", "f.mov"), "wb").write(same)
    open(os.path.join(B, "y", "f.mov"), "wb").write(same)
    open(os.path.join(A, "x", "g.mov"), "wb").write(os.urandom(1300000))
    open(os.path.join(B, "y", "g.mov"), "wb").write(os.urandom(1300000))       # same size and name, different content
    ra, rb = post("/api/media/drive/add", {"path": A, "label": "A", "kind": "ssd"}), post("/api/media/drive/add", {"path": B, "label": "B", "kind": "ssd"})
    ida, idb = ra.get("id"), rb.get("id")
    check("two drives registered", bool(ida and idb), [ra, rb])
    for d in (ida, idb):
        post("/api/media/drive/scan", {"id": d}); job()
    # path safety
    for bad in ("../outside", "x/../../outside"):
        r = post("/api/media/fs/mkdir", {"drive": ida, "path": bad, "name": "n"})
        check("mkdir refuses %r" % bad, "error" in r and not os.path.exists(os.path.join(tmp, "outside")), r)
    r = post("/api/media/fs/mkdir", {"drive": ida, "path": "/abs", "name": "n"})
    check("an absolute path stays inside the drive", os.path.isdir(os.path.join(A, "abs", "n")) and not os.path.exists("/abs"), r)
    check("a folder name with a slash is refused", "error" in post("/api/media/fs/mkdir", {"drive": ida, "path": "", "name": "a/b"}))
    check("a duplicate folder name is refused", "error" in post("/api/media/fs/mkdir", {"drive": ida, "path": "", "name": "x"}))
    check("the drive marker cannot be renamed", "error" in post("/api/media/fs/rename", {"drive": ida, "rel": ".eiger-drive", "name": "z"}))
    check("rename onto an existing name is refused", "error" in post("/api/media/fs/rename", {"drive": ida, "rel": "x/g.mov", "name": "deep"}))
    # listing
    r = post("/api/media/fs/list", {"drive": ida, "path": "x"})
    check("listing shows folders and files with counts", [f["name"] for f in r["folders"]] == ["deep"] and r["folders"][0]["dups"] == 1 and any(f["name"] == "g.mov" and f["copies"] == 2 for f in r["files"]), r)
    # a folder cannot go inside itself
    check("a folder cannot move into itself", "error" in post("/api/media/fs/move", {"mode": "move", "dest": {"drive": ida, "path": "x/deep"}, "items": [{"drive": ida, "rel": "x"}]}))
    # cross drive copy keeps the source, cross drive move removes it only after the checksum
    r = post("/api/media/fs/move", {"mode": "copy", "dest": {"drive": idb, "path": "y"}, "items": [{"drive": ida, "rel": "x/deep"}]}); j = job()
    check("copy to another drive keeps the source and verifies", os.path.exists(os.path.join(B, "y", "deep", "f.mov")) and os.path.exists(os.path.join(A, "x", "deep", "f.mov")) and not j.get("failed"), [r, j])
    r = post("/api/media/fs/move", {"mode": "move", "dest": {"drive": idb, "path": "y"}, "items": [{"drive": ida, "rel": "x/g.mov"}]}); j = job()
    names = sorted(os.listdir(os.path.join(B, "y")))
    check("move to another drive never overwrites: the name is made unique and the source goes", not os.path.exists(os.path.join(A, "x", "g.mov")) and len([n for n in names if n.startswith("g")]) == 2, [names, j])
    # bulk duplicates: identical copy goes to the review folder, a differing one is left alone
    for d in (ida, idb):
        post("/api/media/drive/scan", {"id": d}); job()
    g = post("/api/media/dups", {"min_mb": 1})
    check("duplicate groups are found", g["total"] >= 1, g)
    plan = [{"keep": [{"drive": ida, "rel": "x/deep/f.mov"}], "remove": [{"drive": idb, "rel": "y/f.mov"}]},
            {"keep": [{"drive": idb, "rel": "y/g.mov"}], "remove": [{"drive": idb, "rel": [n for n in names if n.startswith("g") and n != "g.mov"][0] and "y/" + [n for n in names if n.startswith("g") and n != "g.mov"][0]}]}]
    r = post("/api/media/dups/bulk", {"action": "move", "plan": plan}); j = job()
    check("an identical copy goes to the review folder", not os.path.exists(os.path.join(B, "y", "f.mov")) and os.path.exists(os.path.join(B, "_Duplicates_to_review", "y", "f.mov")), [r, j])
    check("a copy with different content is left alone and reported", os.path.exists(os.path.join(B, "y", "g.mov")) and j.get("removed") == 1 and len(j.get("failed", [])) == 1, j)
    check("nothing marked is refused", "error" in post("/api/media/dups/bulk", {"action": "move", "plan": []}))
    # delete
    open(os.path.join(A, "tmp.txt"), "wb").write(b"x")
    r = post("/api/media/fs/delete", {"items": [{"drive": ida, "rel": "tmp.txt"}, {"drive": ida, "rel": ".eiger-drive"}]})
    check("delete removes a file and refuses the drive marker", not os.path.exists(os.path.join(A, "tmp.txt")) and os.path.exists(os.path.join(A, ".eiger-drive")) and len(r.get("skipped", [])) == 1, r)
    srv.terminate()
    print("all media file manager checks passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
