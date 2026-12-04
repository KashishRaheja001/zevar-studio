/* Runs in <head> before the page paints, so the chosen look never flashes the default one.
   Classic script on purpose (not a module): it must block rendering for a few microseconds. */
(function () {
  var THEMES = {
    royal:   { name: "Royal",   desc: "Wine, antique gold, ivory. Classic jewellery house.", color: "#4a0e25", sw: ["#4a0e25", "#c6a04c", "#faf5ea"], fonts: "" },
    pearl:   { name: "Pearl",   desc: "Modern and light. Cool white with sapphire ink.", color: "#ffffff", sw: ["#ffffff", "#22407a", "#8fa6d8"], fonts: "family=Instrument+Serif&family=Manrope:wght@400;500;600;700" },
    blush:   { name: "Blush",   desc: "Soft and warm. Rose gold on cream.", color: "#fffdfc", sw: ["#fdf6f3", "#a1304f", "#c98b7b"], fonts: "family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=DM+Sans:wght@400;500;700" },
    emerald: { name: "Emerald", desc: "Fresh and confident. Mint white, emerald, champagne.", color: "#ffffff", sw: ["#f4f8f5", "#0e5a45", "#b8913a"], fonts: "family=Bricolage+Grotesque:wght@500;600;700&family=Figtree:wght@400;500;600;700" }
  };
  var KEY = "zevar-theme";
  // The operator chooses the default look (and whether visitors may switch) in Admin > Settings; /site-config.js carries it.
  var SITE = window.ZEVAR_SITE || {};
  var pick = THEMES[SITE.theme] ? SITE.theme : "royal";
  var LOCKED = SITE.picker === false;
  if (!LOCKED) {
    try {
      var q = new URLSearchParams(location.search).get("theme");
      var saved = localStorage.getItem(KEY);
      if (q && THEMES[q]) { pick = q; try { localStorage.setItem(KEY, q); } catch (e) {} }
      else if (saved && THEMES[saved]) pick = saved;
    } catch (e) {}
  }

  function apply(id) {
    var t = THEMES[id] || THEMES.royal;
    var root = document.documentElement;
    if (id === "royal") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", id);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", t.color);
    if (t.fonts && !document.querySelector('link[data-theme-font="' + id + '"]')) {
      var l = document.createElement("link");
      l.rel = "stylesheet"; l.setAttribute("data-theme-font", id);
      l.href = "https://fonts.googleapis.com/css2?" + t.fonts + "&display=swap";
      document.head.appendChild(l);
    }
    return id;
  }

  window.ZEVAR_THEMES = THEMES;
  window.ZEVAR_THEME_APPLY = function (id) {
    if (!THEMES[id]) return pick;
    pick = apply(id);
    try { localStorage.setItem(KEY, id); } catch (e) {}
    return pick;
  };
  window.ZEVAR_THEME_PREVIEW = function (id) { if (THEMES[id]) apply(id); };   // try a look without remembering it
  window.ZEVAR_THEME_RESET = function () { apply(pick); };
  window.ZEVAR_THEME_LOCKED = LOCKED;
  window.ZEVAR_THEME_CURRENT = function () { return pick; };
  apply(pick);
})();
