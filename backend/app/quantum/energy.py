"""Shared distance and EV energy consumption model."""
from __future__ import annotations

from math import atan2, cos, radians, sin, sqrt


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometers between two GPS points."""
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = (
        sin(dlat / 2.0) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2.0) ** 2
    )
    return 6371.0 * 2.0 * atan2(sqrt(a), sqrt(1.0 - a))


def estimate_energy_kwh(
    km: float,
    congestion: float = 0.0,
    load_kg: float = 0.0,
) -> float:
    """Estimate EV energy use in kWh for a trip.

    Formula:
        kWh = km * 0.2 * (1 + 0.5 * congestion) * (1 + load_kg / 2000)

    Args:
        km: Trip distance in kilometers (>= 0).
        congestion: Traffic congestion factor in [0, 1].
        load_kg: Cargo mass carried in kilograms (>= 0).
    """
    if km < 0:
        raise ValueError("km must be non-negative")
    if not (0.0 <= congestion <= 1.0):
        raise ValueError("congestion must be in [0, 1]")
    if load_kg < 0:
        raise ValueError("load_kg must be non-negative")
    return km * 0.2 * (1.0 + 0.5 * congestion) * (1.0 + load_kg / 2000.0)


def travel_time_min(
    km: float,
    avg_speed_kmh: float = 30.0,
    congestion: float = 0.0,
) -> float:
    """Estimate travel time in minutes given speed and congestion."""
    if avg_speed_kmh <= 0:
        raise ValueError("avg_speed_kmh must be positive")
    effective_speed = avg_speed_kmh / (1.0 + 0.5 * congestion)
    return (km / effective_speed) * 60.0
