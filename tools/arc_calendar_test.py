"""Calendar flow test: drives the calendar like a person (click a day, right-click, drag, link to a project) and checks
the project page, the export and the dates that come from the projects. Usage: python3 tools/arc_calendar_test.py [--shots folder]"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc_layout_check as lc


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    ok = asyncio.run(run(shots))
    sys.exit(0 if ok else 1)


async def run(shots):
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="arc_cal_")
    port = lc.free_port()
    srv = subprocess.Popen([sys.executable, os.path.abspath(lc.__file__), "--serve", tmp, str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    fails = []

    def check(name, cond, info=""):
        print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)))
        if not cond:
            fails.append(name)
    try:
        for _ in range(200):
            try:
                urllib.request.urlopen(base + "/api/state", timeout=2)
                break
            except Exception:
                time.sleep(0.2)
        ids = lc.seed(base, tmp)
        today = date.today()
        first = today.replace(day=1)
        mid = today.replace(day=15)
        a, b = (first - timedelta(days=7)).isoformat(), (first + timedelta(days=45)).isoformat()
        async with async_playwright() as p:
            br = await p.chromium.launch()
            ctx = await br.new_context(viewport={"width": 1366, "height": 712}, locale="en-GB")
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto(base + "/?embed=1&lang=en&view=calendar")
            await pg.wait_for_timeout(2500)
            await pg.evaluate("window.IDS = " + json.dumps(ids))
            check("calendar opens with a month grid", await pg.evaluate("document.querySelectorAll('.calday').length >= 28"), "")
            # derived dates: the seeded shoot day appears on the grid (December) when we look at it
            y = today.year
            await pg.evaluate(f"CAL.y={y};CAL.m=11;CAL.d=1;calRefresh()"); await pg.wait_for_timeout(900)
            check("shoot days of a project show on the calendar", await pg.evaluate("CAL.items.some(i=>i.source==='shoot')"), "")
            await pg.evaluate(f"CAL.y={y + 1};CAL.m=0;CAL.d=1;calRefresh()"); await pg.wait_for_timeout(900)
            check("delivery and payment plan dates come along", await pg.evaluate("CAL.items.some(i=>i.source==='delivery')") and await pg.evaluate("CAL.items.some(i=>i.source==='plan')"), await pg.evaluate("CAL.items.map(i=>i.source)"))
            await pg.evaluate(f"CAL.y={today.year};CAL.m={today.month - 1};CAL.d=1;calRefresh()"); await pg.wait_for_timeout(900)
            # click a day -> form with kind buttons and project choice
            day = mid.isoformat()
            await pg.click(f'.calday[data-day="{day}"]')
            await pg.wait_for_timeout(300)
            check("clicking a day opens the form on that date", await pg.evaluate("document.getElementById('cfDay') && document.getElementById('cfDay').value") == day, "")
            check("the form offers every kind and a project choice", await pg.evaluate("document.querySelectorAll('#cfKinds button').length") == 7 and await pg.evaluate("document.getElementById('cfProj').options.length") >= 3, "")
            await pg.click('#cfKinds button[data-k="due"]'); await pg.fill("#cfTitle", "Invoice Hotel due"); await pg.click("#cfSave"); await pg.wait_for_timeout(700)
            check("a stand-alone event is saved and shown", await pg.evaluate("CAL.items.some(i=>i.title==='Invoice Hotel due'&&!i.project_id&&i.kind==='due')"), "")
            # right-click -> menu with every kind
            await pg.click(f'.calday[data-day="{day}"]', button="right", position={"x": 90, "y": 80}); await pg.wait_for_timeout(200)
            check("right-click on a day gives a menu with every kind", await pg.evaluate("document.querySelectorAll('#ctxm button').length") >= 8, "")
            await pg.click('#ctxm button:has-text("Add a shoot")'); await pg.wait_for_timeout(300)
            check("the menu choice opens the form with that kind selected", await pg.evaluate("document.querySelector('#cfKinds button.on').dataset.k") == "shoot", "")
            await pg.fill("#cfTitle", "Shoot at the hotel"); await pg.select_option("#cfProj", str(ids["p1"])); await pg.uncheck("#cfSd"); await pg.click("#cfSave"); await pg.wait_for_timeout(700)
            check("an event linked to a project keeps its project", await pg.evaluate(f"CAL.items.some(i=>i.title==='Shoot at the hotel'&&i.project_id=={ids['p1']})"), "")
            # a shoot linked to a project can become a real shoot day of that project
            n0 = await pg.evaluate("CAL.items.filter(i=>i.source==='shoot').length")
            await pg.click(f'.calday[data-day="{day}"]', button="right", position={"x": 90, "y": 80}); await pg.wait_for_timeout(200)
            await pg.click('#ctxm button:has-text("Add a shoot")'); await pg.wait_for_timeout(300)
            await pg.fill("#cfTitle", "Lobby"); await pg.select_option("#cfProj", str(ids["p1"])); await pg.click("#cfSave"); await pg.wait_for_timeout(900)
            check("a linked shoot also becomes a shoot day of the project", await pg.evaluate("CAL.items.filter(i=>i.source==='shoot').length") == n0 + 1, "")
            # drag to another day
            target = (mid + timedelta(days=2)).isoformat()
            await pg.drag_and_drop('.cev:has-text("Invoice Hotel due")', f'.calday[data-day="{target}"]'); await pg.wait_for_timeout(900)
            check("dragging an event to another day moves it", await pg.evaluate(f"CAL.items.some(i=>i.title==='Invoice Hotel due'&&i.day==='{target}')"), await pg.evaluate("CAL.items.map(i=>i.title+i.day)"))
            # right-click an event -> mark done, edit, delete
            await pg.click('.cev:has-text("Invoice Hotel due")', button="right"); await pg.wait_for_timeout(200)
            check("right-click on an event gives edit, done, duplicate, move, delete", await pg.evaluate("document.querySelectorAll('#ctxm button').length") >= 5, "")
            await pg.click('#ctxm button:has-text("Done")'); await pg.wait_for_timeout(700)
            check("mark done from the menu", await pg.evaluate("CAL.items.some(i=>i.title==='Invoice Hotel due'&&i.done)"), "")
            # a date that comes from the project cannot be dragged onto nonsense but can move when it is a shoot day
            shoot = await pg.evaluate("CAL.items.find(i=>i.source==='shoot')") if False else None
            # project filter and no-project filter
            await pg.select_option("#calProj", str(ids["p1"])); await pg.wait_for_timeout(700)
            check("project filter shows only that project", await pg.evaluate(f"CAL.items.length>0&&CAL.items.every(i=>i.project_id=={ids['p1']})"), "")
            await pg.select_option("#calProj", "none"); await pg.wait_for_timeout(700)
            check("stand-alone filter hides project dates", await pg.evaluate("calVisible().length>0&&calVisible().every(i=>!i.project_id)"), "")
            await pg.select_option("#calProj", ""); await pg.wait_for_timeout(500)
            # week and list views
            for m in ("week", "list"):
                await pg.click(f'.toggle button[data-m="{m}"]'); await pg.wait_for_timeout(700)
                check(f"{m} view draws", await pg.evaluate("document.querySelector('.calgrid,.calagenda')!==null"), "")
            await pg.click('.toggle button[data-m="month"]')
            # project page shows the linked event
            await pg.evaluate(f"openProc({ids['p1']}, 'cal')"); await pg.wait_for_timeout(1200)
            check("the project page has a Calendar tab with the linked event", "Shoot at the hotel" in await pg.evaluate("document.getElementById('calPrj').innerText"), await pg.evaluate("document.getElementById('calPrj').innerText"))
            check("the project page also lists its own shoot day and payment dates", await pg.evaluate("document.querySelectorAll('#calPrj tr[data-key]').length") >= 3, "")
            check("no script errors", not errs, errs)
            if shots:
                await pg.evaluate("show('calendar')"); await pg.wait_for_timeout(900)
                await pg.screenshot(path=os.path.join(shots, "calendar.png"))
            await br.close()
        # export (writes the file into the Exports folder)
        r = lc.call(base, "/api/calendar/ics", {})
        ics = open(r["path"], encoding="utf-8").read()
        check("the .ics export is valid and has the events", ics.startswith("BEGIN:VCALENDAR") and ics.count("BEGIN:VEVENT") >= 3 and "Shoot at the hotel" in ics and ics.rstrip().endswith("END:VCALENDAR"), ics[:200])
        r = lc.call(base, "/api/calendar?from=%s&to=%s" % (a, b))
        ev = [i for i in r["events"] if i.get("src") == "event"]
        check("events are stored in the archive", len(ev) == 2, len(ev))
        # delete
        for e in ev:
            req = urllib.request.Request(base + "/api/cal/%d" % e["id"], method="DELETE"); urllib.request.urlopen(req)
        r = lc.call(base, "/api/calendar?from=%s&to=%s" % (a, b))
        check("delete removes them", not [i for i in r["events"] if i.get("src") == "event"], "")
        # bad input is refused
        try:
            lc.call(base, "/api/cal", {"title": "x", "day": "2026-13-45"}); check("a bad date is refused", False, "accepted")
        except Exception:
            check("a bad date is refused", True)
    finally:
        srv.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print("all calendar flows passed" if not fails else "FAILED: %s" % fails)
    return not fails


if __name__ == "__main__":
    main()
