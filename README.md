# Tvirto

Telegram marketplace that matches cargo with carriers who are already driving that way.
MVP market: Georgia (Tbilisi – Kutaisi – Batumi corridor first).

*Tvirto* comes from Georgian ტვირთი (*tvirti*) — "cargo".

## How it works

- A client creates a request in the bot with buttons: what to move (typical items catalog or a
  size/weight class), pickup / drop-off / optional stops as **areas on a map** (point + radius),
  dates, backload or dedicated vehicle, extras.
- Carriers (invite + manual approval) get matching requests and send offers.
- The client accepts one offer; only then both sides get each other's contacts.
- The platform is a bulletin board: it never takes money for transport.

The engine is deterministic: every step is a button or a validated Mini App payload.
An LLM may be added later only as an escalation path for unusual requests.

## Stack

| Part | Technology |
| --- | --- |
| Bot (all business logic) | Python 3.12, aiogram 3 (long polling), FSM in Redis |
| Database | PostgreSQL 17 + PostGIS (matching by distance to a route) |
| Routing | OSRM (Georgia extract from OpenStreetMap) |
| Map Mini App | static HTML + plain JavaScript, MapLibre GL, PMTiles (self-hosted) |
| Website | static HTML + plain JavaScript (language switcher only) |
| Web server | Caddy (TLS, static files) |
| CI | GitHub Actions: ruff, pytest, gitleaks, image to GHCR, geodata build |

There is no Node.js and no frontend build step: the browser parts are static files.
The Mini App returns data to the bot with `Telegram.WebApp.sendData()`, so there is no HTTP API.
For the road preview, Caddy exposes only OSRM's `/route/v1/driving` endpoint at `/osrm/`.

Users are identified by Telegram id only; the bot does not ask for phone numbers.

## Layout

```
src/tvirto/          bot: handlers (wizard), keyboards, db, catalog, route validation, i18n
migrations/          SQL migrations, applied on bot start
data/items.csv       typical items catalog (dimensions, weight, name_<lang> columns)
locales/             gettext catalogs for the bot
webapp/              map Mini App (served at /app/)
site/                public website (served at /)
deploy/Caddyfile     web server config
compose.yml          server stack (bot, db, redis, osrm, web)
.github/workflows/   ci.yml (tests, image), geodata.yml (OSRM graph + map tiles, manual)
```

## Development

Builds and tests run in GitHub Actions. Locally you only need Python if you want to run tests:

```sh
pip install -e ".[dev]"
ruff check . && pytest -q
```

## Configuration

Copy `.env.example` to `.env` on the server and fill it in. Secrets live only in `.env` on the
server and in GitHub Actions secrets — never in the repository.

## Deployment

1. Run the `geodata` workflow; download artifacts to the server:
   `osrm-georgia.tar.xz` → unpack into `data/osrm/`; `georgia.pmtiles` → `webapp/tiles/`.
2. Point the domain's A record to the server; open ports 80/443.
3. `docker compose pull && docker compose up -d`.
4. In @BotFather set the Mini App / menu button URL to `https://<domain>/app/`.

## Adding a language

English is the source language. To add e.g. Georgian (`ka`):

1. Bot: `pybabel extract -F babel.cfg -o locales/messages.pot .` then
   `pybabel init -i locales/messages.pot -d locales -D messages -l ka`, translate
   `locales/ka/LC_MESSAGES/messages.po`, add `ka` to `LOCALES` in `.env`
   (the first entry is the default).
2. Items catalog: add a `name_ka` column to `data/items.csv` (empty cells fall back to English).
3. Map Mini App: add a `ka` block to `webapp/i18n.js`.
4. Website: add `site/i18n/ka.json` (keys = `data-i18n` attributes) and list it in
   `site/i18n/languages.json` (the first entry is the default).

Translations must be reviewed by a native speaker before they are enabled.

## Roadmap (MVP)

- [x] Client request wizard, map Mini App, schema, catalog, site skeleton, CI
- [ ] Carrier onboarding (invite link, profile, admin approval) and trips
- [ ] Matching (PostGIS corridor) and notifications to carriers
- [ ] Offers, acceptance, contact exchange (Telegram links: `t.me/<username>` or
      `tg://user?id=`; carriers must have a username; phone is optional, never required)
- [ ] "Did it happen?" confirmation and ratings
- [ ] Admin commands (approve/block, complaints, daily stats)
