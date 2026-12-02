"""The rough edges the browser check of Part A and B1 left: the error page a browser gets instead of JSON,
the plan page's intro, the note on a persona that an edit sent back to review, the version that is written in
one place, and the demo hotspot (the owner moves it; the viewer sizes it from the picture and has a dark
theme)."""
import re
import tomllib
from pathlib import Path

import optic_frontend
from optic_frontend import STATIC_DIR, TEMPLATES_DIR
from test_demos import _page, _view
from test_gen_templates import _ctx as _plan_ctx
from test_gen_templates import _plan
from test_personas import _persona_ctx
from test_platform_templates import _Req

XSS = "<script>alert(1)</script>"


def _error(jinja_env, **over) -> str:
    ctx = {"request": _Req("/billing/portal"), "status": 502, "detail": "Stripe could not be reached.", "back": "/pricing",
           "signed_in": True, "open_access": False}
    return jinja_env.get_template("error.html").render(**{**ctx, **over})


def test_error_page_shows_the_status_the_message_a_way_back_and_sign_out(jinja_env):
    html = _error(jinja_env)
    assert "<title>502 · Synaps Optic</title>" in html and "Error 502" in html and "<h1>Something went wrong</h1>" in html
    assert '<p class="min-w-0 break-words" role="alert">Stripe could not be reached.</p>' in html
    assert '<a href="/pricing" class="btn btn-secondary btn-sm">Back</a>' in html
    assert '<form method="post" action="/auth/logout">' in html and 'id="app-sidebar"' in html
    assert "btn-primary" not in html.split('<main id="main"')[1]
    # signed out: the public top bar, and nothing to sign out of
    out = _error(jinja_env, signed_in=False, status=404, detail="not found")
    assert "/auth/logout" not in out and 'id="app-sidebar"' not in out and 'href="/auth/login"' in out
    assert "<h1>Page not found</h1>" in out
    assert "<h1>You cannot open this</h1>" in _error(jinja_env, status=403)
    assert "<h1>That did not work</h1>" in _error(jinja_env, status=400)
    # the message is whatever a route raised: escaped, never marked safe
    assert XSS not in _error(jinja_env, detail=XSS) and "&lt;script&gt;alert(1)&lt;/script&gt;" in _error(jinja_env, detail=XSS)
    assert "|safe" not in (TEMPLATES_DIR / "error.html").read_text(encoding="utf-8").replace(" ", "")


def test_plan_intro_is_the_persons_request_and_the_rest_is_behind_a_disclosure(jinja_env):
    tpl = jinja_env.get_template("gen/plan.html")
    prompt = ("How a heat pump moves warmth\n\nVisual style: Soft watercolour\n\nPresenter: Mara <b>.\n\n"
              "Tone of the narration (how the lines are worded, not what is seen): dry\n\n"
              "Narration language: Spanish. Write every narration line in Spanish.")
    ctx = _plan_ctx("planning", [], plan=_plan("planning", prompt=prompt), doc=None)
    ctx["request"] = _Req("/gen/plans/p1")
    html = tpl.render(**ctx)
    header = html.split('<header class="vh">')[1].split("</header>")[0]
    assert '<p class="min-w-0 break-words">How a heat pump moves warmth</p>' in header
    assert "<details" not in header                 # under the header: opening it must not move the heading
    told = html.split('id="planner-told">')[1].split("</details>")[0]
    assert "What the planner was told</summary>" in told and '<details class="-mt-4 mb-8" id="planner-told">' in html   # closed
    for part in ("Visual style: Soft watercolour", "Presenter: Mara &lt;b&gt;.", "Tone of the narration",
                 "Write every narration line in Spanish."):
        assert part in told and part not in header, part           # nothing is hidden, and nothing is in the intro
    assert "<b>" not in told and "How a heat pump" not in told
    # a request with nothing appended has no disclosure
    assert "planner-told" not in tpl.render(**{**ctx, "plan": _plan("planning", prompt="How a heat pump moves warmth")})


def test_persona_card_says_why_an_edited_persona_is_back_in_review(jinja_env):
    tpl = jinja_env.get_template("platform/item.html")
    note = "You changed this persona after it was approved, so it is back in review."

    def render(status, **meta):
        ctx = _persona_ctx(status=status)
        ctx["item"]["meta"].update(meta)
        return tpl.render(**ctx)
    edited = render("review", review_why="edited")
    assert note in edited and 'id="persona-edited-note" role="status"' in edited and "persona-approved-note" not in edited
    assert note not in render("review")                              # submitted for review, never approved
    approved = render("approved")
    assert note not in approved and "persona-approved-note" in approved
    assert note not in render("draft", review_why="edited")


def test_the_version_is_written_in_pyproject_only():
    """`__version__` said 0.3.11 while pyproject said 0.3.42, and nothing read it: it is gone, not repaired."""
    assert not hasattr(optic_frontend, "__version__") and "__version__" not in optic_frontend.__all__
    project = tomllib.loads((Path(optic_frontend.__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", project["project"]["version"])


def test_owner_can_move_a_steps_marker_with_a_click_or_two_number_fields(jinja_env):
    html = _page(jinja_env)
    first = html.split("<li ")[1]
    assert first.startswith('id="step-s1"') and 'data-place="place-s1"' in first
    form = first.split('<form id="place-s1"')[1].split("</form>")[0]
    assert 'action="/api/demos/d1/steps/s1"' in form and 'name="action" value="place"' in form
    assert 'type="number" name="x" value="3.4" min="0" max="100" step="any" required' in form
    assert 'type="number" name="y" value="33.2" min="0" max="100" step="any" required' in form
    assert "Save position</button>" in form and "btn-primary" not in form
    assert html.count('name="action" value="place"') == 2
    script = html.split('document.querySelectorAll("[data-place]")')[1].split("</script>")[0]
    assert "innerHTML" not in script and "fetch(" not in script and "submit" not in script       # the form's button posts it


def test_viewer_sizes_the_ring_from_the_picture_and_keeps_a_44px_target(jinja_env):
    html = _view(jinja_env)
    css = html.split("<style>")[1].split("</style>")[0]
    hotspot = css.split(".hotspot {")[1].split("}")[0]
    assert "width: 44px; height: 44px" in hotspot and "--ring: 26px" in hotspot
    assert "container-type: inline-size" in css and "--ring: clamp(14px, 2.6cqw, 30px)" in css
    assert "inset: calc(50% - var(--ring) / 2)" in css
    # the hotspot is positioned inside the box that is exactly the picture, zoomed or not
    assert re.search(r'<div class="shot"><div class="shot-in">\s*<img [^>]*>\s*<button type="button" class="hotspot"', html)
    assert '<button type="button" class="btn" data-zoom aria-pressed="false">Zoom in</button>' in html
    js = (STATIC_DIR / "app" / "demo-viewer.js").read_text(encoding="utf-8")
    assert "data-zoom" in js and "scrollIntoView" in js and "innerHTML" not in js


def test_viewer_is_dark_when_the_system_is_and_has_no_theme_script(jinja_env):
    html = _view(jinja_env)
    dark = html.split("@media (prefers-color-scheme: dark) {")[1].split("@media")[0]
    assert "color-scheme: dark" in dark and "--white: #0e0e0e" in dark and "--ink: #f2f2f2" in dark
    assert "data-theme" not in html and "localStorage" not in html and "opticTheme" not in html
    assert re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S) == [""]               # still no inline script
    # every colour the page sets is a token, so the dark scale reaches all of it
    body = html.split("<style>")[1].split("</style>")[0].split("body {")[1]
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", body)
