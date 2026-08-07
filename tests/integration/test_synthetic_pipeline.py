from pathlib import Path

from retarget_controller.runtime.builder import build_components, load_config
from retarget_controller.runtime.runner import LiveRunner, RunnerOptions


def test_synthetic_pipeline_runs_headlessly() -> None:
    config = load_config(Path("configs/hand_to_seven_joint_arm.yaml"))
    components = build_components(config, synthetic=True, headless=True)
    LiveRunner(
        components,
        RunnerOptions(seed=7, calibration_seconds=0.1, max_frames=12),
    ).run()

