(function () {
  var button = document.querySelector(".menu-button");
  var menu = document.getElementById("menu");
  if (!button || !menu) return;
  function set(open) {
    button.setAttribute("aria-expanded", String(open));
    button.textContent = open ? button.dataset.close : button.dataset.open;
    menu.classList.toggle("open", open);
  }
  function isOpen() { return button.getAttribute("aria-expanded") === "true"; }
  button.addEventListener("click", function () { set(!isOpen()); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && isOpen()) { set(false); button.focus(); }
  });
  // A same-page link leaves the page loaded, so close the menu on every choice.
  menu.addEventListener("click", function (e) { if (e.target.closest("a") && isOpen()) set(false); });
})();
