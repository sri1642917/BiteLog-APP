import json
from pathlib import Path
import onnx
import torch
from torchvision import models

BASE_DIR = Path(__file__).resolve().parent.parent
CKPT_PATH = BASE_DIR / "models" / "food_classifier_112.pt"
FRONTEND_MODELS = BASE_DIR.parent / "Frontend" / "public" / "models"


def export_single_file_onnx():
    """
    Task: Export food_classifier_112.pt as a single self-contained ONNX file (no external .onnx.data split) for onnxruntime-web.
    input_params:
        None
    output_params:
        onnx_path (Path): Self-contained food_classifier.onnx path.
    returns:
        Path: Path to exported single-file ONNX model.
    raises:
        FileNotFoundError: If food_classifier_112.pt is missing.
    """
    data = torch.load(CKPT_PATH, map_location="cpu")
    classes = data["classes"]
    in_dim = data["state_dict"]["classifier.3.weight"].shape[1]
    model = models.mobilenet_v3_large(weights=None) if in_dim == 1280 else models.mobilenet_v3_small(weights=None)
    model.classifier[3] = torch.nn.Linear(model.classifier[3].in_features, len(classes))
    model.load_state_dict(data["state_dict"])
    model.eval()

    FRONTEND_MODELS.mkdir(parents=True, exist_ok=True)
    onnx_path = FRONTEND_MODELS / "food_classifier.onnx"
    data_path = FRONTEND_MODELS / "food_classifier.onnx.data"
    if data_path.exists():
        data_path.unlink()

    dummy = torch.randn(1, 3, 224, 224)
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

    # Merge any external tensor data directly into the single .onnx protobuf
    loaded = onnx.load(str(onnx_path), load_external_data=True)
    onnx.save_model(loaded, str(onnx_path), save_as_external_data=False)
    if data_path.exists():
        data_path.unlink()

    class_map = {str(i): c for i, c in enumerate(classes)}
    (FRONTEND_MODELS / "class_map.json").write_text(json.dumps(class_map, indent=2), encoding="utf-8")
    size_mb = round(onnx_path.stat().st_size / (1024 * 1024), 2)
    print(f"Exported single self-contained ONNX ({size_mb} MB, {len(classes)} classes) -> {onnx_path}")
    return onnx_path


if __name__ == "__main__":
    export_single_file_onnx()
