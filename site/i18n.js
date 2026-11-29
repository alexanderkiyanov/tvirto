// Site translations. English text is in the HTML; other languages load i18n/<lang>.json
// (same keys as the data-i18n attributes). Add a language: create i18n/<lang>.json and list it
// in i18n/languages.json. The first entry in languages.json is the default.
// Paths are resolved next to this script, so pages in subfolders (/how/, /about/) work too.
(async function () {
  "use strict";
  const base = new URL("i18n/", document.currentScript.src).href;
  const sel = document.getElementById("lang");
  if (!sel) return;
  let langs;
  try {
    langs = await (await fetch(base + "languages.json")).json();
  } catch {
    langs = [{ code: "en", name: "English" }];
  }
  const codes = langs.map((l) => l.code);
  const saved = (() => { try { return localStorage.getItem("lang"); } catch { return null; } })();
  const browser = (navigator.language || "").slice(0, 2);
  const lang = [saved, browser].find((c) => c && codes.includes(c)) || codes[0];

  langs.forEach((l) => {
    const o = document.createElement("option");
    o.value = l.code;
    o.textContent = l.name;
    sel.appendChild(o);
  });
  sel.value = lang;
  sel.hidden = langs.length < 2;
  sel.onchange = () => {
    try { localStorage.setItem("lang", sel.value); } catch { /* private mode */ }
    location.reload();
  };

  if (lang === "en") return;
  try {
    const dict = await (await fetch(base + lang + ".json")).json();
    document.documentElement.lang = lang;
    // Keys ending in _html may contain <b> only; everything else is plain text.
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const v = dict[el.dataset.i18n];
      if (!v) return;
      if (el.dataset.i18n.endsWith("_html")) {
        el.textContent = "";
        v.split(/(<b>.*?<\/b>)/).forEach((part) => {
          const m = part.match(/^<b>(.*)<\/b>$/);
          el.append(m ? Object.assign(document.createElement("b"), { textContent: m[1] }) : part);
        });
      } else {
        el.textContent = v;
      }
    });
  } catch { /* keep English */ }
})();
