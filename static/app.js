/* app.js - theme toggle, search, filters. No dependencies. */
(function () {
  "use strict";

  // ---------- theme ----------
  var KEY = "sl-theme";
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.innerHTML = t === "dark"
        ? '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/></svg>'
        : '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/></svg>';
    }
  }
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  applyTheme(saved || (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

  var toggle = document.getElementById("theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(KEY, next); } catch (e) {}
    });
  }

  // ---------- search ----------
  var panel = document.getElementById("search-panel");
  var input = document.getElementById("search-input");
  var results = document.getElementById("search-results");
  var openBtn = document.getElementById("search-open");
  var INDEX = null;

  function loadIndex(cb) {
    if (INDEX) { cb(INDEX); return; }
    fetch("/search-index.json")
      .then(function (r) { return r.json(); })
      .then(function (d) { INDEX = d; cb(d); })
      .catch(function () { INDEX = []; cb([]); });
  }

  function openPanel() {
    if (!panel) return;
    panel.hidden = false;
    loadIndex(function () {});
    if (input) { input.focus(); input.select(); }
  }
  function closePanel() { if (panel) panel.hidden = true; }

  if (openBtn) openBtn.addEventListener("click", function () {
    if (panel && !panel.hidden) { closePanel(); } else { openPanel(); }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { closePanel(); }
    if ((e.key === "/" || (e.key === "k" && (e.metaKey || e.ctrlKey))) &&
        document.activeElement && document.activeElement.tagName !== "INPUT") {
      e.preventDefault(); openPanel();
    }
  });

  if (input) {
    input.addEventListener("input", function () {
      var q = input.value.trim().toLowerCase();
      if (!q) { results.innerHTML = ""; return; }
      loadIndex(function (idx) {
        var hits = idx.filter(function (it) {
          return (it.t || "").toLowerCase().indexOf(q) !== -1 ||
                 (it.d || "").toLowerCase().indexOf(q) !== -1;
        }).slice(0, 12);
        if (!hits.length) {
          results.innerHTML = '<p class="empty" style="padding:1rem 0">No matches.</p>';
          return;
        }
        results.innerHTML = hits.map(function (h) {
          return '<a href="' + h.u + '"><span class="r-k">' + h.k + '</span>' +
                 '<span class="r-t"></span><span class="r-d"></span></a>';
        }).join("");
        var nodes = results.querySelectorAll("a");
        hits.forEach(function (h, i) {
          nodes[i].querySelector(".r-t").textContent = h.t;
          nodes[i].querySelector(".r-d").textContent = h.d || "";
        });
      });
    });
  }

  document.addEventListener("click", function (e) {
    if (!panel || panel.hidden) return;
    if (!panel.contains(e.target) && e.target !== openBtn) closePanel();
  });

  // ---------- collection filters ----------
  var grid = document.getElementById("collection-grid");
  var emptyMsg = document.getElementById("collection-empty");
  var filterRoot = document.querySelector("[data-filter-root]");

  if (grid && filterRoot) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
    var cats = {};
    var cardCats = cards.map(function (c) {
      var list = Array.prototype.slice.call(c.querySelectorAll(".badge[data-cat]"))
        .map(function (b) { return b.getAttribute("data-cat"); })
        .filter(function (n) { return n && n !== "for"; });
      list.forEach(function (n) { cats[n] = (cats[n] || 0) + 1; });
      return list;
    });
    Object.keys(cats).sort().forEach(function (name) {
      var btn = document.createElement("button");
      btn.className = "chip";
      btn.textContent = name;
      btn.setAttribute("data-filter", name);
      filterRoot.appendChild(btn);
    });

    filterRoot.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-filter]");
      if (!btn) return;
      filterRoot.querySelectorAll(".chip").forEach(function (c) { c.classList.remove("active"); });
      btn.classList.add("active");
      var f = btn.getAttribute("data-filter");
      var shown = 0;
      cards.forEach(function (c, i) {
        var match = f === "all" || cardCats[i].indexOf(f) !== -1;
        c.style.display = match ? "" : "none";
        if (match) shown++;
      });
      if (emptyMsg) emptyMsg.hidden = shown !== 0;
    });
  }
})();
