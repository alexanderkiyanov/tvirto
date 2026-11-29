// UI strings of the map Mini App. Add a language by adding a key (e.g. "ka") with the same fields.
window.TVIRTO_STRINGS = {
  en: {
    from: "Pickup",
    via: "Stop",
    to: "Drop-off",
    hint: "Tap the map to place the point. Tap again or drag the pin to move it.",
    radius: "Area",
    done: "Done",
    remove: "remove",
    need_both: "Set pickup and drop-off first.",
    max_via: "At most 3 stops.",
  },
};

window.t = (function () {
  const tg = window.Telegram && window.Telegram.WebApp;
  const code = ((tg && tg.initDataUnsafe && tg.initDataUnsafe.user &&
    tg.initDataUnsafe.user.language_code) || "en").slice(0, 2);
  const s = window.TVIRTO_STRINGS[code] || window.TVIRTO_STRINGS.en;
  document.documentElement.lang = window.TVIRTO_STRINGS[code] ? code : "en";
  return (key) => s[key] || window.TVIRTO_STRINGS.en[key] || key;
})();
