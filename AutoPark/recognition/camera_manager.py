"""Ouverture et lecture d'une camera OpenCV."""

import cv2


class CameraManager:
    """Gere la capture d'images depuis un index de camera."""

    def __init__(self, camera_index):
        self.camera_index = camera_index
        self.capture = cv2.VideoCapture(camera_index)
        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            raise RuntimeError(
                f"Impossible d'ouvrir la caméra d'index {camera_index}."
            )

    def read_frame(self):
        if self.capture is None or not self.capture.isOpened():
            raise RuntimeError("La caméra n'est pas ouverte.")

        success, frame = self.capture.read()
        if not success or frame is None:
            raise RuntimeError("Impossible de lire une image de la caméra.")
        return frame

    def release(self):
        if self.capture is not None:
            self.capture.release()
            self.capture = None
