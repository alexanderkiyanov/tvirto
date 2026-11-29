// Theme: light by default; the viewer can pick light, dark or "system". Loaded in <head> (no flash).
// Sets <html data-theme="light|dark">, fills every [data-theme-switch] with three buttons and
// fires a "themechange" event on document (the map listens to it).
(function () {
  "use strict";
  const KEY = "theme";
  const media = matchMedia("(prefers-color-scheme: dark)");
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  let pref = ["light", "dark", "system"].includes(read()) ? read() : "light";

  function resolved() { return pref === "system" ? (media.matches ? "dark" : "light") : pref; }
  function apply() {
    const t = resolved();
    if (document.documentElement.dataset.theme !== t) {
      document.documentElement.dataset.theme = t;
      document.dispatchEvent(new CustomEvent("themechange", { detail: t }));
    }
    document.querySelectorAll("[data-theme-switch] button").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.value === pref));
    });
  }
  apply();
  media.addEventListener("change", () => { if (pref === "system") apply(); });

  const OPTIONS = [["light", "☀", "Light theme"], ["dark", "☾", "Dark theme"], ["system", "A", "Theme as on this device"]];
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-theme-switch]").forEach((box) => {
      box.setAttribute("role", "group");
      box.setAttribute("aria-label", "Theme");
      OPTIONS.forEach(([value, icon, label]) => {
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.value = value;
        b.textContent = icon;
        b.title = label;
        b.setAttribute("aria-label", label);
        b.onclick = () => {
          pref = value;
          try { localStorage.setItem(KEY, value); } catch { /* private mode */ }
          apply();
        };
        box.appendChild(b);
      });
    });
    apply();
  });
})();
