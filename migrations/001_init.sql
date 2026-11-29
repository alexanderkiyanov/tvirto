-- Initial schema. Applied once by tvirto.db.migrate().
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE users (
    tg_id       bigint PRIMARY KEY,
    username    text,
    full_name   text,
    phone       text,
    lang        text NOT NULL DEFAULT 'en',
    role        text NOT NULL DEFAULT 'client' CHECK (role IN ('client', 'carrier', 'admin')),
    status      text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'blocked')),
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE carriers (
    user_id        bigint PRIMARY KEY REFERENCES users(tg_id),
    vehicle        text NOT NULL,
    capacity_kg    integer,
    volume_m3      numeric(5,1),
    status         text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'blocked')),
    invited_by     bigint REFERENCES users(tg_id),
    approved_at    timestamptz,
    created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE invites (
    code        text PRIMARY KEY,
    created_by  bigint NOT NULL REFERENCES users(tg_id),
    used_by     bigint REFERENCES users(tg_id),
    created_at  timestamptz NOT NULL DEFAULT now(),
    used_at     timestamptz
);

CREATE TABLE requests (
    id          bigserial PRIMARY KEY,
    client_id   bigint NOT NULL REFERENCES users(tg_id),
    mode        text NOT NULL CHECK (mode IN ('backload', 'dedicated')),
    date_from   date NOT NULL,
    date_to     date NOT NULL CHECK (date_to >= date_from),
    loaders     boolean NOT NULL DEFAULT false,
    no_elevator boolean NOT NULL DEFAULT false,
    route_km    numeric(7,1),
    route_min   integer,
    status      text NOT NULL DEFAULT 'published'
                CHECK (status IN ('draft', 'published', 'has_bids', 'accepted', 'done',
                                  'cancelled', 'expired')),
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX requests_status_dates ON requests (status, date_from, date_to);

-- What is being moved: either a catalog item or a generic size/weight class.
CREATE TABLE request_items (
    id            bigserial PRIMARY KEY,
    request_id    bigint NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
    item_id       text,
    size_class    text,
    weight_class  text,
    qty           integer NOT NULL CHECK (qty BETWEEN 1 AND 99),
    CHECK (item_id IS NOT NULL OR (size_class IS NOT NULL AND weight_class IS NOT NULL))
);

-- Pickup, optional via points and drop-off, each as a circle (point + radius).
CREATE TABLE request_points (
    request_id  bigint NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
    seq         smallint NOT NULL,
    role        text NOT NULL CHECK (role IN ('from', 'via', 'to')),
    geom        geography(Point, 4326) NOT NULL,
    radius_m    integer NOT NULL CHECK (radius_m BETWEEN 200 AND 25000),
    PRIMARY KEY (request_id, seq)
);
CREATE INDEX request_points_geom ON request_points USING gist (geom);

CREATE TABLE trips (
    id          bigserial PRIMARY KEY,
    carrier_id  bigint NOT NULL REFERENCES carriers(user_id),
    route_geom  geography(LineString, 4326) NOT NULL,
    trip_date   date NOT NULL,
    free_m3     numeric(5,1),
    status      text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'done', 'cancelled')),
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX trips_route_geom ON trips USING gist (route_geom);

CREATE TABLE bids (
    id          bigserial PRIMARY KEY,
    request_id  bigint NOT NULL REFERENCES requests(id),
    carrier_id  bigint NOT NULL REFERENCES carriers(user_id),
    price_gel   integer NOT NULL CHECK (price_gel > 0),
    bid_date    date NOT NULL,
    comment     text,
    status      text NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'accepted', 'rejected', 'withdrawn')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (request_id, carrier_id)
);

CREATE TABLE deals (
    id          bigserial PRIMARY KEY,
    request_id  bigint NOT NULL UNIQUE REFERENCES requests(id),
    bid_id      bigint NOT NULL UNIQUE REFERENCES bids(id),
    status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'confirmed_done', 'failed')),
    fail_reason text,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ratings (
    deal_id     bigint NOT NULL REFERENCES deals(id),
    from_user   bigint NOT NULL REFERENCES users(tg_id),
    to_user     bigint NOT NULL REFERENCES users(tg_id),
    score       smallint NOT NULL CHECK (score BETWEEN 1 AND 5),
    text        text,
    created_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (deal_id, from_user)
);

-- Append-only audit log (also the source for future price hints and parser improvements).
CREATE TABLE events (
    id          bigserial PRIMARY KEY,
    actor       bigint,
    type        text NOT NULL,
    payload     jsonb NOT NULL DEFAULT '{}',
    ts          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX events_type_ts ON events (type, ts);
