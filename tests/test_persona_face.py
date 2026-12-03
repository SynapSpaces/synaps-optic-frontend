"""A persona's Face card (list item B2): partials/persona_face.html on platform/item.html, what the Persona video
form sends once a face is learned, and what the plan page and the plan form say about the stills model.

Context keys the templates read:
    item page:  face (None or {photos, at}), face_job (None or {status, error}), face_job_offline, face_job_stuck,
                kaggle_online, face_help, face_cost, face_max_photos, face_note, read_only
    plan page:  persona.face (None | "used" | "unused")
"""
from test_gen_templates import _ctx as _plan_ctx
from test_personas import _persona_ctx
from test_platform_templates import MODULES_NAV, _item_ctx, _Req

HELP = "Give this persona a face: 1 to 5 photos of ONE person."
FACE = {"photos": 3, "at": "2026-12-02T15:04:05+00:00", "bytes": 46_000_000}


def _card(jinja_env, **over) -> str:
    ctx = dict(face=None, face_job=None, face_job_offline=False, face_job_stuck=False, kaggle_online=True,
               face_help=HELP, face_cost=15, face_max_photos=5, face_note="")
    ctx.update(over)
    html = jinja_env.get_template("platform/item.html").render(**_persona_ctx(**ctx))
    assert html.count('id="persona-face"') == 1
    return html.split('<div id="persona-face"')[1].split('id="persona-face-note"')[0]


def test_the_card_asks_for_photos_and_permission_and_says_where_the_photos_go(jinja_env):
    card = _card(jinja_env)
    form = card.split('<form id="persona-face-form"')[1].split("</form>")[0]
    assert 'hx-post="/api/m/marketing/items/it1/face"' in form and 'hx-encoding="multipart/form-data"' in form
    assert 'hx-target="#persona-face"' in form and 'hx-swap="outerHTML"' in form
    photos = form.split('id="persona-face-photos"')[1].split(">")[0]
    assert 'name="photos"' in photos and "multiple" in photos and "required" in photos and 'accept="image/png,image/jpeg"' in photos
    assert 'for="persona-face-photos"' in form and "1 to 5, of one person" in form
    # the permission: a required checkbox with its own label, and plain words about the cloud GPU
    box = form.split('id="persona-face-permission"')[1].split(">")[0]
    assert 'type="checkbox"' in form and 'name="permission"' in box and 'value="yes"' in box and "required" in box
    assert 'for="persona-face-permission"' in form and "has agreed to their face being learned" in form
    privacy = form.split('id="persona-face-privacy"')[1].split("</p>")[0]
    for words in ("sent to the cloud GPU", "outside the studio", "deleted when the training ends", "whether it works or not",
                  "only with that person's permission", "until you press Forget this face"):
        assert words in privacy, words
    assert ">Learn this face</button>" in form and "15 credits" in form and "replaces the face" not in form
    assert HELP in card and "persona-face-forget" not in card and "hx-get" not in card.split(">")[0]
    # a refusal is written into the note, a plain sentence when the answer has none
    assert "hx-on::response-error" in form and "The studio could not take this just now" in form
    assert "hx-on::send-error" in form and 'role="status"' in card


def test_while_a_training_waits_or_runs_the_card_polls_itself_and_holds_no_form(jinja_env):
    for job, online, words, chip in (
            ({"status": "queued"}, True, "Queued: the cloud GPU will start on it soon.", "queued"),
            ({"status": "queued"}, False, "Queued until the studio is back online.", "queued"),
            ({"status": "running"}, True, "Learning the face on the cloud GPU. This takes about 25 minutes", "learning")):
        card = _card(jinja_env, face_job=job, kaggle_online=online)
        head = card.split(">")[0]
        assert 'hx-get="/partials/m/marketing/items/it1/face"' in head and 'hx-trigger="every 5s"' in head and 'hx-swap="outerHTML"' in head
        assert words in card and f">{chip}</span>" in card and "You can leave this page" in card.replace("you can", "You can")
        # nothing to type or choose; a training that only waits can be withdrawn, one that runs cannot
        assert 'type="file"' not in card and "<input" not in card
        assert card.count("<form") == (job["status"] == "queued") and ("Cancel and delete the photos" in card) == (job["status"] == "queued")
    assert "<form" not in _card(jinja_env, face_job={"status": "queued"}, read_only=True)
    card = _card(jinja_env, face_job={"status": "running"}, face_job_offline=True)
    assert "went offline while this face was being learned; it will go on" in card and "hx-get" in card.split(">")[0]
    # the worker has been silent for too long: the poll stops and the form is back, so the person can start over
    card = _card(jinja_env, face_job={"status": "running"}, face_job_offline=True, face_job_stuck=True)
    assert "press the button again to start over; nothing is charged twice" in card
    assert "hx-get" not in card.split(">")[0] and '<form id="persona-face-form"' in card


def test_a_failed_training_shows_its_reason_and_that_nothing_was_charged(jinja_env):
    card = _card(jinja_env, face_job={"status": "failed", "error": "One of the photos is <b>too small</b>."})
    assert "One of the photos is &lt;b&gt;too small&lt;/b&gt;. Nothing was charged for it." in card and "<b>too small" not in card
    assert ">failed</span>" in card and '<form id="persona-face-form"' in card and "hx-get" not in card.split(">")[0]
    card = _card(jinja_env, face_job={"status": "failed", "error": None})
    assert "The face could not be learned. Nothing was charged for it." in card
    # a face learned before stays ready when a second training fails
    card = _card(jinja_env, face=FACE, face_job={"status": "failed", "error": "The cloud GPU did not get to this in time."})
    assert ">ready</span>" in card and "did not get to this in time. Nothing was charged" in card and 'id="persona-face-ready"' in card


