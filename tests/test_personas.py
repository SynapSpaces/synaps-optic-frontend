"""Personas (a Marketing item kind): the Persona card and the "Persona video" card on platform/item.html, the
"Personas" pill and chip on platform/module.html, the Persona select on projects.html and "Presented by" on
gen/plan.html. Rendered with minimal fake contexts, like tests/test_platform_templates.py.

Context keys the templates read:
    item page:     kind ("persona"), persona (None or {look, voice, style, bio, tone}, each optional),
                   persona_voices ([(code, label)]), persona_max ({look, style, bio, tone}: text limits), and
                   item.status (the video form shows only on an approved persona with a look), read_only
    module page:   kinds (the pill shows where "persona" is one), kind (the current kind filter or "")
    projects page: gen_personas ([(item id, name)] of approved personas; missing or [] = no select)
    plan page:     persona (None or missing = nothing; {id, title} = "Presented by <title>")
"""
from test_gen_templates import _ctx as _plan_ctx
from test_platform_templates import MODULES_NAV, _item, _item_ctx, _mod, _module_ctx, _Req

NAME = "<script>alert(1)</script>"
VOICES = [("en", "English"), ("es", "Spanish")]
MAX = {"look": 400, "style": 400, "bio": 400, "tone": 200}
FIELDS = {"look": "silver hair <b>and</b> a yellow raincoat", "voice": "es", "style": "watercolour",
          "bio": "Explains repairs.", "tone": "dry"}


def _persona_ctx(status="approved", persona=FIELDS, **over):
    item = _item(title=NAME, status=status, meta={"kind": "persona"}, body="look: x")
    return _item_ctx(item=item, module="marketing", mod=_mod(label="Marketing"), kind="persona", persona=persona,
                     persona_voices=VOICES, persona_max=MAX, next_status=None, **over)


def test_persona_card_has_the_form_and_says_what_a_persona_is(jinja_env):
    html = jinja_env.get_template("platform/item.html").render(**_persona_ctx())
    form = html.split('<form id="persona"')[1].split("</form>")[0]
    assert 'action="/api/m/marketing/items/it1/persona"' in form and 'method="post"' in html.split('<form id="persona"')[1][:40]
    for name in ("look", "voice", "style", "bio", "tone"):
        assert f'name="{name}"' in form, name
    # the saved values, escaped
    assert "silver hair &lt;b&gt;and&lt;/b&gt; a yellow raincoat</textarea>" in form and "<b>and</b>" not in html
    assert '<option value="es" selected>Spanish</option>' in form and '<option value="en">English</option>' in form
    assert '<option value="">Default voice</option>' in form
    assert 'value="watercolour"' in form and 'value="dry"' in form and "Explains repairs.</textarea>" in form
    assert 'maxlength="400"' in form and 'maxlength="200"' in form
    # honest about the face, and fictional
    assert "It is not a locked face" in form and "can look different from shot to shot" in form
    assert "fictional presenter" in form and "Do not describe a real person" in form
    for word in ("consistent", "same face", "likeness", "identity"):
        assert word not in form.lower(), word
    # the name is escaped, the chip is there, the marketing agents are not offered
    assert "<script>alert(1)" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert '<span class="chip">persona</span>' in html
    assert "/agents/" not in html and "An agent writes its draft" not in html
    # the plain edit form stays, for the text format
    assert 'action="/api/m/marketing/items/it1/edit"' in html


def test_persona_video_form_only_on_an_approved_persona_with_a_look(jinja_env):
    tpl = jinja_env.get_template("platform/item.html")
    card = tpl.render(**_persona_ctx()).split('id="persona-video"')[1]
    form = card.split('action="/api/gen/plans"')[1].split("</form>")[0]
    assert '<input type="hidden" name="persona" value="it1">' in form and "New video with this persona" in form
    assert 'name="prompt"' in form and "required" in form and 'name="target_duration_s" min="5" max="180"' in form
    assert 'name="aspect"' in form and '<option value="9:16" selected>' in form
    assert "You review the plan before anything renders." in card
    for status in ("draft", "review"):
        html = tpl.render(**_persona_ctx(status=status))
        assert 'action="/api/gen/plans"' not in html and "Approve the persona first" in html
    html = tpl.render(**_persona_ctx(persona={"bio": "only a bio"}))
    assert 'action="/api/gen/plans"' not in html and "Describe the look and save the persona first." in html
    html = tpl.render(**_persona_ctx(persona={}))                    # a new persona: an empty form, no crash
    assert 'action="/api/gen/plans"' not in html and "></textarea>" in html
    # a read-only item has neither card; another kind has neither card and keeps its agents
    html = tpl.render(**_persona_ctx(read_only=True))
    assert 'id="persona-video"' not in html and '<form id="persona"' not in html
    html = tpl.render(**_item_ctx(kind="post"))
    assert 'id="persona-video"' not in html and '<form id="persona"' not in html and "/agents/writer" in html


def test_module_page_personas_pill_chip_and_empty_state(jinja_env):
    tpl = jinja_env.get_template("platform/module.html")
    kinds = [("post", "Post"), ("deck", "Deck"), ("persona", "Persona")]
    items = [_item(title=NAME, meta={"kind": "persona"})]
    html = tpl.render(**_module_ctx("marketing", mod=_mod(label="Marketing"), kinds=kinds, items=items))
    assert '<a href="/m/marketing?kind=persona" class="nav-link ">Personas</a>' in html
    assert '<a href="/m/marketing" class="nav-link active">All</a>' in html
    assert '<span class="chip">persona</span>' in html and '<option value="persona">Persona</option>' in html
    assert "<script>alert(1)" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    html = tpl.render(**_module_ctx("marketing", kinds=kinds, items=[], kind="persona"))
    assert '<a href="/m/marketing?kind=persona" class="nav-link active">Personas</a>' in html
    assert '<a href="/m/marketing" class="nav-link ">All</a>' in html
    assert "No personas yet. Create an item above with the kind Persona." in html
    # a module without the kind has no pill
    assert "Personas" not in tpl.render(**_module_ctx(kinds=[("mockup", "Page mockup")]))
    assert "Personas" not in tpl.render(**_module_ctx())


def test_projects_page_offers_approved_personas(jinja_env):
    tpl = jinja_env.get_template("projects.html")
    base = dict(projects=[], fmt=lambda x: str(x), request=_Req("/projects"), is_owner=True, modules_nav=MODULES_NAV)
    html = tpl.render(**base)
    assert 'name="persona"' not in html and "locked face" not in html
    html = tpl.render(**base, gen_personas=[("it9", NAME)])
    form = html.split('action="/api/gen/plans"')[1].split("</form>")[0]
    assert 'name="persona"' in form and '<option value="it9">&lt;script&gt;alert(1)&lt;/script&gt;</option>' in form
    assert '<option value="" selected>None</option>' in form
    assert "Its look is a description the planner follows, not a locked face." in form
    assert "<script>alert(1)" not in html


def test_plan_page_says_who_presents(jinja_env):
    tpl = jinja_env.get_template("gen/plan.html")
    ctx = _plan_ctx("plan_review", [])
    ctx["request"] = _Req("/gen/plans/p1")
    assert "Presented by" not in tpl.render(**ctx) and "Presented by" not in tpl.render(**ctx, persona=None)
    html = tpl.render(**ctx, persona={"id": "it9", "title": NAME})
    head = html.split('id="gen-plan"')[0]
    assert 'Presented by <a href="/m/marketing/items/it9" class="hover:underline">&lt;script&gt;alert(1)&lt;/script&gt;</a>' in head
    assert "<script>alert(1)" not in html
