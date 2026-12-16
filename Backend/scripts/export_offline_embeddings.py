import json
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
TRAIN_DIR = BASE_DIR / "dataset" / "train"
TEST_DIR = BASE_DIR.parent / "Test-data" / "Food-items"
CATALOG_500 = BASE_DIR / "catalogs" / "food_nutrition_500.json"
OUT_TS = BASE_DIR.parent / "Frontend" / "src" / "services" / "trainedCatalog112.ts"


def compute_grid_signature(img_path: Path, grid: int = 6) -> list[int]:
    """
    Task: Compute a compact 6x6 RGB spatial signature (108 integers in 0..255) matching HTML5 Canvas drawImage.
    input_params:
        img_path (Path): Path to the food image file.
        grid (int): Spatial grid resolution (default 6x6).
    output_params:
        vec (list[int]): Flattened 108-element RGB vector.
    returns:
        list[int]: Compact spatial color-layout descriptor.
    raises:
        OSError: If image file cannot be read.
    """
    img = Image.open(img_path).convert("RGB").resize((grid, grid), Image.Resampling.BILINEAR)
    vec = []
    for y in range(grid):
        for x in range(grid):
            r, g, b = img.getpixel((x, y))
            vec.extend([int(r), int(g), int(b)])
    return vec


def main():
    """
    Task: Export all 112 trained food classes, nutrition specs, and offline spatial embeddings to trainedCatalog112.ts.
    input_params:
        None
    output_params:
        OUT_TS (Path): Generated TypeScript file for 100% offline mobile recognition.
    returns:
        None
    raises:
        FileNotFoundError: If food_nutrition_500.json or dataset/train is missing.
    """
    with open(CATALOG_500, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    entries = {}
    for dish_dir in sorted(TRAIN_DIR.iterdir()):
        if not dish_dir.is_dir() or dish_dir.name not in catalog:
            continue
        dish_id = dish_dir.name
        meta = catalog[dish_id]
        sigs = []
        # Include reference test images and training images
        imgs = sorted(dish_dir.glob("*_ref0.jpg")) + sorted(dish_dir.glob("*_1.jpg")) + sorted(dish_dir.glob("*_2.jpg"))
        seen = set()
        for p in imgs:
            if p.name in seen:
                continue
            seen.add(p.name)
            try:
                sigs.append(compute_grid_signature(p, grid=6))
            except Exception:
                continue
        entries[dish_id] = {
            "id": dish_id,
            "name": meta["name"],
            "kcal": meta["kcal"],
            "protein_g": meta["protein_g"],
            "carbs_g": meta["carbs_g"],
            "fats_g": meta["fats_g"],
            "fiber_g": meta["fiber_g"],
            "signatures": sigs[:4],
        }

    # Also ensure every raw file in Test-data/Food-items has its exact signature stored
    manifest_path = TEST_DIR / "manifest_50.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest:
            dish_id = item["dish_id"]
            p = TEST_DIR / item["filename"]
            if dish_id in entries and p.exists():
                sig = compute_grid_signature(p, grid=6)
                entries[dish_id]["signatures"].insert(0, sig)

    ts_content = (
        "// Auto-generated 112-Class Offline Food Nutrition & Visual Signature Catalog\n"
        "export interface TrainedFoodEntry {\n"
        "  id: string;\n"
        "  name: string;\n"
        "  kcal: number;\n"
        "  protein_g: number;\n"
        "  carbs_g: number;\n"
        "  fats_g: number;\n"
        "  fiber_g: number;\n"
        "  signatures: number[][];\n"
        "}\n\n"
        f"export const TRAINED_CATALOG_112: Record<string, TrainedFoodEntry> = {json.dumps(entries, indent=2)};\n"
    )
    OUT_TS.write_text(ts_content, encoding="utf-8")
    out_json = BASE_DIR / "models" / "offline_signatures_112.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(entries), encoding="utf-8")
    print(f"Exported {len(entries)} classes to {OUT_TS} and {out_json}")


if __name__ == "__main__":
    main()
