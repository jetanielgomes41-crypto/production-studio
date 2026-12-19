"""V3.0.2: every name the archive modules use from each other must exist (a missing one only fails on the
computer that reaches that line, as windows_home did on Windows), and the archive's data load must work with the
Windows-only paths switched on."""
import ast, sys, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BAD = []
mods = {"core": "arc_core", "readers": "arc_readers", "contracts": "arc_contracts", "agreements": "arc_agreements", "lookup": "arc_lookup"}
defs = {}
for m in set(mods.values()):
    t = ast.parse(open(m + ".py").read())
    names = set()
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): names.add(n.name)
        elif isinstance(n, ast.Assign):
            for tg in n.targets:
                for x in ast.walk(tg):
                    if isinstance(x, ast.Name): names.add(x.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names: names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name): names.add(n.target.id)
    defs[m] = names
for f in sorted(x for x in os.listdir(".") if x.startswith("arc_") and x.endswith(".py")) + ["studio.py"]:
    src = open(f).read(); t = ast.parse(src)
    alias = {}
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name in defs: alias[a.asname or a.name] = a.name
    if f != "studio.py":
        for k, v in mods.items():
            alias.setdefault(k, v)
    for n in ast.walk(t):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in alias:
            m = alias[n.value.id]
            if n.attr not in defs[m]: BAD.append("%s:%d %s.%s" % (f, n.lineno, n.value.id, n.attr))

for b in sorted(set(BAD)):
    print("missing:", b)
import tempfile
tmp = tempfile.mkdtemp(prefix="arcwin_")
os.environ.update(PS_HOME=tmp, PS_RES=os.getcwd(), PS_ARCHIVE=os.path.join(tmp, "archive"), PS_INBOX=os.path.join(tmp, "inbox"))
sys.path.insert(0, os.getcwd())
import arc_app
arc_app.can_install = lambda: True          # as on Windows in the .exe
try:
    st = arc_app.state()
    ok = isinstance(st.get("properties"), list) and "install_target" in st
except Exception as e:
    import traceback; traceback.print_exc(); ok = False
if not ok:
    BAD.append("state() fails with the Windows paths on")
print("archive names and Windows data load: " + ("OK" if not BAD else "%d problem(s)" % len(BAD)))
sys.exit(1 if BAD else 0)
