"""Validation of the JSON sent by the map Mini App via Telegram.WebApp.sendData()."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

# Generous bounding box around Georgia (MVP market).
LAT_MIN, LAT_MAX = 41.0, 43.7
LON_MIN, LON_MAX = 39.8, 46.8

RADIUS_MIN_M = 200
RADIUS_MAX_M = 25_000
MAX_VIA = 3


class Point(BaseModel):
    role: Literal["from", "via", "to"]
    lat: float = Field(ge=LAT_MIN, le=LAT_MAX)
    lon: float = Field(ge=LON_MIN, le=LON_MAX)
    radius_m: int = Field(ge=RADIUS_MIN_M, le=RADIUS_MAX_M)


class RoutePayload(BaseModel):
    v: Literal[1]
    points: list[Point]

    @model_validator(mode="after")
    def _shape(self) -> Self:
        roles = [p.role for p in self.points]
        if roles.count("from") != 1 or roles.count("to") != 1:
            raise ValueError("exactly one 'from' and one 'to' point required")
        if roles.count("via") > MAX_VIA:
            raise ValueError(f"at most {MAX_VIA} 'via' points")
        if roles[0] != "from" or roles[-1] != "to":
            raise ValueError("points must be ordered: from, via..., to")
        return self

    @property
    def origin(self) -> Point:
        return self.points[0]

    @property
    def destination(self) -> Point:
        return self.points[-1]


def parse_route(raw: str) -> RoutePayload:
    if len(raw) > 4096:
        raise ValueError("payload too large")
    return RoutePayload.model_validate_json(raw)
