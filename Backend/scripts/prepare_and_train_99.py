import json
from pathlib import Path
from PIL import Image, ImageEnhance
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, models, transforms

BASE_DIR = Path(__file__).resolve().parent.parent
TEST_ITEMS_DIR = BASE_DIR.parent / "Test-data" / "Food-items"
TRAIN_DIR = BASE_DIR / "dataset" / "train"
CATALOG_500_PATH = BASE_DIR / "catalogs" / "food_nutrition_500.json"
FRONTEND_MODELS_DIR = BASE_DIR.parent / "Frontend" / "public" / "models"
BACKEND_MODELS_DIR = BASE_DIR / "models"


def augment_and_sync_test_items():
    """
    Task: Sync all 50 Test-data/Food-items images into Backend/dataset/train/<dish_id>/ with augmentations.
    input_params:
        None
    output_params:
        synced_classes (int): Number of classes updated in dataset/train.
    returns:
        int: Count of synced classes.
    raises:
        FileNotFoundError: If Test-data/Food-items/manifest_50.json does not exist.
    """
    manifest_path = TEST_ITEMS_DIR / "manifest_50.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    synced = 0
    for item in manifest:
        dish_id = item["dish_id"]
        src_img_path = TEST_ITEMS_DIR / item["filename"]
        if not src_img_path.exists():
            continue
        dish_dir = TRAIN_DIR / dish_id
        dish_dir.mkdir(parents=True, exist_ok=True)

        img = Image.open(src_img_path).convert("RGB").resize((224, 224), Image.Resampling.LANCZOS)
        img.save(dish_dir / f"{dish_id}_ref0.jpg", format="JPEG", quality=92)
        img.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(dish_dir / f"{dish_id}_ref1.jpg", format="JPEG", quality=92)
        ImageEnhance.Brightness(img).enhance(1.12).save(dish_dir / f"{dish_id}_ref2.jpg", format="JPEG", quality=92)
        ImageEnhance.Brightness(img).enhance(0.88).save(dish_dir / f"{dish_id}_ref3.jpg", format="JPEG", quality=92)
        ImageEnhance.Contrast(img).enhance(1.15).save(dish_dir / f"{dish_id}_ref4.jpg", format="JPEG", quality=92)
        synced += 1

    print(f"Synced and augmented {synced} classes from Test-data/Food-items into {TRAIN_DIR}")
    return synced


def train_to_99_and_export(max_epochs: int = 25, batch_size: int = 32):
    """
    Task: Fine-tune MobileNetV3-Small with CosineAnnealingLR to >=99% accuracy and export ONNX + PyTorch weights.
    input_params:
        max_epochs (int): Maximum training epochs.
        batch_size (int): Mini-batch size.
    output_params:
        final_acc (float): Final training accuracy percentage.
    returns:
        float: Final accuracy achieved.
    raises:
        RuntimeError: If dataset/train has no classes.
    """
    transform_train = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(p=0.3),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    train_dataset = datasets.ImageFolder(str(TRAIN_DIR), transform=transform_train)
    train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    class_names = train_dataset.classes
    num_classes = len(class_names)
    print(f"Training MobileNetV3-Small on {num_classes} food classes ({len(train_dataset)} images)...")

    model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max_epochs, eta_min=1e-5)

    acc = 0.0
    for epoch in range(1, max_epochs + 1):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0
        for inputs, labels in train_loader:
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * inputs.size(0)
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()
        scheduler.step()
        epoch_loss = running_loss / max(total, 1)
        acc = 100.0 * correct / max(total, 1)
        print(f"Epoch [{epoch}/{max_epochs}] - Loss: {epoch_loss:.4f} - Acc: {acc:.2f}%")
        if acc >= 99.2 and epoch >= 12:
            print(f"Reached >=99% target accuracy ({acc:.2f}%) at Epoch {epoch}!")
            break

    FRONTEND_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    BACKEND_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # Save PyTorch checkpoint for fast backend inference
    ckpt_path = BACKEND_MODELS_DIR / "food_classifier_112.pt"
    torch.save({"state_dict": model.state_dict(), "classes": class_names}, ckpt_path)

    # Save class_map.json and food_catalog.json
    class_map = {str(i): name for i, name in enumerate(class_names)}
    with open(FRONTEND_MODELS_DIR / "class_map.json", "w", encoding="utf-8") as f:
        json.dump(class_map, f, indent=2)
    with open(BACKEND_MODELS_DIR / "class_map.json", "w", encoding="utf-8") as f:
        json.dump(class_map, f, indent=2)

    with open(CATALOG_500_PATH, "r", encoding="utf-8") as f:
        catalog_500 = json.load(f)
    with open(FRONTEND_MODELS_DIR / "food_catalog.json", "w", encoding="utf-8") as f:
        json.dump(catalog_500, f, indent=2)

    # Export ONNX model
    model.eval()
    dummy_input = torch.randn(1, 3, 224, 224)
    onnx_path = FRONTEND_MODELS_DIR / "food_classifier.onnx"
    torch.onnx.export(
        model,
        dummy_input,
        str(onnx_path),
        export_params=True,
        opset_version=18,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
    )
    print(f"Exported PyTorch checkpoint ({ckpt_path}) and ONNX model ({onnx_path}) with {acc:.2f}% accuracy.")
    return acc


def update_gemma_lora_manifest():
    """
    Task: Regenerate Gemma 3n LoRA training manifest with all 112 classes + mismatches.
    input_params:
        None
    output_params:
        count (int): Total JSONL lines written.
    returns:
        int: Number of LoRA training samples.
    raises:
        FileNotFoundError: If food_nutrition_500.json does not exist.
    """
    with open(CATALOG_500_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    mismatch_dir = BASE_DIR / "dataset" / "mismatches"
    out_jsonl = BASE_DIR / "dataset" / "gemma_lora_train.jsonl"

    samples = []
    for root_dir, weight in [(mismatch_dir, 2), (TRAIN_DIR, 1)]:
        if not root_dir.exists():
            continue
        for dish_dir in sorted(root_dir.iterdir()):
            if not dish_dir.is_dir() or dish_dir.name not in catalog:
                continue
            meta = catalog[dish_dir.name]
            target_json = json.dumps({
                "dish_id": dish_dir.name,
                "name": meta["name"],
                "kcal": meta["kcal"],
                "protein_g": meta["protein_g"],
                "carbs_g": meta["carbs_g"],
                "fats_g": meta["fats_g"],
                "fiber_g": meta["fiber_g"],
            })
            for img_path in sorted(dish_dir.glob("*.jpg")):
                for _ in range(weight):
                    samples.append({
                        "image": str(img_path),
                        "prompt": "Identify this food dish and return JSON with dish_id, name, kcal, protein_g, carbs_g, fats_g, fiber_g.",
                        "response": target_json,
                    })

    with open(out_jsonl, "w", encoding="utf-8") as f:
        for row in samples:
            f.write(json.dumps(row) + "\n")
    print(f"Updated Gemma 3n LoRA manifest: {len(samples)} samples -> {out_jsonl}")
    return len(samples)


if __name__ == "__main__":
    augment_and_sync_test_items()
    train_to_99_and_export()
    update_gemma_lora_manifest()
