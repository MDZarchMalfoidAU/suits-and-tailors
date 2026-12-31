"""Build the catalogue from numbered artwork folders."""
import argparse
import json
import re
from pathlib import Path

EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif"}
CATEGORIES = ("characters", "creatures")

def numbered(name):
    m = re.fullmatch(r"([0-9]+)-([a-z0-9]+(?:-[a-z0-9]+)*)", name)
    if not m or int(m[1]) < 1:
        raise ValueError(f"Invalid numbered folder: {name}")
    return int(m[1]), m[2]

def visible(path):
    if not path.exists():
        return []
    if not path.is_dir() or path.is_symlink():
        raise ValueError(f"Expected real directory: {path}")
    return [p for p in path.iterdir() if not p.name.startswith(".")]

def ordered(root, prefix, known):
    folders = set(known)
    for p in visible(root / prefix):
        if not p.is_dir() or p.is_symlink():
            raise ValueError(f"Unexpected entry: {p}")
        folders.add(p.name)
    seen = {}
    for folder in folders:
        n, _ = numbered(folder)
        if n in seen:
            raise ValueError(f"Duplicate folder number: {seen[n]} and {folder}")
        seen[n] = folder
    return [seen[n] for n in sorted(seen)]

def images(root, prefix):
    found = {}
    for p in visible(root / prefix):
        if p.is_symlink() or not p.is_file() or p.suffix.lower() not in EXTS or not re.fullmatch(r"[0-9]+", p.stem):
            raise ValueError(f"Use numbered PNG/JPG/JPEG/WebP/AVIF/GIF files: {p}")
        n = int(p.stem)
        if n < 1 or n in found:
            raise ValueError(f"Invalid or duplicate page number: {p}")
        if p.stat().st_size == 0:
            raise ValueError(f"Empty image: {p}")
        found[n] = p.relative_to(root).as_posix()
    return [found[n] for n in sorted(found)]

def gallery_images(root, prefix, allow_subdirs=False):
    """Accept original gallery filenames; sort naturally and consistently."""
    found = []
    for p in visible(root / prefix):
        if allow_subdirs and p.is_dir() and not p.is_symlink():
            continue
        if p.is_symlink() or not p.is_file():
            raise ValueError(f"Unexpected gallery entry: {p}")
        if p.suffix.lower() not in EXTS:
            continue
        if "\\" in p.name or any(ord(ch) < 32 or ord(ch) == 127 for ch in p.name):
            raise ValueError(f"Unsupported control character or backslash in filename: {p}")
        if p.stat().st_size == 0:
            raise ValueError(f"Empty image: {p}")
        found.append(p)
    def key(p):
        parts = re.split(r"([0-9]+)", p.name.casefold())
        return ([int(part) if i % 2 else part for i, part in enumerate(parts)], p.name)
    return [p.relative_to(root).as_posix() for p in sorted(found, key=key)]


def discussion_links(entry):
    """Accept direct Reddit discussion and share URLs in the designated subreddits."""
    raw = entry.get("discussion", {})
    if not isinstance(raw, dict):
        raise ValueError("Invalid discussion metadata")
    result = {}
    for key, subreddit in (("community", "mAIfoid"), ("original", "HarryPotterAIArt")):
        if key not in raw:
            continue
        url = raw[key]
        pattern = rf"https://www\.reddit\.com/r/{subreddit}/(?:comments/[a-z0-9]+(?:/[a-z0-9_-]+)?|s/[a-z0-9]+)/?"
        if not isinstance(url, str) or not re.fullmatch(pattern, url, re.IGNORECASE):
            raise ValueError(f"Invalid Reddit discussion URL: {key}")
        result[key] = url
    if set(raw) - set(result):
        raise ValueError("Unknown discussion metadata key")
    return result


def build_group(root, prefix, known, group, value, id_prefix):
    result = []
    for folder in ordered(root, prefix, known):
        entry = known.get(folder, {})
        pages = (gallery_images if group == "category" else images)(root, f"{prefix}/{folder}")
        result.append({"id": entry.get("id", f"{id_prefix}-{folder}"), group: value,
                       "title": entry.get("title", numbered(folder)[1].replace("-", " ").title()),
                       "summary": entry.get("summary", ""), "pages": pages,
                       "cover": pages[0] if pages else ""})
        if group == "book":
            result[-1]["discussion"] = discussion_links(entry)
    return result

def validate_groups(root, prefix, allowed):
    for p in visible(root / prefix):
        if p.name not in allowed or not p.is_dir() or p.is_symlink():
            raise ValueError(f"Unknown collection: {p}")

