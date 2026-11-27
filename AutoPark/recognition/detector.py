
from pathlib import Path
import cv2
from ultralytics import YOLO


class PlateDetector:
    def __init__(self, model_path="models/license_plate.pt"):
        """
        Charge un modèle YOLO entraîné spécialement
        pour détecter les plaques d'immatriculation.
        """

        self.model_path = Path(model_path)
        if not self.model_path.is_absolute():
            self.model_path = Path(__file__).resolve().parents[1] / self.model_path

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Modèle YOLO introuvable : {self.model_path}\n"
                "Place ton modèle de détection dans le dossier models."
            )

        self.model = YOLO(str(self.model_path))

    def detect(self, image, confidence=0.40):
        """
        Détecte les plaques et retourne leurs images recadrées.
        """

        if image is None:
            raise ValueError("Image invalide.")

        results = self.model.predict(
            source=image,
            conf=confidence,
            verbose=False
        )

        detected_plates = []

        for result in results:
            if result.boxes is None:
                continue

            height, width = image.shape[:2]

            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                x1 = max(0, int(x1))
                y1 = max(0, int(y1))
                x2 = min(width, int(x2))
                y2 = min(height, int(y2))

                if x2 <= x1 or y2 <= y1:
                    continue

                plate_image = image[y1:y2, x1:x2].copy()

                detected_plates.append({
                    "image": plate_image,
                    "bbox": (x1, y1, x2, y2),
                    "confidence": float(box.conf[0].cpu())
                })

        return detected_plates

    def detect_from_file(self, image_path, confidence=0.40):
        image = cv2.imread(str(image_path))

        if image is None:
            raise FileNotFoundError(
                f"Impossible de charger l'image : {image_path}"
            )

        return image, self.detect(image, confidence)
