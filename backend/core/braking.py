"""Simulation parameters use SI units. Wet deceleration is a modeling assumption."""


def deceleration(rain_intensity: float) -> float:
    return 3.0 - rain_intensity


def stopping_distance(v: float, t_r: float = 2.0, a_eff: float = 3.0) -> float:
    if v < 0 or t_r < 0 or a_eff <= 0:
        raise ValueError("Expected nonnegative speed and reaction time, positive deceleration")
    return v * t_r + v * v / (2 * a_eff)


def stopping_margin(distance: float, v: float, t_r: float = 2.0, a_eff: float = 3.0) -> float:
    return distance - stopping_distance(v, t_r, a_eff)
