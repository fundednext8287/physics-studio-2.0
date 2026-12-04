"""One-dimensional kinematics with constant acceleration.

All quantities use SI units: metres (m), seconds (s), metres/second (m/s),
and metres/second squared (m/s²). Positive and negative values represent
direction along a chosen axis.
"""

from __future__ import annotations

import math


def _finite_number(name: str, value: float) -> float:
    """Validate a real, finite numeric input and return it as a float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite.")
    return result


def _positive_time(elapsed_time: float) -> float:
    value = _finite_number("elapsed_time", elapsed_time)
    if value <= 0:
        raise ValueError("elapsed_time must be greater than zero.")
    return value


def _non_negative_time(time: float) -> float:
    value = _finite_number("time", time)
    if value < 0:
        raise ValueError("time must be zero or greater.")
    return value


def displacement(initial_position: float, final_position: float) -> float:
    """Return signed displacement (m): final position minus initial position."""
    x0 = _finite_number("initial_position", initial_position)
    x1 = _finite_number("final_position", final_position)
    return x1 - x0


def average_velocity(displacement_m: float, elapsed_time: float) -> float:
    """Return average velocity (m/s) for a non-zero time interval."""
    dx = _finite_number("displacement_m", displacement_m)
    dt = _positive_time(elapsed_time)
    return dx / dt


def average_acceleration(
    initial_velocity: float, final_velocity: float, elapsed_time: float
) -> float:
    """Return average acceleration (m/s²) over a non-zero time interval."""
    u = _finite_number("initial_velocity", initial_velocity)
    v = _finite_number("final_velocity", final_velocity)
    dt = _positive_time(elapsed_time)
    return (v - u) / dt


def velocity_after_time(
    initial_velocity: float, acceleration: float, time: float
) -> float:
    """Return v = u + at for constant acceleration (m/s)."""
    u = _finite_number("initial_velocity", initial_velocity)
    a = _finite_number("acceleration", acceleration)
    t = _non_negative_time(time)
    return u + a * t


def displacement_after_time(
    initial_velocity: float, acceleration: float, time: float
) -> float:
    """Return s = ut + ½at² for constant acceleration (m)."""
    u = _finite_number("initial_velocity", initial_velocity)
    a = _finite_number("acceleration", acceleration)
    t = _non_negative_time(time)
    return u * t + 0.5 * a * t * t


def final_velocity_squared(
    initial_velocity: float, acceleration: float, displacement_m: float
) -> float:
    """Return v² = u² + 2as (m²/s²), without choosing a direction for v."""
    u = _finite_number("initial_velocity", initial_velocity)
    a = _finite_number("acceleration", acceleration)
    s = _finite_number("displacement_m", displacement_m)
    result = u * u + 2.0 * a * s
    if result < 0:
        raise ValueError("These values have no real final velocity.")
    return result


def speed_after_displacement(
    initial_velocity: float, acceleration: float, displacement_m: float
) -> float:
    """Return the non-negative speed √(u² + 2as) (m/s)."""
    return math.sqrt(
        final_velocity_squared(initial_velocity, acceleration, displacement_m)
    )


__all__ = [
    "displacement",
    "average_velocity",
    "average_acceleration",
    "velocity_after_time",
    "displacement_after_time",
    "final_velocity_squared",
    "speed_after_displacement",
]
