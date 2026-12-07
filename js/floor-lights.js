/* Floor: a night set in a forest. Laser fans and a laser canopy, a pyramid of beams,
   a slowly turning wireframe solid above the stage, pines, haze and a crowd.
   Movement is smooth on purpose: nothing strobes. */
(function () {
  var cv = document.getElementById("rig");
  if (!cv) return;
  var c = cv.getContext("2d"), W = 0, H = 0, dpr = 1;
  var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var trees = document.createElement("canvas"), crowd = [], dust = [];
  var HUES = ["#ff2bd6", "#2bf3ff", "#8a3dff", "#52ff8f", "#ffb02e"];

  function rnd(i) { var x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

  function pine(g, x, base, h, w) {
    g.beginPath(); g.moveTo(x, base - h);
    var n = 9;
    for (var i = 1; i <= n; i++) { var y = base - h + h * i / n, s = w * (0.18 + 0.82 * i / n); g.lineTo(x + s / 2, y); g.lineTo(x + s / 5, y - h / n * 0.35); }
    g.lineTo(x - w / 10, base);
    for (var j = n; j >= 1; j--) { var yy = base - h + h * j / n, ss = w * (0.18 + 0.82 * j / n); g.lineTo(x - ss / 5, yy - h / n * 0.35); g.lineTo(x - ss / 2, yy); }
    g.closePath(); g.fill();
  }

  function size() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    cv.width = W * dpr; cv.height = H * dpr; c.setTransform(dpr, 0, 0, dpr, 0, 0);
    trees.width = cv.width; trees.height = cv.height;
    var g = trees.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    /* two ranks of pines framing the stage, taller at the edges */
    [["#0a1020", 0.30, 0.86, 36], ["#02040a", 0.55, 0.97, 24]].forEach(function (r, k) {
      g.fillStyle = r[0];
      for (var i = 0; i < r[3]; i++) {
        var u = (i + rnd(i + k * 50) * 0.8) / r[3], edge = Math.pow(Math.abs(u - 0.5) * 2, 1.6);
        var h = H * r[1] * (0.25 + edge * 0.9) * (0.75 + rnd(i * 3 + k) * 0.5);
        pine(g, u * W, H * r[2], h, h * 0.36);
      }
      g.fillRect(0, H * r[2] - 2, W, H);
    });
    crowd = []; for (var i = 0; i < Math.ceil(W / 17); i++) crowd.push([i * 17 + rnd(i) * 12, H * (0.915 + rnd(i + 9) * 0.05), 7 + rnd(i + 3) * 6, rnd(i + 7)]);
    dust = []; for (var d = 0; d < 110; d++) dust.push([rnd(d) * W, rnd(d + 200) * H, 0.5 + rnd(d + 400) * 1.6, rnd(d + 600)]);
  }

  function beam(x, y, ang, len, spread, color, alpha) {
    var ex = x + Math.sin(ang) * len, ey = y - Math.cos(ang) * len, px = Math.cos(ang) * spread, py = Math.sin(ang) * spread;
    var g = c.createLinearGradient(x, y, ex, ey);
    g.addColorStop(0, color); g.addColorStop(1, "rgba(0,0,0,0)");
    c.globalAlpha = alpha; c.fillStyle = g;
    c.beginPath(); c.moveTo(x - 2, y); c.lineTo(ex - px, ey - py); c.lineTo(ex + px, ey + py); c.lineTo(x + 2, y); c.fill();
  }

  function laser(x, y, ang, len, color, alpha) {
    var ex = x + Math.sin(ang) * len, ey = y - Math.cos(ang) * len;
    c.strokeStyle = color;
    c.globalAlpha = alpha * 0.18; c.lineWidth = 6; c.beginPath(); c.moveTo(x, y); c.lineTo(ex, ey); c.stroke();
    c.globalAlpha = alpha; c.lineWidth = 1.1; c.beginPath(); c.moveTo(x, y); c.lineTo(ex, ey); c.stroke();
  }

  /* an icosahedron drawn as light */
  var P = (1 + Math.sqrt(5)) / 2, V = [], E = [];
  [[0, 1, P], [0, -1, P], [0, 1, -P], [0, -1, -P], [1, P, 0], [-1, P, 0], [1, -P, 0], [-1, -P, 0], [P, 0, 1], [-P, 0, 1], [P, 0, -1], [-P, 0, -1]].forEach(function (v) { V.push(v); });
  V.forEach(function (a, i) { V.forEach(function (b, j) { if (j > i && Math.abs(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) - 2) < 0.01) E.push([i, j]); }); });
  function solid(cx, cy, r, t, color) {
    var pts = V.map(function (v) {
      var a = t * 0.23, b = t * 0.17;
      var x = v[0] * Math.cos(a) + v[2] * Math.sin(a), z = -v[0] * Math.sin(a) + v[2] * Math.cos(a);
      var y = v[1] * Math.cos(b) - z * Math.sin(b), z2 = v[1] * Math.sin(b) + z * Math.cos(b);
      var s = r / 1.9 * 4.5 / (4.5 + z2); return [cx + x * s, cy + y * s];
    });
    c.strokeStyle = color;
    [[7, 0.12], [1.3, 0.85]].forEach(function (w) {
      c.lineWidth = w[0]; c.globalAlpha = w[1]; c.beginPath();
      E.forEach(function (e) { c.moveTo(pts[e[0]][0], pts[e[0]][1]); c.lineTo(pts[e[1]][0], pts[e[1]][1]); });
      c.stroke();
    });
  }

  function draw(ms) {
    var t = ms / 1000, low = document.body.classList.contains("dim") ? 0.16 : 1;
    var cx = W / 2, stageY = H * 0.84, reach = Math.hypot(W, H);
    var shift = Math.floor(t / 14) % HUES.length;   /* the palette moves on every 14 seconds */
    var A = HUES[shift], B = HUES[(shift + 1) % HUES.length], C = HUES[(shift + 3) % HUES.length];

    c.globalCompositeOperation = "source-over"; c.globalAlpha = 1;
    var sky = c.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, "#03030c"); sky.addColorStop(0.65, "#11062a"); sky.addColorStop(1, "#05020d");
    c.fillStyle = sky; c.fillRect(0, 0, W, H);

    c.globalCompositeOperation = "lighter";
    /* haze */
    [[0.28, A], [0.72, B], [0.5, C]].forEach(function (h, i) {
      var x = W * h[0] + Math.sin(t * 0.11 + i * 2) * W * 0.08, y = H * 0.72 + Math.cos(t * 0.13 + i) * H * 0.05;
      var g = c.createRadialGradient(x, y, 0, x, y, W * 0.36);
      g.addColorStop(0, h[1]); g.addColorStop(1, "rgba(0,0,0,0)");
      c.globalAlpha = 0.16 * low; c.fillStyle = g; c.fillRect(0, 0, W, H);
    });
    /* pyramid of beams: pairs meeting above the stage, breathing open and closed */
    var open = 0.5 + 0.5 * Math.sin(t * 0.31);
    for (var i = 0; i < 9; i++) {
      var u = (i - 4) / 4, x = cx + u * W * 0.34;
      var toApex = Math.atan2(cx - x, stageY - H * 0.08);
      var fan = u * 0.9 + Math.sin(t * 0.5 + i * 0.7) * 0.12;
      beam(x, stageY, toApex * (1 - open) + fan * open, H * 1.05, 16 + 14 * open, i % 2 ? A : B, 0.2 * low);
    }
    /* laser fans from the two towers and the booth */
    [[W * 0.14, stageY - H * 0.12, 0.45, A, 0], [W * 0.86, stageY - H * 0.12, -0.45, B, 1.7], [cx, stageY - 20, 0, C, 3.1]].forEach(function (f) {
      var centre = f[2] + Math.sin(t * 0.37 + f[4]) * 0.5, width = 0.35 + 0.3 * (0.5 + 0.5 * Math.sin(t * 0.53 + f[4]));
      for (var k = 0; k < 13; k++) laser(f[0], f[1], centre + (k / 12 - 0.5) * width * 2, reach, f[3], 0.55 * low);
    });
    /* laser canopy: two crossing grids tilting over the audience */
    for (var n = 0; n < 11; n++) {
      var p = n / 10, sway = Math.sin(t * 0.29) * 0.18;
      laser(0, H * (0.08 + p * 0.28), 1.62 + sway + p * 0.16, reach, B, 0.2 * low);
      laser(W, H * (0.08 + p * 0.28), -1.62 - sway - p * 0.16, reach, A, 0.2 * low);
    }
    solid(cx, H * 0.15, Math.min(W, H) * 0.1, t, C);
    c.globalAlpha = 0.9 * low;
    dust.forEach(function (d) {
      var y = (d[1] - t * (4 + d[3] * 9)) % H; if (y < 0) y += H;
      c.globalAlpha = (0.12 + 0.3 * (0.5 + 0.5 * Math.sin(t * 0.9 + d[3] * 20))) * low;
      c.fillStyle = d[3] > 0.6 ? "#ffd9a0" : "#cfe9ff"; c.beginPath(); c.arc(d[0] + Math.sin(t * 0.3 + d[3] * 9) * 12, y, d[2], 0, 7); c.fill();
    });

    /* pines, then the stage and its LED pillars in front of them */
    c.globalCompositeOperation = "source-over"; c.globalAlpha = 1;
    c.drawImage(trees, 0, 0, W, H);
    c.globalCompositeOperation = "lighter";
    var bars = 28, span = Math.min(W * 0.62, 760);
    for (var b = 0; b < bars; b++) {
      var lvl = 0.35 + 0.65 * Math.abs(Math.sin(t * 1.15 + b * 0.42) * Math.cos(t * 0.4 + b * 0.13));
      var bx = cx - span / 2 + b * span / bars, bh = H * 0.09 * lvl;
      c.globalAlpha = 0.65 * low; c.fillStyle = HUES[(shift + Math.floor(b / 7)) % HUES.length];
      c.fillRect(bx, stageY - bh, span / bars - 4, bh);
    }
    c.globalCompositeOperation = "source-over"; c.globalAlpha = 1;
    c.fillStyle = "#04020a"; c.fillRect(cx - span / 2 - 14, stageY, span + 28, H * 0.035);
    /* stage light spilling on the floor, so the crowd reads as silhouettes */
    c.globalCompositeOperation = "lighter";
    var spill = c.createLinearGradient(0, stageY, 0, H);
    spill.addColorStop(0, "rgba(0,0,0,0)"); spill.addColorStop(0.6, B); spill.addColorStop(1, A);
    c.globalAlpha = 0.3 * low; c.fillStyle = spill; c.fillRect(0, stageY + H * 0.035, W, H - stageY);
    c.globalCompositeOperation = "source-over"; c.globalAlpha = 1;
    c.fillStyle = "#010104";
    crowd.forEach(function (p) {
      var y = p[1] + Math.sin(t * 2.1 + p[3] * 12) * 2.5;
      c.beginPath(); c.arc(p[0], y, p[2], 0, 7); c.fill();
      c.fillRect(p[0] - p[2] * 1.4, y + p[2] * 0.7, p[2] * 2.8, H - y);
      if (p[3] > 0.84) { c.strokeStyle = "#010104"; c.lineWidth = 3.5; c.beginPath(); c.moveTo(p[0] + p[2], y + p[2]); c.lineTo(p[0] + p[2] * 1.9 + Math.sin(t * 1.4 + p[3] * 8) * 5, y - p[2] * 2.4); c.stroke(); }
    });
  }

  function loop(ms) { draw(ms); requestAnimationFrame(loop); }
  window.addEventListener("resize", function () { size(); if (still) draw(8000); });
  size();
  if (still) draw(8000); else requestAnimationFrame(loop);

  var btn = document.getElementById("houselights");
  if (btn) btn.addEventListener("click", function () {
    var low = document.body.classList.toggle("dim");
    btn.setAttribute("aria-pressed", String(low)); btn.textContent = low ? "Lights up" : "Lights down";
    if (still) draw(8000);
  });
})();
