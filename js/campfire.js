/* The fire in the clearing.
   A night campfire in the woods, under the sky of the hill. Nine trees ring the clearing and stumps wait
   by the fire. Touch a tree: a pair of eyes opens in the dark, then an old friend walks out and sits.
   Everything is drawn here, on one canvas plus a few small SVG animals. No images but the sky. */
(function () {
  "use strict";
  var stage = document.getElementById("stage"), cv = document.getElementById("fire"), ctx = cv.getContext("2d");
  var treesEl = document.getElementById("trees"), card = document.getElementById("card"), hint = document.getElementById("hint");
  var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var W = 0, H = 0, dpr = 1, fx = 0, fy = 0, flick = 1, T = 0;

  function rnd(i) { var x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

  /* ---------- the clearing ---------- */
  var STUMPS = [[.20, .86, 1.05], [.34, .90, 1], [.66, .90, 1], [.78, .82, .85], [.37, .72, .6], [.63, .72, .6], [.13, .78, .75], [.52, .67, .55]];   /* x, y (fractions), size */
  var TREES = [
    { id: "tortoise", x: .07, w: .105, tip: "Touch the old oak" },
    { id: "tabby", x: .21, w: .075, tip: "Touch the beech" },
    { id: "dove", x: .39, w: .052, tip: "Touch the birch" },
    { id: "snakes", x: .61, w: .052, tip: "Touch the hickory" },
    { id: "tuxedo", x: .80, w: .075, tip: "Touch the maple" },
    { id: "dogs", x: .93, w: .105, tip: "Touch the sycamore" },
    { id: "hawk", x: .29, w: .058, tip: "Touch the white pine" },
    { id: "slugcat", x: .50, w: .052, tip: "Touch the ash" },
    { id: "rover", x: .71, w: .062, tip: "Touch the poplar" }
  ];
  var GROUND = .78;
  var back = [];   /* the dark forest behind: trunk x, width, tint */
  for (var i = 0; i < 46; i++) back.push([rnd(i + 3), .006 + rnd(i + 90) * .02, rnd(i + 200), (rnd(i + 300) - .5) * .02]);

  /* ---------- fire ---------- */
  var parts = [], embers = [], smoke = [];
  function spawn(dt) {
    var n = Math.round(dt * 70);
    for (var k = 0; k < n; k++) parts.push({ x: fx + (Math.random() - .5) * H * .05, y: fy - 4, vx: (Math.random() - .5) * 8, vy: -(70 + Math.random() * 90) * H / 700, life: 0, max: .8 + Math.random() * .9, r: (8 + Math.random() * 11) * H / 700 });
    if (Math.random() < dt * 14) embers.push({ x: fx + (Math.random() - .5) * H * .06, y: fy - 10, vx: (Math.random() - .5) * 30, vy: -(50 + Math.random() * 90) * H / 700, life: 0, max: 1.6 + Math.random() * 2.4, ph: Math.random() * 9 });
    if (Math.random() < dt * 6) smoke.push({ x: fx + (Math.random() - .5) * H * .03, y: fy - H * .12, vx: (Math.random() - .5) * 6, vy: -(18 + Math.random() * 14) * H / 700, life: 0, max: 4 + Math.random() * 3, r: 8 * H / 700 });
  }
  function step(a, dt, grav) { for (var i = a.length - 1; i >= 0; i--) { var p = a[i]; p.life += dt; if (p.life > p.max) { a.splice(i, 1); continue; } p.x += (p.vx + Math.sin(T * 3 + (p.ph || i)) * 6) * dt; p.y += p.vy * dt; if (grav) p.vy *= 1 - dt * .35; } }

  /* ---------- sizing ---------- */
  function size() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = stage.clientWidth; H = stage.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    fx = W * .5; fy = H * .79;
    buildStatic();
    layoutTrees();
    place();
  }

  /* ---------- textures: made once, then lit by the fire every frame ---------- */
  function mul(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  var barkPat = null, bgc = document.createElement("canvas"), bg = bgc.getContext("2d"), canFilter = "filter" in bg;

  function makeBark() {
    var r = mul(77), c = document.createElement("canvas"); c.width = 192; c.height = 640; var g = c.getContext("2d");
    var b = g.createLinearGradient(0, 0, 192, 0); b.addColorStop(0, "#4d3a29"); b.addColorStop(.5, "#6e543b"); b.addColorStop(1, "#44321f"); g.fillStyle = b; g.fillRect(0, 0, 192, 640);
    for (var i = 0; i < 12000; i++) { var x = r() * 192, y = r() * 640, k = r(); g.fillStyle = k > .55 ? "rgba(150,118,84," + (.05 + r() * .12) + ")" : "rgba(20,13,8," + (.06 + r() * .16) + ")"; g.fillRect(x, y, 1 + r() * 3, 2 + r() * 12); }
    for (var f = 0; f < 70; f++) {   /* deep furrows with a lit lip beside each */
      var x0 = r() * 192, w = .8 + r() * 3.4, path = [];
      g.strokeStyle = "rgba(10,6,3," + (.35 + r() * .35) + ")"; g.lineWidth = w; g.beginPath(); g.moveTo(x0, 0);
      for (var y2 = 0; y2 <= 640; y2 += 14) { x0 += (r() - .5) * 5.5; path.push([x0, y2]); g.lineTo((x0 + 192) % 192, y2); }
      g.stroke();
      g.strokeStyle = "rgba(170,136,98,.22)"; g.lineWidth = w * .55; g.beginPath(); path.forEach(function (p, n) { n ? g.lineTo(((p[0] + w + 192) % 192), p[1]) : g.moveTo(p[0] + w, 0); }); g.stroke();
    }
    for (var l = 0; l < 26; l++) { var lx = r() * 192, ly = r() * 640, lr = 6 + r() * 22, lg = g.createRadialGradient(lx, ly, 0, lx, ly, lr); lg.addColorStop(0, "rgba(92,120,78,.34)"); lg.addColorStop(1, "rgba(92,120,78,0)"); g.fillStyle = lg; g.fillRect(lx - lr, ly - lr, lr * 2, lr * 2); }
    return g.createPattern(c, "repeat");
  }

  function trunkTex(g, x, w, top, bottom, lean, haze, seed) {
    g.save(); g.beginPath(); g.moveTo(x - w * .46 + lean, top); g.lineTo(x + w * .46 + lean, top); g.lineTo(x + w * .54, bottom); g.lineTo(x - w * .54, bottom); g.closePath(); g.clip();
    g.translate(seed * 97 % 192, seed * 211 % 640); g.fillStyle = barkPat; g.fillRect(-192, -640, W + 400, H + 1280); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    var sh = g.createLinearGradient(x - w / 2, 0, x + w / 2, 0);   /* a round trunk: dark at both edges, a soft highlight */
    sh.addColorStop(0, "rgba(0,0,0,.72)"); sh.addColorStop(.28, "rgba(0,0,0,.1)"); sh.addColorStop(.55, "rgba(0,0,0,.28)"); sh.addColorStop(1, "rgba(0,0,0,.78)");
    g.fillStyle = sh; g.fillRect(x - w, top, w * 2, bottom - top);
    if (haze) { g.fillStyle = "rgba(34,46,70," + haze + ")"; g.fillRect(x - w, top, w * 2, bottom - top); }
    g.restore();
  }

  function buildStatic() {
    bgc.width = W * dpr; bgc.height = H * dpr; bg.setTransform(dpr, 0, 0, dpr, 0, 0); bg.clearRect(0, 0, W, H);
    if (!barkPat) barkPat = makeBark();
    var r = mul(1234), gy = H * GROUND;

    /* far ranks first, a little soft and hazy */
    var order = back.map(function (b, k) { return k; }).sort(function (a, b2) { return back[b2][2] - back[a][2]; });
    order.forEach(function (k) {
      var b = back[k], x = b[0] * W, w = b[1] * W * (.7 + (1 - b[2]) * .9), rank = b[2];
      if (canFilter) bg.filter = "blur(" + (rank * 1.6).toFixed(1) + "px)";
      trunkTex(bg, x, w, H * .1, gy - rank * H * .045 + H * .02, b[3] * W, .16 + rank * .5, k * 13 + 5);
    });
    if (canFilter) bg.filter = "none";

    /* ferns and low shrubs between the trunks */
    for (var f = 0; f < 90; f++) {
      var fxp = r() * W, fyp = gy - H * (.01 + r() * .05), sz = H * (.018 + r() * .04);
      for (var l = 0; l < 7; l++) { var a = -Math.PI / 2 + (l - 3) * .38; bg.strokeStyle = "rgba(" + (22 + r() * 26 | 0) + "," + (36 + r() * 36 | 0) + "," + (20 + r() * 14 | 0) + ",.9)"; bg.lineWidth = 1.4; bg.beginPath(); bg.moveTo(fxp, fyp); bg.quadraticCurveTo(fxp + Math.cos(a) * sz * .6, fyp + Math.sin(a) * sz * .9, fxp + Math.cos(a) * sz, fyp + Math.sin(a) * sz * .8 + sz * .35); bg.stroke(); }
    }

    /* the ground: dirt, a lighter packed clearing, then leaf litter and grass in perspective */
    var gr = bg.createLinearGradient(0, gy - H * .06, 0, H); gr.addColorStop(0, "#1a140e"); gr.addColorStop(.4, "#3a2c1d"); gr.addColorStop(1, "#4a3623");
    bg.fillStyle = gr; bg.fillRect(0, gy - H * .06, W, H);
    var pk = bg.createRadialGradient(W * .5, H * .86, 0, W * .5, H * .86, W * .42); pk.addColorStop(0, "rgba(120,94,62,.55)"); pk.addColorStop(1, "rgba(120,94,62,0)");
    bg.save(); bg.translate(0, H * .86); bg.scale(1, .32); bg.translate(0, -H * .86); bg.fillStyle = pk; bg.fillRect(0, 0, W, H * 3); bg.restore();
    for (var n = 0; n < 5200; n++) {
      var y = gy - H * .04 + Math.pow(r(), .8) * (H - gy + H * .04), depth = (y - gy) / (H - gy + 1), sc = .5 + 1.6 * Math.max(0, depth), x = r() * W;
      var hue = r(), col = hue < .35 ? "rgb(" + (96 + r() * 60 | 0) + "," + (52 + r() * 28 | 0) + ",20)" : hue < .7 ? "rgb(" + (70 + r() * 36 | 0) + "," + (46 + r() * 20 | 0) + ",24)" : "rgb(" + (120 + r() * 70 | 0) + "," + (70 + r() * 40 | 0) + ",20)";
      bg.save(); bg.translate(x, y); bg.rotate(r() * 6.28); bg.fillStyle = col; bg.globalAlpha = .55 + r() * .4;
      bg.beginPath(); bg.ellipse(0, 0, (2.2 + r() * 3.4) * sc, (1.1 + r() * 1.7) * sc * .5, 0, 0, 7); bg.fill();
      bg.strokeStyle = "rgba(20,10,4,.5)"; bg.lineWidth = .6; bg.beginPath(); bg.moveTo(-3 * sc, 0); bg.lineTo(3 * sc, 0); bg.stroke(); bg.restore();
    }
    bg.globalAlpha = 1;
    for (var t = 0; t < 70; t++) { var tx = r() * W, ty = gy + H * (.02 + r() * .2), tl = (10 + r() * 28) * (.6 + (ty - gy) / H * 2); bg.strokeStyle = "rgba(38,26,16,.9)"; bg.lineWidth = 1 + r() * 1.6; bg.beginPath(); bg.moveTo(tx, ty); bg.lineTo(tx + tl * Math.cos(r() * 3), ty + tl * Math.sin(r() * 3) * .25); bg.stroke(); }
    for (var gb = 0; gb < 900; gb++) { var gx = r() * W, gyy = gy + H * (.005 + r() * .2), gh = (5 + r() * 12) * (.5 + (gyy - gy) / H * 2.2); bg.strokeStyle = "rgba(" + (40 + r() * 30 | 0) + "," + (60 + r() * 40 | 0) + ",24,.85)"; bg.lineWidth = .9; bg.beginPath(); bg.moveTo(gx, gyy); bg.quadraticCurveTo(gx + (r() - .5) * 6, gyy - gh * .6, gx + (r() - .5) * 9, gyy - gh); bg.stroke(); }

    /* the nine trees you can touch: big, mossy on the north side, with roots flaring into the ground */
    TREES.forEach(function (tr, k) {
      var x = tr.x * W, w = tr.w * W, lean = (tr.x < .5 ? -1 : 1) * w * .05;
      trunkTex(bg, x, w, -10, gy + H * .012, lean, 0, 900 + k * 41);
      for (var q = 0; q < 2; q++) {
        var sgn = q ? 1 : -1; bg.fillStyle = "#2a1f14"; bg.beginPath(); bg.moveTo(x + sgn * w * .5, gy - H * .02); bg.bezierCurveTo(x + sgn * w * .6, gy + H * .005, x + sgn * w * .95, gy + H * .012, x + sgn * w * 1.25, gy + H * .035); bg.lineTo(x + sgn * w * .3, gy + H * .03); bg.closePath(); bg.fill();
      }
      for (var m = 0; m < 40; m++) { var mx = x - w * .5 + r() * w * .4, my = gy - r() * H * .5, mr = 4 + r() * 12, mg = bg.createRadialGradient(mx, my, 0, mx, my, mr); mg.addColorStop(0, "rgba(70,98,50,.4)"); mg.addColorStop(1, "rgba(70,98,50,0)"); bg.fillStyle = mg; bg.fillRect(mx - mr, my - mr, mr * 2, mr * 2); }
    });

    /* canopy: thousands of leaves, with an opening for the stars, branches reaching into it */
    var cg = bg.createLinearGradient(0, 0, 0, H * .52); cg.addColorStop(0, "rgba(2,4,3,1)"); cg.addColorStop(.6, "rgba(3,5,4,.92)"); cg.addColorStop(1, "rgba(3,5,4,0)");
    bg.fillStyle = cg; bg.beginPath(); bg.rect(0, 0, W, H * .52); bg.ellipse(W * .5, H * .05, W * .27, H * .2, 0, 0, Math.PI * 2, true); bg.fill("evenodd");
    bg.strokeStyle = "#0a0806"; bg.lineCap = "round";
    for (var br = 0; br < 26; br++) { var a0 = r() * 6.28, bx0 = W * .5 + Math.cos(a0) * W * .34, by0 = H * .05 + Math.sin(a0) * H * .26; bg.lineWidth = 2 + r() * 5; bg.beginPath(); bg.moveTo(bx0, by0); bg.quadraticCurveTo(bx0 - Math.cos(a0) * W * .08 + (r() - .5) * 30, by0 - Math.sin(a0) * H * .06 + (r() - .5) * 30, bx0 - Math.cos(a0) * W * .15, by0 - Math.sin(a0) * H * .12); bg.stroke(); }
    for (var lf = 0; lf < 6500; lf++) {
      var ang = r() * 6.28, rad = r(), ex = W * .5 + Math.cos(ang) * (W * .27 + rad * W * .5), ey = H * .05 + Math.sin(ang) * (H * .2 + rad * H * .34);
      if (ey > H * .46 || ex < -20 || ex > W + 20) continue; if (ey < 0 && r() < .5) continue;
      var kind = r(), lc = kind < .6 ? "rgb(" + (4 + r() * 9 | 0) + "," + (10 + r() * 16 | 0) + "," + (6 + r() * 8 | 0) + ")" : kind < .8 ? "rgb(" + (16 + r() * 20 | 0) + "," + (22 + r() * 26 | 0) + "," + (8 + r() * 10 | 0) + ")" : "rgb(" + (44 + r() * 40 | 0) + "," + (26 + r() * 20 | 0) + ",8)";
      bg.save(); bg.translate(ex, ey); bg.rotate(r() * 6.28); bg.fillStyle = lc; bg.beginPath(); bg.ellipse(0, 0, 3.5 + r() * 6, 1.6 + r() * 2.6, 0, 0, 7); bg.fill(); bg.restore();
    }

    /* the stone ring and the ash bed */
    var sx = W * .5, sy = H * .805, srx = W * .075, sry = H * .026;
    var ash = bg.createRadialGradient(sx, sy, 0, sx, sy, srx); ash.addColorStop(0, "#0e0a08"); ash.addColorStop(.75, "#1a1410"); ash.addColorStop(1, "rgba(44,35,27,0)");
    bg.save(); bg.translate(sx, sy); bg.scale(1, sry / srx); bg.fillStyle = ash; bg.beginPath(); bg.arc(0, 0, srx * 1.05, 0, 7); bg.fill(); bg.restore();
    for (var st = 0; st < 11; st++) {
      var sa = st / 11 * 6.28 + .2, rx = sx + Math.cos(sa) * srx * 1.08, ry = sy + Math.sin(sa) * sry * 1.1, ss = H * (.019 + r() * .01) * (.85 + .35 * Math.sin(sa));
      var sg = bg.createRadialGradient(rx - ss * .3, ry - ss * .4, 0, rx, ry, ss * 1.3); sg.addColorStop(0, "#9a9084"); sg.addColorStop(.6, "#5b544b"); sg.addColorStop(1, "#262320");
      bg.fillStyle = "rgba(0,0,0,.45)"; bg.beginPath(); bg.ellipse(rx + 3, ry + ss * .6, ss * 1.3, ss * .45, 0, 0, 7); bg.fill();
      bg.fillStyle = sg; bg.beginPath(); bg.ellipse(rx, ry, ss * 1.25, ss * .85, r() * .5 - .25, 0, 7); bg.fill();
      bg.strokeStyle = "rgba(0,0,0,.35)"; bg.lineWidth = 1; bg.stroke();
    }

    /* stumps: bark sides, cut tops with rings and a few checks */
    STUMPS.slice().sort(function (p, q) { return p[1] - q[1]; }).forEach(function (S, k) {
      var x = S[0] * W, y = S[1] * H, sc = (.5 + .6 * S[1]) * S[2], rx = H * .07 * sc, ry = rx * .36, h = H * .06 * sc;
      bg.save(); bg.beginPath(); bg.moveTo(x - rx, y); bg.lineTo(x - rx * 1.08, y + h); bg.bezierCurveTo(x - rx * .5, y + h + ry * 1.1, x + rx * .5, y + h + ry * 1.1, x + rx * 1.08, y + h); bg.lineTo(x + rx, y); bg.closePath(); bg.clip();
      bg.fillStyle = barkPat; bg.translate(k * 53 % 192, k * 131 % 640); bg.fillRect(-200, -700, W + 400, H + 1400); bg.setTransform(dpr, 0, 0, dpr, 0, 0);
      var ss = bg.createLinearGradient(x - rx, 0, x + rx, 0); ss.addColorStop(0, "rgba(0,0,0,.6)"); ss.addColorStop(.3, "rgba(0,0,0,.05)"); ss.addColorStop(1, "rgba(0,0,0,.7)"); bg.fillStyle = ss; bg.fillRect(x - rx * 1.2, y - 4, rx * 2.4, h + ry * 2);
      bg.restore();
      var tg = bg.createRadialGradient(x, y, 0, x, y, rx); tg.addColorStop(0, "#b99a6c"); tg.addColorStop(.6, "#a07f52"); tg.addColorStop(1, "#6b5030");
      bg.fillStyle = tg; bg.beginPath(); bg.ellipse(x, y, rx, ry, 0, 0, 7); bg.fill();
      bg.strokeStyle = "rgba(58,36,18,.55)"; bg.lineWidth = 1;
      for (var q2 = .1; q2 < 1; q2 += .09 + r() * .05) { bg.beginPath(); bg.ellipse(x + rx * .03 * r(), y, rx * q2, ry * q2, 0, 0, 7); bg.stroke(); }
      bg.strokeStyle = "rgba(40,22,10,.6)"; for (var ck = 0; ck < 3; ck++) { var a2 = r() * 6.28; bg.beginPath(); bg.moveTo(x, y); bg.lineTo(x + Math.cos(a2) * rx * .95, y + Math.sin(a2) * ry * .95); bg.stroke(); }
      bg.strokeStyle = "rgba(20,12,6,.7)"; bg.lineWidth = 1.6; bg.beginPath(); bg.ellipse(x, y, rx, ry, 0, 0, 7); bg.stroke();
    });
  }

  /* things that move: a few fireflies, leaves coming down */
  var flies = [], leaves = [];
  for (var fi = 0; fi < 16; fi++) flies.push([rnd(fi + 500), .35 + rnd(fi + 540) * .4, rnd(fi + 580) * 9, .5 + rnd(fi + 620)]);
  for (var li = 0; li < 9; li++) leaves.push([rnd(li + 700), rnd(li + 730), .6 + rnd(li + 760), rnd(li + 790) * 6.28]);

  function warm(a, k) { return "rgba(" + Math.round(255 * k) + "," + Math.round(138 * k) + "," + Math.round(30 * k) + "," + a + ")"; }
  function lightAt(x, y) { var dx = (x - fx) / (W * .5), dy = (y - fy) / (H * .38); return flick / (1 + (dx * dx + dy * dy) * 4.2); }

  function logs() {
    var s = H / 700;
    function log(x0, y0, x1, y1, w) {
      var g = ctx.createLinearGradient(x0, y0 - w, x0, y0 + w); g.addColorStop(0, "#4a3220"); g.addColorStop(.5, "#1d130a"); g.addColorStop(1, "#070403");
      ctx.strokeStyle = g; ctx.lineCap = "round"; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      ctx.strokeStyle = "rgba(255,120,20," + (.6 * flick) + ")"; ctx.lineWidth = w * .24; ctx.beginPath(); ctx.moveTo(x0 + 3, y0 - w * .2); ctx.lineTo(x1 - 3, y1 - w * .2); ctx.stroke();
      ctx.strokeStyle = "rgba(255,210,120," + (.35 * flick) + ")"; ctx.lineWidth = w * .08; ctx.beginPath(); ctx.moveTo(x0 + 6, y0 - w * .3); ctx.lineTo(x1 - 8, y1 - w * .3); ctx.stroke();
    }
    log(fx - 50 * s, fy + 8 * s, fx + 42 * s, fy - 10 * s, 15 * s); log(fx + 48 * s, fy + 6 * s, fx - 36 * s, fy - 8 * s, 13 * s); log(fx - 10 * s, fy + 12 * s, fx + 12 * s, fy - 16 * s, 11 * s);
  }

  function draw(ms) {
    var t = ms / 1000, dt = Math.min(.05, T ? t - T : .016); T = t;
    flick = .78 + .16 * Math.sin(t * 7.1) + .1 * Math.sin(t * 13.7 + 1) + .07 * Math.sin(t * 23.3 + 2) + (Math.random() - .5) * .08;
    ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 1; ctx.clearRect(0, 0, W, H);

    /* the whole forest, textured and bright; the night is laid over it below */
    ctx.drawImage(bgc, 0, 0, W, H);

    /* the night: only a pool of firelight around the pit, falling off through the trunks into blue dark */
    ctx.globalCompositeOperation = "source-atop";
    var R = W * (.68 + .04 * flick);
    ctx.save(); ctx.translate(fx, fy - H * .05); ctx.scale(1, .86);
    var dk = ctx.createRadialGradient(0, 0, R * .04, 0, 0, R * 1.4);
    dk.addColorStop(0, "rgba(4,5,10,0)"); dk.addColorStop(.2, "rgba(4,5,11,.2)"); dk.addColorStop(.45, "rgba(3,5,12,.52)"); dk.addColorStop(.75, "rgba(2,4,11,.78)"); dk.addColorStop(1, "rgba(2,3,9,.9)");
    ctx.fillStyle = dk; ctx.fillRect(-W, -H, W * 2, H * 2); ctx.restore();
    /* a little cool moonlight on the highest trunks and leaves */
    var mn = ctx.createLinearGradient(0, 0, 0, H * .5); mn.addColorStop(0, "rgba(70,92,150,.3)"); mn.addColorStop(1, "rgba(60,80,130,0)"); ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = mn; ctx.fillRect(0, 0, W, H * .5);

    /* firelight: warm, flickering, strongest low and near */
    var pool = ctx.createRadialGradient(fx, fy, 0, fx, fy, W * .46);
    pool.addColorStop(0, warm(.46 * flick, 1)); pool.addColorStop(.22, warm(.22 * flick, 1)); pool.addColorStop(.6, warm(.05 * flick, 1)); pool.addColorStop(1, warm(0, 1));
    ctx.save(); ctx.translate(0, fy); ctx.scale(1, .5); ctx.translate(0, -fy);
    ctx.globalCompositeOperation = "source-atop"; ctx.fillStyle = pool; ctx.fillRect(0, 0, W, H * 2.4); ctx.restore();
    var up = ctx.createRadialGradient(fx, fy - H * .12, 0, fx, fy - H * .12, W * .3); up.addColorStop(0, warm(.18 * flick, 1)); up.addColorStop(1, warm(0, 1));
    ctx.globalCompositeOperation = "source-atop"; ctx.fillStyle = up; ctx.fillRect(0, 0, W, H);   /* trunks and leaves above the fire catch it */
    ctx.globalCompositeOperation = "source-over";

    /* logs and the bed of coals under the flames */
    logs();
    var bed = ctx.createRadialGradient(fx, fy + 4, 0, fx, fy + 4, H * .1); bed.addColorStop(0, "rgba(255,170,60,.75)"); bed.addColorStop(.4, "rgba(255,90,15,.42)"); bed.addColorStop(1, "rgba(120,20,0,0)");
    ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = bed; ctx.fillRect(fx - H * .11, fy - H * .05, H * .22, H * .13);
    /* light on the stones */
    for (var st = 0; st < 11; st++) { var sa = st / 11 * 6.28 + .2, rx = fx + Math.cos(sa) * W * .081, ry = H * .805 + Math.sin(sa) * H * .0286; var sl = ctx.createRadialGradient(rx, ry, 0, rx, ry, H * .03); sl.addColorStop(0, "rgba(255,130,40," + (.4 * flick * (.6 + .4 * Math.sin(sa + 1.6))) + ")"); sl.addColorStop(1, "rgba(255,130,40,0)"); ctx.fillStyle = sl; ctx.fillRect(rx - H * .03, ry - H * .03, H * .06, H * .06); }

    /* flames */
    if (!still) { spawn(dt); step(parts, dt, true); step(embers, dt, false); step(smoke, dt, true); }
    parts.forEach(function (p) {
      var u = p.life / p.max, r = p.r * (1 - u * .8), g2 = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 1.6);
      var col = u < .22 ? "255,238,170" : u < .55 ? "255,150,36" : "205,48,8";
      g2.addColorStop(0, "rgba(" + col + "," + (.3 * (1 - u)) + ")"); g2.addColorStop(1, "rgba(" + col + ",0)");
      ctx.fillStyle = g2; ctx.fillRect(p.x - r * 1.6, p.y - r * 2.2, r * 3.2, r * 3.8);
    });
    embers.forEach(function (e) {
      var u = e.life / e.max, a = (1 - u) * (.6 + .4 * Math.sin(T * 30 + e.ph));
      ctx.fillStyle = "rgba(255," + Math.round(170 - u * 90) + ",40," + a + ")"; ctx.beginPath(); ctx.arc(e.x, e.y, 1 + (1 - u) * 1.2, 0, 7); ctx.fill();
    });
    /* fireflies, and leaves letting go */
    flies.forEach(function (f) {
      var x = (f[0] + Math.sin(t * .2 * f[3] + f[2]) * .06) * W, y = (f[1] + Math.cos(t * .27 * f[3] + f[2]) * .05) * H, a = Math.max(0, Math.sin(t * 1.3 * f[3] + f[2] * 3)) * .7;
      if (a <= .02) return; var fg = ctx.createRadialGradient(x, y, 0, x, y, 9); fg.addColorStop(0, "rgba(225,255,140," + a + ")"); fg.addColorStop(1, "rgba(225,255,140,0)"); ctx.fillStyle = fg; ctx.fillRect(x - 9, y - 9, 18, 18);
    });
    ctx.globalCompositeOperation = "source-over";
    leaves.forEach(function (lv) {
      var yy = ((lv[1] + t * .012 * lv[2]) % 1.1) * H * .86, xx = (lv[0] + Math.sin(t * .4 * lv[2] + lv[3]) * .03) * W, lt = lightAt(xx, yy);
      ctx.save(); ctx.translate(xx, yy); ctx.rotate(t * .8 * lv[2] + lv[3]); ctx.scale(1, .5 + .5 * Math.abs(Math.sin(t * .9 + lv[3])));
      ctx.fillStyle = "rgba(" + Math.round(80 + 170 * Math.min(1, lt)) + "," + Math.round(40 + 70 * Math.min(1, lt)) + ",14,.9)"; ctx.beginPath(); ctx.ellipse(0, 0, 6, 3.2, 0, 0, 7); ctx.fill(); ctx.restore();
    });
    smoke.forEach(function (s) {
      var u = s.life / s.max, r = s.r * (1 + u * 5), g3 = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, r);
      g3.addColorStop(0, "rgba(96,92,92," + (.13 * (1 - u)) + ")"); g3.addColorStop(1, "rgba(96,92,92,0)"); ctx.fillStyle = g3; ctx.fillRect(s.x - r, s.y - r, r * 2, r * 2);
    });
    /* the frame itself: soft edges and the faintest grain, like a long exposure */
    var vg = ctx.createRadialGradient(W * .5, H * .62, H * .3, W * .5, H * .62, Math.max(W, H) * .78); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.6)");
    ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);

    lightCritters();
  }

  /* ---------- the animals ---------- */
  var EYE = '<radialGradient id="eg" cx=".4" cy=".4" r=".7"><stop offset="0" stop-color="#f6ff9c"/><stop offset=".55" stop-color="#c3df2c"/><stop offset="1" stop-color="#55680a"/></radialGradient>';
  function cat(c) {
    return '<svg viewBox="0 0 130 142"><defs><linearGradient id="cb' + c.k + '" x1="0" x2="1"><stop offset="0" stop-color="' + c.lit + '"/><stop offset=".45" stop-color="' + c.body + '"/><stop offset="1" stop-color="' + c.dark + '"/></linearGradient>' + EYE + '</defs>' +
      '<path class="tail" d="M92 134 C124 134 130 100 114 84" stroke="' + c.body + '" stroke-width="10" fill="none" stroke-linecap="round"/>' + (c.rings ? '<path d="M116 92 l-8 3 M122 108 l-9 0 M110 126 l-6 -5" stroke="' + c.stripe + '" stroke-width="3" fill="none"/>' : '') +
      '<path d="M28 136 C20 100 34 66 62 58 C86 52 100 80 98 136Z" fill="url(#cb' + c.k + ')"/>' +
      '<path d="M28 136 C26 110 32 88 44 74 L62 76 C60 100 60 118 64 136Z" fill="' + c.front + '"/>' +
      (c.bib ? '<path d="M32 78 C36 100 38 114 36 130 L56 130 C56 110 54 92 54 78Z" fill="#f4f0e8"/><ellipse cx="42" cy="136" rx="10" ry="4" fill="#f4f0e8"/><ellipse cx="62" cy="136" rx="9" ry="4" fill="#f4f0e8"/>' : '') +
      (c.stripes ? '<g stroke="' + c.stripe + '" stroke-width="3.2" fill="none" stroke-linecap="round" opacity=".85"><path d="M66 62 Q76 82 66 102"/><path d="M78 60 Q88 82 80 106"/><path d="M90 68 Q98 88 94 112"/><path d="M34 100 l10 -3 M32 112 l11 -3"/></g>' : '') +
      '<circle cx="42" cy="46" r="22" fill="url(#cb' + c.k + ')"/>' +
      '<path d="M24 36 L24 10 L42 24Z" fill="' + c.body + '"/><path d="M52 22 L67 8 L66 38Z" fill="' + c.dark + '"/><path d="M28 30 L28 17 L37 25Z" fill="#a4636a" opacity=".55"/>' +
      (c.bib ? '<path d="M36 40 C36 56 30 60 30 62 C34 66 44 66 48 62 C46 58 44 54 44 40Z" fill="#f4f0e8"/>' : '<ellipse cx="38" cy="55" rx="10" ry="7" fill="' + c.muzzle + '"/>') +
      (c.stripes ? '<g stroke="' + c.stripe + '" stroke-width="2.6" fill="none" stroke-linecap="round"><path d="M38 27 l2.5 8 M43 25 l0 9 M48 27 l-2.5 8"/><path d="M22 50 l8 1 M22 56 l8 -1"/></g>' : '') +
      '<path d="M33 52 l5 0 -2.5 3.2z" fill="#c98a90"/>' +
      '<g class="eye"><ellipse cx="31" cy="42" rx="5" ry="4" fill="url(#eg)"/><ellipse cx="31" cy="42" rx="1.1" ry="3.5" fill="#0b0b08"/></g><g class="eye"><ellipse cx="51" cy="42" rx="5" ry="4" fill="url(#eg)"/><ellipse cx="51" cy="42" rx="1.1" ry="3.5" fill="#0b0b08"/></g>' +
      '<g stroke="#fff" stroke-opacity=".5" stroke-width=".7"><path d="M30 55 L12 51 M30 57 L12 58 M54 55 L68 52"/></g></svg>';
  }
  var TABBY = { k: "t", lit: "#b08846", body: "#7a5a30", dark: "#3a2814", front: "#6a4c28", stripe: "#25170b", muzzle: "#c9b28a", stripes: 1, rings: 1 };
  var TUX = { k: "x", lit: "#34343c", body: "#101014", dark: "#050507", front: "#0b0b0e", stripe: "#000", muzzle: "#f4f0e8", bib: 1 };

  function dog(v) {
    var C = [{ body: "#b9803d", lit: "#e8b66a", dark: "#6e4418", ear: "#8a5524", ears: 'M44 38 C62 38 68 58 58 76 C50 68 46 52 44 38Z', snout: 'M28 54 C16 54 8 60 10 68 C14 75 32 73 42 68Z', tail: 'M116 150 C150 150 154 120 140 108' },
      { body: "#6f7077", lit: "#b4b4bc", dark: "#2c2c32", ear: "#4a4a52", ears: 'M30 32 L35 5 L49 28Z M50 28 L63 8 L66 38Z', snout: 'M30 52 C20 54 14 60 16 66 C20 72 34 70 42 66Z', tail: 'M116 152 C146 156 152 126 138 112 C132 122 126 126 118 128' },
      { body: "#b57a3c", lit: "#dba15c", dark: "#5c3a18", ear: "#3b2410", ears: 'M44 34 C68 32 74 72 56 90 C48 74 44 54 44 34Z', snout: 'M29 54 C18 54 11 60 13 67 C17 73 33 72 42 67Z', tail: 'M116 150 C144 150 150 126 138 114' }][v];
    return '<svg viewBox="0 0 160 162"><defs><linearGradient id="db' + v + '" x1="0" x2="1"><stop offset="0" stop-color="' + C.lit + '"/><stop offset=".5" stop-color="' + C.body + '"/><stop offset="1" stop-color="' + C.dark + '"/></linearGradient></defs>' +
      '<path class="tail" d="' + C.tail + '" stroke="' + C.body + '" stroke-width="12" fill="none" stroke-linecap="round"/>' + (v === 2 ? '<path d="M138 114 l-2 3" stroke="#f4f0e8" stroke-width="12" stroke-linecap="round"/>' : '') +
      '<path d="M40 156 C30 110 52 76 86 70 C114 66 126 98 120 156Z" fill="url(#db' + v + ')"/>' + (v === 2 ? '<path d="M70 72 C100 64 124 90 120 130 C104 110 84 96 70 72Z" fill="#17120d" opacity=".85"/>' : '') +
      '<path d="M38 156 C36 122 42 98 54 82 L72 84 C70 112 68 136 72 156Z" fill="' + C.body + '"/><ellipse cx="52" cy="157" rx="13" ry="4.5" fill="' + (v ? "#eeeae2" : C.dark) + '"/><ellipse cx="82" cy="157" rx="12" ry="4.5" fill="' + (v ? "#eeeae2" : C.dark) + '"/>' +
      '<path d="M44 78 C50 90 62 90 64 78 L64 66 L46 62Z" fill="' + (v ? "#eeeae2" : C.lit) + '"/>' +
      '<ellipse cx="48" cy="52" rx="22" ry="19" fill="url(#db' + v + ')"/><path d="' + C.snout + '" fill="' + (v === 2 ? "#eeeae2" : v === 1 ? "#d7d7dc" : C.lit) + '"/>' +
      '<path d="' + C.ears + '" fill="' + C.ear + '"/><ellipse cx="12" cy="62" rx="3.2" ry="2.6" fill="#0a0808"/>' +
      '<g class="eye"><circle cx="38" cy="47" r="3.2" fill="#2a170a"/><circle cx="37" cy="46" r="1" fill="#fff"/></g><g class="eye"><circle cx="54" cy="46" r="3" fill="#2a170a"/><circle cx="53" cy="45" r="1" fill="#fff"/></g>' +
      '<path d="M20 70 C26 76 36 76 40 71" stroke="#2a1608" stroke-width="1.4" fill="none"/></svg>';
  }

  function tortoise() {
    return '<svg viewBox="0 0 170 104"><defs><radialGradient id="ts" cx=".4" cy=".25" r=".9"><stop offset="0" stop-color="#6b4522"/><stop offset=".55" stop-color="#34200e"/><stop offset="1" stop-color="#150b04"/></radialGradient></defs>' +
      '<path d="M120 90 L138 90 L141 102 L116 102Z" fill="#4e4630"/><path d="M142 86 L156 88 L150 94Z" fill="#4e4630"/>' +
      '<path d="M28 84 C26 30 138 26 146 84Z" fill="url(#ts)" stroke="#0e0804" stroke-width="1.5"/>' +
      '<g stroke="#120a04" stroke-width="1.6" fill="none"><path d="M62 84 C58 58 64 38 74 30"/><path d="M88 84 L88 28"/><path d="M114 84 C118 58 112 38 102 30"/><path d="M34 68 C70 60 108 60 140 68"/><path d="M40 52 C74 44 104 44 134 52"/></g>' +
      '<g stroke="#d49a2c" stroke-width="1.6" stroke-opacity=".75" fill="none" stroke-linecap="round"><path d="M75 76 l-3 -8 M81 76 l-1 -10 M70 70 l-7 -4"/><path d="M96 76 l3 -9 M101 74 l6 -7 M91 76 l0 -10"/><path d="M52 64 l-3 -7 M58 62 l1 -8"/><path d="M120 64 l3 -7 M114 62 l-1 -8"/><path d="M80 46 l-2 -7 M88 44 l0 -8 M96 46 l3 -6"/></g>' +
      '<path d="M26 84 L146 84 L142 94 L32 94Z" fill="#6b5030" stroke="#1b1006" stroke-width="1.2"/>' +
      '<ellipse cx="22" cy="78" rx="15" ry="11" fill="#5d5036"/><path d="M12 72 C16 66 26 66 30 72" stroke="#d49a2c" stroke-width="1.6" stroke-opacity=".7" fill="none"/><path d="M8 82 L12 80 L12 84Z" fill="#2e2512"/>' +
      '<g class="eye"><circle cx="16" cy="74" r="3.3" fill="#3a200c"/><circle cx="15" cy="73" r="1.1" fill="#fff"/></g>' +
      '<path d="M36 94 L54 94 L56 104 L32 104Z" fill="#5d5036"/><path d="M62 94 L74 94 L74 99 Q68 101 62 99Z" fill="#5d5036"/><path d="M62 96 q6 3 12 0" stroke="#2b2310" stroke-width="1" fill="none"/></svg>';
  }

  function dove() {
    return '<svg viewBox="0 0 90 96"><defs><linearGradient id="dv" x1="0" x2="1"><stop offset="0" stop-color="#c9b9a2"/><stop offset=".5" stop-color="#9b8872"/><stop offset="1" stop-color="#5f5244"/></linearGradient></defs>' +
      '<path d="M72 70 L88 84 L68 78Z" fill="#6e6152"/><path d="M40 92 l0 -8 M52 92 l0 -8" stroke="#a86a66" stroke-width="2.4"/>' +
      '<ellipse cx="46" cy="62" rx="26" ry="22" fill="url(#dv)"/><ellipse cx="34" cy="70" rx="14" ry="12" fill="#d9bfae" opacity=".8"/>' +
      '<circle cx="24" cy="38" r="12" fill="#b3a28d"/><path d="M13 38 L5 41 L13 43Z" fill="#40362c"/><circle cx="20" cy="36" r="5.2" fill="#e8dcc8" opacity=".9"/>' +
      '<g class="eye"><circle cx="20" cy="36" r="2.6" fill="#1b130c"/></g>' +
      '<g class="wing" style="transform-origin:34px 54px;transform:rotate(22deg);transition:transform 4s ease 3s"><path d="M32 54 C54 42 78 56 72 76 C58 70 42 68 32 54Z" fill="#8a7761" stroke="#4a3e30" stroke-width="1"/><path d="M44 60 l14 8 M52 58 l14 8" stroke="#4a3e30" stroke-width="1" opacity=".6"/><circle cx="52" cy="54" r="1.6" fill="#2a2018"/><circle cx="60" cy="58" r="1.4" fill="#2a2018"/></g></svg>';
  }

  function snakes() {
    var bl = '#16131a', hi = '#4a4352';
    function coil(d, w) { return '<path d="' + d + '" stroke="' + bl + '" stroke-width="' + w + '" fill="none" stroke-linecap="round"/><path d="' + d + '" stroke="' + hi + '" stroke-opacity=".55" stroke-width="' + (w * .18) + '" fill="none" stroke-linecap="round" transform="translate(-1.5 -2.5)"/>'; }
    var cp = 'M168 104 C150 108 132 98 116 94 C98 90 86 96 70 92';
    return '<svg viewBox="0 0 190 112"><ellipse cx="86" cy="100" rx="64" ry="10" fill="#050403" opacity=".7"/>' +
      coil('M22 98 C14 72 56 62 82 72 C112 82 126 96 150 90', 13) + coil('M34 90 C30 66 78 52 102 66 C126 80 128 98 108 100 C90 102 70 94 62 84', 12) +
      coil('M48 80 C50 60 92 48 110 60 C126 70 118 86 100 84 C88 82 82 72 90 66', 11) +
      '<circle cx="90" cy="66" r="6.2" fill="' + bl + '"/><circle cx="87.5" cy="64.5" r="1.4" fill="#d9a53a"/><circle cx="92.5" cy="64.5" r="1.4" fill="#d9a53a"/>' +
      '<g class="cop"><path d="' + cp + '" pathLength="100" class="cp1" stroke="#b9642c" stroke-width="10" fill="none" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="100"/>' +
      '<path d="' + cp + '" pathLength="100" class="cp2" stroke="#4e2410" stroke-opacity=".85" stroke-width="10" fill="none" stroke-dasharray="3.2 4.8" stroke-dashoffset="100" opacity="0"/>' +
      '<g class="cph" opacity="0"><animateMotion id="cpm" dur="6s" begin="indefinite" fill="freeze" rotate="auto" path="' + cp + '"/><path d="M-6 -6 L9 0 L-6 6 C-3 2 -3 -2 -6 -6Z" fill="#c4713a" stroke="#4e2410" stroke-width="1"/><circle cx="3" cy="-3" r="1.2" fill="#e5c24a"/></g></g></svg>';
  }

  function hawk() {
    return '<svg viewBox="0 0 100 130"><defs><linearGradient id="hw" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#ece9e2"/><stop offset="1" stop-color="#a9a69d"/></linearGradient><linearGradient id="hw2" x1="0" x2="1"><stop offset="0" stop-color="#e2dfd7"/><stop offset="1" stop-color="#8d8a82"/></linearGradient></defs>' +
      '<path d="M62 84 L74 126 L60 122 L50 124 L46 88Z" fill="url(#hw2)"/><path d="M60 100 l4 22 M54 98 l2 24" stroke="#6f6c64" stroke-width="1" opacity=".7"/>' +
      '<path d="M36 124 L36 100 M52 124 L52 100" stroke="#d6a93c" stroke-width="4" stroke-linecap="round"/><path d="M28 126 l8 -3 4 3 M44 126 l8 -3 4 3" stroke="#d6a93c" stroke-width="3" fill="none" stroke-linecap="round"/>' +
      '<path d="M26 62 C20 90 28 112 46 112 C70 112 76 84 64 62 C58 50 34 48 26 62Z" fill="url(#hw)"/>' +
      '<path d="M40 70 C32 88 38 106 52 108 C68 104 72 84 62 70 C56 64 46 64 40 70Z" fill="url(#hw2)"/><g stroke="#8d8a82" stroke-width="1" opacity=".75" fill="none"><path d="M44 78 q8 6 14 4 M42 86 q10 7 18 4 M44 94 q10 7 17 3"/></g>' +
      '<path d="M28 80 C34 96 40 100 44 104 C34 106 26 96 28 80Z" fill="#fff" opacity=".9"/>' +
      '<circle cx="32" cy="42" r="17" fill="url(#hw)"/><path d="M18 50 C8 52 6 58 12 66 C14 60 18 58 22 56Z" fill="#e0b84a"/><path d="M12 62 C10 66 12 68 14 68 C14 66 14 64 12 62Z" fill="#3a2e12"/>' +
      '<path d="M20 34 C26 30 34 30 38 34 L36 36 C30 34 24 36 20 38Z" fill="#a9a69d" opacity=".8"/>' +
      '<g class="eye"><circle cx="26" cy="41" r="4.6" fill="#f0b21c"/><circle cx="26" cy="41" r="2.4" fill="#120d05"/><circle cx="25" cy="40" r="1" fill="#fff"/></g></svg>';
  }

  function slugcat() {
    return '<svg viewBox="0 0 150 132"><defs><linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#e8e6de"/><stop offset="1" stop-color="#a6a49a"/></linearGradient></defs>' +
      '<path class="tail" d="M96 124 C140 124 148 86 130 58 C124 48 134 40 142 46" stroke="#e9e7df" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M96 124 C140 124 148 86 130 58" stroke="#a6a49a" stroke-width="3" fill="none" stroke-linecap="round" opacity=".5" transform="translate(3 3)"/>' +
      '<path d="M30 126 C22 94 34 64 60 58 C86 54 100 84 96 126Z" fill="url(#sg)"/>' +
      '<path d="M30 126 C28 106 34 90 44 78 L60 80 C58 100 58 114 62 126Z" fill="#dedcd3"/><ellipse cx="44" cy="127" rx="10" ry="4" fill="#efede6"/><ellipse cx="64" cy="127" rx="9" ry="4" fill="#efede6"/>' +
      '<path d="M26 40 C14 20 8 16 4 14 C14 12 28 22 38 28Z" fill="#e8e6de"/><path d="M52 24 C62 8 68 4 74 2 C74 14 66 26 58 32Z" fill="#d4d2c8"/>' +
      '<path d="M34 28 C20 32 14 52 24 60 C34 68 54 66 60 52 C66 38 56 24 34 28Z" fill="url(#sg)"/><path d="M24 56 C16 56 10 60 12 64 C16 68 26 66 32 62Z" fill="#f2f0e9"/>' +
      '<g class="eye"><ellipse cx="34" cy="46" rx="6" ry="7.4" fill="#0e0e12"/><ellipse cx="32.4" cy="43.4" rx="2.1" ry="2.5" fill="#fff"/></g><g class="eye"><ellipse cx="52" cy="46" rx="5.4" ry="7" fill="#0e0e12"/><ellipse cx="50.6" cy="43.6" rx="1.9" ry="2.3" fill="#fff"/></g>' +
      '<path d="M14 62 l4 -1" stroke="#7a7870" stroke-width="1.2"/></svg>';
  }

  function rover() {
    function wheel(cx) { return '<g><circle cx="' + cx + '" cy="100" r="15" fill="#0e0e10" stroke="#5b5d62" stroke-width="2"/><circle cx="' + cx + '" cy="100" r="9.5" fill="#6d7076"/><circle cx="' + cx + '" cy="100" r="4" fill="#2a2b2e"/>' +
      '<g stroke="#3a3b3f" stroke-width="2"><path d="M' + (cx - 15) + ' 100 h30 M' + cx + ' 85 v30"/></g><g stroke="#8a8d93" stroke-width="1.2" opacity=".7"><path d="M' + (cx - 11) + ' 90 l4 -3 M' + (cx + 4) + ' 87 l5 3 M' + (cx + 12) + ' 102 l-1 5 M' + (cx - 10) + ' 109 l5 3"/></g></g>'; }
    return '<svg viewBox="0 0 230 128"><defs><linearGradient id="rv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9ccd1"/><stop offset=".5" stop-color="#8b8e95"/><stop offset="1" stop-color="#4a4c52"/></linearGradient><linearGradient id="rg" x1="0" x2="1"><stop offset="0" stop-color="#d8dade"/><stop offset="1" stop-color="#6a6d73"/></linearGradient></defs>' +
      '<path d="M40 100 L84 76 L132 88 L180 100 M84 76 L100 100 M132 88 L150 100" stroke="#7d8087" stroke-width="3.4" fill="none" stroke-linecap="round"/>' +
      wheel(38) + wheel(100) + wheel(150) + wheel(196) + '<g opacity=".55">' + wheel(70).replace(/r="15"/g, 'r="13"') + '</g>' +
      '<path d="M170 46 L196 46 L202 66 L168 66Z" fill="#3a3c40"/><g stroke="#5c5f65" stroke-width="2"><path d="M176 48 v16 M184 48 v16 M192 48 v16"/></g><path d="M196 52 L218 50 L218 62 L198 62Z" fill="#9fa2a8"/>' +
      '<path d="M52 58 L168 54 L176 84 L48 84Z" fill="url(#rv)" stroke="#3a3c40" stroke-width="1.5"/><path d="M60 62 L164 60" stroke="#e5e7ea" stroke-width="1.6" opacity=".8"/>' +
      '<g stroke="#2e3034" stroke-width="1.2" fill="none"><path d="M82 58 v26 M118 57 v26 M146 56 v26"/></g><rect x="92" y="62" width="20" height="12" fill="#cfd2d6" opacity=".75"/><rect x="124" y="64" width="16" height="10" fill="#3c4a63" opacity=".8"/>' +
      '<path d="M70 58 L70 22 L76 22 L76 58Z" fill="#c8cbd0"/><path d="M70 22 L52 16 L52 30 L72 30Z" fill="#6f7279" stroke="#2e3034" stroke-width="1.2"/><g class="eye"><circle cx="55" cy="23" r="4.6" fill="#0a0d14" stroke="#9fa2a8" stroke-width="1.2"/><circle cx="55" cy="23" r="2.4" fill="#9fd6ff"/><circle cx="54" cy="22" r="1" fill="#fff"/></g><rect x="60" y="18" width="10" height="7" fill="#3a3c40"/>' +
      '<path d="M54 78 C40 78 30 70 24 64 L18 72 C26 82 44 90 58 86Z" fill="#a9acb2" stroke="#3a3c40" stroke-width="1.2"/><circle cx="22" cy="68" r="7" fill="#5c5f65" stroke="#2e3034" stroke-width="1.2"/></svg>';
  }

  var ANIMALS = {
    tabby: { name: "Tabby cat", w: .15, eyes: "#c9e83a", stump: 1, face: -1, markup: function () { return cat(TABBY); }, story: "The big tabby. My first pet, my first best friend, and the name that was my first word. Green-gold eyes that were never really in the dark." },
    tuxedo: { name: "Tuxedo cat", w: .15, eyes: "#c9e83a", stump: 2, face: -1, markup: function () { return cat(TUX); }, story: "The tuxedo. My second pet, who came to us because we found each other in the woods." },
    tortoise: { name: "Mrs. T", w: .125, eyes: "#a8631e", ground: [.20, .935], climb: 0, face: -1, markup: tortoise, story: "Mrs. T, a box tortoise with a stump where her right front foot should be, from an attack she survived. She grew from the size of a silver dollar to six inches across: dark brown shell, sweet brown eyes. We were friends for ten years, until I left for college and had to set her free. Strong and adventurous, and happiest where the crowd is, she does not stay on the ground: watch her climb right up onto the stump." },
    dogs: { name: "The dogs", w: .2, eyes: "#a8631e", stump: 3, face: -1, variants: 3, markup: function (v) { return dog(v); }, story: "The dogs. A long line of them, every kind, that I walked as a kennel aide and junior vet tech through summers in college. Touch the tree again and another one trots in." },
    dove: { name: "Mourning dove squab", w: .1, eyes: "#fff2c4", stump: 4, face: -1, markup: dove, story: "A mourning dove squab. I cared for it until its hurt wing healed and it could fly away. Watch the wing. (When it is ready, it goes. Touch the birch and it may come back.)" },
    hawk: { name: "White hawk", w: .12, eyes: "#ffd35a", stump: 6, face: -1, markup: hawk, story: "A white hawk, for the meaning of my son's name." },
    slugcat: { name: "Slugcat", w: .105, eyes: "#f2f2ff", stump: 7, face: -1, markup: slugcat, story: "A slugcat, a la Rain World, for my daughter." },
    rover: { name: "Curiosity", w: .21, eyes: "#bfe3ff", ground: [.72, .95], face: -1, markup: rover, story: "Curiosity, the Mars rover. Almost thirteen years after it landed, engineers are still teaching an old rover new tricks. My spirit animal is outside of the animal kingdom." },
    snakes: { name: "Black snakes and a copperhead", w: .19, eyes: "#d9a53a", stump: 5, face: -1, markup: snakes, story: "A pile of black snakes, curled up together, and a copperhead sliding up to join them. I walked under them, or leapt past them, in the woods by the lake behind my childhood home, and I still meet them on trail runs. The copperhead and I recently sunbathed near each other on the granite outcrops beside the waterfalls on the Potomac River Trail in McLean, Virginia." }
  };

  var live = {};   /* id -> { el, state } */
  function stumpTop(i) { var s = STUMPS[i], sc = (.5 + .6 * s[1]) * s[2]; return [s[0], s[1] - .004 * sc]; }   /* feet land on the top of the stump */
  function targetFor(a) { if (a.ground) return a.ground; var t = stumpTop(a.stump); return t; }
  function seatFor(a) { return a.climb != null ? stumpTop(a.climb) : targetFor(a); }
  function scaleAt(y) { return .62 + .62 * y; }

  function layoutTrees() {
    treesEl.innerHTML = "";
    TREES.forEach(function (tr) {
      var b = document.createElement("button"); b.type = "button"; b.className = "tree" + (tr.called ? " called" : "");
      b.style.left = tr.x * 100 + "%"; b.style.top = "0"; b.style.height = (GROUND * 100 + 2) + "%"; b.style.width = Math.max(tr.w * 1.15, .06) * 100 + "%";
      b.setAttribute("aria-label", ANIMALS[tr.id].name + ": " + tr.tip);
      b.innerHTML = '<span class="tip">' + tr.tip + '</span>';
      b.addEventListener("click", function () { call(tr, b); });
      tr.btn = b; treesEl.appendChild(b);
    });
  }

  function showCard(a) { card.innerHTML = '<b></b><span></span>'; card.firstChild.textContent = a.name; card.lastChild.textContent = a.story; card.hidden = false; }

  function eyesAt(tr, a) {
    var e = document.createElement("div"); e.className = "eyes"; e.style.left = tr.x * 100 + "%"; e.style.top = (GROUND - .13) * 100 + "%"; e.style.fontSize = Math.max(9, W * .011) + "px";
    e.innerHTML = '<i style="background:radial-gradient(circle at 40% 40%,#fff,' + a.eyes + ' 55%,#2a1a08);box-shadow:0 0 .9em .25em ' + a.eyes + '99"></i><i style="background:radial-gradient(circle at 40% 40%,#fff,' + a.eyes + ' 55%,#2a1a08);box-shadow:0 0 .9em .25em ' + a.eyes + '99"></i>';
    stage.appendChild(e); return e;
  }

  function call(tr, btn) {
    var a = ANIMALS[tr.id], L = live[tr.id];
    hint.style.opacity = 0;
    if (L && L.state !== "gone") { showCard(a); if (tr.id === "dogs" && L.state === "sat") { dismiss(tr.id, function () { call(tr, btn); }); } return; }
    var prevV = L && L.v; if (L && L.state === "gone") { delete live[tr.id]; }
    tr.called = true; btn.classList.add("called");
    var e = eyesAt(tr, a); live[tr.id] = { state: "eyes", eyes: e, v: a.variants ? ((prevV == null ? (Math.random() * 3 | 0) : prevV + 1) % 3) : 0 };
    var delay = still ? 50 : 300; setTimeout(function () { e.classList.add("on"); }, delay);
    setTimeout(function () { emerge(tr, a); }, still ? 100 : 2800);
  }

  function emerge(tr, a) {
    var L = live[tr.id]; if (!L) return;
    var el = document.createElement("div"); el.className = "critter"; el.innerHTML = '<div class="flip">' + a.markup(L.v || 0) + '</div>'; L.el = el;
    var wPct = a.w * 100; el.style.width = wPct * scaleAt(.9) + "%";
    el.style.left = tr.x * 100 + "%"; el.style.top = (GROUND + .02) * 100 + "%";
    el.addEventListener("click", function () { showCard(a); });
    stage.appendChild(el);
    var tgt = targetFor(a), sc = scaleAt(tgt[1]);
    el.style.width = wPct * sc + "%";
    var flip = el.firstChild;
    /* they all face the fire when they sit */
    var side = tgt[0] < .5 ? 1 : -1;     /* the fire is to the right of left-side seats */
    var art = a.face;                    /* which way the drawing faces: -1 = left */
    flip.style.transform = "scaleX(" + (art === (side > 0 ? 1 : -1) ? 1 : -1) + ")";
    el.dataset.side = side;
    void el.offsetWidth; el.classList.add("in", "walking");
    L.state = "walking";
    requestAnimationFrame(function () { el.style.left = tgt[0] * 100 + "%"; el.style.top = tgt[1] * 100 + "%"; });
    if (L.eyes) { setTimeout(function () { L.eyes.classList.remove("on"); }, 1200); setTimeout(function () { L.eyes.remove(); L.eyes = null; }, 3200); }
    function settle() {
      el.classList.remove("walking", "climbing"); el.classList.add("sat"); L.state = "sat"; showCard(a);
      if (tr.id === "snakes") copperhead(el);
      if (tr.id === "dove") { var w = el.querySelector(".wing"); if (w) w.style.transform = "rotate(0deg)"; setTimeout(function () { fly(tr.id); }, 16000); }
    }
    setTimeout(function () {
      if (a.climb == null) { settle(); return; }
      /* a pause at the foot of the stump, then up: front legs first, shell tilted, the rest of her hauled after */
      el.classList.remove("walking"); L.state = "climbing";
      var top = stumpTop(a.climb), sc2 = scaleAt(top[1]);
      setTimeout(function () {
        el.classList.add("climbing"); el.style.transition = "left 3.6s ease-in-out, top 3.6s cubic-bezier(.3,.1,.3,1), opacity 2.4s ease";
        requestAnimationFrame(function () { el.style.left = top[0] * 100 + "%"; el.style.top = top[1] * 100 + "%"; el.style.width = a.w * 100 * sc2 + "%"; });
        setTimeout(settle, still ? 100 : 3800);
      }, still ? 50 : 1400);
    }, still ? 150 : 6200);
  }

  function copperhead(el) {
    var p1 = el.querySelector(".cp1"), p2 = el.querySelector(".cp2"), h = el.querySelector(".cph"), m = el.querySelector("#cpm");
    if (!p1) return;
    p1.style.transition = "stroke-dashoffset 6s ease-in-out"; p2.style.transition = "stroke-dashoffset 6s ease-in-out, opacity 1s";
    void p1.getBoundingClientRect();
    p1.style.strokeDashoffset = "0"; p2.style.opacity = "1"; p2.style.strokeDashoffset = "0";
    if (h) { h.setAttribute("opacity", "1"); if (m && m.beginElement) m.beginElement(); }
  }

  function fly(id) {
    var L = live[id]; if (!L || !L.el) return;
    var el = L.el; el.classList.remove("sat"); el.classList.add("fly"); L.state = "flying";
    el.style.left = (parseFloat(el.style.left) + (Math.random() < .5 ? -1 : 1) * 24) + "%"; el.style.top = "-12%"; el.style.opacity = "0";
    setTimeout(function () { el.remove(); L.state = "gone"; var tr = TREES.filter(function (t) { return t.id === id; })[0]; tr.called = false; tr.btn.classList.remove("called"); card.hidden = true; }, 3400);
  }
  function dismiss(id, then) {
    var L = live[id]; if (!L || !L.el) { then && then(); return; }
    var el = L.el; el.style.transition = "opacity 1.6s"; el.style.opacity = "0"; L.state = "gone";
    setTimeout(function () { el.remove(); var v = L.v; delete live[id]; live[id] = { state: "gone", v: v }; then && then(); }, 1700);
  }

  function place() {
    /* critters keep their seat when the window is resized: percentages already handle it, widths refresh here */
    Object.keys(live).forEach(function (id) { var L = live[id]; if (!L || !L.el) return; var a = ANIMALS[id], t = seatFor(a); L.el.style.width = a.w * 100 * scaleAt(t[1]) * 1 + "%"; });
  }

  function lightCritters() {
    Object.keys(live).forEach(function (id) {
      var L = live[id]; if (!L || !L.el) return;
      var r = L.el.getBoundingClientRect(), sr = stage.getBoundingClientRect(), x = r.left + r.width / 2 - sr.left, y = r.bottom - sr.top;
      var k = Math.min(1.25, .42 + lightAt(x, y) * 1.05), dir = x < fx ? 1 : -1;
      L.el.style.filter = "brightness(" + k.toFixed(3) + ") sepia(.18) drop-shadow(" + (dir * 3) + "px 0 3px rgba(255,140,50," + (.5 * Math.min(1, k)).toFixed(2) + "))";
    });
  }


  /* ---------- sound: a fire and crickets, made live and never repeating, so it can run for hours ---------- */
  (function () {
    var btn = document.getElementById("sound"); if (!btn) return;
    var AC = window.AudioContext || window.webkitAudioContext; if (!AC) { btn.hidden = true; return; }
    var ac = null, master, on = false, timers = [], noiseBuf = null;
    function noise() { if (noiseBuf) return noiseBuf; var n = ac.sampleRate * 4, b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0), last = 0; for (var i = 0; i < n; i++) { var w = Math.random() * 2 - 1; last = (last + .02 * w) / 1.02; d[i] = w; } return (noiseBuf = b); }
    function src(loop) { var s = ac.createBufferSource(); s.buffer = noise(); s.loop = !!loop; return s; }

    function build() {
      ac = new AC(); master = ac.createGain(); master.gain.value = 0; master.connect(ac.destination);
      /* no wind or hiss bed: only the crackles and the crickets */
      crackle(); crickets();
    }

    /* crackles and pops: short bursts of noise, in little clusters with quiet between */
    function crackle() {
      function burst(big) {
        var t = ac.currentTime + .02, s = src(false), f = ac.createBiquadFilter(), g = ac.createGain(), pan = ac.createStereoPanner ? ac.createStereoPanner() : null;
        f.type = "bandpass"; f.frequency.value = big ? 900 + Math.random() * 700 : 1400 + Math.random() * 3200; f.Q.value = big ? .7 : 1.4 + Math.random() * 3;
        var peak = big ? .22 + Math.random() * .16 : .09 + Math.random() * .3, dur = big ? .04 + Math.random() * .04 : .012 + Math.random() * .05;
        g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + .002); g.gain.exponentialRampToValueAtTime(.0008, t + dur);
        s.connect(f); f.connect(g); if (pan) { pan.pan.value = (Math.random() - .5) * .9; g.connect(pan); pan.connect(master); } else g.connect(master);
        s.start(t, Math.random() * 3); s.stop(t + dur + .05);
      }
      (function next() {
        if (!on) { timers.push(setTimeout(next, 600)); return; }
        var n = 1 + (Math.random() < .35 ? 1 + (Math.random() * 4 | 0) : 0);
        for (var i = 0; i < n; i++) setTimeout(function () { burst(Math.random() < .07); }, i * (20 + Math.random() * 70));
        timers.push(setTimeout(next, 90 + Math.pow(Math.random(), 1.6) * 1500));
      })();
    }

    /* crickets: several, each in its own place and its own pitch, chirping in short trills */
    function crickets() {
      function voice(pitch, pan, rate, level) {
        var p = ac.createStereoPanner ? ac.createStereoPanner() : null; if (p) { p.pan.value = pan; p.connect(master); }
        (function chirp() {
          if (on) {
            var t0 = ac.currentTime + .03, pulses = 3 + (Math.random() * 3 | 0), gap = .028 + Math.random() * .008;
            for (var k = 0; k < pulses; k++) {
              var o = ac.createOscillator(), g = ac.createGain(), o2 = ac.createOscillator(), g2 = ac.createGain(), t = t0 + k * gap, d = .017;
              o.type = "sine"; o.frequency.value = pitch * (1 + (Math.random() - .5) * .006); o2.type = "sine"; o2.frequency.value = pitch * 2.01; g2.gain.value = .22;
              g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + .005); g.gain.linearRampToValueAtTime(0, t + d);
              o.connect(g); o2.connect(g2); g2.connect(g); g.connect(p || master); o.start(t); o2.start(t); o.stop(t + d + .01); o2.stop(t + d + .01);
            }
          }
          timers.push(setTimeout(chirp, rate * (.8 + Math.random() * .5) * 1000));
        })();
      }
      [[4300, -.7, .62, .0075], [4750, .5, .74, .0065], [5100, -.2, .55, .0055], [3900, .8, .9, .0065], [4550, -.9, .68, .005], [5300, .1, .8, .0045]].forEach(function (c, i) { setTimeout(function () { voice(c[0], c[1], c[2], c[3]); }, i * 370); });
    }

    function setOn(v) {
      on = v; btn.setAttribute("aria-pressed", v); btn.textContent = v ? "Sound off" : "Sound on";
      if (v) { if (!ac) build(); ac.resume && ac.resume(); master.gain.cancelScheduledValues(ac.currentTime); master.gain.setTargetAtTime(.9, ac.currentTime, 1.2); }
      else if (ac) { master.gain.cancelScheduledValues(ac.currentTime); master.gain.setTargetAtTime(0, ac.currentTime, .5); setTimeout(function () { if (!on && ac) ac.suspend(); }, 1800); }
    }
    btn.addEventListener("click", function () { setOn(!on); });
    document.addEventListener("visibilitychange", function () { if (!ac) return; if (document.hidden) ac.suspend(); else if (on) ac.resume(); });
  })();

  function loop(ms) { draw(ms); requestAnimationFrame(loop); }
  window.addEventListener("resize", function () { size(); if (still) draw(9000); });
  size();
  if (still) draw(9000); else requestAnimationFrame(loop);
})();
