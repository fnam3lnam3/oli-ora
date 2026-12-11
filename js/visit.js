/* Counts this visit once per browser session. No cookies, no storage of IP. See privacy.html. */
(function () {
  "use strict";
  if (navigator.doNotTrack === "1" || window.doNotTrack === "1" || navigator.globalPrivacyControl) return;
  if (/^(localhost|127\.|\[::1\])/.test(location.hostname)) return;
  try { if (sessionStorage.getItem("jn-counted")) return; sessionStorage.setItem("jn-counted", "1"); } catch (e) {}
  var url = "https://dash.juliananeelbauer.com/hit";
  if (navigator.sendBeacon) navigator.sendBeacon(url, ""); else fetch(url, { method: "POST", mode: "no-cors", keepalive: true });
})();
