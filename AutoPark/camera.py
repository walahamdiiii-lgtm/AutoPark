
import cv2
import os
from datetime import datetime
from pathlib import Path

from camera_config import (
    CAMERA_MODE,
    USB_CAMERA_INDEX,
    IP_CAMERA_URL,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    CAPTURE_FOLDER
)


class SmartParkCamera:

    def __init__(self):
        self.camera = None
        self.running = False

        self.capture_dir = Path(CAPTURE_FOLDER)
        self.capture_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def start(self):

        if self.running:
            return True

        if CAMERA_MODE == "usb":
            self.camera = cv2.VideoCapture(
                USB_CAMERA_INDEX,
                cv2.CAP_DSHOW
            )

        elif CAMERA_MODE == "ip":
            self.camera = cv2.VideoCapture(
                IP_CAMERA_URL
            )

        else:
            raise ValueError("Invalid camera mode")

        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            raise RuntimeError(
                "Cannot connect to camera"
            )

        self.camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            FRAME_WIDTH
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            FRAME_HEIGHT
        )

        self.running = True

        print("SMARTPARK CAMERA STARTED")

        return True

    def get_frame(self):

        if not self.running or self.camera is None:
            return None

        success, frame = self.camera.read()

        if not success:
            return None

        return frame

    def capture_image(self, frame=None):

        if frame is None:
            frame = self.get_frame()

        if frame is None:
            raise RuntimeError(
                "No camera image available"
            )

        filename = datetime.now().strftime(
            "vehicle_%Y%m%d_%H%M%S_%f.jpg"
        )

        path = self.capture_dir / filename

        if not cv2.imwrite(str(path), frame):
            raise RuntimeError("Image save failed")

        print("IMAGE SAVED:", path)

        return str(path)

    def stop(self):

        self.running = False

        if self.camera is not None:
            self.camera.release()
            self.camera = None

        print("SMARTPARK CAMERA STOPPED")

    def __del__(self):
        self.stop()

