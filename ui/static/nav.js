"use strict";
// "Full app" sits open beside the page on a wide screen. On a phone it is a menu above the bottom bar, shut until asked for.
(() => {
  const more = document.querySelector(".side details");
  const phone = matchMedia("(max-width: 860px)");
  const settle = () => { more.open = !phone.matches && Boolean(more.querySelector("[aria-current]")); };
  phone.addEventListener("change", settle);
  document.addEventListener("click", (event) => { if (phone.matches && !more.contains(event.target)) more.open = false; });
  document.addEventListener("keydown", (event) => {
    if (!phone.matches || !more.open || event.key !== "Escape") return;
    more.open = false;
    more.querySelector("summary").focus();
  });
  settle();
})();
