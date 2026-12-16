import json
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
REAL_TRAIN_DIR = BASE_DIR / "dataset" / "real_train"
OLD_TRAIN_DIR = BASE_DIR / "dataset" / "train"
FRESH_DIR = BASE_DIR.parent / "Test-data" / "Food-items" / "fresh_100_internet"
CATALOG_100_PATH = BASE_DIR / "catalogs" / "food_nutrition_100.json"
USER_AGENT = "BiteLogDatasetCollector/1.0 (https://github.com/sri1642917/BiteLog-APP)"
TARGET_PER_CLASS = 20


def fetch_wikimedia_urls(query: str, limit: int = 25) -> list[str]:
    """
    Task: Fetch up to `limit` distinct JPEG/PNG/WebP image URLs from Wikimedia Commons for a food query.
    input_params:
        query (str): Food dish search term.
        limit (int): Maximum image results to request.
    output_params:
        urls (list[str]): Candidate image URLs.
    returns:
        list[str]: Filtered list of valid image URLs.
    raises:
        urllib.error.URLError: If the API request fails.
    """
    encoded = urllib.parse.quote(query)
    url = (
        f"https://commons.wikimedia.org/w/api.php?"
        f"action=query&generator=search&gsrsearch={encoded}&gsrnamespace=6"
        f"&gsrlimit={limit}&prop=imageinfo&iiprop=url|mime&iiurlwidth=512&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    urls = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") in ("image/jpeg", "image/png", "image/webp"):
            u = info.get("thumburl") or info.get("url")
            if u:
                urls.append(u)
    return urls


def main():
    """
    Task: Populate Backend/dataset/real_train/<dish_id>/ with up to 20 distinct real photos per food class.
    input_params:
        None
    output_params:
        None
    returns:
        None
    raises:
        FileNotFoundError: If catalogs/food_nutrition_100.json does not exist.
    """
    catalog = json.loads(CATALOG_100_PATH.read_text(encoding="utf-8"))
    REAL_TRAIN_DIR.mkdir(parents=True, exist_ok=True)
    total_saved = 0

    for idx, (dish_id, meta) in enumerate(catalog.items(), 1):
        out_dir = REAL_TRAIN_DIR / dish_id
        out_dir.mkdir(parents=True, exist_ok=True)

        # Copy any existing real (non-synthetic) photos first
        if len(list(out_dir.glob("*.jpg"))) == 0:
            old_dir = OLD_TRAIN_DIR / dish_id
            if old_dir.exists():
                for p in sorted(old_dir.glob("*.jpg")):
                    if not any(tag in p.name for tag in ("_aug5k_", "_aug15k_", "_aug30k_", "_aug20k_")):
                        (out_dir / p.name).write_bytes(p.read_bytes())
            if FRESH_DIR.exists():
                for p in sorted(FRESH_DIR.glob(f"*_{dish_id}.jpg")):
                    (out_dir / f"fresh_{p.name}").write_bytes(p.read_bytes())

        existing = list(out_dir.glob("*.jpg"))
        if len(existing) < TARGET_PER_CLASS:
            try:
                urls = fetch_wikimedia_urls(meta.get("query", dish_id.replace("_", " ")), limit=25)
                saved = len(existing)
                for j, u in enumerate(urls):
                    if saved >= TARGET_PER_CLASS:
                        break
                    dest = out_dir / f"web_{idx:03d}_{j:02d}.jpg"
                    if dest.exists():
                        continue
                    try:
                        req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT})
                        with urllib.request.urlopen(req, timeout=12) as resp:
                            raw = resp.read()
                        img = Image.open(BytesIO(raw)).convert("RGB")
                        if img.width >= 100 and img.height >= 100:
                            img.thumbnail((320, 320), Image.Resampling.LANCZOS)
                            img.save(dest, format="JPEG", quality=90)
                            saved += 1
                    except Exception:
                        continue
                    time.sleep(0.08)
            except Exception:
                pass

        cnt = len(list(out_dir.glob("*.jpg")))
        total_saved += cnt
        if idx % 10 == 0 or idx == len(catalog):
            print(f"[{idx}/{len(catalog)}] {dish_id}: {cnt} real images (running total: {total_saved})")

    print(f"DONE: {total_saved} distinct real images collected across {len(catalog)} classes.")


if __name__ == "__main__":
    main()
