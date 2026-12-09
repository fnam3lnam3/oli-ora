/* The fire in the clearing.
   A night campfire in the woods, under the sky of the hill. Six trees ring the clearing and six stumps wait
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
  var STUMPS = [[.20, .86, .8], [.34, .90, 1], [.66, .90, 1], [.78, .82, .85], [.37, .72, .6], [.63, .72, .6]];   /* x, y (fractions), size */
  var TREES = [
    { id: "tortoise", x: .07, w: .105, tip: "Touch the old oak" },
    { id: "tabby", x: .21, w: .075, tip: "Touch the beech" },
    { id: "dove", x: .39, w: .052, tip: "Touch the birch" },
    { id: "snakes", x: .61, w: .052, tip: "Touch the hickory" },
    { id: "tuxedo", x: .80, w: .075, tip: "Touch the maple" },
    { id: "dogs", x: .93, w: .105, tip: "Touch the sycamore" }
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
    layoutTrees();
    place();
  }

  /* ---------- drawing ---------- */
  function warm(a, k) { return "rgba(" + Math.round(255 * k) + "," + Math.round(138 * k) + "," + Math.round(30 * k) + "," + a + ")"; }
  function lightAt(x, y) { var dx = (x - fx) / (W * .5), dy = (y - fy) / (H * .38); return flick / (1 + (dx * dx + dy * dy) * 4.2); }

  function trunk(x, w, top, bottom, tint, lean, lit, big) {
    var g = ctx.createLinearGradient(x - w / 2, 0, x + w / 2, 0);
    var dir = x < fx ? 1 : -1;              /* the side facing the fire is lit */
    var l = Math.min(1, lit);
    var dark = "rgb(" + Math.round(8 + tint * 8) + "," + Math.round(6 + tint * 5) + "," + Math.round(5 + tint * 3) + ")";
    var warmc = "rgb(" + Math.round(40 + l * 150 * (big ? 1 : .6)) + "," + Math.round(24 + l * 74 * (big ? 1 : .6)) + "," + Math.round(14 + l * 22) + ")";
    if (dir > 0) { g.addColorStop(0, dark); g.addColorStop(.55, dark); g.addColorStop(1, warmc); } else { g.addColorStop(0, warmc); g.addColorStop(.45, dark); g.addColorStop(1, dark); }
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.moveTo(x - w * .46 + lean, top); ctx.lineTo(x + w * .46 + lean, top); ctx.lineTo(x + w * .52, bottom); ctx.lineTo(x - w * .52, bottom); ctx.closePath(); ctx.fill();
    /* bark furrows */
    ctx.strokeStyle = "rgba(0,0,0,.45)"; ctx.lineWidth = Math.max(1, w * .035);
    var n = Math.max(3, Math.round(w / 9));
    for (var i = 0; i < n; i++) { var u = (i + .5) / n, bx = x - w * .5 + u * w; ctx.beginPath(); ctx.moveTo(bx + lean, top); ctx.bezierCurveTo(bx + w * .04 + lean * .6, top + (bottom - top) * .35, bx - w * .04, top + (bottom - top) * .65, bx, bottom); ctx.stroke(); }
    if (big) {   /* lit ridges on the fire side */
      ctx.strokeStyle = warm(.35 * l, 1); ctx.lineWidth = Math.max(1, w * .02);
      for (var j = 0; j < n; j++) { var uu = dir > 0 ? .78 + (j / n) * .2 : .02 + (j / n) * .2, bxx = x - w * .5 + uu * w; ctx.beginPath(); ctx.moveTo(bxx, bottom - (bottom - top) * .85); ctx.lineTo(bxx, bottom); ctx.stroke(); }
    }
  }

  function stump(sx, sy, sz) {
    var s = (.5 + .6 * sy / H) * sz, rx = H * .07 * s, ry = rx * .36, h = H * .06 * s, lit = lightAt(sx, sy);
    var side = ctx.createLinearGradient(sx - rx, 0, sx + rx, 0), k = Math.min(1, lit * 1.3), dir = sx < fx ? 1 : -1;
    var d = "rgb(20,12,8)", wc = "rgb(" + Math.round(70 + 150 * k) + "," + Math.round(38 + 70 * k) + "," + Math.round(16 + 20 * k) + ")";
    if (dir > 0) { side.addColorStop(0, d); side.addColorStop(.5, "rgb(34,20,12)"); side.addColorStop(1, wc); } else { side.addColorStop(0, wc); side.addColorStop(.5, "rgb(34,20,12)"); side.addColorStop(1, d); }
    ctx.fillStyle = side; ctx.beginPath(); ctx.moveTo(sx - rx, sy); ctx.lineTo(sx - rx * 1.08, sy + h); ctx.bezierCurveTo(sx - rx * .5, sy + h + ry * 1.1, sx + rx * .5, sy + h + ry * 1.1, sx + rx * 1.08, sy + h); ctx.lineTo(sx + rx, sy); ctx.closePath(); ctx.fill();
    /* top, with rings */
    var tg = ctx.createRadialGradient(sx + (fx - sx) * .12, sy, 0, sx, sy, rx);
    tg.addColorStop(0, "rgb(" + Math.round(120 + 120 * k) + "," + Math.round(80 + 80 * k) + "," + Math.round(44 + 40 * k) + ")"); tg.addColorStop(1, "rgb(" + Math.round(50 + 60 * k) + "," + Math.round(32 + 36 * k) + "," + Math.round(18 + 18 * k) + ")");
    ctx.fillStyle = tg; ctx.beginPath(); ctx.ellipse(sx, sy, rx, ry, 0, 0, 7); ctx.fill();
    ctx.strokeStyle = "rgba(30,16,8,.5)"; ctx.lineWidth = 1;
    for (var r = .18; r < 1; r += .17) { ctx.beginPath(); ctx.ellipse(sx + rx * .04, sy, rx * r, ry * r, 0, 0, 7); ctx.stroke(); }
  }

  function logs() {
    var s = H / 700;
    function log(x0, y0, x1, y1, w) {
      var g = ctx.createLinearGradient(x0, y0 - w, x0, y0 + w); g.addColorStop(0, "#2a1a0e"); g.addColorStop(.5, "#120a05"); g.addColorStop(1, "#050302");
      ctx.strokeStyle = g; ctx.lineCap = "round"; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      ctx.strokeStyle = warm(.55 * flick, 1); ctx.lineWidth = w * .22; ctx.beginPath(); ctx.moveTo(x0 + 3, y0 - w * .2); ctx.lineTo(x1 - 3, y1 - w * .2); ctx.stroke();
    }
    log(fx - 48 * s, fy + 8 * s, fx + 40 * s, fy - 10 * s, 15 * s); log(fx + 46 * s, fy + 6 * s, fx - 34 * s, fy - 8 * s, 13 * s);
  }

  function draw(ms) {
    var t = ms / 1000, dt = Math.min(.05, T ? t - T : .016); T = t;
    flick = .78 + .16 * Math.sin(t * 7.1) + .1 * Math.sin(t * 13.7 + 1) + .07 * Math.sin(t * 23.3 + 2) + (Math.random() - .5) * .08;
    ctx.clearRect(0, 0, W, H);
    var gy = H * GROUND;

    /* the ground: dark earth, a pool of firelight */
    var gr = ctx.createLinearGradient(0, gy - H * .06, 0, H); gr.addColorStop(0, "#080503"); gr.addColorStop(1, "#0d0805");
    ctx.fillStyle = gr; ctx.fillRect(0, gy - H * .06, W, H);

    /* forest behind: three ranks fading into the dark, mist between */
    for (var i = 0; i < back.length; i++) {
      var b = back[i], x = b[0] * W, w = b[1] * W, rank = b[2], lit = lightAt(x, gy) * (.22 + .35 * (1 - rank)) ;
      trunk(x, w * (.6 + (1 - rank) * .8), H * .12, gy - rank * H * .045 + H * .02, rank, b[3] * W, lit, false);
    }
    var mist = ctx.createLinearGradient(0, gy - H * .3, 0, gy + H * .02); mist.addColorStop(0, "rgba(40,50,70,0)"); mist.addColorStop(.7, "rgba(38,44,60,.16)"); mist.addColorStop(1, "rgba(30,26,30,.04)");
    ctx.fillStyle = mist; ctx.fillRect(0, gy - H * .3, W, H * .32);

    /* the six trees that can be touched */
    TREES.forEach(function (tr) {
      var x = tr.x * W, w = tr.w * W, lit = lightAt(x, gy) * .85 + (tr.called ? .04 : 0);
      trunk(x, w, -10, gy + H * .015, .5, (tr.x < .5 ? -1 : 1) * w * .06, lit, true);
      /* roots */
      ctx.fillStyle = "rgb(" + Math.round(18 + lit * 60) + "," + Math.round(11 + lit * 30) + ",8)";
      ctx.beginPath(); ctx.moveTo(x - w * .5, gy + H * .015); ctx.quadraticCurveTo(x - w * .85, gy + H * .02, x - w * 1.0, gy + H * .035); ctx.lineTo(x - w * .3, gy + H * .02); ctx.fill();
      ctx.beginPath(); ctx.moveTo(x + w * .5, gy + H * .015); ctx.quadraticCurveTo(x + w * .85, gy + H * .02, x + w * 1.0, gy + H * .035); ctx.lineTo(x + w * .3, gy + H * .02); ctx.fill();
    });

    /* canopy: thick leaves overhead, fading into the trunks, with an opening for the stars */
    var cg = ctx.createLinearGradient(0, 0, 0, H * .56); cg.addColorStop(0, "rgba(1,1,1,1)"); cg.addColorStop(.5, "rgba(1,1,1,.96)"); cg.addColorStop(1, "rgba(1,1,1,0)");
    ctx.fillStyle = cg;
    ctx.beginPath(); ctx.rect(0, 0, W, H * .56); ctx.ellipse(W * .5, H * .05, W * .27, H * .2, 0, 0, Math.PI * 2, true); ctx.fill("evenodd");
    ctx.fillStyle = "#010101";
    for (var c = 0; c < 150; c++) { var a = rnd(c) * Math.PI * 2, ex = W * .5 + Math.cos(a) * (W * .27 + rnd(c + 40) * W * .035), ey = H * .05 + Math.sin(a) * (H * .2 + rnd(c + 80) * H * .03); if (ey < 0 || ey > H * .34) continue; ctx.beginPath(); ctx.arc(ex, ey, 5 + rnd(c + 120) * 24, 0, 7); ctx.fill(); }
    /* firelit underside of the leaves */
    var ul = ctx.createRadialGradient(fx, H * .18, 0, fx, H * .18, W * .34); ul.addColorStop(0, warm(.1 * flick, 1)); ul.addColorStop(1, warm(0, 1));
    ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = ul; ctx.fillRect(0, 0, W, H * .4); ctx.globalCompositeOperation = "source-over";

    /* stumps */
    STUMPS.slice().sort(function (p, q) { return p[1] - q[1]; }).forEach(function (s) { stump(s[0] * W, s[1] * H, s[2]); });

    /* the pool of light on the ground and on everything near the fire */
    var pool = ctx.createRadialGradient(fx, fy, 0, fx, fy, W * .46);
    pool.addColorStop(0, warm(.4 * flick, 1)); pool.addColorStop(.25, warm(.18 * flick, 1)); pool.addColorStop(1, warm(0, 1));
    ctx.save(); ctx.translate(0, fy); ctx.scale(1, .42); ctx.translate(0, -fy);
    ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = pool; ctx.fillRect(0, 0, W, H * 2.4); ctx.restore();
    ctx.globalCompositeOperation = "source-over";

    /* logs, embers glowing under the flames */
    logs();
    var bed = ctx.createRadialGradient(fx, fy + 4, 0, fx, fy + 4, H * .09); bed.addColorStop(0, "rgba(255,170,60,.7)"); bed.addColorStop(.4, "rgba(255,100,20,.4)"); bed.addColorStop(1, "rgba(120,20,0,0)");
    ctx.globalCompositeOperation = "lighter"; ctx.fillStyle = bed; ctx.fillRect(fx - H * .1, fy - H * .05, H * .2, H * .12);

    /* flames */
    if (!still) { spawn(dt); step(parts, dt, true); step(embers, dt, false); step(smoke, dt, true); }
    parts.forEach(function (p) {
      var u = p.life / p.max, r = p.r * (1 - u * .8), g2 = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 1.6);
      var col = u < .25 ? "255,244,190" : u < .6 ? "255,160,40" : "210,50,8";
      g2.addColorStop(0, "rgba(" + col + "," + (.34 * (1 - u)) + ")"); g2.addColorStop(1, "rgba(" + col + ",0)");
      ctx.fillStyle = g2; ctx.fillRect(p.x - r * 1.6, p.y - r * 1.6, r * 3.2, r * 3.2);
    });
    /* sparks */
    embers.forEach(function (e) {
      var u = e.life / e.max, a = (1 - u) * (.6 + .4 * Math.sin(T * 30 + e.ph));
      ctx.fillStyle = "rgba(255," + Math.round(170 - u * 90) + ",40," + a + ")"; ctx.beginPath(); ctx.arc(e.x, e.y, 1.1 + (1 - u) * 1.3, 0, 7); ctx.fill();
    });
    /* smoke drifting up through the opening */
    ctx.globalCompositeOperation = "source-over";
    smoke.forEach(function (s) {
      var u = s.life / s.max, r = s.r * (1 + u * 5), g3 = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, r);
      g3.addColorStop(0, "rgba(90,86,86," + (.12 * (1 - u)) + ")"); g3.addColorStop(1, "rgba(90,86,86,0)"); ctx.fillStyle = g3; ctx.fillRect(s.x - r, s.y - r, r * 2, r * 2);
    });
    /* the whole frame, a little darker toward the edges, like a night photograph */
    var vg = ctx.createRadialGradient(W * .5, H * .62, H * .3, W * .5, H * .62, Math.max(W, H) * .78); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.62)");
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

  var ANIMALS = {
    tabby: { name: "Tabby cat", w: .15, eyes: "#c9e83a", stump: 1, face: -1, markup: function () { return cat(TABBY); }, story: "The big tabby. My first pet, my first best friend, and the name that was my first word. Green-gold eyes that were never really in the dark." },
    tuxedo: { name: "Tuxedo cat", w: .15, eyes: "#c9e83a", stump: 2, face: -1, markup: function () { return cat(TUX); }, story: "The tuxedo. My second pet, who came to us because we found each other in the woods." },
    tortoise: { name: "Mrs. T", w: .17, eyes: "#a8631e", ground: [.13, .93], face: -1, markup: tortoise, story: "Mrs. T, a box tortoise with a stump where her right front foot should be, from an attack she survived. She grew from the size of a silver dollar to six inches across: dark brown shell, sweet brown eyes. We were friends for ten years, until I left for college and had to set her free." },
    dogs: { name: "The dogs", w: .2, eyes: "#a8631e", stump: 3, face: -1, variants: 3, markup: function (v) { return dog(v); }, story: "The dogs. A long line of them, every kind, that I walked as a kennel aide and junior vet tech through summers in college. Touch the tree again and another one trots in." },
    dove: { name: "Mourning dove squab", w: .1, eyes: "#fff2c4", stump: 4, face: -1, markup: dove, story: "A mourning dove squab. I cared for it until its hurt wing healed and it could fly away. Watch the wing. (When it is ready, it goes. Touch the birch and it may come back.)" },
    snakes: { name: "Black snakes and a copperhead", w: .19, eyes: "#d9a53a", stump: 5, face: -1, markup: snakes, story: "A pile of black snakes, curled up together, and a copperhead sliding up to join them. I walked under them, or leapt past them, in the woods by the lake behind my childhood home, and I still meet them on trail runs. The copperhead and I recently sunbathed near each other on the granite outcrops beside the waterfalls on the Potomac River Trail in McLean, Virginia." }
  };

  var live = {};   /* id -> { el, state } */
  function stumpTop(i) { var s = STUMPS[i], sc = (.5 + .6 * s[1]) * s[2]; return [s[0], s[1] - .004 * sc]; }   /* feet land on the top of the stump */
  function targetFor(a) { if (a.ground) return a.ground; var t = stumpTop(a.stump); return t; }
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
    setTimeout(function () {
      el.classList.remove("walking"); el.classList.add("sat"); L.state = "sat"; showCard(a);
      if (tr.id === "snakes") copperhead(el);
      if (tr.id === "dove") { var w = el.querySelector(".wing"); if (w) w.style.transform = "rotate(0deg)"; setTimeout(function () { fly(tr.id); }, 16000); }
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
    Object.keys(live).forEach(function (id) { var L = live[id]; if (!L || !L.el) return; var a = ANIMALS[id], t = targetFor(a); L.el.style.width = a.w * 100 * scaleAt(t[1]) + "%"; });
  }

  function lightCritters() {
    Object.keys(live).forEach(function (id) {
      var L = live[id]; if (!L || !L.el) return;
      var r = L.el.getBoundingClientRect(), sr = stage.getBoundingClientRect(), x = r.left + r.width / 2 - sr.left, y = r.bottom - sr.top;
      var k = Math.min(1.25, .42 + lightAt(x, y) * 1.05), dir = x < fx ? 1 : -1;
      L.el.style.filter = "brightness(" + k.toFixed(3) + ") sepia(.18) drop-shadow(" + (dir * 3) + "px 0 3px rgba(255,140,50," + (.5 * Math.min(1, k)).toFixed(2) + "))";
    });
  }

  function loop(ms) { draw(ms); requestAnimationFrame(loop); }
  window.addEventListener("resize", function () { size(); if (still) draw(9000); });
  size();
  if (still) draw(9000); else requestAnimationFrame(loop);
})();
