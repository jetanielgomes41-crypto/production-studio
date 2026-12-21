"""Media manager flow test: drives, scan, duplicates, single copies, project folders, offload with checksum, check out and
check in, and the DaVinci Resolve link (against a stand-in for Resolve's scripting module). Usage: python3 tools/media_test.py"""
import json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(name, cond, info=""):
    print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)[:300]))
    if not cond:
        fails.append(name)


def free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


FAKE = '''
import json, os
LOG = os.environ["FAKE_RESOLVE_LOG"]
def log(*a):
    with open(LOG, "a") as f: f.write(json.dumps(a) + "\\n")
class Item: pass
class Pool:
    def GetRootFolder(self): return "root"
    def AddSubFolder(self, parent, name): log("AddSubFolder", name); return "f:" + name
    def SetCurrentFolder(self, f): log("SetCurrentFolder", str(f)); return True
    def ImportMedia(self, files): log("ImportMedia", len(files)); return [Item() for _ in files]
    def CreateEmptyTimeline(self, n): log("CreateEmptyTimeline", n); return True
class Proj:
    def GetMediaPool(self): return Pool()
    def SetRenderSettings(self, d): log("SetRenderSettings", d); return True
    def LoadRenderPreset(self, p): log("LoadRenderPreset", p); return True
    def AddRenderJob(self): log("AddRenderJob"); return "job1"
    def StartRendering(self, j): log("StartRendering", j); return True
class PM:
    def LoadProject(self, n): log("LoadProject", n); return None
    def CreateProject(self, n): log("CreateProject", n); return Proj()
    def GetCurrentProject(self): return Proj()
class R:
    def GetProductName(self): return "DaVinci Resolve Studio"
    def GetVersionString(self): return "19.0.0"
    def GetProjectManager(self): return PM()
def scriptapp(name):
    if os.path.exists(os.environ["FAKE_RESOLVE_OFF"]): return None
    return R()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="media_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    mod = os.path.join(tmp, "resolve", "Modules"); os.makedirs(mod)
    open(os.path.join(mod, "DaVinciResolveScript.py"), "w").write(FAKE)
    log, off = os.path.join(tmp, "resolve.log"), os.path.join(tmp, "resolve.off")
    port = free_port()
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time
sys.path.insert(0, %r)
import studio
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
import arc_core
pid = studio.arc_new_project("Hotel film", "Chez Rosa Sarl")
con = arc_core.db()
for d in ("2026-03-10", "2026-03-11"):
    con.execute("INSERT INTO shoot_days(property_id, day, created) VALUES(?,?,?)", (pid, d, "2026-01-01"))
con.commit(); con.close()
arc_core.save_deliverable(pid, {"name": "Hero", "version": "V1"})
while True: time.sleep(1)
""" % (app, port))
    env = dict(os.environ, RESOLVE_SCRIPT_API=os.path.dirname(mod), FAKE_RESOLVE_LOG=log, FAKE_RESOLVE_OFF=off)
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    base = "http://127.0.0.1:%d" % port

    def call(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            j = json.loads(e.read() or b"{}"); j.setdefault("error", "http %d" % e.code); return j

    def wait():
        for _ in range(300):
            j = call("/api/media/job")
            if j.get("status") != "working":
                return j
            time.sleep(0.2)
        return {"status": "timeout"}
    try:
        for _ in range(150):
            try:
                urllib.request.urlopen(base + "/api/version", timeout=2)
                if call("/api/projects") and call("/api/media/projects").get("projects"): break
            except Exception:
                pass
            time.sleep(0.3)
        A, B = os.path.join(tmp, "EV-A"), os.path.join(tmp, "EV-B")
        for d in (A, B):
            os.makedirs(d)
        blob = os.urandom(2 * 1048576)
        os.makedirs(os.path.join(A, "Old", "Ramada")); os.makedirs(os.path.join(B, "Backup", "Ramada")); os.makedirs(os.path.join(A, "Solo"))
        open(os.path.join(A, "Old", "Ramada", "a.mov"), "wb").write(blob)
        open(os.path.join(B, "Backup", "Ramada", "a.mov"), "wb").write(blob)
        open(os.path.join(A, "Solo", "unique.mov"), "wb").write(os.urandom(1500000))
        open(os.path.join(A, "Solo", "c.mov"), "wb").write(os.urandom(1200000))
        open(os.path.join(B, "Backup", "c.mov"), "wb").write(os.urandom(1200000))      # same size and name, other content
        open(os.path.join(A, ".DS_Store"), "wb").write(b"x")
        # --- drives
        r = call("/api/media/drive/add", {"path": A, "label": "EV-A", "kind": "ssd"})
        check("a drive is registered and marked", r.get("ok") and os.path.isfile(os.path.join(A, ".eiger-drive")), r)
        ida = r.get("id")
        r2 = call("/api/media/drive/add", {"path": A, "label": "EV-A renamed", "kind": "ssd"})
        check("registering the same drive again keeps its id", r2.get("id") == ida, r2)
        call("/api/media/drive/add", {"path": A, "label": "EV-A", "kind": "ssd"})
        idb = call("/api/media/drive/add", {"path": B, "label": "EV-B", "kind": "hdd"}).get("id")
        check("a drive without a name is refused", bool(call("/api/media/drive/add", {"path": B, "label": ""}).get("error")))
        for i in (ida, idb):
            check("scan starts", call("/api/media/drive/scan", {"id": i}).get("ok"))
            check("scan finishes", wait().get("status") == "done")
        dr = {d["label"]: d for d in call("/api/media/drives")["drives"]}
        check("drives are online with their files counted (marker and .DS_Store left out)", dr["EV-A"]["online"] and dr["EV-A"]["files"] == 3 and dr["EV-B"]["files"] == 2, dr)
        fo = call("/api/media/drive/folders", {"id": ida, "path": ""})
        check("browsing lists the folders with sizes", {f["name"] for f in fo["folders"]} == {"Old", "Solo"}, fo)
        # --- duplicates
        du = call("/api/media/dups", {"min_mb": 1})
        names = {g["name"]: g for g in du["groups"]}
        check("duplicates: same name and size on two drives found", "a.mov" in names and "c.mov" in names and "unique.mov" not in names, list(names))
        check("duplicates: not verified before the content is checked", not names["a.mov"]["verified"])
        call("/api/media/dups/verify", {"keys": [names["a.mov"]["key"], names["c.mov"]["key"]]})
        check("content check finishes", wait().get("status") == "done")
        du = call("/api/media/dups", {"min_mb": 1}); names = {g["name"]: g for g in du["groups"]}
        check("identical content is verified, different content is flagged", names["a.mov"]["verified"] and names["c.mov"]["differs"] and not names["c.mov"]["verified"], names)
        # --- single copy (before anything is removed)
        si = call("/api/media/single", {})
        paths = {(f["label"], f["folder"]) for f in si["folders"]}
        check("single copy: the unique file and the two different c.mov are listed, the copied a.mov is not", si["files"] == 3 and any(f["folder"].startswith("Solo") for f in si["folders"]), si)
        # --- act on duplicates
        fa = names["a.mov"]["files"]; fb = next(f for f in fa if f["label"] == "EV-B")
        r = call("/api/media/dups/act", {"key": names["a.mov"]["key"], "items": [{"drive": f["drive"], "rel": f["rel"]} for f in fa], "action": "move"})
        check("the last copy cannot be removed", bool(r.get("error")), r)
        fc = names["c.mov"]["files"]
        r = call("/api/media/dups/act", {"key": names["c.mov"]["key"], "items": [{"drive": fc[0]["drive"], "rel": fc[0]["rel"]}], "action": "move"})
        check("a file with different content is left alone", r.get("ok") and not r["done"] and r["skipped"], r)
        r = call("/api/media/dups/act", {"key": names["a.mov"]["key"], "items": [{"drive": fb["drive"], "rel": fb["rel"]}], "action": "move"})
        check("a verified duplicate is moved to the review folder", r.get("ok") and len(r["done"]) == 1 and os.path.isfile(os.path.join(B, "_Duplicates_to_review", "Backup", "Ramada", "a.mov")) and not os.path.exists(os.path.join(B, "Backup", "Ramada", "a.mov")), r)
        check("the copy that stays is untouched", os.path.isfile(os.path.join(A, "Old", "Ramada", "a.mov")))
        # --- project folders
        pr = call("/api/media/projects")["projects"]
        check("projects of the archive are listed with their id", len(pr) == 1 and pr[0]["id"].startswith("a"), pr)
        pid = pr[0]["id"]; ref = pr[0]["ref"]
        r = call("/api/media/project/structure", {"project": pid, "drive": ida})
        check("project folders are created, with a folder per shoot day and camera", r.get("ok") and os.path.isdir(os.path.join(A, "Projects", ref + " Hotel film", "01_Footage", "2026-03-11_Day02", "B-Cam")) and os.path.isdir(os.path.join(A, "Projects", ref + " Hotel film", "06_Exports")), r)
        check("the project is linked to the drive", call("/api/media/projects")["projects"][0]["media"]["label"] == "EV-A")
        # --- offload
        card = os.path.join(tmp, "CARD"); os.makedirs(os.path.join(card, "PRIVATE"))
        for i in range(3):
            open(os.path.join(card, "PRIVATE", "C%04d.MP4" % i), "wb").write(os.urandom(300000))
        r = call("/api/media/offload", {"project": pid, "source": card, "day": "2026-03-10", "card": "A001"})
        j = wait()
        check("offload to the project folder is checked", r.get("ok") and j.get("status") == "done" and j["results"][0]["ok"] == 3, j)
        of = call("/api/media/offloads", {"project": pid})["offloads"]
        check("one checked copy: the card is not yet safe to wipe", len(of) == 1 and of[0]["copies"] == 1 and not of[0]["can_wipe"], of)
        extra = os.path.join(B, "Cards", "A001")
        call("/api/media/offload", {"project": pid, "source": card, "day": "2026-03-10", "card": "A001", "dests": [os.path.join(A, "Projects", ref + " Hotel film", "01_Footage", "2026-03-10", "A001"), extra]})
        j = wait()
        of = call("/api/media/offloads", {"project": pid})["offloads"]
        check("two checked copies: the card can be wiped", of[0]["can_wipe"] and os.path.isfile(os.path.join(extra, "PRIVATE", "C0002.MP4")), of)
        check("copies are byte for byte the card", open(os.path.join(extra, "PRIVATE", "C0001.MP4"), "rb").read() == open(os.path.join(card, "PRIVATE", "C0001.MP4"), "rb").read())
        # --- check out and check in
        wd = os.path.join(tmp, "Working")
        check("working folder saved", call("/api/media/workdir", {"path": wd}).get("ok"))
        r = call("/api/media/checkout", {"project": pid}); j = wait()
        local = r.get("local", "")
        check("check out copies the footage to this computer", j.get("status") == "done" and os.path.isfile(os.path.join(local, "01_Footage", "2026-03-10", "A001", "PRIVATE", "C0000.MP4")), j)
        open(os.path.join(local, "01_Footage", "new_clip.mov"), "wb").write(b"edited" * 1000)
        co = call("/api/media/checkouts", {})["checkouts"]
        r = call("/api/media/checkin", {"id": co[0]["id"], "clear": False}); j = wait()
        root = os.path.join(A, "Projects", ref + " Hotel film")
        check("check in sends back only the new file", j.get("sent") == 1 and os.path.isfile(os.path.join(root, "01_Footage", "new_clip.mov")) and os.path.isdir(local), j)
        r = call("/api/media/checkin", {"id": co[0]["id"], "clear": True}); j = wait()
        check("check in and clear removes the local copy only after the drive has it", j.get("cleared") and not os.path.isdir(local), j)
        # --- drive not connected
        os.rename(A, A + "_off")
        r = call("/api/media/drive/scan", {"id": ida})
        check("a drive that is not connected cannot be scanned", bool(r.get("error")) and not [d for d in call("/api/media/drives")["drives"] if d["label"] == "EV-A"][0]["online"], r)
        r = call("/api/media/checkout", {"project": pid})
        check("check out is refused while the drive is away", bool(r.get("error")), r)
        os.rename(A + "_off", A)
        # --- Resolve
        rs = call("/api/media/resolve/status")
        check("Resolve connection is found", rs.get("ok") and "Studio" in rs.get("product", ""), rs)
        open(off, "w").write("1")
        rs = call("/api/media/resolve/status")
        check("Resolve not running gives a clear message", not rs.get("ok") and "not running" in rs.get("error", ""), rs)
        os.remove(off)
        r = call("/api/media/resolve/send", {"project": pid})
        lg = [json.loads(x) for x in open(log)]
        check("send to Resolve: project, bins, clips, timelines", r.get("ok") and r["imported"] == 4 and any("2026-03-10" in b for b in r["bins"]) and "01_Footage" in r["bins"] and len(r["timelines"]) == 2 and ["CreateProject", ref + " Hotel film"] in [x[:2] for x in lg], r)
        check("send to Resolve: render folder is the project's 06_Exports", ["SetRenderSettings", {"TargetDir": os.path.join(root, "06_Exports")}] in lg, [x for x in lg if x[0] == "SetRenderSettings"])
        r = call("/api/media/resolve/render", {"project": pid, "name": "Hero", "version": "V2", "start": True})
        lg = [json.loads(x) for x in open(log)]
        check("render is queued with the deliverable name and the project's folder, and started", r.get("ok") and r["file"] == ref + "_Hero_V2" and ["StartRendering", "job1"] in lg
              and ["SetRenderSettings", {"TargetDir": os.path.join(root, "06_Exports"), "CustomName": ref + "_Hero_V2"}] in lg, (r, lg[-4:]))
        open(os.path.join(root, "06_Exports", ref + "_Hero_V2.mp4"), "wb").write(b"x" * 5000)
        ex = call("/api/media/exports", {"project": pid})
        check("the exported file is matched to its deliverable", ex["files"] and ex["files"][0]["deliverable"] == ex["deliverables"][0]["id"], ex)
        r = call("/api/media/exports/link", {"project": pid, "file": ref + "_Hero_V2.mp4", "deliverable": ex["deliverables"][0]["id"]})
        ex = call("/api/media/exports", {"project": pid})
        check("linking writes the file into the deliverable", r.get("ok") and ex["files"][0]["linked"], (r, ex))
        # --- remove from list leaves files
        call("/api/media/drive/remove", {"id": idb})
        check("removing a drive from the list leaves its files", os.path.isfile(os.path.join(B, "Backup", "c.mov")) and len(call("/api/media/drives")["drives"]) == 1)
    finally:
        srv.terminate()
    print("all media flows passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
