/* Floor booth: a glass geodesic of twenty faces, each face a playlist.
   It floats and turns in the lights, and turns to other sides as the cursor moves left or right (or a finger drags across). Touch a face and it holds still while that playlist opens;
   touch anywhere else and it floats and turns again.
   Today's twenty come from the master list in assets/data/playlists.json: face i shows
   master[(i + day) % length], so every face moves one playlist ahead each day.
   Spotify loads only when a playlist is opened. Nothing else leaves the page. */
(function () {
  "use strict";
  var wrap = document.getElementById("geo-wrap");
  if (!wrap) return;
  var cv = document.getElementById("geo"), ctx = cv.getContext("2d");
  var tip = document.getElementById("geo-tip"), panel = document.getElementById("geo-panel");
  var listEl = document.getElementById("geo-list");
  var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var depth = document.documentElement.getAttribute("data-depth") || "";

  /* ---------- which playlists today ---------- */
  function dayNumber() {
    var q = /[?&]day=(-?\d+)/.exec(location.search);
    if (q) return parseInt(q[1], 10);
    var d = new Date();
    return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5);
  }
  var picks = [];

  /* ---------- the solid ---------- */
  var P = (1 + Math.sqrt(5)) / 2, V = [], F = [];
  [[0, 1, P], [0, -1, P], [0, 1, -P], [0, -1, -P], [1, P, 0], [-1, P, 0], [1, -P, 0], [-1, -P, 0], [P, 0, 1], [-P, 0, 1], [P, 0, -1], [-P, 0, -1]].forEach(function (v) { V.push(v); });
  function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); }
  for (var i = 0; i < 12; i++) for (var j = i + 1; j < 12; j++) for (var k = j + 1; k < 12; k++)
    if (Math.abs(dist(V[i], V[j]) - 2) < .01 && Math.abs(dist(V[j], V[k]) - 2) < .01 && Math.abs(dist(V[i], V[k]) - 2) < .01) F.push([i, j, k]);
  /* twenty distinct colors, spread around the wheel */
  var HUE = F.map(function (_, n) { return (n * 137.5) % 360; });

  var W = 0, H = 0, dpr = 1, R = 0, cxp = 0, cyp = 0;
  var yaw = 0, yawTarget = 0, lastX = null, dragged = 0, over = false;
  var rot = 0, spin = 1, spinTarget = 1, last = 0, selected = -1, hover = -1, hitFaces = [];

  function size() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = wrap.clientWidth; W = w; H = Math.round(Math.min(w, 700) * 0.95);
    cv.style.height = H + "px";
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    R = Math.min(W, H) * 0.5; cxp = W / 2; cyp = H / 2;
  }

  var STAND = Math.atan2(P, 1);   /* stand it on a vertex, so every face can be turned to the front */
  function project(a) {
    var b = 0.25, cs = Math.cos(STAND), sn = Math.sin(STAND);
    return V.map(function (v) {
      var vy = v[1] * cs + v[2] * sn, vz = -v[1] * sn + v[2] * cs;
      var x = v[0] * Math.cos(a) + vz * Math.sin(a), z = -v[0] * Math.sin(a) + vz * Math.cos(a);
      var y = vy * Math.cos(b) - z * Math.sin(b), z2 = vy * Math.sin(b) + z * Math.cos(b);
      return [x, y, z2];
    });
  }

  function draw(ms) {
    var t = ms / 1000, dt = last ? Math.min(0.05, t - last) : 0; last = t;
    spin += (spinTarget - spin) * Math.min(1, dt * 4);
    if (!over) yawTarget += dt * spin * 0.23;   /* slow idle turn, sideways only */
    yaw = still ? yawTarget : yaw + (yawTarget - yaw) * Math.min(1, dt * 10);
    var bob = Math.sin(t * 0.7) * R * 0.035;
    var pts = project(yaw), s = R * 0.66 / 1.9, cy = cyp + bob;
    function scr(p) { var k = 4.5 / (4.5 + p[2]); return [cxp + p[0] * s * k * 1.0, cy + p[1] * s * k * 1.0]; }
    ctx.clearRect(0, 0, W, H);

    /* halo behind the glass, in the color of whatever is selected or drifting past */
    var hh = selected >= 0 ? HUE[selected] : (t * 24) % 360;
    var g = ctx.createRadialGradient(cxp, cy, 0, cxp, cy, R * 1.15);
    g.addColorStop(0, "hsla(" + hh + ",100%,65%,.28)"); g.addColorStop(.5, "hsla(" + (hh + 60) + ",100%,55%,.1)"); g.addColorStop(1, "hsla(" + hh + ",100%,50%,0)");
    ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

    var faces = F.map(function (f, n) {
      var a = pts[f[0]], b = pts[f[1]], c = pts[f[2]];
      var cx3 = (a[0] + b[0] + c[0]) / 3, cy3 = (a[1] + b[1] + c[1]) / 3, cz3 = (a[2] + b[2] + c[2]) / 3;
      var front = cz3 < -(cx3 * cx3 + cy3 * cy3 + cz3 * cz3) / 4.5;
      var lit = Math.max(0, (-cz3 * 0.6 + cy3 * -0.3 + cx3 * -0.35) / 2.2 + 0.5);
      return { n: n, f: f, z: cz3, front: front, lit: lit, s: [scr(a), scr(b), scr(c)] };
    }).sort(function (p, q) { return q.z - p.z; });

    hitFaces = [];
    faces.forEach(function (o) {
      var h = HUE[o.n], sel = o.n === selected, hov = o.n === hover && o.front;
      var dim = selected >= 0 && !sel ? 0.55 : 1;
      var p = o.s;
      ctx.globalCompositeOperation = "lighter";
      ctx.beginPath(); ctx.moveTo(p[0][0], p[0][1]); ctx.lineTo(p[1][0], p[1][1]); ctx.lineTo(p[2][0], p[2][1]); ctx.closePath();
      if (o.front) {
        var mx = (p[0][0] + p[1][0] + p[2][0]) / 3, my = (p[0][1] + p[1][1] + p[2][1]) / 3;
        var fg = ctx.createRadialGradient(mx, my, 0, mx, my, R * 0.45);
        var la = (0.44 + o.lit * 0.42 + (hov ? 0.2 : 0) + (sel ? 0.28 : 0)) * dim;
        fg.addColorStop(0, "hsla(" + h + ",100%," + (60 + o.lit * 14) + "%," + la.toFixed(3) + ")");
        fg.addColorStop(1, "hsla(" + h + ",100%,45%," + (la * 0.55).toFixed(3) + ")");
        ctx.fillStyle = fg; ctx.fill();
        hitFaces.push(o);
      } else {
        ctx.fillStyle = "hsla(" + h + ",100%,60%,.07)"; ctx.fill();
      }
      /* edges: a wide soft pass and a bright thin one */
      ctx.lineJoin = "round";
      ctx.strokeStyle = "hsla(" + h + ",100%,72%," + ((o.front ? 0.38 : 0.1) * dim) + ")"; ctx.lineWidth = o.front ? 7 : 4; ctx.stroke();
      ctx.strokeStyle = "hsla(" + h + ",100%,88%," + ((o.front ? (sel ? 1 : 0.85) : 0.22) * (selected >= 0 && !sel ? 0.7 : 1)) + ")"; ctx.lineWidth = sel ? 2.6 : 1.3; ctx.stroke();
    });
    /* vertex sparks */
    ctx.globalCompositeOperation = "lighter";
    pts.forEach(function (v) {
      if (v[2] > 0.2) return; var q = scr(v), r = 3 + (-v[2]) * 2;
      var sg = ctx.createRadialGradient(q[0], q[1], 0, q[0], q[1], r * 4);
      sg.addColorStop(0, "rgba(255,255,255,.9)"); sg.addColorStop(.25, "rgba(255,255,255,.25)"); sg.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = sg; ctx.fillRect(q[0] - r * 4, q[1] - r * 4, r * 8, r * 8);
    });
    ctx.globalCompositeOperation = "source-over";
  }

  function loop(ms) { draw(ms); requestAnimationFrame(loop); }

  /* ---------- touch ---------- */
  function inTri(px, py, p) {
    var d1 = (px - p[1][0]) * (p[0][1] - p[1][1]) - (p[0][0] - p[1][0]) * (py - p[1][1]);
    var d2 = (px - p[2][0]) * (p[1][1] - p[2][1]) - (p[1][0] - p[2][0]) * (py - p[2][1]);
    var d3 = (px - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (py - p[0][1]);
    var neg = d1 < 0 || d2 < 0 || d3 < 0, pos = d1 > 0 || d2 > 0 || d3 > 0;
    return !(neg && pos);
  }
  function faceAt(ev) {
    var r = cv.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
    for (var i = hitFaces.length - 1; i >= 0; i--) if (inTri(x, y, hitFaces[i].s)) return hitFaces[i].n;   /* nearest first */
    return -1;
  }
  /* left and right movement turns the solid; up and down does nothing. It holds still while a playlist is open. */
  function turn(e) {
    var dx = lastX === null ? 0 : e.clientX - lastX; lastX = e.clientX;
    dragged += Math.abs(dx);
    if (selected < 0 && W) yawTarget -= dx * (2 * Math.PI / W);
  }
  cv.addEventListener("pointerenter", function (e) { if (e.pointerType !== "touch") { over = true; lastX = e.clientX; } });
  cv.addEventListener("pointerdown", function (e) { lastX = e.clientX; dragged = 0; if (e.pointerType === "touch") over = true; });
  cv.addEventListener("pointerup", function (e) { if (e.pointerType === "touch") { over = false; lastX = null; } });
  cv.addEventListener("pointercancel", function () { over = false; lastX = null; });
  cv.addEventListener("pointermove", function (e) {
    turn(e);
    if (e.pointerType === "touch") { if (still) draw(8000); return; }
    over = true;
    hover = faceAt(e); cv.style.cursor = hover >= 0 ? "pointer" : "default";
    if (hover >= 0 && picks[hover]) {
      var r = wrap.getBoundingClientRect();
      tip.textContent = picks[hover].name; tip.hidden = false;
      tip.style.left = Math.min(r.width - 20, Math.max(20, e.clientX - r.left)) + "px"; tip.style.top = (e.clientY - r.top - 18) + "px";
    } else tip.hidden = true;
    if (still) draw(8000);
  });
  cv.addEventListener("pointerleave", function () { hover = -1; tip.hidden = true; over = false; lastX = null; });
  cv.addEventListener("click", function (e) {
    if (dragged > 12 && e.pointerType === "touch") { dragged = 0; return; }   /* that was a swipe, not a tap */
    var n = faceAt(e);
    if (n >= 0) { e.stopPropagation(); open(n); } else close();
  });
  document.addEventListener("click", function (e) { if (selected >= 0 && !panel.contains(e.target) && e.target !== cv) close(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });

  function open(n) {
    var p = picks[n]; if (!p) return;
    selected = n; spinTarget = 0; if (still) draw(8000);
    var hue = HUE[n];
    panel.style.setProperty("--ph", hue);
    panel.innerHTML = '<button type="button" class="geo-x" aria-label="Close playlist">&times;</button><h3></h3><p class="tag"></p>' +
      '<iframe title="Spotify playlist" loading="lazy" allow="encrypted-media; clipboard-write" src="https://open.spotify.com/embed/playlist/' + p.id + '?theme=0"></iframe>' +
      '<p class="geo-foot"><a target="_blank" rel="noopener" href="https://open.spotify.com/playlist/' + p.id + '">Open in Spotify &nearr;</a> <span>Spotify loads only when you open a playlist. Tap away to let the shape float again.</span></p>';
    panel.querySelector("h3").textContent = p.name; panel.querySelector(".tag").textContent = p.tag;
    panel.querySelector(".geo-x").addEventListener("click", function (e) { e.stopPropagation(); close(); });
    panel.hidden = false;
    var r = panel.getBoundingClientRect(); if (r.bottom > innerHeight || r.top < 0) panel.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "nearest" });
  }
  function close() {
    if (selected < 0) return;
    selected = -1; spinTarget = 1; panel.hidden = true; panel.innerHTML = ""; if (still) draw(8000);
  }

  /* ---------- start ---------- */
  fetch(depth + "assets/data/playlists.json").then(function (r) { return r.json(); }).then(function (d) {
    var day = dayNumber(), M = d.master.length;
    for (var i = 0; i < F.length; i++) picks.push(d.master[(((i + day) % M) + M) % M]);
    listEl.innerHTML = picks.map(function (p) { return '<li><a target="_blank" rel="noopener" href="https://open.spotify.com/playlist/' + p.id + '">' + p.name.replace(/</g, "&lt;") + '</a> <span>' + p.tag + '</span></li>'; }).join("");
    document.getElementById("geo-day").textContent = "Today's twenty, picked from " + M + ". Tomorrow every face moves one playlist ahead.";
    wrap.classList.add("ready");
  }).catch(function () {});
  window.addEventListener("resize", function () { size(); if (still) draw(8000); });
  size();
  if (still) draw(8000); else requestAnimationFrame(loop);
})();
