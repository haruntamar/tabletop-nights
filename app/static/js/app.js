/* TableTop Nights - behaviour shared by every page: the dark / light switch. */
(function () {
  "use strict";
  var root = document.documentElement;
  var button = document.getElementById("theme-toggle");
  if (!button) return;
  button.addEventListener("click", function () {
    var next = root.dataset.bsTheme === "light" ? "dark" : "light";
    root.dataset.bsTheme = next;
    try { localStorage.setItem("theme", next); } catch (e) { /* private mode: the choice lasts for this page */ }
  });
})();
