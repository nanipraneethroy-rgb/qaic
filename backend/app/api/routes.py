"""Road-network routing services."""

from __future__ import annotations

import json
from urllib.parse import quote
from urllib.request import urlopen

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter()
_ROUTE_CACHE: dict[str, dict] = {}


class RouteWaypoint(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class RoadRouteRequest(BaseModel):
    waypoints: list[RouteWaypoint] = Field(min_length=2, max_length=20)


@router.post("/routes/road")
def road_route(request: RoadRouteRequest) -> dict:
    coordinates = ";".join(
        f"{quote(str(point.lng))},{quote(str(point.lat))}"
        for point in request.waypoints
    )
    cache_key = coordinates
    if cache_key in _ROUTE_CACHE:
        return _ROUTE_CACHE[cache_key]

    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{coordinates}?alternatives=true&steps=false&geometries=geojson"
        "&overview=full&annotations=false"
    )
    try:
        with urlopen(url, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Road routing service unavailable") from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise HTTPException(status_code=404, detail="No drivable road route found")

    # OSRM's fastest route is normally preferred; alternatives make a lower-distance
    # option possible when it is effectively the same or faster.
    best = min(payload["routes"], key=lambda route: (route["duration"], route["distance"]))
    result = {
        "mode": "driving",
        "geometry": [[point[1], point[0]] for point in best["geometry"]["coordinates"]],
        "distance_m": round(best["distance"]),
        "duration_s": round(best["duration"]),
    }
    if len(_ROUTE_CACHE) >= 500:
        _ROUTE_CACHE.clear()
    _ROUTE_CACHE[cache_key] = result
    return result
