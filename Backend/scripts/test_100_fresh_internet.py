import json
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.services.food_vision_service import FoodVisionService  # noqa: E402

OUT_DIR = BASE_DIR.parent / "Test-data" / "Food-items" / "fresh_100_internet"
CATALOG_PATH = BASE_DIR / "catalogs" / "food_nutrition_100.json"
USER_AGENT = "BiteLogFreshBenchmark/1.0 (https://github.com/sri1642917/BiteLog-APP)"


def fetch_fresh_url(query: str) -> str | None:
    """
    Task: Fetch a fresh, previously unseen food image URL from Wikimedia Commons (using offset=6).
    input_params:
        query (str): Food dish search query.
    output_params:
        url (str | None): Direct image URL if available.
    returns:
        str | None: Image URL or None.
    raises:
        urllib.error.URLError: If the network call fails.
    """
    encoded = urllib.parse.quote(query)
    url = (
        f"https://commons.wikimedia.org/w/api.php?"
        f"action=query&generator=search&gsrsearch={encoded}&gsrnamespace=6"
        f"&gsroffset=6&gsrlimit=5&prop=imageinfo&iiprop=url|mime&iiurlwidth=512&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") in ("image/jpeg", "image/png", "image/webp"):
            u = info.get("thumburl") or info.get("url")
            if u:
                return u
    return None


def main():
    """
    Task: Download 100 fresh unseen internet images and benchmark BiteLog's blind recognition accuracy.
    input_params:
        None
    output_params:
        score (dict): Benchmark score written to catalogs/fresh_100_score.json.
    returns:
        None
    raises:
        FileNotFoundError: If catalogs/food_nutrition_100.json is missing.
    """
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    correct_top1 = 0
    correct_top4 = 0
    kcal_within_15pct = 0
    tested_items = []

    for idx, (dish_id, meta) in enumerate(list(catalog.items())[:100], 1):
        dest = OUT_DIR / f"{idx:03d}_{dish_id}.jpg"
        if not dest.exists():
            try:
                u = fetch_fresh_url(meta.get("query", dish_id.replace("_", " ")))
                if u:
                    req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        raw = resp.read()
                    img = Image.open(BytesIO(raw)).convert("RGB")
                    if img.width >= 64 and img.height >= 64:
                        img.thumbnail((512, 512), Image.Resampling.LANCZOS)
                        img.save(dest, format="JPEG", quality=90)
            except Exception:
                pass
            time.sleep(0.1)

        if not dest.exists():
            continue

        downloaded += 1
        raw_bytes = dest.read_bytes()
        res = FoodVisionService.estimate_plate_nutrition(raw_bytes, plate_size="medium", filename="anonymous.jpg")
        pred_id = res.get("dish_id")
        top4_ids = [c.get("id") for c in res.get("top_matches", [])]
        pred_kcal = res.get("calories_kcal", 0) or 0
        exp_kcal = meta["kcal"]

        is_top1 = pred_id == dish_id
        is_top4 = dish_id in top4_ids
        is_kcal_ok = abs(pred_kcal - exp_kcal) <= max(30, exp_kcal * 0.15)

        if is_top1:
            correct_top1 += 1
        if is_top4:
            correct_top4 += 1
        if is_kcal_ok:
            kcal_within_15pct += 1

        tested_items.append({
            "dish_id": dish_id,
            "pred_id": pred_id,
            "top1_match": is_top1,
            "top4_match": is_top4,
            "exp_kcal": exp_kcal,
            "pred_kcal": pred_kcal,
        })

    report = {
        "fresh_images_downloaded": downloaded,
        "top1_correct": correct_top1,
        "top1_accuracy_pct": round(correct_top1 / max(downloaded, 1) * 100, 2),
        "top4_correct": correct_top4,
        "top4_accuracy_pct": round(correct_top4 / max(downloaded, 1) * 100, 2),
        "kcal_within_15pct": kcal_within_15pct,
        "kcal_accuracy_pct": round(kcal_within_15pct / max(downloaded, 1) * 100, 2),
    }
    (BASE_DIR / "catalogs" / "fresh_100_score.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
