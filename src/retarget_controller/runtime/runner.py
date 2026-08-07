from __future__ import annotations

import time
from dataclasses import dataclass

from retarget_controller.core.signals import SignalFrame
from retarget_controller.mapping.executor import MappingExecutor
from retarget_controller.mapping.random_policy import RandomOneToOneMappingPolicy
from retarget_controller.processing.calibration import CalibratedRangeNormalizer
from retarget_controller.processing.command_safety import CommandRateLimiter
from retarget_controller.runtime.builder import BuiltComponents
from retarget_controller.ui.composite import UiStatus


@dataclass(frozen=True, slots=True)
class RunnerOptions:
    seed: int = 42
    mapping_count: int = 7
    randomize_direction: bool = True
    calibration_seconds: float = 3.0
    max_frames: int | None = None


class LiveRunner:
    def __init__(self, components: BuiltComponents, options: RunnerOptions) -> None:
        self.components = components
        self.options = options
        self._seed = options.seed
        self._paused = False
        self._running = True

    def run(self) -> None:
        source = self.components.source
        recognizer = self.components.recognizer
        extractor = self.components.extractor
        target = self.components.target
        ui = self.components.ui

        policy = RandomOneToOneMappingPolicy(
            count=self.options.mapping_count,
            randomize_direction=self.options.randomize_direction,
        )
        plan = policy.create_plan(extractor.schema(), target.ports(), self._seed)
        mapper = MappingExecutor(target.ports(), plan)
        normalizer = CalibratedRangeNormalizer(
            duration_seconds=self.options.calibration_seconds
        )
        limiter = CommandRateLimiter(target.ports())
        limiter.reset(target.state().desired)
        self._apply_highlights(plan)

        last_timestamp_ns: int | None = None
        last_signals: SignalFrame | None = None
        frame_count = 0
        try:
            source.start()
            while self._running:
                frame_sample = source.read()
                if frame_sample is None:
                    time.sleep(0.005)
                    continue
                dt = self._frame_dt(frame_sample.timestamp_ns, last_timestamp_ns)
                last_timestamp_ns = frame_sample.timestamp_ns

                observation_sample = recognizer.recognize(frame_sample)
                tracking = observation_sample is not None
                if observation_sample is not None:
                    processed_sample = extractor.extract(observation_sample)
                    for processor in self.components.signal_processors:
                        processed_sample = processor.process(processed_sample)
                    normalized_sample = normalizer.process(processed_sample)
                    last_signals = normalized_sample.value
                    if normalizer.ready and not self._paused:
                        command = mapper.apply(normalized_sample)
                        command = limiter.process(command, dt)
                        target.apply(command)

                target.step(dt)
                if ui is not None:
                    action = ui.render(
                        camera_bgr=frame_sample.value.image_bgr,
                        observation=(
                            None if observation_sample is None else observation_sample.value
                        ),
                        signals=last_signals,
                        plan=mapper.plan,
                        target_rgb=target.render(),
                        target_state=target.state(),
                        status=UiStatus(
                            tracking=tracking,
                            paused=self._paused,
                            calibration_progress=normalizer.progress(frame_sample.timestamp_ns),
                            calibrated=normalizer.ready,
                            seed=self._seed,
                        ),
                    )
                    if action == "quit":
                        self._running = False
                    elif action == "pause":
                        self._paused = not self._paused
                    elif action == "calibrate":
                        normalizer.reset()
                        for processor in self.components.signal_processors:
                            processor.reset()
                    elif action == "remap":
                        self._seed += 1
                        new_plan = policy.create_plan(
                            extractor.schema(), target.ports(), self._seed
                        )
                        mapper.set_plan(new_plan)
                        self._apply_highlights(new_plan)

                frame_count += 1
                if self.options.max_frames is not None and frame_count >= self.options.max_frames:
                    self._running = False
        finally:
            source.close()
            recognizer.close()
            if ui is not None:
                ui.close()
            target.close()

    def _apply_highlights(self, plan) -> None:
        self.components.target.set_highlights(
            {assignment.target_id: assignment.color for assignment in plan.assignments}
        )

    @staticmethod
    def _frame_dt(timestamp_ns: int, previous_ns: int | None) -> float:
        if previous_ns is None:
            return 1.0 / 30.0
        return max(0.0, min((timestamp_ns - previous_ns) / 1e9, 0.05))
