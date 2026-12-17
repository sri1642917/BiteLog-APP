import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.services.food_vision_service import FoodVisionService  # noqa: E402

UNKNOWN_DIR = BASE_DIR.parent / "Test-data" / "Food-items" / "unknown_300"
MISMATCH_DIR = BASE_DIR / "dataset" / "mismatches"
CATALOG_100_PATH = BASE_DIR / "catalogs" / "food_nutrition_100.json"
REPORT_PATH = BASE_DIR / "catalogs" / "unknown_300_report.json"
USER_AGENT = "BiteLogUnknownBenchmark/1.0 (https://github.com/sri1642917/BiteLog-APP)"


def fetch_unknown_urls(query: str, limit: int = 4) -> list[str]:
    """
    Task: Fetch up to `limit` completely unseen food image URLs from Wikimedia Commons (offset=20).
    input_params:
        query (str): Food dish search term.
        limit (int): Maximum image results to request.
    output_params:
        urls (list[str]): Candidate image URLs.
    returns:
        list[str]: Filtered list of JPEG/PNG/WebP URLs.
    raises:
        urllib.error.URLError: If the network request fails.
    """
    encoded = urllib.parse.quote(query)
    url = (
        f"https://commons.wikimedia.org/w/api.php?"
        f"action=query&generator=search&gsrsearch={encoded}&gsrnamespace=6"
        f"&gsroffset=20&gsrlimit={limit + 3}&prop=imageinfo&iiprop=url|mime&iiurlwidth=512&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    urls = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") in ("image/jpeg", "image/png", "image/webp"):
            u = info.get("thumburl") or info.get("url")
            if u:
                urls.append(u)
    return urls[:limit]


def main():
    """
    Task: Download up to 300 unknown food plate images, benchmark BiteLog, and quarantine failed predictions.
    input_params:
        None
    output_params:
        report (dict): Accuracy metrics written to catalogs/unknown_300_report.json.
    returns:
        None
    raises:
        FileNotFoundError: If catalogs/food_nutrition_100.json is missing.
    """
    catalog = json.loads(CATALOG_100_PATH.read_text(encoding="utf-8"))
    UNKNOWN_DIR.mkdir(parents=True, exist_ok=True)
    MISMATCH_DIR.mkdir(parents=True, exist_ok=True)

    total = 0
    top1_ok = 0
    top4_ok = 0
    kcal_ok = 0
    failed_count = 0

    for idx, (dish_id, meta) in enumerate(catalog.items(), 1):
        dish_dir = UNKNOWN_DIR / dish_id
        dish_dir.mkdir(parents=True, exist_ok=True)
        existing = list(dish_dir.glob("*.jpg"))
        if len(existing) < 3:
            try:
                urls = fetch_unknown_urls(meta.get("query", dish_id.replace("_", " ")), limit=3)
                for j, u in enumerate(urls):
                    dest = dish_dir / f"unk_{idx:03d}_{j + 1}.jpg"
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
                    except Exception:
                        continue
                    time.sleep(0.05)
            except Exception:
                pass

        for p in sorted(dish_dir.glob("*.jpg")):
            total += 1
            res = FoodVisionService.estimate_plate_nutrition(p.read_bytes(), plate_size="medium", filename="anonymous.jpg")
            pred_id = res.get("dish_id")
            top4_ids = [c.get("id") for c in res.get("top_matches", [])]
            pred_kcal = res.get("calories_kcal", 0) or 0
            exp_kcal = meta["kcal"]

            is_top1 = pred_id == dish_id
            is_top4 = dish_id in top4_ids
            is_kcal = abs(pred_kcal - exp_kcal) <= max(30, exp_kcal * 0.15)

            if is_top1:
                top1_ok += 1
            else:
                failed_count += 1
                m_dir = MISMATCH_DIR / dish_id
                m_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, m_dir / p.name)
            if is_top4:
                top4_ok += 1
            if is_kcal:
                kcal_ok += 1

        if idx % 20 == 0 or idx == len(catalog):
            print(f"[{idx}/100] Tested {total} unknown images | Top-1: {top1_ok}/{total} ({round(top1_ok/max(total,1)*100, 1)}%)")

    report = {
        "unknown_images_tested": total,
        "top1_correct": top1_ok,
        "top1_accuracy_pct": round(top1_ok / max(total, 1) * 100, 2),
        "top4_correct": top4_ok,
        "top4_accuracy_pct": round(top4_ok / max(total, 1) * 100, 2),
        "kcal_within_15pct": kcal_ok,
        "kcal_accuracy_pct": round(kcal_ok / max(total, 1) * 100, 2),
        "failed_quarantined": failed_count,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
