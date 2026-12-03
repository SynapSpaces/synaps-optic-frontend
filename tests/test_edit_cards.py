"""The Inpaint and Sketch to image cards of the clip's AI tools (backend dashboard.py POST /api/clips/{id}/inpaint
and /sketch, gen_video/upscale.py): a painting area over the clip's first frame with a brush size and a clear
button, a drawing upload, a prompt each, and the same job states and poll rule as the Upscale card they share
their two macros with. `inpaint` / `sketch` are the asset's newest job of each kind."""
from html.parser import HTMLParser

import pytest

from optic_frontend import STATIC_DIR, TEMPLATES_DIR

HELP = {"inpaint_help": "Paint over a part of the first frame.", "sketch_help": "A drawing and a sentence become a picture."}


# what the backend passes (dashboard._upscale_ctx): field, legend, value -> label, the value chosen at first
CHOICES = [("light", "Light from", {"left": "Left", "right": "Right", "behind": "Behind (rim light)"}, "left"),
           ("strength", "Strength", {"soft": "Soft", "medium": "Medium", "strong": "Strong"}, "medium"),
           ("warmth", "Colour of the light", {"cool": "Cool", "neutral": "Neutral", "warm": "Warm"}, "neutral")]


# what a restyle can keep from the clip (gen_contract.RESTYLE_CONTROLS): value -> label, the first chosen at first
CONTROLS = {"canny": "Outlines: the edges of everything in the picture", "depth": "Shapes: how near and how far things are"}


@pytest.fixture
def tools(jinja_env):
    tpl = jinja_env.get_template("partials/ai_tools.html")

    def _render(**over):
        ctx = {"request": None, "selected_clip": {"id": "c1", "source_start": 1.5}, "selected_asset": {"id": "a1"},
               "project_id": "p1", "transcript": None, "animation": None, "active_animations": 0, "has_srt": False,
               "selected_asset_analyzed": False, "gpu_online": True, "upscale": None, "kaggle_online": True,
               "upscale_help": "Twice the size.", "inpaint": None, "sketch": None, "relight": None,
               "relight_help": "The first frame under a new light.", "relight_choices": CHOICES,
               "restyle": None, "restyle_help": "This whole clip redrawn in a new look.", "restyle_controls": CONTROLS, **HELP}
        return tpl.render(**{**ctx, **over})
    return _render


def _inpaint(html: str) -> str:
    return html.split("Inpaint <span")[1].split("Sketch to image <span")[0]


def _relight(html: str) -> str:
    return html.split("Relight <span")[1].split("Restyle <span")[0]


def _restyle(html: str) -> str:
    return html.split("Restyle <span")[1].split("Upscale <span")[0]


def _sketch(html: str) -> str:
    return html.split("Sketch to image <span")[1].split("Relight <span")[0]


class _Controls(HTMLParser):
    """Every form control and canvas with its attributes, and the `for` of every label."""

    def __init__(self):
        super().__init__()
        self.controls, self.labelled = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label" and a.get("for"):
            self.labelled.add(a["for"])
        if tag in ("input", "button", "canvas", "img"):
            self.controls.append((tag, a))


def test_the_inpaint_card_has_the_frame_a_canvas_over_it_a_brush_a_clear_button_and_a_prompt(tools):
    html = tools()
    card = _inpaint(html)
    assert 'hx-post="/api/clips/c1/inpaint"' in card and 'hx-encoding="multipart/form-data"' in card
    assert 'hx-target="#ai-tools-card"' in card and "data-inpaint" in card
    # the picture is the frame the backend cuts for the job: the asset at the clip's trim start, asked for lazily
    assert 'src="/api/assets/a1/frame?t=1.5"' in card and 'loading="lazy"' in card
    assert "data-inpaint-canvas" in card and "data-inpaint-brush" in card and "data-inpaint-clear" in card
    assert 'name="prompt"' in card and 'maxlength="300"' in card and "required" in card
    assert HELP["inpaint_help"] in card and 'id="inpaint-note"' in card and "hx-on::response-error" in card
    assert "disabled" not in card and "chip" not in card.split("</h3>")[1].split("</div>")[0]
    assert 'hx-trigger="every 3s"' not in html
    assert 'src="/api/assets/a1/frame?t=0"' in _inpaint(tools(selected_clip={"id": "c1"}))


