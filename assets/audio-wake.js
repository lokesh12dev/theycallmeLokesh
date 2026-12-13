// AudioContext wake-up hardening (loaded as a classic script before the bundle).
// The app creates its AudioContext after the ENTER gesture (curtain animation),
// which some mobile browsers (esp. iOS Safari) leave suspended. Register every
// context the app creates and resume it on the next real user gesture.
(function () {
  var AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  var ctxs = [];
  function wake() {
    for (var i = 0; i < ctxs.length; i++) {
      var c = ctxs[i];
      if (c.state === "suspended") {
        try { var p = c.resume(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
      }
    }
  }
  function PatchedAudioContext() {
    var c = new AC();
    ctxs.push(c);
    if (c.state === "suspended") {
      try { var p = c.resume(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
    }
    return c;
  }
  PatchedAudioContext.prototype = AC.prototype;
  window.AudioContext = PatchedAudioContext;
  if (window.webkitAudioContext) window.webkitAudioContext = PatchedAudioContext;
  ["pointerdown", "touchend", "keydown", "click"].forEach(function (t) {
    document.addEventListener(t, wake, true);
  });
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) wake();
  });
})();
