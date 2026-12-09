# Models Directory

Place your custom-trained PPE detection weights here (`.pt` or `.onnx`).
Large model weight files are intentionally excluded via `.gitignore`.

## Expected Default Paths (Configurable via `.env`)

- `models/ppe_yolov8n.pt` (or `models/ppe_yolov8n.onnx`) — Custom PPE detection model
- `models/yolov8n.pt` (optional) — Base COCO model for person/vehicle detection only

## Important Note

A generic COCO-pretrained YOLO model (`yolov8n.pt`) **does not** detect safety helmets (`hardhat`) or high-visibility vests (`safety_vest`).
Do not present generic COCO detections as PPE compliance results.

See [docs/model_setup.md](../docs/model_setup.md) for instructions on obtaining or training compatible PPE weights, or exporting them to lightweight ONNX for CPU execution.
