import os
import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
import config
from gesture.classifier import GestureClassifier
from utils.logger import logger

MODEL_URL = "https://storage.googleapis.com/mediapipe-assets/hand_landmarker.task"
MODEL_FILE_NAME = "hand_landmarker.task"


class GestureDetector:
    """
    Integrates MediaPipe Tasks Hand Landmarker to capture, analyze, and draw skeletal overlays
    on real-time webcam frames. Falls back gracefully if the task model cannot be downloaded.
    """

    class _LandmarkWrapper:
        def __init__(self, landmarks):
            self.landmark = landmarks

    def __init__(self):
        self.enabled = False
        self.landmarker = None
        self.last_timestamp_ms = 0
        self.hand_connections = []
        self.classifier = GestureClassifier()

        try:
            self.model_path = self._ensure_model_asset()
            if self.model_path is None:
                raise RuntimeError("MediaPipe hand landmarker model asset unavailable")

            self.hand_connections = mp.tasks.vision.hand_landmarker.HandLandmarksConnections.HAND_CONNECTIONS
            self.base_options = mp.tasks.BaseOptions(model_asset_path=str(self.model_path))
            self.running_mode = mp.tasks.vision.RunningMode.VIDEO
            self.landmarker = mp.tasks.vision.hand_landmarker.HandLandmarker.create_from_options(
                mp.tasks.vision.hand_landmarker.HandLandmarkerOptions(
                    base_options=self.base_options,
                    running_mode=self.running_mode,
                    num_hands=1,
                    min_hand_detection_confidence=0.6,
                    min_hand_presence_confidence=0.6,
                    min_tracking_confidence=0.6,
                )
            )
            self.enabled = True
            logger.info("MediaPipe Hand Landmarker initialized successfully.")
        except Exception as exc:
            logger.error(f"Gesture detection disabled: {exc}")
            self.enabled = False

    def _ensure_model_asset(self) -> Path | None:
        project_root = Path(__file__).resolve().parents[2]
        models_dir = project_root / "models"
        models_dir.mkdir(parents=True, exist_ok=True)

        model_path = models_dir / MODEL_FILE_NAME
        if model_path.exists():
            return model_path

        try:
            logger.info(f"Downloading MediaPipe hand landmarker model to: {model_path}")
            urllib.request.urlretrieve(MODEL_URL, model_path)
            logger.info("MediaPipe hand landmarker model downloaded successfully.")
            return model_path
        except Exception as exc:
            logger.error(f"Failed to download MediaPipe hand landmarker model: {exc}")
            if model_path.exists():
                model_path.unlink(missing_ok=True)
            return None

    def _draw_landmarks(self, frame, landmarks):
        height, width, _ = frame.shape

        for connection in self.hand_connections:
            start = landmarks[connection.start]
            end = landmarks[connection.end]
            start_pt = (
                int(min(max(start.x * width, 0), width - 1)),
                int(min(max(start.y * height, 0), height - 1)),
            )
            end_pt = (
                int(min(max(end.x * width, 0), width - 1)),
                int(min(max(end.y * height, 0), height - 1)),
            )
            cv2.line(frame, start_pt, end_pt, (240, 240, 240), 2, cv2.LINE_AA)

        for lm in landmarks:
            point = (
                int(min(max(lm.x * width, 0), width - 1)),
                int(min(max(lm.y * height, 0), height - 1)),
            )
            cv2.circle(frame, point, 4, (212, 245, 0), -1, cv2.LINE_AA)

    def _classify_hand_landmarks(self, landmarks, width, height):
        try:
            return self.classifier.classify(self._LandmarkWrapper(landmarks), width, height)
        except Exception as exc:
            logger.error(f"Error in gesture classification: {exc}")
            return "None"

    def process_frame(self, frame):
        """
        Processes a single BGR OpenCV frame.
        Draws overlays and classifies hand gesture using MediaPipe Tasks.
        Returns: (annotated_frame, gesture_name)
        """
        if frame is None:
            return None, "None"

        if not self.enabled:
            return frame, "None"

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(mp.ImageFormat.SRGB, rgb_frame)

        timestamp_ms = int(time.time() * 1000)
        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1
        self.last_timestamp_ms = timestamp_ms

        results = self.landmarker.detect_for_video(mp_image, timestamp_ms)
        gesture_name = "None"

        if results.hand_landmarks:
            for hand_landmarks in results.hand_landmarks:
                self._draw_landmarks(frame, hand_landmarks)
                gesture_name = self._classify_hand_landmarks(hand_landmarks, frame.shape[1], frame.shape[0])

        return frame, gesture_name

    def close(self):
        """Releases MediaPipe resources."""
        if self.landmarker:
            try:
                self.landmarker.close()
            except Exception as exc:
                logger.error(f"Error closing MediaPipe Hand Landmarker: {exc}")
        logger.info("Gesture detector shut down.")
