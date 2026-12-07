"""Launcher. The real program is in studio.py. A file named studio.py inside the 'update' folder replaces it."""
import importlib.util
import os
import sys

def home_dir():
    """Where the user's data lives. Windows: %APPDATA%\\ProductionStudio. Mac: Documents/ProductionStudio. Not frozen: the source folder."""
    if getattr(sys, "frozen", False):
        if sys.platform == "darwin":
            d = os.path.expanduser("~/Documents/ProductionStudio")
        elif os.name == "nt":
            d = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ProductionStudio")
        else:
            return os.path.dirname(sys.executable)
        os.makedirs(d, exist_ok=True)
        return d
    return os.path.dirname(os.path.abspath(__file__))


def migrate_old_data(old, new):
    """One time, Windows only: copy (never move) the data folders that sit next to the .exe into the new home.
    The 'update' folder is not copied: the built-in program is newer than any old update files."""
    marker = os.path.join(new, ".migrated")
    if os.path.exists(marker) or os.path.abspath(old) == os.path.abspath(new):
        return
    try:
        import shutil
        for name in ("data", "pricelist", "documents", "invoices_pdf", "languages", "fonts"):
            s, d = os.path.join(old, name), os.path.join(new, name)
            if os.path.isdir(s) and not os.path.exists(d):
                shutil.copytree(s, d)
        for name in ("logo.png",):
            s, d = os.path.join(old, name), os.path.join(new, name)
            if os.path.isfile(s) and not os.path.exists(d):
                shutil.copy2(s, d)
        with open(marker, "w", encoding="utf-8") as f:
            f.write("old data copied from " + old)
    except Exception as e:      # never stop the program because of a copy problem
        print("data copy skipped:", repr(e), flush=True)


try:
    from build_info import BUILD
except ImportError:
    BUILD = "0"

APP_DIR = home_dir()
UPDATE_DIR = os.path.join(APP_DIR, "update")


def flatten_update():
    """Windows 'Extract All' puts the files in a folder named after the zip. Move them up to where they belong."""
    import shutil
    try:
        if os.path.exists(os.path.join(UPDATE_DIR, "BUILD.txt")):
            return
        inner = [d for d in os.listdir(UPDATE_DIR) if os.path.exists(os.path.join(UPDATE_DIR, d, "BUILD.txt"))]
        if len(inner) != 1:
            return
        src = os.path.join(UPDATE_DIR, inner[0])
        for name in os.listdir(src):
            b = os.path.join(UPDATE_DIR, name)
            if os.path.isdir(b):
                shutil.rmtree(b, ignore_errors=True)
            elif os.path.exists(b):
                os.remove(b)
            shutil.move(os.path.join(src, name), b)
        shutil.rmtree(src, ignore_errors=True)
    except OSError:
        pass


def update_ok():
    """The update folder is used only when its BUILD.txt is newer than this program, so a forgotten old update
    can never replace newer code."""
    try:
        os.makedirs(UPDATE_DIR, exist_ok=True)
        flatten_update()
        with open(os.path.join(UPDATE_DIR, "BUILD.txt"), encoding="utf-8") as f:
            return f.read().strip() > BUILD
    except OSError:
        return False
if getattr(sys, "frozen", False) and os.name == "nt":
    migrate_old_data(os.path.dirname(sys.executable), APP_DIR)
os.environ["PS_HOME"] = APP_DIR


def start():
    ok = update_ok()
    os.environ["PS_UPDATE_OK"] = "1" if ok else "0"
    f = os.path.join(UPDATE_DIR, "studio.py")
    if ok and os.path.exists(f):
        try:
            spec = importlib.util.spec_from_file_location("studio", f)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["studio"] = mod
            spec.loader.exec_module(mod)
            mod.main()
            return
        except SystemExit:
            raise
        except Exception as e:       # a broken update must never stop the program
            sys.modules.pop("studio", None)
            print("update/studio.py ignored:", repr(e), flush=True)
    import studio
    studio.main()


if __name__ == "__main__":
    start()
