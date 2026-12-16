import json
import os
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

_BASE = Path(__file__).resolve().parent.parent
DATASET_DIR = _BASE / "dataset" / "train"
CATALOG_PATH = _BASE / "catalogs" / "food_nutrition_100.json"
IMAGES_PER_CLASS = 5
USER_AGENT = "BiteLogDatasetCollector/1.0 (https://github.com/sri1642917/BiteLog-APP)"


def fetch_wikimedia_images(query: str, limit: int = 8):
    """
    Task: Search Wikimedia Commons for food image URLs matching a dish query.
    input_params:
        query (str): Search term for the food item.
        limit (int): Maximum number of image results to fetch.
    output_params:
        urls (list[str]): List of direct image/thumbnail URLs.
    returns:
        list[str]: Filtered list of JPEG/PNG/WebP image URLs.
    raises:
        urllib.error.URLError: If the Wikimedia API request fails.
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
        mime = info.get("mime", "")
        if mime in ("image/jpeg", "image/png", "image/webp"):
            thumb = info.get("thumburl") or info.get("url")
            if thumb:
                urls.append(thumb)
    return urls


def download_and_validate(url: str, out_path: Path) -> bool:
    """
    Task: Download an image URL, validate dimensions, resize to 224x224, and save as JPEG.
    input_params:
        url (str): Source image URL.
        out_path (Path): Destination file path for the processed JPEG.
    output_params:
        saved (bool): Whether the image passed validation and was saved.
    returns:
        bool: True if saved successfully, False if image is too small.
    raises:
        Exception: If network download or PIL image decoding fails.
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read()
    img = Image.open(BytesIO(raw)).convert("RGB")
    if img.width < 64 or img.height < 64:
        return False
    img = img.resize((224, 224), Image.Resampling.LANCZOS)
    img.save(out_path, format="JPEG", quality=90)
    return True


def main():
    """
    Task: Populate Backend/dataset/train/<dish_id>/ with images for all 100 food classes.
    input_params:
        None
    output_params:
        None
    returns:
        None
    raises:
        FileNotFoundError: If food_nutrition_100.json does not exist.
    """
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    total_downloaded = 0
    classes_ready = 0

    for idx, (dish_id, meta) in enumerate(catalog.items(), 1):
        dish_dir = DATASET_DIR / dish_id
        dish_dir.mkdir(parents=True, exist_ok=True)
        existing = list(dish_dir.glob("*.jpg"))
        if len(existing) >= IMAGES_PER_CLASS:
            classes_ready += 1
            total_downloaded += len(existing)
            continue

        query = meta.get("query", dish_id.replace("_", " "))
        try:
            urls = fetch_wikimedia_images(query, limit=IMAGES_PER_CLASS + 4)
        except Exception as e:
            print(f"[{idx}/100] {dish_id}: search failed ({e})")
            urls = []

        saved = len(existing)
        for j, u in enumerate(urls):
            if saved >= IMAGES_PER_CLASS:
                break
            out_file = dish_dir / f"{dish_id}_{saved + 1}.jpg"
            try:
                if download_and_validate(u, out_file):
                    saved += 1
            except Exception:
                continue
            time.sleep(0.15)

        if saved > 0:
            classes_ready += 1
        total_downloaded += saved
        print(f"[{idx}/100] {dish_id}: {saved} images")

    print(f"DONE: {classes_ready}/100 classes populated, {total_downloaded} total images.")


if __name__ == "__main__":
    main()