def generate(root):
    meta = json.loads((root / "metadata.json").read_text(encoding="utf-8"))
    books = meta["books"]
    numbers = [b["number"] for b in books]
    if len(numbers) != len(set(numbers)):
        raise ValueError("Duplicate book number")
    validate_groups(root, "comics", {f"book-{n:02d}" for n in numbers})
    validate_groups(root, "gallery", CATEGORIES)
    def registered(entries, key, allowed):
        result = {v: {} for v in allowed}
        for e in entries:
            v, folder = e[key], e["folder"]
            if v not in result or folder in result[v]:
                raise ValueError(f"Duplicate or unknown metadata entry: {e}")
            result[v][folder] = e
        return result
    known = registered(meta["chapters"], "book", numbers)
    known_gallery = registered(meta["gallery"], "category", CATEGORIES)
    chapters, gallery = [], []
    for n in numbers:
        chapters += build_group(root, f"comics/book-{n:02d}", known[n], "book", n, f"book-{n:02d}")
    for cat in CATEGORIES:
        gallery += build_group(root, f"gallery/{cat}", known_gallery[cat], "category", cat, cat)
    for entries in (chapters, gallery):
        if len({c["id"] for c in entries}) != len(entries):
            raise ValueError("Duplicate entry ID")
    return dict(books=books, chapters=chapters, gallery=gallery)

SPOILER_CATEGORIES = ("chapter-drafts", "imagined-panels", "what-ifs", "character-concepts", "deleted-scenes", "omakes")
def spoiler_scripts(root, path):
    result = []
    order_file = path / ".script-order.json"
    order = json.loads(order_file.read_text(encoding="utf-8")) if order_file.is_file() else []
    if not isinstance(order, list) or any(not isinstance(name, str) for name in order) or len(set(order)) != len(order):
        raise ValueError(f"Expected a list of distinct script filenames: {order_file}")
    rank = {name: i for i, name in enumerate(order)}
    for p in sorted(visible(path), key=lambda p: (rank.get(p.name, len(rank)), p.name.casefold(), p.name)):
        if p.suffix.lower() != ".txt" or not p.is_file():
            continue
        if p.is_symlink() or "\\" in p.name or any(ord(ch) < 32 or ord(ch) == 127 for ch in p.name):
            raise ValueError(f"Invalid spoiler script path: {p}")
        if not p.read_text(encoding="utf-8").strip():
            raise ValueError(f"Empty spoiler script: {p}")
        result.append({"title": p.stem.replace("-", " ").replace("_", " "), "path": p.relative_to(root).as_posix()})
    return result

def generate_spoilers(root):
    base = root / "spoilers"
    result = []
    for n in (4, 5, 6, 7):
        book = base / f"book-{n:02d}"
        categories = []
        for cat in SPOILER_CATEGORIES:
            path = book / cat
            if not path.is_dir():
                continue
            pages = gallery_images(root, path.relative_to(root).as_posix(), allow_subdirs=True)
            groups = []
            for folder in sorted(visible(path), key=lambda p: (p.name.casefold(), p.name)):
                if not folder.is_dir():
                    continue
                if folder.is_symlink():
                    raise ValueError(f"Unexpected spoiler folder: {folder}")
                if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", folder.name):
                    raise ValueError(f"Use lowercase hyphenated spoiler folder names: {folder}")
                group_pages = gallery_images(root, folder.relative_to(root).as_posix())
                title = {"septumsempra-november-test-draft": "Septumsempra - November Test Draft", "under-the-mistletoe": "Under the mistletoe"}.get(folder.name, folder.name.replace("-", " ").title())
                item = {"id": folder.name, "title": title, "pages": group_pages}
                scripts = spoiler_scripts(root, folder)
                if scripts:
                    item["scripts"] = scripts
                groups.append(item)
            scripts = spoiler_scripts(root, path)
            if pages or groups or scripts or cat == "imagined-panels":
                item = {"id": cat, "pages": pages, "groups": groups}
                if scripts:
                    item["scripts"] = scripts
                categories.append(item)
        if categories:
            result.append({"number": n, "categories": categories})
    return {"books": result}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    data = generate(args.root)
    (args.root / "catalogue.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    spoiler_data = generate_spoilers(args.root)
    (args.root / "spoilers").mkdir(exist_ok=True)
    (args.root / "spoilers/catalogue.json").write_text(json.dumps(spoiler_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(data['chapters'])} episodes, {sum(len(c['pages']) for c in data['chapters'])} comic pages; "
          f"{len(data['gallery'])} gallery entries, {sum(len(c['pages']) for c in data['gallery'])} sheets.")
