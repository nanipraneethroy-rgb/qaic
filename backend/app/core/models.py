"""Pydantic models for the scenario file. Field names mirror the DB columns."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

VehicleStatus = Literal["idle", "delivering", "charging", "stranded"]
DeliveryStatus = Literal["pending", "assigned", "delivered", "failed"]


class Vehicle(BaseModel):
    id: str
    name: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    battery_soc: float = Field(ge=0, le=100)  # percent
    battery_soh: float = Field(ge=0, le=100)  # percent
    capacity_kwh: float = Field(gt=0)
    load_kg: float = Field(ge=0)
    status: VehicleStatus


class Delivery(BaseModel):
    id: str
    dest_lat: float = Field(ge=-90, le=90)
    dest_lng: float = Field(ge=-180, le=180)
    weight_kg: float = Field(gt=0)
    deadline_min: int = Field(gt=0)
    priority: int = Field(ge=1, le=3)  # 1 = most urgent
    assigned_vehicle: str | None = None
    status: DeliveryStatus = "pending"


class ChargingStation(BaseModel):
    id: str
    name: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    total_chargers: int = Field(ge=0)
    free_chargers: int = Field(ge=0)
    rate_kw: float = Field(gt=0)
    wait_min: float = Field(ge=0)

    @model_validator(mode="after")
    def _free_not_above_total(self) -> "ChargingStation":
        if self.free_chargers > self.total_chargers:
            raise ValueError(f"{self.id}: free_chargers exceeds total_chargers")
        return self


class ScenarioConfig(BaseModel):
    """Tunable knobs used by the QUBO builder (finalised in Step 2)."""

    reserve_soc_pct: float = 10
    max_deliveries_per_vehicle: int = 2
    max_payload_kg: float = 600
    avg_speed_kmh: float = 30
    congestion_default: float = Field(0.0, ge=0, le=1)
    w_lateness: float = 0.1
    w_v2v_loss: float = 1.0
    v2v_efficiency: float = Field(0.9, gt=0, le=1)
    v2v_block_kwh: float = 5.0


class Scenario(BaseModel):
    name: str
    city: str
    config: ScenarioConfig = Field(default_factory=ScenarioConfig)
    vehicles: list[Vehicle]
    deliveries: list[Delivery]
    charging_stations: list[ChargingStation]

    @model_validator(mode="after")
    def _check_ids(self) -> "Scenario":
        groups = (
            ("vehicle", self.vehicles),
            ("delivery", self.deliveries),
            ("station", self.charging_stations),
        )
        for label, items in groups:
            ids = [i.id for i in items]
            if len(ids) != len(set(ids)):
                raise ValueError(f"duplicate {label} ids")
        vehicle_ids = {v.id for v in self.vehicles}
        for d in self.deliveries:
            if d.assigned_vehicle and d.assigned_vehicle not in vehicle_ids:
                raise ValueError(f"{d.id}: unknown vehicle {d.assigned_vehicle}")
        return self
