// Draft C: plays the example chat step by step, then restarts. Reduced motion: show it all at once.
(function () {
  "use strict";
  const chat = document.getElementById("chat");
  const msgs = Array.from(chat.querySelectorAll(".msg"));
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    msgs.forEach((m) => m.classList.add("in"));
    return;
  }
  let i = 0;
  function tick() {
    if (i >= msgs.length) {
      setTimeout(() => {
        msgs.forEach((m) => m.classList.remove("in"));
        chat.scrollTop = 0;
        i = 0;
        setTimeout(tick, 700);
      }, 4500);
      return;
    }
    msgs[i].classList.add("in");
    chat.scrollTo({ top: chat.scrollHeight, behavior: "smooth" });
    const delay = msgs[i].classList.contains("me") ? 900 : 1700;
    i++;
    setTimeout(tick, delay);
  }
  setTimeout(tick, 500);
})();
