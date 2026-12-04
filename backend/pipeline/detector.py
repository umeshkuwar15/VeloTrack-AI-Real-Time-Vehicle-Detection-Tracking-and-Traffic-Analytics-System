from ultralytics import YOLO

from config import DETECTION_CONF, DETECTION_IMGSZ, VEHICLE_CLASS_IDS, YOLO_MODEL


class VehicleDetector:
    """CPU YOLO primary detector (not DeepStream / nvinfer)."""

    def __init__(self):
        weights = str(YOLO_MODEL) if YOLO_MODEL.exists() else "yolov8n.pt"
        self.model = YOLO(weights)
        self.class_ids = list(VEHICLE_CLASS_IDS.keys())

    def detect(self, frame):
        results = self.model.predict(
            frame,
            conf=DETECTION_CONF,
            imgsz=DETECTION_IMGSZ,
            classes=self.class_ids,
            device="cpu",
            verbose=False,
        )
        detections = []
        if not results:
            return detections
        boxes = results[0].boxes
        if boxes is None:
            return detections
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            cls_id = int(box.cls[0])
            detections.append(
                {
                    "bbox": [int(x1), int(y1), int(x2), int(y2)],
                    "score": float(box.conf[0]),
                    "vehicle_type": VEHICLE_CLASS_IDS.get(cls_id, "vehicle"),
                }
            )
        return detections
