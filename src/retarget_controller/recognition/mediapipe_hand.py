from __future__ import annotations

from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.features.hand_topology import HAND_TOPOLOGY
from retarget_controller.recognition.landmarks import LandmarkGraphObservation
from retarget_controller.recognition.model_assets import ensure_hand_landmarker_model
from retarget_controller.sources.opencv_camera import ImageFrame


class MediaPipeHandRecognizer:
    def __init__(
        self,
        model_path: Path | None = None,
        minimum_detection_confidence: float = 0.5,
        minimum_presence_confidence: float = 0.5,
        minimum_tracking_confidence: float = 0.5,
    ) -> None:
        resolved_model = ensure_hand_landmarker_model(model_path)
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(resolved_model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=minimum_detection_confidence,
            min_hand_presence_confidence=minimum_presence_confidence,
            min_tracking_confidence=minimum_tracking_confidence,
        )
        self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = -1

    def recognize(
        self, sample: Sample[ImageFrame]
    ) -> Sample[LandmarkGraphObservation] | None:
        rgb = cv2.cvtColor(sample.value.image_bgr, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        timestamp_ms = max(sample.timestamp_ns // 1_000_000, self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.hand_landmarks:
            return None

        landmarks = result.hand_landmarks[0]
        points = np.asarray(
            [[float(item.x), float(item.y), float(item.z)] for item in landmarks],
            dtype=np.float64,
        )
        confidence = np.ones(len(landmarks), dtype=np.float64)
        entity_id = "hand:0"
        if result.handedness and result.handedness[0]:
            category = result.handedness[0][0]
            entity_id = f"hand:{category.category_name.lower()}"
            confidence.fill(float(category.score))

        return Sample(
            timestamp_ns=sample.timestamp_ns,
            sequence=sample.sequence,
            value=LandmarkGraphObservation(
                topology=HAND_TOPOLOGY,
                points=points,
                confidence=confidence,
                coordinate_space="normalized_image",
                entity_id=entity_id,
            ),
        )

    def close(self) -> None:
        self._landmarker.close()

