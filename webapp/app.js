// Map Mini App: pick pickup / optional stops / drop-off as circles, send them to the bot.
// Payload format is validated server-side by tvirto/route_payload.py (keep in sync).
(function () {
  "use strict";
  const tg = window.Telegram.WebApp;
  tg.ready();
  tg.expand();

  const RADII_M = [200, 500, 1000, 2000, 3000, 5000, 10000, 25000];
  const MAX_VIA = 3;
  const COLORS = { from: "#2e7d32", via: "#f9a825", to: "#c62828" };

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });

  // Vector tiles for Georgia, served from our own host (built by the geodata workflow).
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol("pmtiles", protocol.tile);
  const tiles = "pmtiles://" + new URL("tiles/georgia.pmtiles", location.href).href;

  const map = new maplibregl.Map({
    container: "map",
    center: [43.4, 42.1],
    zoom: 6.4,
    maxBounds: [[39.8, 41.0], [46.8, 43.7]], // same box as route_payload.py
    attributionControl: { compact: true },
    style: {
      version: 8,
      glyphs: "https://protomaps.github.io/basemaps-assets/fonts/{fontstack}/{range}.pbf",
      sources: {
        base: {
          type: "vector",
          url: tiles,
          attribution: '© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a>',
        },
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": "#f4f1ea" } },
        { id: "water", type: "fill", source: "base", "source-layer": "water",
          paint: { "fill-color": "#a8cfe6" } },
        { id: "roads-minor", type: "line", source: "base", "source-layer": "roads",
          filter: ["in", "kind", "minor_road", "medium_road"], minzoom: 11,
          paint: { "line-color": "#ffffff", "line-width": 1.2 } },
        { id: "roads-major", type: "line", source: "base", "source-layer": "roads",
          filter: ["in", "kind", "highway", "major_road"],
          paint: { "line-color": "#f2b968", "line-width": ["interpolate", ["linear"], ["zoom"],
            6, 0.8, 12, 3] } },
        { id: "boundaries", type: "line", source: "base", "source-layer": "boundaries",
          paint: { "line-color": "#9e9e9e", "line-dasharray": [2, 2] } },
        { id: "places", type: "symbol", source: "base", "source-layer": "places",
          layout: { "text-field": ["coalesce", ["get", "name:en"], ["get", "name"]],
            "text-font": ["Noto Sans Regular"], "text-size": 12 },
          paint: { "text-color": "#333333", "text-halo-color": "#ffffff", "text-halo-width": 1 } },
      ],
    },
  });

  // points: [{role, lat, lon, radiusIdx}], kept ordered: from, via..., to
  let points = [];
  let role = "from";
  let selected = null;

  function ordered() {
    const f = points.filter((p) => p.role === "from");
    const v = points.filter((p) => p.role === "via");
    const d = points.filter((p) => p.role === "to");
    return [...f, ...v, ...d];
  }

  function circle(lon, lat, radiusM, steps = 48) {
    const coords = [];
    const dLat = radiusM / 111320;
    const dLon = radiusM / (111320 * Math.cos((lat * Math.PI) / 180));
    for (let i = 0; i <= steps; i++) {
      const a = (i / steps) * 2 * Math.PI;
      coords.push([lon + dLon * Math.cos(a), lat + dLat * Math.sin(a)]);
    }
    return coords;
  }

  function geojson() {
    const list = ordered();
    const features = list.map((p) => ({
      type: "Feature",
      properties: { color: COLORS[p.role] },
      geometry: { type: "Polygon", coordinates: [circle(p.lon, p.lat, RADII_M[p.radiusIdx])] },
    }));
    if (list.length > 1) {
      features.push({
        type: "Feature",
        properties: { color: "#555555", line: true },
        geometry: { type: "LineString", coordinates: list.map((p) => [p.lon, p.lat]) },
      });
    }
    return { type: "FeatureCollection", features };
  }

  function fmtRadius(m) {
    return m >= 1000 ? "±" + m / 1000 + " km" : "±" + m + " m";
  }

  function render() {
    const src = map.getSource("sel");
    if (src) src.setData(geojson());

    const ol = document.getElementById("points");
    ol.innerHTML = "";
    ordered().forEach((p) => {
      const li = document.createElement("li");
      li.textContent = t(p.role) + " " + fmtRadius(RADII_M[p.radiusIdx]);
      li.style.fontWeight = p === selected ? "600" : "400";
      li.onclick = () => { selected = p; render(); };
      const rm = document.createElement("button");
      rm.textContent = t("remove");
      rm.onclick = (e) => {
        e.stopPropagation();
        points = points.filter((x) => x !== p);
        if (selected === p) selected = null;
        render();
      };
      li.appendChild(rm);
      ol.appendChild(li);
    });

    const row = document.getElementById("radius-row");
    row.hidden = !selected;
    if (selected) {
      document.getElementById("radius").value = selected.radiusIdx;
      document.getElementById("radius-value").textContent = fmtRadius(RADII_M[selected.radiusIdx]);
    }

    const ready = points.some((p) => p.role === "from") && points.some((p) => p.role === "to");
    tg.MainButton.setText(t("done"));
    if (ready) tg.MainButton.show(); else tg.MainButton.hide();
  }

  map.on("load", () => {
    map.addSource("sel", { type: "geojson", data: geojson() });
    map.addLayer({ id: "sel-fill", type: "fill", source: "sel", filter: ["!has", "line"],
      paint: { "fill-color": ["get", "color"], "fill-opacity": 0.25 } });
    map.addLayer({ id: "sel-outline", type: "line", source: "sel", filter: ["!has", "line"],
      paint: { "line-color": ["get", "color"], "line-width": 2 } });
    map.addLayer({ id: "sel-route", type: "line", source: "sel", filter: ["has", "line"],
      paint: { "line-color": ["get", "color"], "line-width": 2, "line-dasharray": [2, 2] } });
  });

  map.on("click", (e) => {
    const p = { role, lat: e.lngLat.lat, lon: e.lngLat.lng, radiusIdx: 2 };
    if (role === "via") {
      if (points.filter((x) => x.role === "via").length >= MAX_VIA) return;
      points.push(p);
    } else {
      points = points.filter((x) => x.role !== role);
      points.push(p);
    }
    selected = p;
    render();
  });

  document.querySelectorAll("#roles button").forEach((b) => {
    b.onclick = () => {
      role = b.dataset.role;
      document.querySelectorAll("#roles button").forEach((x) => x.classList.toggle("active", x === b));
    };
  });

  document.getElementById("radius").oninput = (e) => {
    if (!selected) return;
    selected.radiusIdx = Number(e.target.value);
    render();
  };

  tg.MainButton.onClick(() => {
    const list = ordered();
    if (!list.length || list[0].role !== "from" || list[list.length - 1].role !== "to") {
      tg.showAlert(t("need_both"));
      return;
    }
    const payload = {
      v: 1,
      points: list.map((p) => ({
        role: p.role,
        lat: Math.round(p.lat * 1e6) / 1e6,
        lon: Math.round(p.lon * 1e6) / 1e6,
        radius_m: RADII_M[p.radiusIdx],
      })),
    };
    tg.sendData(JSON.stringify(payload));
  });

  render();
})();
