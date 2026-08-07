from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from retarget_controller.runtime.builder import build_components, load_config
from retarget_controller.runtime.runner import LiveRunner, RunnerOptions

DEFAULT_CONFIG = Path("configs/hand_to_seven_joint_arm.yaml")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="retarget-controller",
        description="Map random observed human variables onto simulated robot controls.",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--seed", type=int, help="override the random mapping seed")
    parser.add_argument("--camera", type=int, help="override the camera index")
    parser.add_argument("--model", type=Path, help="use an existing MediaPipe .task model")
    parser.add_argument(
        "--synthetic", action="store_true", help="replace camera and recognition with animation"
    )
    parser.add_argument("--headless", action="store_true", help="disable the OpenCV UI")
    parser.add_argument("--frames", type=int, help="stop after this many frames")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config)
    mapping_config: dict[str, Any] = dict(config.get("mapping", {}))
    calibration_config: dict[str, Any] = dict(config.get("calibration", {}))
    max_frames = args.frames
    if args.headless and args.synthetic and max_frames is None:
        max_frames = 120

    components = build_components(
        config,
        synthetic=args.synthetic,
        headless=args.headless,
        camera_override=args.camera,
        model_override=args.model,
    )
    options = RunnerOptions(
        seed=args.seed if args.seed is not None else int(mapping_config.get("seed", 42)),
        mapping_count=int(mapping_config.get("count", 7)),
        randomize_direction=bool(mapping_config.get("randomize_direction", True)),
        calibration_seconds=float(calibration_config.get("duration_seconds", 3.0)),
        max_frames=max_frames,
    )
    LiveRunner(components, options).run()


if __name__ == "__main__":
    main()

