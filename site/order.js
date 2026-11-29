// Order page: panel preview. Nothing here is sent anywhere: the selects only drive the map
// preview (road route from our own OSRM); the real request is created in @tvirtobot.
(function () {
  "use strict";

  // Town centres, [lon, lat]. Areas only, like the bot: no street addresses.
  const TOWNS = {
    Tbilisi: [44.793, 41.715], Rustavi: [45.0, 41.549], Mtskheta: [44.718, 41.845],
    Gori: [44.108, 41.984], Khashuri: [43.599, 41.994], Borjomi: [43.381, 41.84],
    Zestaponi: [43.042, 42.11], Kutaisi: [42.699, 42.267], Samtredia: [42.338, 42.154],
    Senaki: [42.067, 42.27], Zugdidi: [41.871, 42.509], Poti: [41.672, 42.146],
    Kobuleti: [41.778, 41.821], Batumi: [41.637, 41.642], Telavi: [45.477, 41.919],
    Akhaltsikhe: [42.982, 41.639],
  };
  const LABELLED = ["Tbilisi", "Kutaisi", "Batumi", "Gori", "Zugdidi", "Telavi", "Poti", "Rustavi"];
  const OSRM = new URL("/osrm/route/v1/driving/", location.href).href;
  const TILES = "pmtiles://" + new URL("/app/tiles/georgia.pmtiles", location.href).href;
  // Map colours follow the site theme (theme.js sets html[data-theme] and fires "themechange").
  const PALETTE = {
    light: { bg: "#eef1f5", water: "#c3d9ef", minor: "#ffffff", major: "#f6c983", border: "#9aa6b8", route: "#1d4ed8", casing: "#ffffff" },
    dark: { bg: "#121a26", water: "#1b2c42", minor: "#1f2a3a", major: "#4b4a40", border: "#4b5a70", route: "#7ea2ff", casing: "#0c111a" },
  };
  const theme = () => (document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  let C = PALETTE[theme()];

  const $ = (id) => document.getElementById(id);
  const sel = { from: $("from"), via: $("via"), to: $("to") };
  Object.values(sel).forEach((s) => {
    Object.keys(TOWNS).forEach((name) => s.add(new Option(name, name)));
  });
  sel.from.value = "Tbilisi";
  sel.via.value = "Gori";
  sel.to.value = "Kutaisi";

  // tabs and radio-like groups
  document.querySelectorAll(".tab").forEach((t) => {
    t.onclick = () => {
      document.querySelectorAll(".tab").forEach((x) => {
        x.classList.toggle("active", x === t);
        x.setAttribute("aria-selected", String(x === t));
      });
      document.querySelectorAll(".tabpane").forEach((p) => { p.hidden = p.dataset.pane !== t.dataset.tab; });
    };
  });
  document.querySelectorAll('[role="radiogroup"]').forEach((g) => {
    g.querySelectorAll('[role="radio"]').forEach((b) => {
      b.onclick = () => g.querySelectorAll('[role="radio"]').forEach((x) => x.setAttribute("aria-checked", String(x === b)));
    });
  });

  const viaRow = $("via-row");
  $("via-add").onclick = () => { viaRow.hidden = false; $("via-add").disabled = true; update(); };
  $("via-remove").onclick = (e) => { e.preventDefault(); viaRow.hidden = true; $("via-add").disabled = false; update(); };
  $("swap").onclick = () => { const a = sel.from.value; sel.from.value = sel.to.value; sel.to.value = a; update(); };
  Object.values(sel).forEach((s) => { s.onchange = update; });

  // map
  let map = null;
  const markers = [];
  try {
    maplibregl.setWorkerUrl(new URL("/vendor/maplibre-gl-csp-worker.js", location.href).href);
    const protocol = new pmtiles.Protocol();
    maplibregl.addProtocol("pmtiles", protocol.tile);
    map = new maplibregl.Map({
      container: "map",
      bounds: [[41.3, 41.3], [46.2, 42.9]],
      fitBoundsOptions: { padding: 30 },
      maxBounds: [[39.8, 40.6], [47.2, 44.0]],
      attributionControl: { compact: true },
      cooperativeGestures: matchMedia("(max-width: 860px)").matches,
      style: {
        version: 8,
        sources: { base: { type: "vector", url: TILES,
          attribution: '© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a>' } },
        layers: [
          { id: "bg", type: "background", paint: { "background-color": C.bg } },
          { id: "water", type: "fill", source: "base", "source-layer": "water", paint: { "fill-color": C.water } },
          { id: "roads-minor", type: "line", source: "base", "source-layer": "roads", minzoom: 10,
            filter: ["in", "kind", "minor_road", "medium_road"], paint: { "line-color": C.minor, "line-width": 1 } },
          { id: "roads-major", type: "line", source: "base", "source-layer": "roads",
            filter: ["in", "kind", "highway", "major_road"],
            paint: { "line-color": C.major, "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.8, 12, 3] } },
          { id: "boundaries", type: "line", source: "base", "source-layer": "boundaries",
            paint: { "line-color": C.border, "line-dasharray": [2, 2] } },
        ],
      },
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    // City names as HTML labels: no glyph server needed, CSP stays 'self'.
    LABELLED.forEach((name) => {
      const el = document.createElement("div");
      el.className = "city";
      el.textContent = name;
      new maplibregl.Marker({ element: el, anchor: "left", offset: [-3, 0] }).setLngLat(TOWNS[name]).addTo(map);
    });
    map.on("load", () => {
      map.addSource("route", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: "route-casing", type: "line", source: "route", filter: ["!=", ["get", "straight"], true], layout: { "line-cap": "round", "line-join": "round" },
        paint: { "line-color": C.casing, "line-width": 8, "line-opacity": 0.9 } });
      map.addLayer({ id: "route", type: "line", source: "route", filter: ["!=", ["get", "straight"], true], layout: { "line-cap": "round", "line-join": "round" },
        paint: { "line-color": C.route, "line-width": 4.5 } });
      map.addLayer({ id: "route-straight", type: "line", source: "route", filter: ["==", ["get", "straight"], true],
        paint: { "line-color": C.route, "line-width": 2, "line-dasharray": [2, 2] } });
      update();
    });
    document.addEventListener("themechange", () => {
      C = PALETTE[theme()];
      if (!map.isStyleLoaded()) return;
      map.setPaintProperty("bg", "background-color", C.bg);
      map.setPaintProperty("water", "fill-color", C.water);
      map.setPaintProperty("roads-minor", "line-color", C.minor);
      map.setPaintProperty("roads-major", "line-color", C.major);
      map.setPaintProperty("boundaries", "line-color", C.border);
      map.setPaintProperty("route-casing", "line-color", C.casing);
      map.setPaintProperty("route", "line-color", C.route);
      map.setPaintProperty("route-straight", "line-color", C.route);
    });
  } catch (err) {
    $("map").classList.add("no-map");
  }

  let seq = 0;
  function stops() {
    const list = [["from", sel.from.value]];
    if (!viaRow.hidden) list.push(["via", sel.via.value]);
    list.push(["to", sel.to.value]);
    return list;
  }

  async function update() {
    const list = stops();
    const info = $("route-info");
    if (list[0][1] === list[list.length - 1][1]) {
      info.textContent = "Pickup and drop-off are the same town — fine for moves across town.";
    } else {
      info.textContent = "";
    }
    if (!map || !map.getSource("route")) return;

    markers.splice(0).forEach((m) => m.remove());
    list.forEach(([role, name]) => {
      const el = document.createElement("div");
      el.className = "mk mk-" + role;
      el.textContent = name;
      markers.push(new maplibregl.Marker({ element: el, anchor: "bottom" }).setLngLat(TOWNS[name]).addTo(map));
    });

    const coords = list.map(([, n]) => TOWNS[n]);
    const b = coords.reduce((acc, c) => acc.extend(c), new maplibregl.LngLatBounds(coords[0], coords[0]));
    map.fitBounds(b, { padding: { top: 70, bottom: 70, left: 70, right: 70 }, maxZoom: 10, duration: 600 });

    const straight = { type: "Feature", properties: { straight: true }, geometry: { type: "LineString", coordinates: coords } };
    map.getSource("route").setData({ type: "FeatureCollection", features: [straight] });
    if (new Set(list.map((x) => x[1])).size < 2) return;

    const my = ++seq;
    try {
      const r = await fetch(OSRM + coords.map((c) => c.join(",")).join(";") + "?overview=full&geometries=geojson");
      const d = await r.json();
      if (my !== seq || d.code !== "Ok") return;
      const best = d.routes[0];
      map.getSource("route").setData({ type: "Feature", properties: {}, geometry: best.geometry });
      const min = Math.round(best.duration / 60);
      info.textContent = "About " + Math.round(best.distance / 1000) + " km · " +
        Math.floor(min / 60) + " h " + (min % 60) + " min by road. Drivers going this way will see your request.";
    } catch { /* keep the straight line */ }
  }
})();