def test_every_control_can_be_reached_and_is_named_and_the_canvas_says_what_it_is(tools):
    for card in (_inpaint(tools()), _sketch(tools())):
        seen = _Controls()
        seen.feed(card)
        for tag, a in seen.controls:
            if tag == "input":                               # a visible label points at it
                assert a.get("id") in seen.labelled, a
                assert a.get("tabindex") != "-1" and "hidden" not in a
            elif tag == "img":
                assert a.get("alt")
            elif tag == "canvas":                            # named, and described by the paragraph under it
                assert a.get("role") == "img" and a.get("aria-label") and a.get("aria-describedby") == "inpaint-canvas-help"
        assert [a.get("type") for tag, a in seen.controls if tag == "button"].count("button") <= 1   # Clear; the rest submit
    card = _inpaint(tools())
    helptext = card.split('id="inpaint-canvas-help"')[1].split("</p>")[0]
    assert "mark the part to redraw" in helptext and "cannot be done from the keyboard" in helptext
    assert 'role="status">Nothing is painted yet.' in helptext       # what the script updates for a screen reader
    assert ">Clear paint<" in card and "Brush size" in card and "What should be there" in card
    assert "</canvas>" in card and "needs a browser" in card.split("<canvas")[1].split("</canvas>")[0]   # the fallback text


def test_nothing_in_the_two_cards_is_marked_to_be_kept_across_swaps(tools):
    """htmx 2.0.4 moves an hx-preserve element into every response that names it, and the card's poll throws its
    response away (hx-swap="none"): a kept block left the page at the first poll (browser check, 2026-12-02)."""
    html = tools(inpaint={"status": "queued", "error": None})
    assert " hx-preserve" not in html           # nor the Animate card's Motion and Seed, which vanished the same way
    assert 'id="anim-motion"' in html and 'id="anim-seed"' in html


def test_the_sketch_card_takes_a_drawing_or_none_and_a_prompt(tools):
    card = _sketch(tools())
    assert 'hx-post="/api/clips/c1/sketch"' in card and 'hx-encoding="multipart/form-data"' in card
    assert 'type="file"' in card and 'name="drawing"' in card and 'accept="image/png,image/jpeg"' in card
    assert "required" not in card.split('name="drawing"')[1].split(">")[0]          # no file: the clip's frame is traced
    assert "this clip's first frame is traced" in card
    assert 'name="prompt"' in card and "Make picture" in card and HELP["sketch_help"] in card
    assert 'id="sketch-note"' in card and "disabled" not in card


@pytest.mark.parametrize("name, card", [("inpaint", _inpaint), ("sketch", _sketch), ("relight", _relight),
                                        ("restyle", _restyle)])
def test_queued_running_failed_and_done_read_like_the_upscale_card(tools, name, card):
    job = {"status": "queued", "error": None, "kind": f"{name}_still"}
    on = tools(**{name: job})
    assert 'hx-trigger="every 3s"' in on and "Queued…" in card(on) and card(on).count("disabled") == 1
    off = card(tools(**{name: job}, kaggle_online=False))
    assert "Queued until the studio is back online" in off and "Queued…" not in off
    running = {"status": "running", "error": None}
    assert "Working on the cloud GPU" in card(tools(**{name: running}))
    offline = card(tools(**{name: running, f"{name}_offline": True}))
    assert "it will resume when it is back" in offline and offline.count("disabled") == 1
    stuck = card(tools(**{name: running, f"{name}_offline": True, f"{name}_stuck": True}))
    assert "to start it again; nothing is charged twice." in stuck and "disabled" not in stuck
    failed = card(tools(**{name: {"status": "failed", "error": "The cloud GPU <b>ran out of memory</b>."}}))
    assert "chip-err" in failed and "&lt;b&gt;ran out of memory" in failed and "Nothing was charged for it." in failed
    assert "disabled" not in failed
    done = card(tools(**{name: {"status": "done", "error": None}}))
    assert "chip-ok" in done and "in Uploads" in done and 'href="/projects/p1?clip=c1&amp;panel=media"' in done
    # one card's job says nothing in the others
    for other in (_inpaint, _sketch, _relight, _restyle):
        assert other is card or ("Queued" not in other(on) and "disabled" not in other(on))
    assert "Queued" not in on.split("Upscale <span")[1]
    note = card(tools(**{f"{name}_note": "An inpaint of this clip is already waiting."}))
    assert 'role="status">An inpaint of this clip is already waiting.' in note


