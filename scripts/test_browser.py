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
    for name in ("comics", "gallery", "spoilers"):
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, site / name)
    subprocess.run([sys.executable, str(ROOT / "scripts/generate_catalogue.py"), "--root", str(site)], check=True)
    original = json.loads((site / "catalogue.json").read_text())
    first = next(c for c in original["chapters"] if len(c["pages"]) >= 2)
    # Use a temporary discussion fixture so reader tests do not depend on public Reddit availability.
    metadata_path = site / "metadata.json"
    metadata = json.loads(metadata_path.read_text())
    first_meta = next(c for c in metadata["chapters"] if c["id"] == first["id"])
    first_meta["discussion"] = {"community": "https://www.reddit.com/r/mAIfoid/comments/abc123/chapter_title/", "original": "https://www.reddit.com/r/HarryPotterAIArt/s/DeF456AbCd"}
    metadata_path.write_text(json.dumps(metadata))
    # Isolate temporary spoiler fixtures from real uploaded panels, never publish them.
    shutil.rmtree(site / "spoilers", ignore_errors=True)
    script_folder = site / "spoilers/book-05/imagined-panels/under-the-mistletoe"
    script_folder.mkdir(parents=True)
    script_text = "HARRY: Merry Christmas.\n\n<em>Literal stage direction</em>"
    (script_folder / "Under the mistletoe.txt").write_text(script_text, encoding="utf-8")
    nested = site / "spoilers/book-06/imagined-panels/septumsempra-november-test-draft"
    nested.mkdir(parents=True)
    shutil.copy(site / first["pages"][0], nested / ("Original panel" + Path(first["pages"][0]).suffix))
    spoiler = site / "spoilers/book-07/imagined-panels"
    spoiler.mkdir(parents=True, exist_ok=True)
    shutil.copy(site / first["pages"][0], spoiler / ("02" + Path(first["pages"][0]).suffix))
    shutil.copy(site / first["pages"][0], spoiler / ("01" + Path(first["pages"][0]).suffix))
    # Copy an existing comic image into a temporary gallery only; never publish it.
    gallery = site / "gallery/characters/02-harry-potter"
    gallery.mkdir(parents=True, exist_ok=True)
    fixture = gallery / ("Gallery test (référence #1 & 100%)." + Path(first["pages"][0]).suffix.lstrip("."))
    shutil.copy(site / first["pages"][0], fixture)
    subprocess.run([sys.executable, str(ROOT / "scripts/generate_catalogue.py"), "--root", str(site)], check=True)
    updated = json.loads((site / "catalogue.json").read_text())
    entry = next(c for c in updated["gallery"] if c["id"] == "characters-02-harry-potter")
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
            page.goto(url + "#gallery-reader?id=characters-02-harry-potter&page=" + str(fixture_page))
            page.locator("#stage img").wait_for()
            page.locator("#stage img").evaluate("(img) => img.decode()")
            assert page.locator("h1").inner_text() == "Harry Potter"
            assert page.locator("#stage img").evaluate("(img) => decodeURIComponent(new URL(img.src).pathname).split('/').pop()") == fixture.name
            assert page.evaluate("JSON.parse(localStorage.getItem('malfoid:last')).id") == first["id"]
            page.goto(url + "#reader?id=" + first["id"])
            page.locator("#stage img").wait_for()
            expect(page.locator("#count")).to_contain_text("2 /")
            page.locator("#mode").select_option("single")
            page.locator("#jump").select_option("1")
            expect(page.locator("#chapter-discussion")).to_be_hidden()
            page.locator("#jump").select_option(str(len(first["pages"])))
            expect(page.locator("#chapter-discussion")).to_be_visible()
            expect(page.locator("#chapter-discussion a")).to_have_count(2)
            expect(page.locator("#chapter-discussion a").first).to_have_attribute("href", first_meta["discussion"]["community"])
            expect(page.locator("#chapter-discussion a").last).to_have_attribute("href", first_meta["discussion"]["original"])
            page.locator("#mode").select_option("spread")
            page.locator("#jump").select_option(str(len(first["pages"]) - 1))
            expect(page.locator("#chapter-discussion")).to_be_visible()
            page.locator("#mode").select_option("scroll")
            expect(page.locator("#chapter-discussion")).to_be_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#mode").select_option("single")
            page.goto(url + "#gallery-reader?id=characters-02-harry-potter")
            page.locator("#stage img").first.wait_for()
            expect(page.locator("#chapter-discussion")).to_have_count(0)
            page.goto(url + "#characters")
            page.locator(".gallery-section").first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            # Hidden spoiler entrance: three quick taps on the existing footer name.
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(url + "#home")
            seal = page.locator("#footer-seal")
            seal.click()
            expect(page).to_have_url(url + "#home")
            seal.click()
            expect(page).to_have_url(url + "#home")
            seal.click()
            expect(page).to_have_url(url + "#door-394")
            expect(page.locator("h1")).to_have_text("The Room of Spoilers")
            expect(page.locator("#spoiler-warning")).to_be_visible()
            expect(page.locator("#spoiler-archive")).to_be_hidden()
            page.locator("#spoiler-accept").click()
            expect(page).to_have_url(url + "#room-of-spoilers")
            expect(page.locator("h1")).to_have_text("The Room of Spoilers")
            expect(page.locator("#spoiler-warning")).to_have_count(0)
            assert page.locator("#spoiler-archive").evaluate("(el) => el.clientWidth") > 760
            expect(page.locator("#spoiler-archive")).to_contain_text("Book VII")
            assert page.locator("#spoiler-archive img").count() == 0
            expect(page.locator("#spoiler-archive summary")).to_have_count(0)
            page.locator('#spoiler-archive a[href="#spoiler-book?book=7"]').click()
            expect(page).to_have_url(url + "#spoiler-book?book=7")
            expect(page.locator("h1")).to_have_text("Book VII Spoilers")
            expect(page.locator("#spoiler-archive img")).to_have_count(0)
            page.locator("#spoiler-archive summary").get_by_text("Imagined Panels (2)", exact=True).click()
            expect(page.locator("#spoiler-archive img")).to_have_count(2)
            assert "/01." in page.locator("#spoiler-archive img").first.get_attribute("src")
            page.get_by_role("link", name="Back to Room of Spoilers").first.click()
            expect(page).to_have_url(url + "#room-of-spoilers")
            page.locator('#spoiler-archive a[href="#spoiler-book?book=6"]').click()
            expect(page).to_have_url(url + "#spoiler-book?book=6")
            expect(page.locator("h1")).to_have_text("Book VI Spoilers")
            page.locator("#spoiler-archive summary").get_by_text("Imagined Panels (1)", exact=True).click()
            expect(page.locator("#spoiler-archive img")).to_have_count(0)
            page.locator("#spoiler-archive summary").get_by_text("Septumsempra - November Test Draft (1)", exact=True).click()
            expect(page.locator("#spoiler-archive img")).to_have_count(1)
            expect(page.locator("#spoiler-archive img").first).to_have_attribute("src", "spoilers/book-06/imagined-panels/septumsempra-november-test-draft/Original%20panel" + Path(first["pages"][0]).suffix)
            page.get_by_role("link", name="Back to Room of Spoilers").first.click()
            page.locator('#spoiler-archive a[href="#spoiler-book?book=5"]').click()
            expect(page).to_have_url(url + "#spoiler-book?book=5")
            expect(page.locator("h1")).to_have_text("Book V Spoilers")
            expect(page.locator("#spoiler-archive img")).to_have_count(0)
            page.locator("#spoiler-archive summary").get_by_text("Imagined Panels (0 · 1 script)", exact=True).click()
            page.locator("#spoiler-archive summary").get_by_text("Under the mistletoe (0 · 1 script)", exact=True).click()
            expect(page.locator(".spoiler-script-text")).to_have_count(0)
            page.locator("#spoiler-archive summary").get_by_text("Read script: Under the mistletoe", exact=True).click()
            expect(page.locator(".spoiler-script-text")).to_have_text(script_text)
            expect(page.locator(".spoiler-script-text em")).to_have_count(0)
            assert page.locator(".spoiler-script-text").text_content() == script_text
            page.reload()
            expect(page).to_have_url(url + "#door-394")
            expect(page.locator("#spoiler-warning")).to_be_visible()
            expect(page.locator("#spoiler-archive")).to_be_hidden()
            page.get_by_role("link", name="Turn back while you still can").click()
            expect(page).to_have_url(url + "#home")
            mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mobile.goto(url + "#home")
            mobile_seal = mobile.locator("#footer-seal")
            mobile_seal.tap()
            mobile_seal.tap()
            mobile_seal.tap()
            expect(mobile).to_have_url(url + "#door-394")
            expect(mobile.locator("#spoiler-warning")).to_be_visible()
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
            mobile.locator("#spoiler-accept").tap()
            expect(mobile).to_have_url(url + "#room-of-spoilers")
            expect(mobile.locator("#spoiler-archive")).to_contain_text("Book VII")
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
            mobile.locator('#spoiler-archive a[href="#spoiler-book?book=7"]').tap()
            expect(mobile).to_have_url(url + "#spoiler-book?book=7")
            expect(mobile.locator("h1")).to_have_text("Book VII Spoilers")
            expect(mobile.locator("#spoiler-archive summary").get_by_text("Imagined Panels (2)", exact=True)).to_be_visible()
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
            mobile.get_by_role("link", name="Back to Room of Spoilers").first.tap()
            expect(mobile).to_have_url(url + "#room-of-spoilers")
            mobile.get_by_role("link", name="Leave the room").tap()
            expect(mobile).to_have_url(url + "#home")
            mobile.goto(url + "#spoiler-book?book=7")
            expect(mobile).to_have_url(url + "#door-394")
            expect(mobile.locator("#spoiler-warning")).to_be_visible()
            mobile.close()
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("Browser smoke tests passed.")
