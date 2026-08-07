from __future__ import annotations

from dataclasses import dataclass
from math import pi

import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.core.signals import (
    SignalFrame,
    SignalSchema,
    SignalSpec,
    SourceVisualBinding,
)
from retarget_controller.recognition.landmarks import LandmarkGraphObservation, LandmarkTopology


@dataclass(frozen=True, slots=True)
class _FeatureDefinition:
    kind: str
    indices: tuple[int, ...]


class LandmarkGeometryExtractor:
    """Generate scalar geometric variables from any landmark topology."""

    def __init__(self, topology: LandmarkTopology) -> None:
        self._topology = topology
        self._definitions, specs = self._build_definitions(topology)
        self._schema = SignalSchema.from_specs(tuple(specs))

    def schema(self) -> SignalSchema:
        return self._schema

    def extract(
        self, sample: Sample[LandmarkGraphObservation]
    ) -> Sample[SignalFrame]:
        observation = sample.value
        if observation.topology.id != self._topology.id:
            raise ValueError(
                f"expected topology {self._topology.id}, got {observation.topology.id}"
            )

        points = observation.points[:, :2]
        landmark_confidence = observation.confidence
        values = np.full(len(self._definitions), np.nan, dtype=np.float64)
        confidence = np.zeros(len(self._definitions), dtype=np.float64)
        valid = np.zeros(len(self._definitions), dtype=np.bool_)

        normalization = 1.0
        if self._topology.normalization_edge is not None:
            a, b = self._topology.normalization_edge
            normalization = float(np.linalg.norm(points[b] - points[a]))

        for index, definition in enumerate(self._definitions):
            ids = definition.indices
            confidence[index] = float(np.min(landmark_confidence[list(ids)]))
            value: float | None = None

            if definition.kind == "bend":
                a, center, b = ids
                first = points[a] - points[center]
                second = points[b] - points[center]
                denominator = float(np.linalg.norm(first) * np.linalg.norm(second))
                if denominator > 1e-8:
                    cosine = float(np.clip(np.dot(first, second) / denominator, -1.0, 1.0))
                    value = pi - float(np.arccos(cosine))
            elif definition.kind == "orientation":
                a, b = ids
                delta = points[b] - points[a]
                if float(np.linalg.norm(delta)) > 1e-8:
                    value = float(np.arctan2(delta[1], delta[0]))
            elif definition.kind == "distance":
                a, b = ids
                if normalization > 1e-8:
                    value = float(np.linalg.norm(points[b] - points[a]) / normalization)
            elif definition.kind == "centroid_x":
                value = float(np.mean(points[:, 0]))
            elif definition.kind == "centroid_y":
                value = float(np.mean(points[:, 1]))
            elif definition.kind == "bbox_width":
                value = float(np.ptp(points[:, 0]))
            elif definition.kind == "bbox_height":
                value = float(np.ptp(points[:, 1]))

            if value is not None and np.isfinite(value) and confidence[index] >= 0.05:
                values[index] = value
                valid[index] = True

        return Sample(
            timestamp_ns=sample.timestamp_ns,
            sequence=sample.sequence,
            value=SignalFrame(
                schema=self._schema,
                values=values,
                confidence=confidence,
                valid=valid,
            ),
        )

    @staticmethod
    def _build_definitions(
        topology: LandmarkTopology,
    ) -> tuple[list[_FeatureDefinition], list[SignalSpec]]:
        definitions: list[_FeatureDefinition] = []
        specs: list[SignalSpec] = []

        for a, center, b in topology.angle_triplets:
            joint_name = topology.node_names[center]
            definitions.append(_FeatureDefinition("bend", (a, center, b)))
            specs.append(
                SignalSpec(
                    id=f"{topology.id}.bend.{joint_name}",
                    label=f"{joint_name} bend",
                    unit="rad",
                    expected_range=(0.0, pi),
                    visual_binding=SourceVisualBinding(
                        point_indices=(center,), edges=((a, center), (center, b))
                    ),
                )
            )

        for a, b in topology.edges:
            edge_name = f"{topology.node_names[a]}–{topology.node_names[b]}"
            definitions.append(_FeatureDefinition("orientation", (a, b)))
            specs.append(
                SignalSpec(
                    id=f"{topology.id}.orientation.{a}.{b}",
                    label=f"{edge_name} angle",
                    unit="rad",
                    expected_range=(-pi, pi),
                    cyclic_period=2.0 * pi,
                    visual_binding=SourceVisualBinding(edges=((a, b),)),
                )
            )

        for a, b in topology.normalized_distance_pairs:
            pair_name = f"{topology.node_names[a]}–{topology.node_names[b]}"
            definitions.append(_FeatureDefinition("distance", (a, b)))
            specs.append(
                SignalSpec(
                    id=f"{topology.id}.distance.{a}.{b}",
                    label=f"{pair_name} distance",
                    unit="palm_width",
                    expected_range=(0.0, 4.0),
                    visual_binding=SourceVisualBinding(
                        point_indices=(a, b), edges=((a, b),)
                    ),
                )
            )

        all_points = tuple(range(len(topology.node_names)))
        for kind, label, visual in (
            (
                "centroid_x",
                "hand center x",
                SourceVisualBinding(point_indices=all_points, centroid=True),
            ),
            (
                "centroid_y",
                "hand center y",
                SourceVisualBinding(point_indices=all_points, centroid=True),
            ),
            (
                "bbox_width",
                "hand width",
                SourceVisualBinding(point_indices=all_points, bounding_box=True),
            ),
            (
                "bbox_height",
                "hand height",
                SourceVisualBinding(point_indices=all_points, bounding_box=True),
            ),
        ):
            definitions.append(_FeatureDefinition(kind, all_points))
            specs.append(
                SignalSpec(
                    id=f"{topology.id}.{kind}",
                    label=label,
                    unit="image_fraction",
                    expected_range=(0.0, 1.0),
                    visual_binding=visual,
                )
            )

        return definitions, specs
