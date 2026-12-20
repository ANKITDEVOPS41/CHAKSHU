"""Ideal visual baseline. Only the rider's geometric view is tested."""
from backend.core.geometry import occluded
from backend.schemas import Scene, State


def line_of_sight(scene: Scene) -> State:
    for rider in scene.actors:
        if rider.kind == "motorcycle":
            for p in scene.actors:
                if (p.kind == "pedestrian" and p.x >= rider.x
                        and not occluded((rider.x, rider.y), (p.x, p.y), scene.bus)):
                    return State.CONFLICT
    return State.MONITORING
