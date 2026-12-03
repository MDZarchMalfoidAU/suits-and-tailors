"""Smoke test the site in Chromium, without publishing."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    site = Path(tmp)
    for name in ("index.html", "metadata.json"):
        shutil.copy(ROOT / name, site)
    for name in ("comics", "gallery"):
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, site / name)
    subprocess.run([sys.executable, str(ROOT / "scripts/generate_catalogue.py"), "--root", str(site)], check=True)
    original = json.loads((site / "catalogue.json").read_text())
    first = next(c for c in original["chapters"] if len(c["pages"]) >= 2)
    # Copy an existing comic image into a temporary gallery only; never publish it.
    gallery = site / "gallery/characters/01-harry-potter"
    gallery.mkdir(parents=True, exist_ok=True)
    fixture = gallery / ("Gallery test (référence #1 & 100%)." + Path(first["pages"][0]).suffix.lstrip("."))
    shutil.copy(site / first["pages"][0], fixture)
    subprocess.run([sys.executable, str(ROOT / "scripts/generate_catalogue.py"), "--root", str(site)], check=True)
    updated = json.loads((site / "catalogue.json").read_text())
    entry = next(c for c in updated["gallery"] if c["id"] == "characters-01-harry-potter")
    fixture_page = entry["pages"].index(fixture.relative_to(site).as_posix()) + 1
    server = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "--bind", "127.0.0.1", "--directory", str(site)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            url = "http://127.0.0.1:8765/"
            page.goto(url + "#chronicles")
            page.locator(".chapter-grid").wait_for()
            assert page.locator(".chapter").count() == len(original["chapters"])
            page.goto(url + "#reader?id=" + first["id"])
            page.locator("#stage img").wait_for()
            page.locator("#stage img").evaluate("(img) => img.decode()")
            page.locator("#next").click()
            expect(page.locator("#count")).to_contain_text("2 /")
            page.goto(url + "#characters")
            page.locator(".gallery-section").first.wait_for()
            assert page.locator(".gallery-section .chapter").count() == len(original["gallery"])
            page.get_by_role("link", name="Creatures", exact=True).click()
            expect(page.locator(".gallery-section")).to_have_count(1)
            page.goto(url + "#gallery-reader?id=characters-01-harry-potter&page=" + str(fixture_page))
            page.locator("#stage img").wait_for()
            page.locator("#stage img").evaluate("(img) => img.decode()")
            assert page.locator("h1").inner_text() == "Harry Potter"
            assert page.locator("#stage img").evaluate("(img) => decodeURIComponent(new URL(img.src).pathname).split('/').pop()") == fixture.name
            assert page.evaluate("JSON.parse(localStorage.getItem('malfoid:last')).id") == first["id"]
            page.goto(url + "#reader?id=" + first["id"])
            page.locator("#stage img").wait_for()
            expect(page.locator("#count")).to_contain_text("2 /")
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(url + "#characters")
            page.locator(".gallery-section").first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("Browser smoke tests passed.")