def test_a_cancelled_training_reads_as_cancelled_not_as_a_failure(jinja_env):
    card = _card(jinja_env, face_job={"status": "cancelled", "error": "Cancelled before it started."})
    assert '<span class="chip">cancelled</span>' in card and "chip-err" not in card and "status-err" not in card
    assert "The training was cancelled before it started. Its photos were deleted and nothing was charged." in card
    assert '<form id="persona-face-form"' in card and "hx-get" not in card.split(">")[0] and "Cancel and delete" not in card
    # a face learned before stays ready, with the cancel said under it
    card = _card(jinja_env, face=FACE, face_job={"status": "cancelled", "error": "Cancelled before it started."})
    assert ">ready</span>" in card and 'id="persona-face-cancelled"' in card and 'id="persona-face-ready"' in card


def test_a_learned_face_is_ready_can_be_forgotten_and_says_which_stills_model_uses_it(jinja_env):
    card = _card(jinja_env, face=FACE, face_job={"status": "done"})
    ready = card.split('id="persona-face-ready"')[1].split("</p>")[0]
    assert "from 3 photos on 2026-12-02" in ready and "when its stills are made with Stable Diffusion XL" in ready
    assert "photos themselves were deleted" in ready and ">ready</span>" in card
    forget = card.split('<form id="persona-face-forget"')[1].split("</form>")[0]
    assert 'hx-post="/api/m/marketing/items/it1/face/forget"' in forget and "hx-confirm=" in forget and ">Forget this face</button>" in forget
    assert ">Learn this face again</button>" in card and "replaces the face learned before" in card
    assert "from 1 photo on" in _card(jinja_env, face={**FACE, "photos": 1})
    # while a new training runs there is nothing to press
    card = _card(jinja_env, face=FACE, face_job={"status": "running"})
    assert "persona-face-forget" not in card and "<form" not in card and 'id="persona-face-ready"' in card


def test_the_note_carries_the_routes_line_and_a_read_only_persona_has_no_forms(jinja_env):
    html = jinja_env.get_template("platform/item.html").render(**_persona_ctx(
        face=None, face_job={"status": "queued"}, face_note="A face training of this persona is already waiting.", face_help=HELP))
    assert 'id="persona-face-note" class="ss-meta" role="status">A face training of this persona is already waiting.</p>' in html
    html = jinja_env.get_template("platform/item.html").render(**_persona_ctx(face=FACE, face_help=HELP, read_only=True))
    card = html.split('<div id="persona-face"')[1].split('id="persona-face-note"')[0]
    assert "<form" not in card and 'id="persona-face-ready"' in card
    # no other kind of item has the card, and a persona page rendered without the face keys still renders
    assert 'id="persona-face"' not in jinja_env.get_template("platform/item.html").render(**_item_ctx(kind="post"))
    assert '<form id="persona-face-form"' in jinja_env.get_template("platform/item.html").render(**_persona_ctx())


def test_the_persona_video_form_asks_for_the_stills_model_a_face_is_used_with(jinja_env):
    tpl = jinja_env.get_template("platform/item.html")
    html = tpl.render(**_persona_ctx(face=FACE, face_help=HELP))
    form = html.split('id="persona-video"')[1].split("</form>")[0]
    assert '<input type="hidden" name="still_model" value="sdxl">' in form
    assert "made with Stable Diffusion XL" in html.split('id="persona-video-face"')[1].split("</p>")[0]
    html = tpl.render(**_persona_ctx(face=None, face_help=HELP))
    assert 'name="still_model"' not in html and 'id="persona-video-face"' not in html


def test_the_plan_page_says_when_a_learned_face_is_not_used(jinja_env):
    tpl = jinja_env.get_template("gen/plan.html")
    ctx = _plan_ctx("plan_review", [])
    ctx["request"] = _Req("/gen/plans/p1")
    used = tpl.render(**ctx, persona={"id": "it1", "title": "Mara", "face": "used"})
    assert ">Mara</a>, with the learned face</span>" in used and "plan-face-unused" not in used
    unused = tpl.render(**ctx, persona={"id": "it1", "title": "Mara", "face": "unused"})
    assert "The learned face is not used: this plan's stills model is not Stable Diffusion XL" in unused
    assert "with the learned face" not in unused
    for persona in ({"id": "it1", "title": "Mara", "face": None}, {"id": "it1", "title": "Mara"}):
        plain = tpl.render(**ctx, persona=persona)
        assert ">Mara</a></span>" in plain and "learned face" not in plain


def test_the_plan_form_says_which_stills_model_a_learned_face_needs(jinja_env):
    base = dict(projects=[], fmt=lambda x: str(x), request=_Req("/projects"), is_owner=True, modules_nav=MODULES_NAV)
    html = jinja_env.get_template("projects.html").render(**base, gen_personas=[("it1", "Mara")])
    assert "shows that face only when Stills is Stable Diffusion XL; FLUX.1 schnell cannot use it." in html
