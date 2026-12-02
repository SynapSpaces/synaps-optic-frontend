/* The Inpaint card's painting area (templates/partials/ai_tools.html, backend POST /api/clips/{id}/inpaint).

   A canvas lies over the clip's first frame. Dragging a pointer over it paints round strokes; the canvas has the
   frame's own pixel size, so what is painted is the mask the backend takes: a PNG, paint on a transparent ground.
   The PNG is put into the form's request as the file field "mask" when htmx sends it, and a press with nothing
   painted is stopped here with the sentence the backend would answer.

   Every listener is on the document: htmx replaces the whole card after each press of one of its buttons, and a
   new canvas needs no set-up of its own. No dependency but htmx's events. */
(function () {
  "use strict";
  var PAINT = "#ff2bd6";
  var stroke = null;                      // the canvas a pointer is painting on, and where it last was

  function sized(canvas) {                // the canvas takes the frame's pixel size once the picture has loaded
    var img = canvas.parentElement.querySelector("[data-inpaint-frame]");
    if (!img || !img.naturalWidth) return false;
    if (canvas.width !== img.naturalWidth || canvas.height !== img.naturalHeight) {
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
    }
    return true;
  }

  function at(canvas, e) {                // a pointer's place in the canvas's own pixels
    var r = canvas.getBoundingClientRect();
    return [(e.clientX - r.left) * canvas.width / r.width, (e.clientY - r.top) * canvas.height / r.height];
  }

  function line(canvas, from, to) {
    var size = canvas.closest("form").querySelector("[data-inpaint-brush]");
    var ctx = canvas.getContext("2d");
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = PAINT;
    ctx.lineWidth = canvas.width * Number(size ? size.value : 6) / 100;    // the slider is a share of the width
    ctx.beginPath();
    ctx.moveTo(from[0], from[1]);
    ctx.lineTo(to[0], to[1]);
    ctx.stroke();
  }

  function mark(canvas, painted) {        // what the form and a screen reader know about the paint
    if (painted) canvas.dataset.painted = "1"; else delete canvas.dataset.painted;
    if (painted) document.getElementById("inpaint-note").textContent = "";     // "paint first" is answered
    var state = canvas.closest("form").querySelector("[data-inpaint-state]");
    if (state) state.textContent = painted ? "A part of the picture is painted." : "Nothing is painted yet.";
  }

  function png(canvas) {                  // the canvas as a PNG file, made at once (toBlob answers later)
    var bytes = atob(canvas.toDataURL("image/png").split(",")[1]);
    var buf = new Uint8Array(bytes.length);
    for (var i = 0; i < bytes.length; i++) buf[i] = bytes.charCodeAt(i);
    return new Blob([buf], { type: "image/png" });
  }

  document.addEventListener("pointerdown", function (e) {
    var canvas = e.target.closest ? e.target.closest("[data-inpaint-canvas]") : null;
    if (!canvas || !sized(canvas)) return;
    e.preventDefault();
    try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
    stroke = { canvas: canvas, last: at(canvas, e) };
    line(canvas, stroke.last, stroke.last);
    mark(canvas, true);
  });

  document.addEventListener("pointermove", function (e) {
    if (!stroke) return;
    var p = at(stroke.canvas, e);
    line(stroke.canvas, stroke.last, p);
    stroke.last = p;
  });

  ["pointerup", "pointercancel"].forEach(function (name) {
    document.addEventListener(name, function () { stroke = null; });
  });

  document.addEventListener("click", function (e) {
    var button = e.target.closest ? e.target.closest("[data-inpaint-clear]") : null;
    if (!button) return;
    var canvas = button.closest("form").querySelector("[data-inpaint-canvas]");
    canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
    mark(canvas, false);
  });

  document.addEventListener("htmx:configRequest", function (e) {
    var form = e.detail.elt && e.detail.elt.matches && e.detail.elt.matches("form[data-inpaint]") ? e.detail.elt : null;
    if (!form) return;
    var canvas = form.querySelector("[data-inpaint-canvas]");
    if (!canvas.dataset.painted) {
      e.preventDefault();
      document.getElementById("inpaint-note").textContent = "Paint over the part of the picture to change first.";
      return;
    }
    e.detail.formData.set("mask", png(canvas), "mask.png");
  });
})();
