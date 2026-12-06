/* TableTop Nights, the home page. Numbers that count up, sections that arrive, What to play tonight,
   and the colours of the SQL behind every section. Nothing here is needed to read the page. Without
   JavaScript every number, seat and tile is already in the HTML. */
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

  /* ---- What to play tonight ----
     The members choose how many they are, and the die turns to show that number. Only the game is
     drawn at random, by the server, from the games that members own and that suit that many players.
     Every choice starts a new request, and only the answer to the latest one is shown. */
  var die = document.getElementById("die");
  var again = document.getElementById("suggest");
  var result = document.getElementById("tonight-result");
  var countButtons = document.querySelectorAll(".player-counts .player-count");
  /* how to turn the cube so that face n looks at the reader */
  var FACE = { 1: [0, 0], 2: [0, -90], 3: [-90, 0], 4: [90, 0], 5: [0, 90], 6: [0, 180] };
  var players = die ? parseInt(die.dataset.face, 10) || 4 : 4;
  var spin = 0, latest = 0;

  function turn(face) {
    var f = FACE[face];
    die.style.transform = "rotateX(" + (f[0] - 14) + "deg) rotateY(" + (f[1] + spin + 18) + "deg)";
    die.setAttribute("aria-label", "A die showing " + face);
  }
  function esc(text) {
    return String(text).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function render(data) {
    var g = data.game;
    if (!g) {
      result.innerHTML = '<p class="idle">No member owns a game for ' + esc(data.who) + ".</p>";
    } else {
      result.innerHTML =
        '<a class="name" href="' + esc(g.url) + '">' + esc(g.name) + (g.year ? " <small>" + esc(g.year) + "</small>" : "") + "</a>" +
        (g.categories ? '<p class="kinds">' + esc(g.categories) + "</p>" : "") +
        '<div class="facts">' + g.facts.map(function (f) { return '<span class="fact">' + esc(f) + "</span>"; }).join("") + "</div>" +
        '<p class="notes">' + esc(g.notes.join(". ")) + ".</p>" +
        '<p class="drawn">' + esc(g.drawn) + "</p>";
    }
    result.classList.remove("show");
    void result.offsetWidth;               /* restart the entrance animation */
    result.classList.add("show");
  }
  function suggest(spinTurns) {
    var request = ++latest;
    spin += 360 * spinTurns;
    turn(players);
    var settled = new Promise(function (resolve) { setTimeout(resolve, still || !spinTurns ? 0 : 900); });
    var drawn = fetch(again.dataset.url + "?players=" + players, { headers: { Accept: "application/json" } })
      .then(function (response) {
        if (!response.ok) { throw new Error(response.status); }
        return response.json();
      });
    Promise.all([drawn, settled])
      .then(function (values) { if (request === latest) { render(values[0]); } })
      .catch(function () {
        if (request === latest) { result.innerHTML = '<p class="idle">The suggestion did not arrive. Please try again.</p>'; }
      });
  }
  if (die && again && result) {
    turn(players);
    countButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        players = parseInt(button.dataset.players, 10);
        countButtons.forEach(function (b) { b.setAttribute("aria-pressed", b === button ? "true" : "false"); });
        suggest(0);
      });
    });
    again.addEventListener("click", function () { suggest(1); });
    die.addEventListener("click", function () { suggest(1); });
  }

  /* ---- the light over the hero follows the pointer, like a lamp over a table ---- */
  var hero = document.querySelector(".hero");
  if (hero && !still && window.matchMedia && window.matchMedia("(pointer: fine)").matches) {
    hero.addEventListener("pointermove", function (event) {
      var box = hero.getBoundingClientRect();
      hero.style.setProperty("--mx", ((event.clientX - box.left) / box.width * 100).toFixed(1) + "%");
      hero.style.setProperty("--my", ((event.clientY - box.top) / box.height * 100).toFixed(1) + "%");
    });
  }

  /* ---- the calendar opens at the most recent weeks when it has to scroll ---- */
  document.querySelectorAll(".season-cal").forEach(function (el) { el.scrollLeft = el.scrollWidth; });

  /* ---- colour the SQL of the "Show the SQL" panels ---- */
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
