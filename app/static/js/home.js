/* TableTop Nights - the home page: numbers that count up, sections that arrive, the die, and the
   SQL behind every section. Nothing here is needed to read the page: without JavaScript every
   number, seat and tile is already in the HTML. */
(function () {
  "use strict";
  var root = document.documentElement;
  var still = root.dataset.motion === "off" ||
    (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  /* ---- sections arrive as they are scrolled to ---- */
  var revealed = document.querySelectorAll(".reveal");
  if (still || !("IntersectionObserver" in window)) {
    revealed.forEach(function (el) { el.classList.add("in"); });
  } else {
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("in"); seen.unobserve(entry.target); }
      });
    }, { threshold: 0.12 });
    revealed.forEach(function (el) { seen.observe(el); });
  }

  /* ---- numbers count up to the value the server rendered ---- */
  function countUp(el) {
    var target = parseInt(el.dataset.count, 10);
    if (!target || still) { return; }
    var start = performance.now(), duration = 1100 + Math.min(900, target / 3);
    el.textContent = "0";
    function frame(now) {
      var t = Math.min(1, (now - start) / duration);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = Math.round(target * eased).toLocaleString("en-US");
      if (t < 1) { requestAnimationFrame(frame); }
    }
    requestAnimationFrame(frame);
  }
  var counters = document.querySelectorAll("[data-count]");
  if (!still && "IntersectionObserver" in window) {
    var counted = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { countUp(entry.target); counted.unobserve(entry.target); }
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { counted.observe(el); });
  }

  /* ---- the die: roll for the number of players, get a game from the catalog ---- */
  var die = document.getElementById("die");
  var rollButton = document.getElementById("roll");
  var result = document.getElementById("roll-result");
  /* how to turn the cube so that face n looks at the reader */
  var FACE = { 1: [0, 0], 2: [0, -90], 3: [-90, 0], 4: [90, 0], 5: [0, 90], 6: [0, 180] };
  var spinX = 0, spinY = 0, rolling = false;

  function show(face) {
    var f = FACE[face];
    die.style.transform = "rotateX(" + (f[0] + spinX - 14) + "deg) rotateY(" + (f[1] + spinY + 18) + "deg)";
  }
  function esc(text) {
    return String(text).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fact(text) { return '<span class="fact">' + esc(text) + "</span>"; }
  function render(data) {
    var n = data.players, g = data.game;
    var who = n === 1 ? "one player" : n + " players";
    if (!g) {
      result.innerHTML = '<div class="for">For ' + who + '</div><div class="idle">Nobody owns a game for that many players. Roll again.</div>';
    } else {
      var facts = [g.players + " players", g.minutes + " min", g.age + "+"];
      if (g.rating !== null) { facts.push("★ " + g.rating.toFixed(1)); }
      facts.push(g.owners + (g.owners === 1 ? " owner" : " owners"));
      facts.push(g.times_played ? "played " + g.times_played + (g.times_played === 1 ? " time" : " times") : "never played here yet");
      result.innerHTML =
        '<div class="for">For ' + who + "</div>" +
        '<a class="name" href="' + esc(g.url) + '">' + esc(g.name) + (g.year ? ' <small style="opacity:.55;font-weight:500">' + esc(g.year) + "</small>" : "") + "</a>" +
        '<div class="facts">' + facts.map(fact).join("") + "</div>" +
        '<div class="drawn">Drawn from ' + g.candidates + " owned games that fit" + (g.categories ? " · " + esc(g.categories) : "") + "</div>";
    }
    result.classList.remove("show");
    void result.offsetWidth;               /* restart the entrance animation */
    result.classList.add("show");
  }
  function roll() {
    if (rolling) { return; }
    rolling = true;
    rollButton.disabled = true;
    var face = 1 + Math.floor(Math.random() * 6);
    spinX += 360 * (1 + Math.floor(Math.random() * 2));
    spinY += 360 * (1 + Math.floor(Math.random() * 2));
    show(face);
    var landed = new Promise(function (resolve) { setTimeout(resolve, still ? 0 : 1250); });
    var drawn = fetch(rollButton.dataset.url + "?players=" + face, { headers: { Accept: "application/json" } })
      .then(function (response) { return response.json(); });
    Promise.all([drawn, landed]).then(function (values) { render(values[0]); })
      .catch(function () { result.innerHTML = '<div class="idle">The catalog did not answer. Try again.</div>'; })
      .then(function () { rolling = false; rollButton.disabled = false; });
  }
  if (die && rollButton && result) {
    show(parseInt(die.dataset.face, 10) || 4);
    rollButton.addEventListener("click", roll);
    die.addEventListener("click", roll);
  }

  /* ---- the light in the hero follows the pointer, and the card leans towards it ---- */
  var hero = document.querySelector(".hero");
  var card = document.querySelector(".roll-card");
  if (hero && !still && window.matchMedia && window.matchMedia("(pointer: fine)").matches) {
    hero.addEventListener("pointermove", function (event) {
      var box = hero.getBoundingClientRect();
      var x = (event.clientX - box.left) / box.width, y = (event.clientY - box.top) / box.height;
      hero.style.setProperty("--mx", (x * 100).toFixed(1) + "%");
      hero.style.setProperty("--my", (y * 100).toFixed(1) + "%");
      if (card) {
        card.style.setProperty("--ty", ((x - 0.5) * 7).toFixed(2) + "deg");
        card.style.setProperty("--tx", ((0.5 - y) * 6).toFixed(2) + "deg");
      }
    });
    hero.addEventListener("pointerleave", function () {
      if (card) { card.style.setProperty("--ty", "0deg"); card.style.setProperty("--tx", "0deg"); }
    });
  }

  /* ---- the calendar opens at the most recent weeks when it has to scroll ---- */
  document.querySelectorAll(".season-cal").forEach(function (el) { el.scrollLeft = el.scrollWidth; });

  /* ---- colour the SQL of the "see the SQL" panels ---- */
  var KEYWORDS = "SELECT|FROM|WHERE|JOIN|LEFT|RIGHT|FULL|OUTER|INNER|ON|AND|OR|NOT|AS|GROUP BY|ORDER BY|HAVING|LIMIT|OFFSET|" +
    "WITH|CASE|WHEN|THEN|ELSE|END|IS|NULL|IN|EXISTS|BETWEEN|DESC|ASC|OVER|PARTITION BY|FILTER|DISTINCT|UNION ALL|" +
    "NULLS LAST|AT TIME ZONE|INSERT INTO|VALUES|RETURNING|UPDATE|SET|DELETE";
  var token = new RegExp("(--[^\\n]*)|('(?:[^']|'')*')|(%\\(\\w+\\)s|%s)|\\b(" + KEYWORDS.replace(/ /g, "\\s+") + ")\\b|\\b([A-Za-z_]+)(?=\\()", "g");
  document.querySelectorAll("pre.sql-code").forEach(function (pre) {
    var raw = pre.textContent, out = "", last = 0, m;
    token.lastIndex = 0;
    while ((m = token.exec(raw)) !== null) {
      var kind = m[1] ? "cm" : m[2] ? "st" : m[3] ? "pm" : m[4] ? "kw" : "fn";
      out += esc(raw.slice(last, m.index)) + '<span class="' + kind + '">' + esc(m[0]) + "</span>";
      last = token.lastIndex;
    }
    pre.innerHTML = out + esc(raw.slice(last));
  });
})();
