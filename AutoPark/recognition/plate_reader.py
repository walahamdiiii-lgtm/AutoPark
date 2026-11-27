
import re
import cv2
import easyocr
import numpy as np


class PlateReader:
    def __init__(self):
        print("Initialisation du moteur OCR...")

        # Les plaques tunisiennes utilisent principalement des chiffres
        # et des lettres latines.
        self.reader = easyocr.Reader(
            ['en'],
            gpu=False
        )

        print("Moteur OCR prêt.")

    def preprocess(self, image):
        """
        Améliore l'image avant la lecture OCR.
        image : image OpenCV en BGR.
        """

        if image is None:
            raise ValueError("Image invalide.")

        # Agrandir l'image pour faciliter la lecture
        height, width = image.shape[:2]

        if width < 600:
            scale = 600 / width
            image = cv2.resize(
                image,
                None,
                fx=scale,
                fy=scale,
                interpolation=cv2.INTER_CUBIC
            )

        # Conversion en niveaux de gris
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Réduction du bruit
        gray = cv2.bilateralFilter(gray, 11, 17, 17)

        # Amélioration du contraste
        gray = cv2.equalizeHist(gray)

        return gray

    def normalize_plate(self, text):
        """
        Nettoie le texte reconnu.
        """

        text = text.upper()
        text = re.sub(r'[^A-Z0-9]', '', text)

        return text

    def read_plate(self, image):
        """
        Lit une plaque déjà recadrée.
        Retourne le texte et le niveau de confiance.
        """

        processed = self.preprocess(image)

        results = self.reader.readtext(
            processed,
            detail=1,
            paragraph=False,
            allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        )

        if not results:
            return {
                "success": False,
                "plate": "",
                "confidence": 0.0,
                "message": "Aucun texte détecté."
            }

        # Trier les éléments de gauche à droite
        results.sort(key=lambda item: min(
            point[0] for point in item[0]
        ))

        detected_text = ""
        confidences = []

        for box, text, confidence in results:
            cleaned = self.normalize_plate(text)

            if cleaned:
                detected_text += cleaned
                confidences.append(float(confidence))

        if not detected_text:
            return {
                "success": False,
                "plate": "",
                "confidence": 0.0,
                "message": "Texte illisible."
            }

        average_confidence = (
            sum(confidences) / len(confidences)
            if confidences else 0.0
        )

        return {
            "success": True,
            "plate": detected_text,
            "confidence": round(average_confidence, 3),
            "message": "Lecture terminée."
        }

    def read_plate_from_file(self, image_path):
        """
        Charge une image depuis le disque et lit la plaque.
        """

        image = cv2.imread(image_path)

        if image is None:
            return {
                "success": False,
                "plate": "",
                "confidence": 0.0,
                "message": "Impossible de charger l'image."
            }

        return self.read_plate(image)
