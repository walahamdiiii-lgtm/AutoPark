# recognition_pipeline.py

import os
import re
import cv2
import easyocr
from ultralytics import YOLO


class SmartParkRecognition:

    def __init__(self):
        self.model_path = os.path.join(
            "models", "license_plate.pt"
        )

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"YOLO model not found: {self.model_path}"
            )

        print("Loading YOLO model...")
        self.model = YOLO(self.model_path)

        print("Loading EasyOCR...")
        self.reader = easyocr.Reader(["en"], gpu=False)

        print("SMARTPARK RECOGNITION READY")

    @staticmethod
    def normalize_plate(text):
        """Remove spaces and symbols from the OCR result."""
        text = text.upper()
        return re.sub(r"[^A-Z0-9]", "", text)

    def recognize(self, image, min_detection_confidence=0.25):
        """
        Detect license plates and read their text.
        Returns a list of detection dictionaries.
        """
        if image is None:
            raise ValueError("The input image is empty.")

        results = self.model.predict(
            source=image,
            imgsz=1280,
            conf=min_detection_confidence,
            verbose=False
        )

        detections = []

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:
                detection_confidence = float(box.conf[0])

                x1, y1, x2, y2 = map(
                    int, box.xyxy[0].tolist()
                )

                height, width = image.shape[:2]

                # Keep coordinates inside the image.
                x1 = max(0, min(x1, width - 1))
                x2 = max(0, min(x2, width))
                y1 = max(0, min(y1, height - 1))
                y2 = max(0, min(y2, height))

                plate_crop = image[y1:y2, x1:x2]

                if plate_crop.size == 0:
                    continue

                # Enlarge the plate crop to help OCR.
                plate_crop = cv2.resize(
                    plate_crop,
                    None,
                    fx=2,
                    fy=2,
                    interpolation=cv2.INTER_CUBIC
                )

                gray = cv2.cvtColor(
                    plate_crop, cv2.COLOR_BGR2GRAY
                )

                ocr_results = self.reader.readtext(
                    gray,
                    detail=1,
                    paragraph=False
                )

                text_parts = []
                ocr_confidences = []

                for item in ocr_results:
                    raw_text = item[1]
                    ocr_confidence = float(item[2])

                    cleaned = self.normalize_plate(raw_text)

                    if cleaned:
                        text_parts.append(cleaned)
                        ocr_confidences.append(ocr_confidence)

                plate_text = "".join(text_parts)

                average_ocr_confidence = (
                    sum(ocr_confidences) / len(ocr_confidences)
                    if ocr_confidences else 0.0
                )

                detections.append({
                    "plate_number": plate_text,
                    "detection_confidence": detection_confidence,
                    "ocr_confidence": average_ocr_confidence,
                    "box": (x1, y1, x2, y2)
                })

        return detections

    def recognize_file(self, image_path):
        image = cv2.imread(image_path)

        if image is None:
            raise FileNotFoundError(
                f"Cannot read image: {image_path}"
            )

        return self.recognize(image)