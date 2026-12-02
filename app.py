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


APP_DIR = home_dir()
if getattr(sys, "frozen", False) and os.name == "nt":
    migrate_old_data(os.path.dirname(sys.executable), APP_DIR)
os.environ["PS_HOME"] = APP_DIR


def start():
    f = os.path.join(APP_DIR, "update", "studio.py")
    if os.path.exists(f):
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
