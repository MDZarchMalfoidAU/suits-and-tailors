import json
import shutil
import tempfile
import unittest
from pathlib import Path
from generate_catalogue import generate, generate_spoilers

ROOT = Path(__file__).resolve().parents[1]

class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(ROOT / "metadata.json", self.root)

    def add(self, name, content=b"fixture"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def test_existing(self):
        data = generate(ROOT)
        baseline = json.loads((ROOT / "scripts/baseline.json").read_text())
        for old in baseline:
            new = next(c for c in data["chapters"] if c["id"] == old["id"])
            self.assertEqual(new["title"], old["title"])
            self.assertEqual(new["book"], old["book"])
        # Original paths are tested separately at migration time; future deletions are allowed.
        self.assertGreaterEqual(len(data["gallery"]), 30)
        for entry in data["chapters"] + data["gallery"]:
            for page in entry["pages"]:
                self.assertTrue((ROOT / page).is_file())

    def test_discover_sort_delete(self):
        a = self.add("comics/book-04/09-tempting-fate/010.webp")
        self.add("comics/book-04/09-tempting-fate/002.png")
        self.add("comics/book-04/10-new-chapter/001.jpg")
        self.add("gallery/characters/02-harry-potter/010.JPG")
        b = self.add("gallery/characters/02-harry-potter/002.webp")
        self.add("gallery/creatures/04-basilisk/001.png")
        self.add("gallery/characters/27-new-character/001.avif")
        data = generate(self.root)
        c = next(c for c in data["chapters"] if c["id"] == "tempting-fate")
        self.assertEqual(c["title"], "Tempting Fate")
        self.assertEqual([Path(p).name for p in c["pages"]], ["002.png", "010.webp"])
        self.assertEqual(next(c for c in data["chapters"] if c["id"] == "book-04-10-new-chapter")["title"], "New Chapter")
        self.assertEqual([Path(p).name for p in next(c for c in data["gallery"] if c["title"] == "Harry Potter")["pages"]], ["002.webp", "010.JPG"])
        self.assertGreaterEqual(len(data["gallery"]), 31)
        a.unlink()
        b.unlink()
        self.assertEqual(len(next(c for c in generate(self.root)["chapters"] if c["id"] == "tempting-fate")["pages"]), 1)
        self.assertEqual(len(next(c for c in generate(self.root)["gallery"] if c["title"] == "Harry Potter")["pages"]), 1)

    def test_discussions(self):
        meta_path = self.root / "metadata.json"
        meta = json.loads(meta_path.read_text())
        entry = next(c for c in meta["chapters"] if c["id"] == "girl-talk")
        entry["discussion"] = {
            "community": "https://www.reddit.com/r/mAIfoid/comments/abc123/chapter_title/",
            "original": "https://www.reddit.com/r/HarryPotterAIArt/s/DeF456AbCd",
        }
        meta_path.write_text(json.dumps(meta))
        data = generate(self.root)
        self.assertEqual(next(c for c in data["chapters"] if c["id"] == "girl-talk")["discussion"], entry["discussion"])
        self.assertTrue(all("discussion" not in g for g in data["gallery"]))
        self.add("comics/book-04/10-new-chapter/001.jpg")
        self.assertEqual(next(c for c in generate(self.root)["chapters"] if c["id"] == "book-04-10-new-chapter")["discussion"], {})
        entry["discussion"]["community"] = "https://example.com/r/mAIfoid/comments/abc123/"
        meta_path.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError, "Invalid Reddit discussion URL"):
            generate(self.root)

    def test_duplicate_page(self):
        self.add("comics/book-04/09-tempting-fate/001.png")
        self.add("comics/book-04/09-tempting-fate/1.jpg")
        with self.assertRaisesRegex(ValueError, "duplicate page"):
            generate(self.root)

    def test_duplicate_folder(self):
        self.add("comics/book-04/01-wrong-name/001.png")
        with self.assertRaisesRegex(ValueError, "Duplicate folder"):
            generate(self.root)

    def test_invalid_file(self):
        p = self.add("gallery/creatures/04-basilisk/001.png", b"")
        with self.assertRaisesRegex(ValueError, "Empty image"):
            generate(self.root)
        p.unlink()
        self.add("comics/book-04/09-tempting-fate/not-numbered.png")
        with self.assertRaisesRegex(ValueError, "numbered"):
            generate(self.root)

    def test_original_gallery_filenames(self):
        prefix = "gallery/characters/02-harry-potter/"
        names = ["Design 10.png", "Design 2.JPG", "Harry Potter (référence #1 & 100%).webp", "Design 2.png"]
        for name in names:
            self.add(prefix + name)
        self.add(prefix + "notes.txt")
        self.add("gallery/creatures/04-basilisk/Basilisk design final.jpeg")
        data = generate(self.root)
        self.assertEqual([Path(p).name for p in next(c for c in data["gallery"] if c["title"] == "Harry Potter")["pages"]], [names[1], names[3], names[0], names[2]])
        basilisk = next(c for c in data["gallery"] if c["title"] == "Basilisk")
        self.assertEqual(Path(basilisk["pages"][0]).name, "Basilisk design final.jpeg")

    def test_original_spoiler_filenames(self):
        prefix = "spoilers/book-07/imagined-panels/"
        names = ["Panel 10.png", "Panel 2.JPG", "Dracaena - Year 7.webp", "Panel 2.png"]
        for name in names:
            self.add(prefix + name)
        self.add(prefix + ".gitkeep", b"")
        self.add(prefix + "notes.txt")
        self.add("spoilers/book-06/deleted-scenes/Scene final.gif")
        data = generate_spoilers(self.root)
        self.assertEqual([b["number"] for b in data["books"]], [6, 7])
        pages = data["books"][1]["categories"][0]["pages"]
        self.assertEqual([Path(p).name for p in pages], [names[2], names[1], names[3], names[0]])
        self.assertEqual(data["books"][0]["categories"][0]["pages"], ["spoilers/book-06/deleted-scenes/Scene final.gif"])

    def test_spoiler_empty_image_rejected(self):
        self.add("spoilers/book-07/imagined-panels/Empty.png", b"")
        with self.assertRaisesRegex(ValueError, "Empty image"):
            generate_spoilers(self.root)

    def test_spoilers_do_not_relax_comic_numbering(self):
        self.add("spoilers/book-07/imagined-panels/Original name.png")
        self.add("comics/book-04/09-tempting-fate/Original name.png")
        self.assertEqual(len(generate_spoilers(self.root)["books"][0]["categories"][0]["pages"]), 1)
        with self.assertRaisesRegex(ValueError, "numbered"):
            generate(self.root)

    def test_spoiler_named_collections(self):
        prefix = "spoilers/book-06/imagined-panels/"
        self.add(prefix + "septumsempra-november-test-draft/.gitkeep", b"")
        self.add(prefix + "Standalone panel.png")
        self.add("spoilers/book-07/imagined-panels/Original name.webp")
        cat = generate_spoilers(self.root)["books"][0]["categories"][0]
        self.assertEqual(cat["groups"], [{"id": "septumsempra-november-test-draft", "title": "Septumsempra - November Test Draft", "pages": []}])
        self.assertEqual(cat["pages"], [prefix + "Standalone panel.png"])
        self.add(prefix + "septumsempra-november-test-draft/Panel 10.png")
        self.add(prefix + "septumsempra-november-test-draft/Panel 2.webp")
        cat = generate_spoilers(self.root)["books"][0]["categories"][0]
        self.assertEqual(cat["groups"][0]["pages"], [prefix + "septumsempra-november-test-draft/Panel 2.webp", prefix + "septumsempra-november-test-draft/Panel 10.png"])

    def test_empty_imagined_panels_visible_for_book_five(self):
        self.add("spoilers/book-05/imagined-panels/.gitkeep", b"")
        data = generate_spoilers(self.root)
        self.assertEqual(data["books"], [{"number": 5, "categories": [{"id": "imagined-panels", "pages": [], "groups": []}]}])

    def test_spoiler_script_chronology(self):
        prefix = "spoilers/book-07/chapter-drafts/"
        ordered = ["The Opportune Moment.txt", "After the Manor Rescue.txt", "Lost Voices.txt"]
        for name in reversed(ordered):
            self.add(prefix + name)
        self.add(prefix + "A future draft.txt")
        self.add(prefix + ".script-order.json", json.dumps(ordered).encode("utf-8"))
        self.add("spoilers/book-06/chapter-drafts/Z.txt")
        self.add("spoilers/book-06/chapter-drafts/A.txt")
        books = generate_spoilers(self.root)["books"]
        self.assertEqual([s["title"] for s in books[0]["categories"][0]["scripts"]], ["A", "Z"])
        scripts = books[1]["categories"][0]["scripts"]
        self.assertEqual([Path(s["path"]).name for s in scripts], ordered + ["A future draft.txt"])
        self.assertEqual([s["title"] for s in scripts], [Path(n).stem for n in ordered + ["A future draft.txt"]])

    def test_spoiler_scripts_discovered_separately(self):
        prefix = "spoilers/book-05/imagined-panels/under-the-mistletoe/"
        self.add(prefix + "Under the mistletoe.txt", "HARRY: Merry Christmas.\n".encode("utf-8"))
        self.add(prefix + "Panel 1.png")
        self.add("spoilers/book-05/chapter-drafts/Another script.txt", b"Draft")
        cats = generate_spoilers(self.root)["books"][0]["categories"]
        self.assertEqual(cats[0]["scripts"][0]["title"], "Another script")
        group = cats[1]["groups"][0]
        self.assertEqual(group["pages"], [prefix + "Panel 1.png"])
        self.assertEqual(group["scripts"], [{"title": "Under the mistletoe", "path": prefix + "Under the mistletoe.txt"}])
