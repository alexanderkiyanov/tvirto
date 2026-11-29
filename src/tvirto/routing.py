"""Road distance and duration via the local OSRM instance."""

import logging
from dataclasses import dataclass

import aiohttp

from tvirto.route_payload import RoutePayload

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class RouteInfo:
    km: float
    minutes: int


async def route_info(osrm_url: str, route: RoutePayload) -> RouteInfo | None:
    coords = ";".join(f"{p.lon:.6f},{p.lat:.6f}" for p in route.points)
    url = f"{osrm_url}/route/v1/driving/{coords}?overview=false"
    try:
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession(timeout=timeout) as s, s.get(url) as r:
            data = await r.json()
    except (aiohttp.ClientError, TimeoutError) as e:
        log.warning("osrm unavailable: %s", e)
        return None
    if data.get("code") != "Ok" or not data.get("routes"):
        log.warning("osrm no route: %s", data.get("code"))
        return None
    best = data["routes"][0]
    return RouteInfo(km=round(best["distance"] / 1000, 1), minutes=round(best["duration"] / 60))
