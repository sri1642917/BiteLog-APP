import argparse
import json
import random
from pathlib import Path
from PIL import Image
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms

BASE_DIR = Path(__file__).resolve().parent.parent
TRAIN_DIR = BASE_DIR / "dataset" / "train"
REAL_TRAIN_DIR = BASE_DIR / "dataset" / "real_train"
MISMATCH_DIR = BASE_DIR / "dataset" / "mismatches"
FRESH_DIR = BASE_DIR.parent / "Test-data" / "Food-items" / "fresh_100_internet"
CATALOG_100_PATH = BASE_DIR / "catalogs" / "food_nutrition_100.json"
BACKEND_MODELS_DIR = BASE_DIR / "models"
FRONTEND_MODELS_DIR = BASE_DIR.parent / "Frontend" / "public" / "models"


class RealFoodDataset(Dataset):
    def __init__(self, samples: list[tuple[Path, int]], transform=None):
        """
        Task: Dataset wrapper for real (non-duplicated) food images and integer class labels.
        input_params:
            samples (list[tuple[Path, int]]): List of (image_path, class_index).
            transform (callable, optional): Torchvision transform pipeline.
        output_params:
            None
        returns:
            None
        raises:
            None
        """
        self.samples = samples
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        p, label = self.samples[idx]
        img = Image.open(p).convert("RGB")
        if self.transform:
            img = self.transform(img)
        return img, label


def collect_real_samples() -> tuple[list[str], list[tuple[Path, int]], list[tuple[Path, int]]]:
    """
    Task: Collect real distinct images per class (excluding synthetic aug copies) and split 80/20 train/val.
    input_params:
        None
    output_params:
        classes (list[str]): Sorted class IDs.
        train_samples (list[tuple[Path, int]]): Training image/label pairs.
        val_samples (list[tuple[Path, int]]): Unseen validation image/label pairs.
    returns:
        tuple: (classes, train_samples, val_samples)
    raises:
        FileNotFoundError: If catalogs/food_nutrition_100.json does not exist.
    """
    cat100 = json.loads(CATALOG_100_PATH.read_text(encoding="utf-8"))
    classes = sorted(cat100.keys())
    cls_to_idx = {c: i for i, c in enumerate(classes)}

    train_samples = []
    val_samples = []
    rng = random.Random(42)

    for c in classes:
        d_dir = REAL_TRAIN_DIR / c if (REAL_TRAIN_DIR / c).exists() and list((REAL_TRAIN_DIR / c).glob("*.jpg")) else (TRAIN_DIR / c)
        real_imgs = []
        if d_dir.exists():
            for p in sorted(d_dir.glob("*.jpg")):
                if any(tag in p.name for tag in ("_aug5k_", "_aug15k_", "_aug30k_", "_aug20k_")):
                    continue
                real_imgs.append(p)
        # Also include fresh internet images if present
        fresh_matches = sorted(FRESH_DIR.glob(f"*_{c}.jpg")) if FRESH_DIR.exists() else []
        real_imgs.extend(fresh_matches)

        # Hard-Negative Mining: include quarantined failed predictions (3x weight in train)
        mismatch_imgs = sorted((MISMATCH_DIR / c).glob("*.jpg")) if (MISMATCH_DIR / c).exists() else []

        rng.shuffle(real_imgs)
        if len(real_imgs) >= 4:
            split = max(1, int(len(real_imgs) * 0.8))
            for p in real_imgs[:split]:
                train_samples.append((p, cls_to_idx[c]))
            for p in real_imgs[split:]:
                val_samples.append((p, cls_to_idx[c]))
        else:
            for p in real_imgs:
                train_samples.append((p, cls_to_idx[c]))

        for p in mismatch_imgs:
            for _ in range(3):
                train_samples.append((p, cls_to_idx[c]))

    return classes, train_samples, val_samples


def main():
    """
    Task: Train MobileNetV3-Small on real multi-photo split with strong augmentation and export ONNX + PyTorch weights.
    input_params:
        None
    output_params:
        None
    returns:
        None
    raises:
        RuntimeError: If no training samples are found.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--backbone", default="mobilenet_v3_large", choices=["mobilenet_v3_small", "mobilenet_v3_large"])
    parser.add_argument("--epochs", type=int, default=20)
    args = parser.parse_args()

    classes, train_samples, val_samples = collect_real_samples()
    print(f"Real Multi-Photo Split ({args.backbone}): {len(classes)} classes | {len(train_samples)} train | {len(val_samples)} val")

    tfm_train = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.7, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    tfm_val = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    train_loader = DataLoader(RealFoodDataset(train_samples, tfm_train), batch_size=32, shuffle=True)
    val_loader = DataLoader(RealFoodDataset(val_samples, tfm_val), batch_size=32, shuffle=False)

    if args.backbone == "mobilenet_v3_large":
        model = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.DEFAULT)
    else:
        model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(classes))

    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    optimizer = optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=1e-3)
    epochs = args.epochs
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-5)

    best_val = 0.0
    best_state = None
    for epoch in range(1, epochs + 1):
        model.train()
        tr_correct, tr_total, tr_loss = 0, 0, 0.0
        for imgs, labels in train_loader:
            optimizer.zero_grad()
            out = model(imgs)
            loss = criterion(out, labels)
            loss.backward()
            optimizer.step()
            tr_loss += loss.item() * imgs.size(0)
            tr_correct += (out.argmax(1) == labels).sum().item()
            tr_total += labels.size(0)
        scheduler.step()

        model.eval()
        va_correct, va_total = 0, 0
        with torch.no_grad():
            for imgs, labels in val_loader:
                out = model(imgs)
                va_correct += (out.argmax(1) == labels).sum().item()
                va_total += labels.size(0)
        tr_acc = 100.0 * tr_correct / max(tr_total, 1)
        va_acc = 100.0 * va_correct / max(va_total, 1)
        if va_acc >= best_val:
            best_val = va_acc
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        print(f"Epoch [{epoch}/{epochs}] - Loss: {tr_loss/max(tr_total,1):.4f} - Train Acc: {tr_acc:.2f}% - Val Acc: {va_acc:.2f}%")

    if best_state is not None:
        model.load_state_dict(best_state)

    BACKEND_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    FRONTEND_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    ckpt_path = BACKEND_MODELS_DIR / "food_classifier_112.pt"
    torch.save({"state_dict": model.state_dict(), "classes": classes}, ckpt_path)

    class_map = {str(i): c for i, c in enumerate(classes)}
    (BACKEND_MODELS_DIR / "class_map.json").write_text(json.dumps(class_map, indent=2), encoding="utf-8")
    (FRONTEND_MODELS_DIR / "class_map.json").write_text(json.dumps(class_map, indent=2), encoding="utf-8")

    model.eval()
    dummy = torch.randn(1, 3, 224, 224)
    onnx_path = FRONTEND_MODELS_DIR / "food_classifier.onnx"
    torch.onnx.export(
        model,
        dummy,
        str(onnx_path),
        export_params=True,
        opset_version=18,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
    )
    print(f"Exported generalized model (Best Val Acc: {best_val:.2f}%) -> {ckpt_path} & {onnx_path}")


if __name__ == "__main__":
    main()
