import numpy as np

from retarget_controller.core.sample import Sample
from retarget_controller.features.hand_topology import HAND_TOPOLOGY
from retarget_controller.features.landmark_geometry import LandmarkGeometryExtractor
from retarget_controller.recognition.synthetic_hand import SyntheticHandRecognizer
from retarget_controller.sources.opencv_camera import ImageFrame


def test_hand_extractor_produces_many_finite_selectable_signals() -> None:
    recognizer = SyntheticHandRecognizer()
    observation = recognizer.recognize(
        Sample(1_000_000_000, 0, ImageFrame(np.zeros((32, 32, 3), dtype=np.uint8)))
    )
    extractor = LandmarkGeometryExtractor(HAND_TOPOLOGY)
    result = extractor.extract(observation).value

    assert len(result.schema.specs) > 30
    assert np.count_nonzero(result.valid) == len(result.schema.specs)
    assert np.all(np.isfinite(result.values))
    assert all(spec.visual_binding is not None for spec in result.schema.specs)


def test_feature_ids_are_stable_and_unique() -> None:
    schema = LandmarkGeometryExtractor(HAND_TOPOLOGY).schema()
    assert len(schema.index_by_id) == len(schema.specs)
    assert schema.specs[0].id == "mediapipe_hand_21.bend.thumb_cmc"

