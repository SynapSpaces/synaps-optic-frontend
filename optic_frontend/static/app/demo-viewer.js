/* The shared demo viewer (templates/demos/view.html, served at /d/<token>). The page arrives with every step
   in order; this shows one at a time. The hotspot or Next moves on, Back goes back, the arrow keys do both.
   "Zoom in" (shown on a phone) enlarges the picture inside its frame and keeps the marker in view.
   The page's CSP allows no inline script, so this file is all of it. Captions are the owner's text: they are
   only ever moved with textContent. */
(function () {
  "use strict";
  var steps = Array.prototype.slice.call(document.querySelectorAll("[data-step]"));
  var controls = document.querySelector("[data-controls]");
  if (!steps.length || !controls) return;
  var back = controls.querySelector("[data-back]");
  var forward = controls.querySelector("[data-forward]");
  var count = controls.querySelector("[data-count]");
  var live = document.querySelector("[data-live]");
  var zoom = controls.querySelector("[data-zoom]");
  var last = steps.length - 1;
  var at = 0;

  function show(i, focusHotspot) {
    at = Math.max(0, Math.min(i, last));
    steps.forEach(function (step, n) { step.hidden = n !== at; });
    if (steps[at + 1]) steps[at + 1].querySelector("img").loading = "eager";   // fetched while this step is read
    back.setAttribute("aria-disabled", at === 0 ? "true" : "false");   // never `disabled`: that drops keyboard focus
    forward.textContent = at === last && last > 0 ? "Start again" : "Next";
    count.textContent = "Step " + (at + 1) + " of " + steps.length;
    live.textContent = count.textContent + ": " + steps[at].querySelector("[data-caption]").textContent;
    if (focusHotspot) steps[at].querySelector("[data-next]").focus();
    reveal();
  }

  // Zoomed in, the picture is wider than its frame: bring this step's marker to the middle of it.
  function reveal() {
    if (zoom.getAttribute("aria-pressed") === "true") {
      steps[at].querySelector("[data-next]").scrollIntoView({ block: "nearest", inline: "center" });
    }
  }

  function advance(focusHotspot) { show(at === last ? 0 : at + 1, focusHotspot); }

  steps.forEach(function (step) {
    step.querySelector("[data-next]").addEventListener("click", function () { advance(true); });
  });
  back.addEventListener("click", function () { show(at - 1, false); });
  forward.addEventListener("click", function () { advance(false); });
  zoom.addEventListener("click", function () {
    var on = document.body.classList.toggle("zoomed");
    zoom.setAttribute("aria-pressed", on ? "true" : "false");
    zoom.textContent = on ? "Zoom out" : "Zoom in";
    reveal();
  });
  document.addEventListener("keydown", function (event) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "ArrowRight") show(at + 1, false);
    else if (event.key === "ArrowLeft") show(at - 1, false);
  });

  controls.hidden = false;
  show(0, false);
})();
