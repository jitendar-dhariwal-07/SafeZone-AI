# Model Setup Guide (PPE Detection)

## Why Generic COCO Weights Are Not Enough

A standard COCO-pretrained YOLO model (`yolov8n.pt`) detects `person`, `car`, and `truck`, **not** industrial PPE classes such as `helmet`, `no_helmet`, `vest`, or `no_vest`. SafeZone AI will never misrepresent generic COCO detections as PPE compliance.

## Supported Model Formats

SafeZone AI supports two inference backends via `VISION_MODE` and `PPE_MODEL_PATH` in `.env`:

1. **ONNX Runtime (`VISION_MODE=onnx` or `auto`)** — Recommended for CPU-only laptops (lightweight, fast, works out of the box with `onnxruntime`).
2. **Ultralytics PyTorch (`VISION_MODE=yolo` or `auto`)** — Requires installing `ultralytics` and `torch` in `.venv`.

## Expected Class Labels

Your custom PPE model should map class IDs to:
- `0`: `helmet`
- `1`: `no_helmet`
- `2`: `vest`
- `3`: `no_vest`
- `4`: `person`
- `5`: `forklift` (optional, for Near-Miss Radar vehicle proximity)
- `6`: `machinery` (optional)

## How to Obtain or Export PPE Weights

1. Train or download an open-source PPE dataset (e.g., Roboflow Hardhat / Construction Safety PPE datasets) using YOLOv8n (`yolov8n.pt` base).
2. Export to ONNX for CPU execution:
   ```bash
   yolo export model=best.pt format=onnx imgsz=640 simplify=True
   ```
3. Place the exported file at `models/ppe_yolov8n.onnx` and set in `.env`:
   ```env
   VISION_MODE=onnx
   PPE_MODEL_PATH=./models/ppe_yolov8n.onnx
   ```
4. Restart the backend. The **Demo Mode** banner will automatically disappear once real model weights are loaded.
