import numpy as np

from retarget_controller.core.controls import CommandFrame
from retarget_controller.targets.mujoco_backend import MujocoTargetBackend


def test_mujoco_target_exposes_and_moves_seven_ports() -> None:
    target = MujocoTargetBackend(render_enabled=False)
    try:
        ports = target.ports()
        assert len(ports) == 7
        start = target.state().positions
        desired = np.asarray([port.minimum + 0.7 * (port.maximum - port.minimum) for port in ports])
        target.apply(
            CommandFrame(
                tuple(port.id for port in ports),
                desired,
                np.ones(7, dtype=np.bool_),
            )
        )
        target.step(0.05)
        assert not np.allclose(target.state().positions, start)
    finally:
        target.close()


def test_target_highlighting_is_addressed_by_logical_port() -> None:
    target = MujocoTargetBackend(render_enabled=False)
    try:
        target.set_highlights({target.ports()[0].id: (255, 0, 0)})
        geom_id = target._geom_ids["link_1_geom"]
        assert np.allclose(target.model.geom_rgba[geom_id, :3], (1.0, 0.0, 0.0))
    finally:
        target.close()

