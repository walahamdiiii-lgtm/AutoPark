
import re

def validate_plate(text, confidence):
    if not text:
        return False, "Aucune plaque détectée"

    # Nettoyage du texte
    plate = re.sub(r'[^A-Z0-9]', '', text.upper())

    # Confiance minimale
    if confidence < 70:
        return False, "Confiance OCR insuffisante"

    # Format tunisien simplifié :
    # Exemple : 123 تونس 4567
    # Le format exact doit être adapté
    # au type de plaque reconnu.

    if len(plate) < 5:
        return False, "Plaque trop courte"

    return True, plate