class _Ancestors(HTMLParser):
    """For every element: the ids of the elements it sits in."""
    VOID = {"input", "br", "img", "hr", "meta", "link", "path"}

    def __init__(self):
        super().__init__()
        self.stack, self.seen = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.seen.append((a.get("id") or a.get("name") or next((k for k in a if k.startswith("data-inpaint-")), None),
                          [i for i in self.stack if i]))
        if tag not in self.VOID:
            self.stack.append(a.get("id"))

    def handle_endtag(self, tag):
        if tag not in self.VOID:
            self.stack.pop()


def test_the_poll_swaps_the_status_and_the_button_never_the_paint_the_file_or_the_words(tools):
    html = tools(inpaint={"status": "queued", "error": None}, sketch={"status": "running", "error": None})
    poll = html.split('id="ai-tools-poll"')[1].split(">")[0]
    regions = {r[1:] for r in poll.split('hx-select-oob="')[1].split('"')[0].split(",")}
    assert {"ai-inpaint-status", "ai-inpaint-actions", "ai-sketch-status", "ai-sketch-actions"} <= regions
    for region in regions:
        assert html.count(f'id="{region}"') == 1, region
    walk = _Ancestors()
    walk.feed(html)
    assert walk.stack == []                                                 # the markup is balanced
    inside = {name: ids for name, ids in walk.seen if name}
    for kept in ("data-inpaint-canvas", "data-inpaint-frame", "inpaint-brush", "inpaint-prompt", "inpaint-note",
                 "sketch-drawing", "sketch-prompt", "sketch-note", "inpaint-canvas-help"):
        assert inside[kept][0] == "ai-tools-card" and not regions & set(inside[kept]), kept


def test_the_painting_script_is_loaded_by_the_editor_and_sends_the_canvas_as_the_mask():
    editor = (TEMPLATES_DIR / "editor.html").read_text(encoding="utf-8")
    assert '<script src="/static/app/inpaint.js" defer></script>' in editor
    js = (STATIC_DIR / "app" / "inpaint.js").read_text(encoding="utf-8")
    for hook in ("[data-inpaint-canvas]", "[data-inpaint-frame]", "[data-inpaint-brush]", "[data-inpaint-clear]",
                 "[data-inpaint-state]", "form[data-inpaint]"):
        assert hook in js, hook
    # listeners on the document (the card is replaced after every press), pointer events (mouse, touch, pen), the
    # canvas at the frame's own size, the mask as a PNG file field, and no request with nothing painted
    assert js.count("document.addEventListener(") >= 4 and "pointerdown" in js and "pointermove" in js
    assert "naturalWidth" in js and 'formData.set("mask"' in js and '"image/png"' in js
    assert "e.preventDefault();" in js.split("htmx:configRequest")[1] and "Paint over the part of the picture to change first." in js
    assert "http://" not in js and "https://" not in js and "eval(" not in js


def test_a_refusal_without_a_sentence_of_its_own_still_leaves_one_in_the_cards_note(tools):
    """A 422 or 429 carries the route's sentence as JSON; a 500 or a dropped connection carries nothing the
    handler can read, and the note stayed empty (review, 2026-12-02)."""
    html = tools()
    for name, card in (("inpaint", _inpaint(html)), ("sketch", _sketch(html)), ("relight", _relight(html)),
                       ("restyle", _restyle(html)), ("upscale", html.split("Upscale <span")[1])):
        form = card.split(f'hx-post="/api/clips/c1/{name}"')[1].split(">")[0]
        assert f"getElementById('{name}-note').textContent = ''" in form.split("hx-on::response-error")[0]
        error = form.split('hx-on::response-error="')[1].split('"')[0]
        assert "JSON.parse(event.detail.xhr.responseText).detail" in error and "typeof d === 'string' ? d :" in error
        assert "The studio could not take this just now. Try again in a moment." in error
        assert "The studio could not be reached." in form.split('hx-on::send-error="')[1].split('"')[0]


# ----------------------------------------------------------------------------- relight (list item B8)
class _Selects(HTMLParser):
    """Every select with its options (value, selected, text), and the `for` of every label."""

    def __init__(self):
        super().__init__()
        self.selects, self.labelled, self._open = {}, set(), None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label" and a.get("for"):
            self.labelled.add(a["for"])
        elif tag == "select":
            self._open = self.selects.setdefault(a["name"], {"id": a.get("id"), "options": []})
        elif tag == "option" and self._open is not None:
            self._open["options"].append([a["value"], "selected" in a, ""])

    def handle_data(self, data):
        if self._open is not None and self._open["options"] and data.strip():
            self._open["options"][-1][2] += data.strip()

    def handle_endtag(self, tag):
        if tag == "select":
            self._open = None


