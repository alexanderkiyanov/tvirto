// Site translations. English text is in the HTML; other languages load i18n/<lang>.json
// (same keys as the data-i18n attributes). Add a language: create i18n/<lang>.json and list it
// in i18n/languages.json. The first entry in languages.json is the default.
(async function () {
  "use strict";
  const sel = document.getElementById("lang");
  let langs;
  try {
    langs = await (await fetch("i18n/languages.json")).json();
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
    const dict = await (await fetch("i18n/" + lang + ".json")).json();
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const v = dict[el.dataset.i18n];
      if (v) el.textContent = v;
    });
  } catch { /* keep English */ }
})();
