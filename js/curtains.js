/* juliananeelbauer.com :: curtains.
   JN.curtains("theater", { sub: "..." }) draws plush red velvet curtains over the whole page, with an "Opening Soon!" sign
   hung where they meet. The page stays closed until assets/data/curtains.json says "open" for it. Preview any time with ?curtain=open. */
(function () {
  "use strict";
  var depth = document.documentElement.getAttribute("data-depth") || "";
  function curtains(name, opts) {
    opts = opts || {};
    var preview = /[?&]curtain=open\b/.test(location.search);
    var el = null;
    function close() {
      if (el) return;
      document.body.classList.add("curtain-closed");
      var main = document.getElementById("main"); if (main) { main.setAttribute("inert", ""); main.setAttribute("aria-hidden", "true"); }
      el = document.createElement("div"); el.className = "curtains"; el.setAttribute("role", "status");
      el.innerHTML = '<div class="cur-panel cur-l"></div><div class="cur-panel cur-r"></div><div class="cur-seam"></div><div class="cur-foot"></div><div class="cur-valance"></div>' +
        '<div class="cur-sign"><div class="cur-plate"><i></i><i></i><b>Opening Soon!</b><span>' + (opts.sub || "Almost ready") + '</span></div></div>';
      document.body.appendChild(el);
    }
    function open(animate) {
      document.body.classList.remove("curtain-closed");
      var main = document.getElementById("main"); if (main) { main.removeAttribute("inert"); main.removeAttribute("aria-hidden"); }
      if (!el) return;
      if (!animate) { el.remove(); el = null; return; }
      void el.offsetWidth; el.classList.add("opening"); var e = el; el = null; setTimeout(function () { e.remove(); }, 3800);
    }
    close();                                   /* closed first, so nothing shows before the answer arrives */
    if (!window.fetch) return;
    fetch(depth + "assets/data/curtains.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (cfg) {
      if (cfg && cfg[name] === "open") open(false);
      else if (preview) setTimeout(function () { open(true); }, 600);
    });
  }
  window.JN = window.JN || {}; window.JN.curtains = curtains;
})();
