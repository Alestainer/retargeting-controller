# Retarget Controller

A live playground that maps randomly selected human-observation signals onto robot control
ports. The initial demo detects a hand, selects seven geometric variables, and controls a
seven-joint MuJoCo arm while showing matching source/target colors.

The mapping is intentionally not anatomical. It is generated once from a seed and stays fixed
until you request another one.

## Run it

Python 3.12 and `uv` are required. From the repository root:

```bash
uv sync
uv run retarget-controller --config configs/hand_to_seven_joint_arm.yaml
```

The first run downloads the official MediaPipe hand-landmarker model to the user cache and
checks its SHA-256 digest. macOS will ask for camera permission when the webcam first opens.
If capture is denied, enable camera access for the launching application under **System
Settings → Privacy & Security → Camera**, then run the command again.

Controls:

- `C`: collect new source ranges for three seconds. Move the hand during calibration.
- `R`: generate another seeded random seven-to-seven mapping.
- `Space`: pause or resume commands.
- `Q` or `Escape`: quit.

If the hand disappears, the simulated arm holds its most recent targets.

## Verify without a camera

```bash
uv run ruff check .
uv run pytest
uv run retarget-controller \
  --config configs/hand_to_seven_joint_arm.yaml \
  --synthetic --headless --frames 120
```

To see the composite UI with animated synthetic landmarks, omit `--headless`.

## Swappable boundaries

The pipeline is divided into frame source, recognizer, feature extractor, signal processors,
mapping policy/executor, command processors, target backend, and UI. The mapping layer only
sees scalar `SignalSpec` values and target `ControlPort` descriptions; it does not import
MediaPipe or MuJoCo.

Hand and future whole-body recognition can share `LandmarkGraphObservation` and
`LandmarkGeometryExtractor` with different topologies. Something entirely different can
provide its own observation type and extractor, as long as it produces a `SignalFrame`.

`signal_processors` is empty in the default configuration. The processor contract and a
timestamp-aware EMA implementation are present so a Kalman, One Euro, or other filter can be
added later without changing recognition, mapping, or simulation.

## Browser-only demo

The additive `web/` implementation runs camera capture, MediaPipe recognition, mapping,
MuJoCo physics, and Three.js visualization entirely in the browser. There is no backend and
no video is uploaded. It uses the same seven-joint MJCF file as the Python application.

```bash
cd web
npm install
npm run dev
```

Open the printed local URL and click **Enable camera**. For a camera-free animated source,
append `?synthetic=1` to the URL. Browser controls are `R` for a new random mapping and
`Space` to pause. The browser demo currently uses each signal's declared expected range
directly; interactive calibration can be added after the basic control path is stable.

The mapping table is editable: drag a hand-signal cell onto a robot-joint cell to swap the
two one-to-one assignments. The highlighted hand geometry and robot link preview the pair
during the drag. The robot panel can switch between the articulated-arm and seven-link
tentacle embodiments; each selection reloads a matching MuJoCo model and renderer.

The browser demo currently draws its seven controls from a pool of fifteen finger bend
angles. Position, orientation, distance, and bounding-box signals remain non-selectable so
they can be enabled by a future signal policy without changing the recognizer interface.
The hand overlay draws only the fifteen links along the fingers, omitting wrist and palm
links.

To verify a production build:

```bash
npm run check
```

The Vite build is static and ready for GitHub Pages. Set `VITE_BASE_PATH` to the repository
subpath (for example `/retargeting-controller/`) when building for a project Pages site; keep
the default `/` for a custom domain or user site. The production artifact is `web/dist/`.
