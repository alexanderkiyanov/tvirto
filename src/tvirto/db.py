"""Postgres access: pool, migrations and the queries the bot needs."""

import json
import logging
from dataclasses import dataclass
from datetime import date

import asyncpg

from tvirto.paths import MIGRATIONS_DIR
from tvirto.route_payload import RoutePayload

log = logging.getLogger(__name__)


async def create_pool(dsn: str) -> asyncpg.Pool:
    return await asyncpg.create_pool(dsn, min_size=1, max_size=5)


async def migrate(pool: asyncpg.Pool) -> None:
    """Apply migrations/NNN_*.sql in order, each exactly once."""
    async with pool.acquire() as con:
        await con.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        done = {r["name"] for r in await con.fetch("SELECT name FROM schema_migrations")}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in done:
                continue
            log.info("applying migration %s", path.name)
            async with con.transaction():
                await con.execute(path.read_text(encoding="utf-8"))
                await con.execute("INSERT INTO schema_migrations (name) VALUES ($1)", path.name)


async def upsert_user(
    pool: asyncpg.Pool, tg_id: int, username: str | None, full_name: str, lang: str
) -> None:
    await pool.execute(
        """
        INSERT INTO users (tg_id, username, full_name, lang) VALUES ($1, $2, $3, $4)
        ON CONFLICT (tg_id) DO UPDATE SET username = $2, full_name = $3
        """,
        tg_id, username, full_name, lang,
    )


async def get_phone(pool: asyncpg.Pool, tg_id: int) -> str | None:
    return await pool.fetchval("SELECT phone FROM users WHERE tg_id = $1", tg_id)


async def set_phone(pool: asyncpg.Pool, tg_id: int, phone: str) -> None:
    await pool.execute("UPDATE users SET phone = $2 WHERE tg_id = $1", tg_id, phone)


async def active_request_count(pool: asyncpg.Pool, client_id: int) -> int:
    return await pool.fetchval(
        "SELECT count(*) FROM requests WHERE client_id = $1 "
        "AND status IN ('published', 'has_bids', 'accepted')",
        client_id,
    )


@dataclass
class NewRequest:
    client_id: int
    mode: str
    date_from: date
    date_to: date
    loaders: bool
    no_elevator: bool
    items: list[dict]
    route: RoutePayload
    route_km: float | None
    route_min: int | None


async def create_request(pool: asyncpg.Pool, r: NewRequest) -> int:
    async with pool.acquire() as con, con.transaction():
        req_id: int = await con.fetchval(
            """
            INSERT INTO requests (client_id, mode, date_from, date_to, loaders, no_elevator,
                                  route_km, route_min)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING id
            """,
            r.client_id, r.mode, r.date_from, r.date_to, r.loaders, r.no_elevator,
            r.route_km, r.route_min,
        )
        await con.executemany(
            "INSERT INTO request_items (request_id, item_id, size_class, weight_class, qty) "
            "VALUES ($1, $2, $3, $4, $5)",
            [
                (req_id, i.get("item"), i.get("size"), i.get("weight"), i["qty"])
                for i in r.items
            ],
        )
        await con.executemany(
            "INSERT INTO request_points (request_id, seq, role, geom, radius_m) "
            "VALUES ($1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography, $6)",
            [
                (req_id, seq, p.role, p.lon, p.lat, p.radius_m)
                for seq, p in enumerate(r.route.points)
            ],
        )
        await log_event(con, r.client_id, "request_published", {"request_id": req_id})
    return req_id


async def log_event(
    con: asyncpg.Pool | asyncpg.Connection, actor: int | None, type_: str, payload: dict
) -> None:
    await con.execute(
        "INSERT INTO events (actor, type, payload) VALUES ($1, $2, $3::jsonb)",
        actor, type_, json.dumps(payload),
    )
