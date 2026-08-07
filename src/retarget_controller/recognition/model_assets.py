from __future__ import annotations

import hashlib
import os
import urllib.request
from pathlib import Path

from platformdirs import user_cache_path

HAND_LANDMARKER_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
HAND_LANDMARKER_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def ensure_hand_landmarker_model(override: Path | None = None) -> Path:
    if override is not None:
        path = override.expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"MediaPipe model does not exist: {path}")
        return path

    cache_directory = user_cache_path("retarget-controller", ensure_exists=True) / "models"
    cache_directory.mkdir(parents=True, exist_ok=True)
    destination = cache_directory / "hand_landmarker.task"
    if destination.is_file() and _sha256(destination) == HAND_LANDMARKER_SHA256:
        return destination

    temporary = destination.with_suffix(".download")
    try:
        print(f"Downloading MediaPipe hand model to {destination} ...")
        with (
            urllib.request.urlopen(HAND_LANDMARKER_URL, timeout=60) as response,
            temporary.open("wb") as output,
        ):
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        actual_hash = _sha256(temporary)
        if actual_hash != HAND_LANDMARKER_SHA256:
            raise RuntimeError(
                f"hand model checksum mismatch: expected {HAND_LANDMARKER_SHA256}, "
                f"received {actual_hash}"
            )
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as model_file:
        while chunk := model_file.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()