def test_the_relight_card_offers_three_labelled_choices_and_nothing_to_type(tools):
    card = _relight(tools())
    assert 'hx-post="/api/clips/c1/relight"' in card and "The first frame under a new light." in card
    assert 'type="text"' not in card and "<textarea" not in card and 'type="file"' not in card
    seen = _Selects()
    seen.feed(card)
    assert list(seen.selects) == ["light", "strength", "warmth"]
    for (field, legend, choices, chosen), select in zip(CHOICES, seen.selects.values()):
        assert select["id"] == f"relight-{field}" and select["id"] in seen.labelled and f">{legend}</label>" in card
        assert [(v, text) for v, _, text in select["options"]] == list(choices.items())
        assert [v for v, selected, _ in select["options"] if selected] == [chosen]
    assert 'id="relight-submit"' in card and 'id="relight-note"' in card and "disabled" not in card
    assert ">\n                        Relight\n" in card and 'hx-trigger="every 3s"' not in tools()


def test_the_poll_follows_a_relight_and_leaves_its_choices_alone(tools):
    html = tools(relight={"status": "running", "error": None})
    poll = html.split('id="ai-tools-poll"')[1].split(">")[0]
    regions = {r[1:] for r in poll.split('hx-select-oob="')[1].split('"')[0].split(",")}
    assert 'hx-trigger="every 3s"' in poll and {"ai-relight-status", "ai-relight-actions"} <= regions
    walk = _Ancestors()
    walk.feed(html)
    inside = {name: ids for name, ids in walk.seen if name}
    for kept in ("relight-light", "relight-strength", "relight-warmth", "relight-note"):
        assert inside[kept][0] == "ai-tools-card" and not regions & set(inside[kept]), kept
    assert inside["relight-submit"][-1] == "ai-relight-actions"


# ----------------------------------------------------------------------------- restyle (list item B6)
def test_the_restyle_card_takes_the_look_in_words_and_one_of_two_things_to_keep(tools):
    card = _restyle(tools())
    assert 'hx-post="/api/clips/c1/restyle"' in card and "This whole clip redrawn in a new look." in card
    assert 'hx-encoding' not in card and 'type="file"' not in card            # words and a choice: nothing is uploaded
    prompt = card.split('id="restyle-prompt"')[1].split(">")[0]
    assert 'name="prompt"' in prompt and 'maxlength="300"' in prompt and "required" in prompt
    seen = _Selects()
    seen.feed(card)
    assert list(seen.selects) == ["control"] and seen.selects["control"]["id"] == "restyle-control"
    assert {"restyle-prompt", "restyle-control"} <= seen.labelled
    assert [(v, text) for v, _, text in seen.selects["control"]["options"]] == list(CONTROLS.items())
    assert [v for v, selected, _ in seen.selects["control"]["options"] if selected] == ["canny"]
    assert 'id="restyle-submit"' in card and 'id="restyle-note"' in card and "disabled" not in card
    assert ">\n                        Restyle\n" in card and 'hx-trigger="every 3s"' not in tools()
    # a page that was rendered without the choices (an older backend) still renders
    assert "<option" not in _restyle(tools(restyle_controls=None))


def test_the_poll_follows_a_restyle_and_leaves_what_was_typed_alone(tools):
    html = tools(restyle={"status": "running", "error": None})
    poll = html.split('id="ai-tools-poll"')[1].split(">")[0]
    regions = {r[1:] for r in poll.split('hx-select-oob="')[1].split('"')[0].split(",")}
    assert 'hx-trigger="every 3s"' in poll and {"ai-restyle-status", "ai-restyle-actions"} <= regions
    for region in regions:
        assert html.count(f'id="{region}"') == 1, region
    walk = _Ancestors()
    walk.feed(html)
    assert walk.stack == []
    inside = {name: ids for name, ids in walk.seen if name}
    for kept in ("restyle-prompt", "restyle-control", "restyle-note"):
        assert inside[kept][0] == "ai-tools-card" and not regions & set(inside[kept]), kept
    assert inside["restyle-submit"][-1] == "ai-restyle-actions"


def test_the_recast_page_says_where_a_clip_of_ones_own_is_restyled():
    page = (TEMPLATES_DIR / "recast" / "index.html").read_text(encoding="utf-8")
    line = next(ln for ln in page.splitlines() if "Restyle" in ln)
    assert 'href="/projects"' in line and "AI tools" in line
