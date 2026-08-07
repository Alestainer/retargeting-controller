from __future__ import annotations

from retarget_controller.recognition.landmarks import LandmarkTopology

HAND_NODE_NAMES = (
    "wrist",
    "thumb_cmc",
    "thumb_mcp",
    "thumb_ip",
    "thumb_tip",
    "index_mcp",
    "index_pip",
    "index_dip",
    "index_tip",
    "middle_mcp",
    "middle_pip",
    "middle_dip",
    "middle_tip",
    "ring_mcp",
    "ring_pip",
    "ring_dip",
    "ring_tip",
    "pinky_mcp",
    "pinky_pip",
    "pinky_dip",
    "pinky_tip",
)

HAND_EDGES = (
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (0, 17),
)

HAND_ANGLE_TRIPLETS = (
    (0, 1, 2),
    (1, 2, 3),
    (2, 3, 4),
    (0, 5, 6),
    (5, 6, 7),
    (6, 7, 8),
    (0, 9, 10),
    (9, 10, 11),
    (10, 11, 12),
    (0, 13, 14),
    (13, 14, 15),
    (14, 15, 16),
    (0, 17, 18),
    (17, 18, 19),
    (18, 19, 20),
)

HAND_DISTANCE_PAIRS = (
    (4, 8),
    (4, 12),
    (4, 16),
    (4, 20),
    (8, 12),
    (12, 16),
    (16, 20),
    (8, 20),
    (0, 4),
    (0, 8),
    (0, 12),
    (0, 16),
    (0, 20),
)

HAND_TOPOLOGY = LandmarkTopology(
    id="mediapipe_hand_21",
    node_names=HAND_NODE_NAMES,
    edges=HAND_EDGES,
    angle_triplets=HAND_ANGLE_TRIPLETS,
    normalized_distance_pairs=HAND_DISTANCE_PAIRS,
    normalization_edge=(5, 17),
)

