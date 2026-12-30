"""Real browser acceptance checks, on an independent disposable database."""

import os, sys, secrets, subprocess, socket, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from SourceCode.main import db
from psycopg import sql

dest = root / "Docs/screens"
dest.mkdir(exist_ok=True)


def run(port):
    with sync_playwright() as w:
        chrome = os.getenv("CHROME")
        b = w.chromium.launch(executable_path=chrome or None)
        p = b.new_page(viewport=dict(width=1440, height=1160), locale="tr-TR")
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(7000)

        def snap(key):
            p.evaluate(
                "document.querySelector('#toast').classList.remove('show');window.scrollTo(0,0)"
            )
            p.wait_for_timeout(500)
            p.screenshot(path=dest / (key + ".jpg"), quality=89)

        def go(path, wait):
            p.evaluate("path=>go(path)", path)
            p.wait_for_selector(wait)

        p.goto(f"http://127.0.0.1:{port}/")
        p.wait_for_selector(".heroart img")
        snap("kesif")
        p.click(".copy .cta")
        p.wait_for_selector("#historyPlot")
        snap("urun")
        p.click(".period button:nth-child(3)")
        assert "90 günlük" in p.inner_text("#history")
        p.click(".chips button:nth-child(2)")
        p.wait_for_selector("text=MAX-S")
        p.click(".studio .fav")
        p.click("form button[type=button]")
        p.fill("[name=name]", "Deneme Üyesi")
        p.fill("[name=email]", "browser@example.invalid")
        p.fill("[name=password]", secrets.token_hex(8))
        p.click("dialog form .cta")
        p.wait_for_selector("dialog", state="hidden")
        p.wait_for_function("me.user!==null")
        p.click(".studio .fav")
        p.wait_for_selector(".activefav")
        p.click(".purchase .cta")
        p.fill("[name=target]", "20500")
        p.click("dialog form .cta")
        p.wait_for_selector(".nav i")
        p.click(".nav button:nth-child(2)")
        p.wait_for_selector(".tracking.hit")
        p.click(".nav button:first-child")
        p.wait_for_selector('h1:text-is("Favorilerim")')
        p.wait_for_selector(".cards .activefav")
        p.fill(".search input", "iphone")
        p.click("#results .more")
        p.wait_for_selector("#filters")
        assert "iPhone" in p.inner_text("#items")
        p.fill("[name=max]", "20000")
        p.wait_for_selector("#items .cards")
        assert p.locator("#items article").count() == 1
        go("/panel", "#plot5")
        snap("panel")
        assert p.locator("canvas").count() == 6
        p.click("a.selected + a")
        p.wait_for_selector("#qlist button")
        p.click("#qlist button:nth-child(2)")
        p.click("#params button")
        p.wait_for_selector("#out tbody")
        snap("sql")
        with p.expect_download() as event:
            p.click("#out button:first-child")
        assert event.value.path().stat().st_size > 50
        go("/yonetim", "main .blank .cta")
        p.click(".blank .cta")
        p.fill("[name=email]", "admin@radar.test")
        p.fill("[name=password]", os.environ["ADMIN_PASSWORD"])
        p.click("dialog form .cta")
        p.wait_for_selector("#records tbody")
        snap("yonetim")
        p.select_option("#resource", "brands")
        p.wait_for_selector('td:text-is("Microsoft")')
        p.click(".toolbar .cta")
        p.fill("[name=name]", "Deneme marka")
        p.click("dialog .cta")
        p.wait_for_selector('td:text-is("Deneme marka")')
        p.locator('tr:has-text("Deneme marka") button[title="Düzenle"]').click()
        p.fill("[name=name]", "Yeni deneme")
        p.click("dialog .cta")
        p.wait_for_selector('td:text-is("Yeni deneme")')
        p.locator('tr:has-text("Yeni deneme") button[title="Sil"]').click()
        p.click("dialog .cta")
        p.wait_for_selector('td:text-is("Yeni deneme")', state="hidden")
        p.click(".toolbar .outline")
        p.set_input_files("input[type=file]", root / "Data/prices.csv")
        p.click("dialog .cta")
        p.wait_for_selector("text=2 kayıt eklendi")
        p.click("dialog .round")
        for width in (320, 390, 820, 1280):
            p.set_viewport_size(dict(width=width, height=960))
            for path, wait in [
                ("/", ".banner"),
                ("/urun/1", "#historyPlot"),
                ("/katalog", "#filters"),
                ("/panel", "#plot5"),
                ("/sql", "#params"),
                ("/yonetim", "#records"),
            ]:
                go(path, wait)
                assert p.evaluate("document.body.scrollWidth") <= width + 1, (
                    path,
                    width,
                )
                if path == "/urun/1" and width == 390:
                    snap("mobil")
        assert not errors, errors
        b.close()
        print("Tarayıcı senaryoları geçti.")


if __name__ == "__main__":
    os.chdir(root)
    os.environ.update(
        dict(x.split("=", 1) for x in Path(".env").read_text().splitlines())
    )
    os.environ["DB_NAME"] = "postgres"
    temp = "ui_" + secrets.token_hex(6)
    with db() as control:
        control.autocommit = True
        control.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(temp)))
        proc = None
        try:
            os.environ["DB_NAME"] = temp
            with db() as c:
                for f in ["01-schema", "02-seed"]:
                    c.execute((root / f"SourceCode/sql/{f}.sql").read_text())
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "SourceCode.main:app",
                    "--port",
                    str(port),
                    "--log-level",
                    "warning",
                ]
            )
            for _ in range(40):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/api/me")
                    break
                except OSError:
                    time.sleep(0.2)
            run(port)
        finally:
            if proc:
                proc.terminate()
                proc.wait()
            control.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(temp)))
