from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray

from retarget_controller.core.controls import TargetState
from retarget_controller.core.signals import SignalFrame
from retarget_controller.mapping.plan import MappingPlan
from retarget_controller.recognition.landmarks import LandmarkGraphObservation


@dataclass(frozen=True, slots=True)
class UiStatus:
    tracking: bool
    paused: bool
    calibration_progress: float
    calibrated: bool
    seed: int


class CompositeOpenCvUi:
    PANEL_WIDTH = 640
    PANEL_HEIGHT = 480
    LEGEND_HEIGHT = 238

    def __init__(self, window_name: str = "Retarget Controller") -> None:
        self.window_name = window_name
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    def render(
        self,
        camera_bgr: NDArray[np.uint8],
        observation: LandmarkGraphObservation | None,
        signals: SignalFrame | None,
        plan: MappingPlan,
        target_rgb: NDArray[np.uint8] | None,
        target_state: TargetState,
        status: UiStatus,
    ) -> str | None:
        source = cv2.resize(camera_bgr, (self.PANEL_WIDTH, self.PANEL_HEIGHT))
        target = self._target_panel(target_rgb)
        self._draw_source(source, observation, signals, plan)

        canvas = np.full(
            (self.PANEL_HEIGHT + self.LEGEND_HEIGHT, self.PANEL_WIDTH * 2, 3),
            (24, 27, 32),
            dtype=np.uint8,
        )
        canvas[: self.PANEL_HEIGHT, : self.PANEL_WIDTH] = source
        canvas[: self.PANEL_HEIGHT, self.PANEL_WIDTH :] = target
        self._draw_headers(canvas)
        self._draw_legend(canvas, signals, plan, target_state, status)
        cv2.imshow(self.window_name, canvas)
        return self._decode_key(cv2.waitKey(1) & 0xFF)

    def close(self) -> None:
        cv2.destroyWindow(self.window_name)

    def _target_panel(self, target_rgb: NDArray[np.uint8] | None) -> NDArray[np.uint8]:
        if target_rgb is None:
            return np.full(
                (self.PANEL_HEIGHT, self.PANEL_WIDTH, 3), (35, 38, 44), dtype=np.uint8
            )
        target_bgr = cv2.cvtColor(target_rgb, cv2.COLOR_RGB2BGR)
        return cv2.resize(target_bgr, (self.PANEL_WIDTH, self.PANEL_HEIGHT))

    def _draw_source(
        self,
        panel: NDArray[np.uint8],
        observation: LandmarkGraphObservation | None,
        signals: SignalFrame | None,
        plan: MappingPlan,
    ) -> None:
        if observation is None:
            cv2.putText(
                panel,
                "Show one hand to the camera",
                (145, 235),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (230, 230, 230),
                2,
                cv2.LINE_AA,
            )
            return

        points = self._pixel_points(observation.points)
        for a, b in observation.topology.edges:
            cv2.line(panel, points[a], points[b], (145, 145, 145), 2, cv2.LINE_AA)
        for point in points:
            cv2.circle(panel, point, 3, (200, 200, 200), -1, cv2.LINE_AA)

        specs = {} if signals is None else {spec.id: spec for spec in signals.schema.specs}
        for assignment in plan.assignments:
            spec = specs.get(assignment.source_id)
            if spec is None or spec.visual_binding is None:
                continue
            color = assignment.color[::-1]
            for a, b in spec.visual_binding.edges:
                cv2.line(panel, points[a], points[b], color, 5, cv2.LINE_AA)
            bound_points = [points[index] for index in spec.visual_binding.point_indices]
            if spec.visual_binding.centroid and bound_points:
                center = tuple(np.mean(bound_points, axis=0).astype(int))
                cv2.drawMarker(
                    panel, center, color, cv2.MARKER_CROSS, 24, 4, cv2.LINE_AA
                )
            elif spec.visual_binding.bounding_box and bound_points:
                coordinates = np.asarray(bound_points)
                minimum = tuple(np.min(coordinates, axis=0).astype(int))
                maximum = tuple(np.max(coordinates, axis=0).astype(int))
                cv2.rectangle(panel, minimum, maximum, color, 4, cv2.LINE_AA)
            else:
                for point in bound_points:
                    cv2.circle(panel, point, 6, color, -1, cv2.LINE_AA)

    def _draw_headers(self, canvas: NDArray[np.uint8]) -> None:
        for text, x in (("SOURCE / OBSERVABLES", 14), ("MUJOCO / CONTROL PORTS", 654)):
            cv2.rectangle(canvas, (x - 8, 8), (x + 285, 39), (20, 22, 27), -1)
            cv2.putText(
                canvas, text, (x, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (240, 240, 240), 2
            )

    def _draw_legend(
        self,
        canvas: NDArray[np.uint8],
        signals: SignalFrame | None,
        plan: MappingPlan,
        target_state: TargetState,
        status: UiStatus,
    ) -> None:
        top = self.PANEL_HEIGHT
        cv2.rectangle(canvas, (0, top), (canvas.shape[1], canvas.shape[0]), (24, 27, 32), -1)
        schema_by_id = {} if signals is None else {spec.id: spec for spec in signals.schema.specs}
        target_indices = {port_id: index for index, port_id in enumerate(target_state.port_ids)}

        for row, assignment in enumerate(plan.assignments):
            y = top + 31 + row * 25
            color = assignment.color[::-1]
            cv2.circle(canvas, (19, y - 5), 7, color, -1, cv2.LINE_AA)
            spec = schema_by_id.get(assignment.source_id)
            source_label = assignment.source_id if spec is None else spec.label
            source_value = float("nan")
            if signals is not None and spec is not None:
                source_value = float(signals.values[signals.schema.index(assignment.source_id)])
            target_index = target_indices[assignment.target_id]
            desired = target_state.desired[target_index]
            direction = " (inverted)" if assignment.inverted else ""
            label = f"{source_label}{direction}  ->  robot joint {target_index + 1}"
            cv2.putText(
                canvas,
                label,
                (36, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (226, 228, 232),
                1,
                cv2.LINE_AA,
            )
            value_text = "--" if not np.isfinite(source_value) else f"{source_value:0.2f}"
            cv2.putText(
                canvas,
                f"source {value_text}   target {desired:+0.2f} rad",
                (815, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (178, 182, 190),
                1,
                cv2.LINE_AA,
            )

        state = "PAUSED" if status.paused else "RUNNING"
        tracking = "HAND TRACKED" if status.tracking else "NO HAND - HOLDING"
        footer = (
            f"{state}  |  {tracking}  |  seed {status.seed}  |  "
            "C calibrate  R remap  Space pause  Q quit"
        )
        cv2.putText(
            canvas,
            footer,
            (14, canvas.shape[0] - 13),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (205, 208, 214),
            1,
            cv2.LINE_AA,
        )
        if not status.calibrated:
            x0, x1 = 780, 1240
            y0 = top + 12
            cv2.rectangle(canvas, (x0, y0), (x1, y0 + 12), (65, 68, 76), 1)
            fill = int((x1 - x0) * status.calibration_progress)
            cv2.rectangle(canvas, (x0, y0), (x0 + fill, y0 + 12), (50, 190, 130), -1)
            cv2.putText(
                canvas,
                "Move your hand to calibrate",
                (560, y0 + 11),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (220, 220, 220),
                1,
                cv2.LINE_AA,
            )

    def _pixel_points(self, points: NDArray[np.float64]) -> list[tuple[int, int]]:
        return [
            (
                int(np.clip(point[0], 0.0, 1.0) * (self.PANEL_WIDTH - 1)),
                int(np.clip(point[1], 0.0, 1.0) * (self.PANEL_HEIGHT - 1)),
            )
            for point in points
        ]

    @staticmethod
    def _decode_key(key: int) -> str | None:
        if key in (ord("q"), ord("Q"), 27):
            return "quit"
        if key in (ord("c"), ord("C")):
            return "calibrate"
        if key in (ord("r"), ord("R")):
            return "remap"
        if key == ord(" "):
            return "pause"
        return None
