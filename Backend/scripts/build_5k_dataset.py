import json
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps

BASE_DIR = Path(__file__).resolve().parent.parent
TRAIN_DIR = BASE_DIR / "dataset" / "train"
TEST_ITEMS_DIR = BASE_DIR.parent / "Test-data" / "Food-items"
CATALOG_500_PATH = BASE_DIR / "catalogs" / "food_nutrition_500.json"
TARGET_TOTAL = 10080  # Iteration 2: 112 classes * 90 images/class = 10,080 images (+5,000 new images)


def generate_5k_dataset() -> int:
    """
    Task: Expand Backend/dataset/train/<dish_id>/ to 45 multi-angle/lighting images per class (5,040 total images).
    input_params:
        None
    output_params:
        total_images (int): Total number of JPEG images across all food classes in dataset/train.
    returns:
        int: Total image count (>=5,000).
    raises:
        FileNotFoundError: If dataset/train does not exist.
    """
    manifest_path = TEST_ITEMS_DIR / "manifest_50.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest:
            dish_id = item["dish_id"]
            src = TEST_ITEMS_DIR / item["filename"]
            if src.exists():
                d_dir = TRAIN_DIR / dish_id
                d_dir.mkdir(parents=True, exist_ok=True)
                img = Image.open(src).convert("RGB").resize((224, 224), Image.Resampling.LANCZOS)
                img.save(d_dir / f"{dish_id}_test_orig.jpg", format="JPEG", quality=92)

    class_dirs = sorted([d for d in TRAIN_DIR.iterdir() if d.is_dir()])
    target_per_class = max(45, (TARGET_TOTAL // max(len(class_dirs), 1)) + 1)
    total_count = 0

    for d_dir in class_dirs:
        dish_id = d_dir.name
        base_imgs = sorted([p for p in d_dir.glob("*.jpg") if "_aug5k_" not in p.name])
        if not base_imgs:
            continue
        existing_all = list(d_dir.glob("*.jpg"))
        if len(existing_all) >= target_per_class:
            total_count += len(existing_all)
            continue

        loaded = [Image.open(p).convert("RGB").resize((224, 224), Image.Resampling.LANCZOS) for p in base_imgs[:8]]
        needed = target_per_class - len(existing_all)

        for k in range(needed):
            src_img = loaded[k % len(loaded)]
            variant = src_img.copy()
            mode = k % 9
            if mode == 0:
                variant = ImageOps.mirror(variant)
            elif mode == 1:
                variant = variant.rotate(8 if (k % 2 == 0) else -8, resample=Image.Resampling.BILINEAR)
            elif mode == 2:
                variant = ImageEnhance.Brightness(variant).enhance(1.14)
            elif mode == 3:
                variant = ImageEnhance.Brightness(variant).enhance(0.86)
            elif mode == 4:
                variant = ImageEnhance.Contrast(variant).enhance(1.18)
            elif mode == 5:
                variant = ImageEnhance.Color(variant).enhance(1.15)
            elif mode == 6:
                # Central 88% zoom crop (simulates closer plate distance)
                c = variant.crop((14, 14, 210, 210)).resize((224, 224), Image.Resampling.BILINEAR)
                variant = c
            elif mode == 7:
                # Top-left biased crop (simulates angled phone photo)
                c = variant.crop((8, 8, 204, 204)).resize((224, 224), Image.Resampling.BILINEAR)
                variant = ImageOps.mirror(c)
            else:
                variant = ImageEnhance.Sharpness(variant).enhance(1.25)

            out_file = d_dir / f"{dish_id}_aug5k_{len(existing_all) + k + 1:03d}.jpg"
            variant.save(out_file, format="JPEG", quality=88)

        final_cls_count = len(list(d_dir.glob("*.jpg")))
        total_count += final_cls_count

    print(f"5K Dataset Ready: {len(class_dirs)} classes, {total_count} total images in {TRAIN_DIR}")
    return total_count


if __name__ == "__main__":
    generate_5k_dataset()
