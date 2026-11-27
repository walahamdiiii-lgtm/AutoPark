"""Orchestration de la détection YOLO et de la lecture OCR des plaques."""

from recognition.detector import PlateDetector
from recognition.plate_reader import PlateReader


class ANPRSystem:
    """ANPR : détection YOLO suivie de la lecture de plaque par OCR."""

    def __init__(self):
        print("Chargement du système ANPR...")
        self.detector = PlateDetector()
        self.reader = PlateReader()
        print("Système ANPR prêt.")

    def process_image(self, image):
        detections = self.detector.detect(image)
        results = []

        for detection in detections:
            plate_image = detection["image"]
            ocr_result = self.reader.read_plate(plate_image)

            results.append({
                "plate": ocr_result["plate"],
                "success": ocr_result["success"],
                "ocr_confidence": ocr_result["confidence"],
                "detection_confidence": detection["confidence"],
                "bbox": detection["bbox"],
                "plate_image": plate_image,
            })

        return results
