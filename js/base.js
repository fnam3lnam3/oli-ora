/* juliananeelbauer.com :: shared behaviors. No dependencies, no tracking. */
(function () {
  "use strict";
  var root = document.documentElement;
  var CANON = "juliananeelbauer.com", h = location.hostname;
  if (/^(www\.)?juliananeelbauer\.(net|org|com)$/.test(h) && h !== CANON) { location.replace("https://" + CANON + location.pathname + location.search + location.hash); return; }
  var depth = root.getAttribute("data-depth") || "";   // "" at site root, "../" in /worlds/

  /* ---------- 1. Photo slots ----------
     <figure class="slot" data-slot="tech/technica-2019.jpg" data-label="Technica 2019"></figure>
     Drop the file in assets/photos/ and it appears. Until then the slot is not shown at all
     (v1.0): no grey boxes. A slot marked data-keep shows its label instead. Wrap a photo and
     its caption, or a whole band of photos, in an element with data-photos and that element
     only appears once at least one photo inside it exists. */
  function settle(fig, ok) {
    fig.classList.toggle("missing", !ok);
    fig.classList.add(ok ? "has-photo" : "no-photo");
    for (var g = fig.parentElement && fig.parentElement.closest("[data-photos]"); g; g = g.parentElement && g.parentElement.closest("[data-photos]")) {
      if (ok) g.classList.add("has-photos");
    }
  }
  function hydrateSlots(scope) {
    (scope || document).querySelectorAll("figure.slot[data-slot]").forEach(function (fig) {
      if (fig.querySelector("img")) return;
      var img = new Image();
      img.decoding = "async";   /* not lazy: a hidden slot has to be able to find out its photo exists */
      img.alt = fig.getAttribute("data-alt") || fig.getAttribute("data-label") || "";
      fig.classList.add("missing");
      img.onload = function () { settle(fig, true); };
      img.onerror = function () { settle(fig, false); };
      img.src = depth + "assets/photos/" + fig.getAttribute("data-slot");
      fig.insertBefore(img, fig.firstChild);
    });
  }
  hydrateSlots();
  window.JN = { hydrateSlots: hydrateSlots };

  /* ---------- 1b. Documents (v1.0) ----------
     <a data-doc href="../assets/docs/cv.pdf">Full CV</a> stays hidden until that file exists.
     A shelf or list marked data-docs appears once any document in it does. */
  document.querySelectorAll("a[data-doc]").forEach(function (a) {
    if (!window.fetch) return;
    fetch(a.href, { method: "HEAD" }).then(function (r) {
      if (!r.ok) return;
      a.classList.add("doc-ok");
      var g = a.closest("[data-docs]"); if (g) g.classList.add("has-docs");
    }).catch(function () {});
  });

  /* ---------- 2. Lightbox ----------
     Any element with data-lightbox="#template-id" opens that template's content. */
  var lb = document.createElement("div");
  lb.className = "lightbox";
  lb.setAttribute("role", "dialog");
  lb.setAttribute("aria-modal", "true");
  lb.innerHTML = '<button class="lb-close" aria-label="Close">&times;</button><div class="lb-inner"></div>';
  document.body.appendChild(lb);
  var lastFocus = null;
  function openLightbox(html) {
    lastFocus = document.activeElement;
    lb.querySelector(".lb-inner").innerHTML = html;
    hydrateSlots(lb);
    lb.classList.add("open");
    lb.querySelector(".lb-close").focus();
  }
  function closeLightbox() {
    lb.classList.remove("open");
    if (lastFocus) lastFocus.focus();
  }
  lb.addEventListener("click", function (e) { if (e.target === lb || e.target.classList.contains("lb-close")) closeLightbox(); });
  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-lightbox]");
    if (!t) return;
    e.preventDefault();
    var tpl = document.querySelector(t.getAttribute("data-lightbox"));
    if (tpl) openLightbox(tpl.innerHTML);
  });
  window.JN.openLightbox = openLightbox;

  /* ---------- 2b. Photo galleries from a manifest (v1.0) ----------
     JN.gallery(container, "shell") reads assets/photos/shell/manifest.json, a list of
     {"f": "file.jpg", "alt": "what is in it"}, and fills the container with a mosaic. A tap opens the
     photo large, with arrows (and the left and right keys) to move through the set.
     Add a photo: put the file in that folder and one line in manifest.json. No manifest, no gallery. */
  var activeNav = null;
  document.addEventListener("keydown", function (e) {
    if (!activeNav || !lb.classList.contains("open") || !lb.querySelector(".lb-viewer")) return;
    if (e.key === "ArrowLeft") activeNav(-1); else if (e.key === "ArrowRight") activeNav(1);
  });
  function gallery(el, dir, opts) {
    opts = opts || {};
    if (!el || !window.fetch) return;
    fetch(depth + "assets/photos/" + dir + "/manifest.json").then(function (r) { return r.ok ? r.json() : []; }).then(function (list) {
      if (!list.length) return;
      var base = depth + "assets/photos/" + dir + "/";
      list.forEach(function (it, i) {
        var b = document.createElement("button");
        b.type = "button"; b.setAttribute("aria-label", "Open photo: " + it.alt);
        var img = new Image(); img.loading = "lazy"; img.decoding = "async"; img.alt = it.alt; img.src = base + it.f;
        img.onerror = function () { b.remove(); };
        b.appendChild(img);
        b.addEventListener("click", function () { view(i); });
        el.appendChild(b);
      });
      el.classList.add("has-photos");
      var cur = 0;
      function view(i) {
        cur = (i + list.length) % list.length;
        var it = list[cur];
        openLightbox('<div class="lb-viewer"><button class="lb-prev" aria-label="Previous photo">&lsaquo;</button><figure><img src="' + base + it.f + '" alt="' + it.alt.replace(/"/g, "&quot;") + '"><figcaption>' + it.alt + '</figcaption></figure><button class="lb-next" aria-label="Next photo">&rsaquo;</button></div>');
        lb.querySelector(".lb-prev").onclick = function (e) { e.stopPropagation(); view(cur - 1); };
        lb.querySelector(".lb-next").onclick = function (e) { e.stopPropagation(); view(cur + 1); };
        activeNav = function (d) { view(cur + d); };
      }
    }).catch(function () {});
  }
  window.JN.gallery = gallery;

  /* A scrolling reel from the same kind of manifest: JN.reel(trackEl, "technica"). The track is filled
     twice so the loop is seamless; the reel (its parent) appears once there is at least one photo. */
  function reel(track, dir) {
    if (!track || !window.fetch) return;
    fetch(depth + "assets/photos/" + dir + "/manifest.json").then(function (r) { return r.ok ? r.json() : []; }).then(function (list) {
      if (!list.length) return;
      var base = depth + "assets/photos/" + dir + "/";
      [0, 1].forEach(function (pass) {
        list.forEach(function (it) {
          var fig = document.createElement("figure"); fig.className = "slot has-photo";
          if (pass) fig.setAttribute("aria-hidden", "true");
          var img = new Image(); img.decoding = "async"; img.alt = pass ? "" : it.alt; img.src = base + it.f;
          fig.appendChild(img); track.appendChild(fig);
        });
      });
      var box = track.closest(".reel"); if (box) box.classList.add("has-photos");
    }).catch(function () {});
  }
  window.JN.reel = reel;

  /* ---------- 2c. The gold star amulet (v1.0) ----------
     A small gold star on a ring, the same one that sits in the sky over the hill. Each world that has
     something behind it gets one: JN.star("campfire.html", "Sit by the fire"). Put it in a container
     with { parent: el } or leave it in the corner of the screen. */
  function star(href, label, opts) {
    opts = opts || {};
    var a = document.createElement("a");
    a.className = "jn-star" + (opts.parent ? " inline" : "");
    a.href = href; a.setAttribute("aria-label", label); a.title = label;
    a.innerHTML = '<svg viewBox="0 0 48 58" width="100%" height="100%" aria-hidden="true"><defs>' +
      '<linearGradient id="jsg1" x1="0.1" y1="0" x2="0.9" y2="1"><stop offset="0" stop-color="#fff6c2"/><stop offset=".32" stop-color="#f1c85a"/><stop offset=".62" stop-color="#c9922a"/><stop offset="1" stop-color="#7e5512"/></linearGradient>' +
      '<linearGradient id="jsg2" x1="0.9" y1="0" x2="0.1" y2="1"><stop offset="0" stop-color="#ffe9a0"/><stop offset=".5" stop-color="#e0a93a"/><stop offset="1" stop-color="#a06f1c"/></linearGradient>' +
      '<radialGradient id="jsg3" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff9dc"/><stop offset=".5" stop-color="#d9a640"/><stop offset="1" stop-color="#6e4810"/></radialGradient>' +
      '<clipPath id="jsc"><path d="M24 17 L28.6 27.6 L40 28.8 L31.4 36.6 L33.9 47.8 L24 42 L14.1 47.8 L16.6 36.6 L8 28.8 L19.4 27.6Z"/></clipPath></defs>' +
      '<circle cx="24" cy="8.6" r="5.2" fill="none" stroke="url(#jsg2)" stroke-width="2.4"/><circle cx="24" cy="8.6" r="5.2" fill="none" stroke="#fff3b8" stroke-opacity=".55" stroke-width=".6" transform="translate(-.5 -.5)"/>' +
      '<path d="M24 17 L28.6 27.6 L40 28.8 L31.4 36.6 L33.9 47.8 L24 42 L14.1 47.8 L16.6 36.6 L8 28.8 L19.4 27.6Z" fill="url(#jsg1)" stroke="#6b4510" stroke-width="1" stroke-linejoin="round"/>' +
      '<path d="M24 22.6 L26.9 29.6 L34.3 30.3 L28.7 35.4 L30.4 42.6 L24 38.9 L17.6 42.6 L19.3 35.4 L13.7 30.3 L21.1 29.6Z" fill="url(#jsg3)" stroke="#8d5f17" stroke-width=".5" stroke-linejoin="round"/>' +
      '<path d="M24 17 L19.4 27.6 L8 28.8 M24 17 L28.6 27.6" stroke="#fffbe4" stroke-opacity=".75" stroke-width=".9" fill="none" stroke-linejoin="round"/>' +
      '<g clip-path="url(#jsc)"><rect class="jn-glint" x="-20" y="10" width="9" height="46" fill="#fff" fill-opacity=".7" transform="rotate(24 24 30)"/></g></svg>';
    (opts.parent || document.body).appendChild(a);
    return a;
  }
  window.JN.star = star;

  /* ---------- 3. Toast for small surprises ---------- */
  var toastEl;
  function toast(html, ms) {
    if (!toastEl) { toastEl = document.createElement("div"); toastEl.className = "toast"; toastEl.setAttribute("role", "status"); document.body.appendChild(toastEl); }
    toastEl.innerHTML = html;
    toastEl.classList.add("show");
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(function () { toastEl.classList.remove("show"); }, ms || 6500);
  }
  window.JN.toast = toast;

  /* ---------- 4. Keyboard: Esc closes, H returns to the hill ---------- */
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeLightbox();
    if (e.target.matches("input, textarea, [contenteditable]")) return;
    if ((e.key === "h" || e.key === "H") && !e.metaKey && !e.ctrlKey && depth) window.location.href = depth + "index.html";
  });

  /* ---------- 5. Typed incantations (easter eggs) ---------- */
  var MORSE = { A:".-",B:"-...",C:"-.-.",D:"-..",E:".",F:"..-.",G:"--.",H:"....",I:"..",J:".---",K:"-.-",L:".-..",M:"--",N:"-.",O:"---",P:".--.",Q:"--.-",R:".-.",S:"...",T:"-",U:"..-",V:"...-",W:".--",X:"-..-",Y:"-.--",Z:"--..",0:"-----",1:".----",2:"..---",3:"...--",4:"....-",5:".....",6:"-....",7:"--...",8:"---..",9:"----." };
  function playMorse(text) {
    try {
      var AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
      var ctx = new AC(), t = ctx.currentTime + 0.05, unit = 0.07;
      text.toUpperCase().split("").forEach(function (ch) {
        if (ch === " ") { t += unit * 7; return; }
        (MORSE[ch] || "").split("").forEach(function (s) {
          var o = ctx.createOscillator(), g = ctx.createGain();
          o.frequency.value = 680; o.connect(g); g.connect(ctx.destination);
          var d = s === "." ? unit : unit * 3;
          g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.12, t + 0.005);
          g.gain.setValueAtTime(0.12, t + d - 0.005); g.gain.linearRampToValueAtTime(0, t + d);
          o.start(t); o.stop(t + d + 0.01); t += d + unit;
        });
        t += unit * 2;
      });
    } catch (err) { /* silence is also an answer */ }
  }
  window.JN.playMorse = playMorse;

  var spells = {
    "kb3tag": function () { playMorse("KB3TAG"); toast('<span class="mono">-.- -... ...-- - .- --.</span><br>KB3TAG, listening. 73.'); },
    "socrates": function () { toast("“I know that I know nothing.” Then let us begin.<cite>after Plato, Apology 21d</cite>"); },
    "manuscripts": function () { toast("“Manuscripts don’t burn.”<cite>Bulgakov, The Master and Margarita</cite>"); },
    "gogol": function () { toast("Somewhere on this site a nose is walking around in a uniform. It outranks you.<cite>after Gogol, The Nose (1836)</cite>"); },
    "chekhov": function () { toast("If a radio appears in the first act, it must transmit by the third.<cite>after Chekhov, letter to Lazarev, 1889</cite>"); },
    "humans": function () { window.location.href = depth + "humans.txt"; }
  };
  var buf = "";
  document.addEventListener("keydown", function (e) {
    if (e.target.matches("input, textarea, [contenteditable]") || e.key.length !== 1) return;
    buf = (buf + e.key.toLowerCase()).slice(-16);
    Object.keys(spells).forEach(function (k) { if (buf.endsWith(k)) { buf = ""; spells[k](); } });
  });

  /* Konami code: the trapdoor to the backstage */
  var konami = ["ArrowUp","ArrowUp","ArrowDown","ArrowDown","ArrowLeft","ArrowRight","ArrowLeft","ArrowRight","b","a"], ki = 0;
  document.addEventListener("keydown", function (e) {
    ki = (e.key === konami[ki]) ? ki + 1 : (e.key === konami[0] ? 1 : 0);
    if (ki === konami.length) { ki = 0; toast('A trapdoor opens. <a href="' + depth + 'worlds/backstage.html" style="color:#c9a24a">Descend to the backstage ↓</a>', 12000); }
  });

  /* ---------- 6. A note for those who open the console ---------- */
  if (window.console && console.log) {
    console.log("%cHello, fellow builder.", "font:600 16px Georgia,serif;color:#b5532f");
    console.log("No frameworks, no trackers, no cookies. View source freely.\nMachine-readable: /llms.txt  /api/profile.json  /sitemap.xml\nTry typing: socrates, kb3tag, chekhov, gogol, manuscripts. Or the old code.");
  }

  /* ---------- 7. Entry fade from the color of the path you walked ---------- */
  try {
    var c = sessionStorage.getItem("jn-path-color");
    if (c && depth) {
      var veil = document.createElement("div");
      veil.style.cssText = "position:fixed;inset:0;z-index:999;pointer-events:none;background:" + c + ";transition:opacity 1.1s cubic-bezier(.2,.7,.1,1)";
      document.body.appendChild(veil);
      requestAnimationFrame(function () { requestAnimationFrame(function () { veil.style.opacity = "0"; }); });
      setTimeout(function () { veil.remove(); }, 1300);
      sessionStorage.removeItem("jn-path-color");
    }
  } catch (err) {}
})();
