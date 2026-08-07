from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from retarget_controller.core.registry import ComponentRegistry
from retarget_controller.features.hand_topology import HAND_TOPOLOGY
from retarget_controller.features.landmark_geometry import LandmarkGeometryExtractor
from retarget_controller.processing.ema import SignalEma
from retarget_controller.recognition.mediapipe_hand import MediaPipeHandRecognizer
from retarget_controller.recognition.synthetic_hand import SyntheticHandRecognizer
from retarget_controller.sources.opencv_camera import OpenCVCameraSource
from retarget_controller.sources.synthetic import SyntheticImageSource
from retarget_controller.targets.mujoco_backend import MujocoTargetBackend
from retarget_controller.ui.composite import CompositeOpenCvUi


@dataclass(slots=True)
class BuiltComponents:
    source: Any
    recognizer: Any
    extractor: LandmarkGeometryExtractor
    signal_processors: list[Any]
    target: MujocoTargetBackend
    ui: CompositeOpenCvUi | None


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as config_file:
        loaded = yaml.safe_load(config_file)
    if not isinstance(loaded, dict):
        raise ValueError("configuration root must be an object")
    return loaded


def build_components(
    config: dict[str, Any],
    *,
    synthetic: bool,
    headless: bool,
    camera_override: int | None = None,
    model_override: Path | None = None,
) -> BuiltComponents:
    registry = ComponentRegistry()
    registry.register(
        "source",
        "opencv_camera",
        lambda item: OpenCVCameraSource(
            camera_index=(
                camera_override if camera_override is not None else int(item.get("camera_index", 0))
            ),
            width=int(item.get("width", 960)),
            height=int(item.get("height", 720)),
            mirror=bool(item.get("mirror", True)),
        ),
    )
    registry.register(
        "source",
        "synthetic",
        lambda item: SyntheticImageSource(
            width=int(item.get("width", 960)), height=int(item.get("height", 720))
        ),
    )
    registry.register(
        "recognizer",
        "mediapipe_hand",
        lambda item: MediaPipeHandRecognizer(
            model_path=model_override,
            minimum_detection_confidence=float(item.get("minimum_detection_confidence", 0.5)),
            minimum_presence_confidence=float(item.get("minimum_presence_confidence", 0.5)),
            minimum_tracking_confidence=float(item.get("minimum_tracking_confidence", 0.5)),
        ),
    )
    registry.register("recognizer", "synthetic_hand", lambda item: SyntheticHandRecognizer())
    registry.register(
        "signal_processor",
        "ema",
        lambda item: SignalEma(time_constant_ms=float(item.get("time_constant_ms", 80.0))),
    )
    registry.register(
        "target",
        "mujoco",
        lambda item: MujocoTargetBackend(
            model_resource=str(item.get("model_resource", "seven_joint_arm.xml")),
            render_width=int(item.get("render_width", 640)),
            render_height=int(item.get("render_height", 640)),
            render_enabled=not headless,
        ),
    )

    source_config = dict(config.get("source", {}))
    recognizer_config = dict(config.get("recognizer", {}))
    if synthetic:
        source_config["type"] = "synthetic"
        recognizer_config["type"] = "synthetic_hand"

    source = registry.create("source", source_config)
    recognizer = registry.create("recognizer", recognizer_config)
    target = registry.create("target", dict(config.get("target", {})))
    processor_configs = config.get("signal_processors", [])
    if not isinstance(processor_configs, list):
        raise ValueError("signal_processors must be a list")
    signal_processors = [
        registry.create("signal_processor", dict(item)) for item in processor_configs
    ]
    ui = None if headless else CompositeOpenCvUi()
    return BuiltComponents(
        source=source,
        recognizer=recognizer,
        extractor=LandmarkGeometryExtractor(HAND_TOPOLOGY),
        signal_processors=signal_processors,
        target=target,
        ui=ui,
    )
