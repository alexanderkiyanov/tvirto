import json

import pytest
from pydantic import ValidationError

from tvirto.route_payload import parse_route

TBILISI = {"lat": 41.7151, "lon": 44.8271}
BATUMI = {"lat": 41.6168, "lon": 41.6367}
KUTAISI = {"lat": 42.2679, "lon": 42.6946}


def payload(*points, v=1):
    return json.dumps({"v": v, "points": list(points)})


def pt(role, where, radius_m=1000):
    return {"role": role, **where, "radius_m": radius_m}


def test_valid_with_via():
    r = parse_route(payload(pt("from", TBILISI), pt("via", KUTAISI), pt("to", BATUMI)))
    assert r.origin.role == "from"
    assert r.destination.radius_m == 1000
    assert len(r.points) == 3


@pytest.mark.parametrize(
    "points",
    [
        [pt("from", TBILISI)],  # no destination
        [pt("to", BATUMI), pt("from", TBILISI)],  # wrong order
        [pt("from", TBILISI), pt("from", KUTAISI), pt("to", BATUMI)],  # two origins
        [pt("from", TBILISI), *[pt("via", KUTAISI)] * 4, pt("to", BATUMI)],  # too many stops
        [pt("from", TBILISI, radius_m=50), pt("to", BATUMI)],  # radius too small
        [pt("from", {"lat": 55.75, "lon": 37.61}), pt("to", BATUMI)],  # outside Georgia
    ],
)
def test_invalid(points):
    with pytest.raises(ValidationError):
        parse_route(payload(*points))


def test_unknown_version():
    with pytest.raises(ValidationError):
        parse_route(payload(pt("from", TBILISI), pt("to", BATUMI), v=2))


def test_too_large():
    with pytest.raises(ValueError):
        parse_route("x" * 5000)
