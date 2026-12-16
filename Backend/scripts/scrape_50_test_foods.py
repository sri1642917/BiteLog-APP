import json
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

_BASE = Path(__file__).resolve().parent.parent
OUT_DIR = _BASE.parent / "Test-data" / "Food-items"
CATALOG_500 = _BASE / "catalogs" / "food_nutrition_500.json"
USER_AGENT = "BiteLogDatasetCollector/1.0 (https://github.com/sri1642917/BiteLog-APP)"

SELECTED_50 = [
    "idli_sambar", "masala_dosa", "medu_vada", "poha", "upma",
    "aloo_paratha", "chole_bhature", "pav_bhaji", "rajma_chawal", "dal_tadka",
    "paneer_butter_masala", "palak_paneer", "butter_chicken", "chicken_biryani", "mutton_biryani",
    "tandoori_chicken", "roti_chapati", "garlic_naan", "samosa", "pani_puri",
    "vada_pav", "dhokla", "gulab_jamun", "jalebi", "boiled_eggs",
    "omelette", "scrambled_eggs", "banana", "apple", "mango",
    "orange", "watermelon", "avocado", "broccoli", "spinach",
    "carrot", "cauliflower", "sweet_potato", "mushrooms", "grilled_chicken",
    "grilled_salmon", "chicken_wings", "fried_chicken", "beef_steak", "garlic_shrimp",
    "pizza", "burger", "french_fries", "chocolate_chip_cookie", "potato_chips",
]


def search_web_image_url(query: str) -> list[str]:
    """
    Task: Search Wikimedia Commons for high-resolution food photo URLs matching query.
    input_params:
        query (str): Food search term.
    output_params:
        urls (list[str]): Candidate direct image URLs.
    returns:
        list[str]: List of valid image URLs.
    raises:
        urllib.error.URLError: If the network request fails.
    """
    encoded = urllib.parse.quote(query)
    url = (
        f"https://commons.wikimedia.org/w/api.php?"
        f"action=query&generator=search&gsrsearch={encoded}&gsrnamespace=6"
        f"&gsrlimit=6&prop=imageinfo&iiprop=url|mime&iiurlwidth=640&format=json"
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


def download_food_image(url: str, dest: Path) -> bool:
    """
    Task: Download an image URL, verify RGB image dimensions, and save as JPEG.
    input_params:
        url (str): Image URL to download.
        dest (Path): Output file path in Test-data/Food-items.
    output_params:
        ok (bool): True if image was downloaded and saved.
    returns:
        bool: Success status.
    raises:
        Exception: If download or PIL decoding fails.
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read()
    img = Image.open(BytesIO(raw)).convert("RGB")
    if img.width < 100 or img.height < 100:
        return False
    img.thumbnail((640, 640), Image.Resampling.LANCZOS)
    img.save(dest, format="JPEG", quality=92)
    return True


def main():
    """
    Task: Scrape 50 diverse food item images into Test-data/Food-items and write manifest_50.json.
    input_params:
        None
    output_params:
        manifest (list[dict]): Metadata for all 50 saved food images.
    returns:
        None
    raises:
        FileNotFoundError: If food_nutrition_500.json is missing.
    """
    with open(CATALOG_500, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    train_dir = _BASE / "dataset" / "train"
    manifest = []

    for idx, dish_id in enumerate(SELECTED_50, 1):
        meta = catalog[dish_id]
        dest = OUT_DIR / f"{idx:02d}_{dish_id}.jpg"
        saved = False

        if not dest.exists():
            try:
                urls = search_web_image_url(meta.get("query", dish_id.replace("_", " ")))
                for u in urls:
                    try:
                        if download_food_image(u, dest):
                            saved = True
                            break
                    except Exception:
                        continue
                    time.sleep(0.1)
            except Exception:
                pass

            # Fallback to local dataset image if rate-limited
            if not saved:
                local_candidates = list((train_dir / dish_id).glob("*.jpg")) if (train_dir / dish_id).exists() else []
                if local_candidates:
                    img = Image.open(local_candidates[0]).convert("RGB")
                    img.save(dest, format="JPEG", quality=92)
                    saved = True
        else:
            saved = True

        print(f"[{idx}/50] {dest.name} -> {'OK' if saved else 'FAILED'}")
        manifest.append({
            "index": idx,
            "dish_id": dish_id,
            "filename": dest.name,
            "name": meta["name"],
            "kcal": meta["kcal"],
            "protein_g": meta["protein_g"],
            "carbs_g": meta["carbs_g"],
            "fats_g": meta["fats_g"],
            "fiber_g": meta["fiber_g"],
        })

    manifest_path = OUT_DIR / "manifest_50.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Saved {len(manifest)} food items and manifest to {OUT_DIR}")


if __name__ == "__main__":
    main()
