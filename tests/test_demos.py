"""Interactive demos: the clip tool that makes one, the owner's list and demo pages, and the standalone public
viewer with its script (backend demo_routes.py; the viewer is served at /d/<token> under a CSP that allows no
inline script)."""
import re

from optic_frontend import STATIC_DIR, TEMPLATES_DIR

XSS = '<script>alert(1)</script>'
STEPS = [{"id": "s1", "caption": XSS, "x": 3.4, "y": 33.2},
         {"id": "s2", "caption": 'Open "Settings"', "x": 50.0, "y": 50.0}]


class _Req:
    def __init__(self, path):
        self.url = type("U", (), {"path": path})()


def _demo(**over) -> dict:
    return {"id": "d1", "title": "Demo <b>one</b>", "steps": STEPS, "share_token": None, **over}


def _page(jinja_env, **ctx) -> str:
    base = {"request": _Req("/demos/d1"), "demo": _demo(), "share_url": None, "title_max": 120,
            "caption_max": 300, "is_owner": False}
    return jinja_env.get_template("demos/demo.html").render(**{**base, **ctx})


def _view(jinja_env, steps=None, title="Demo <b>one</b>") -> str:
    steps = STEPS if steps is None else steps
    return jinja_env.get_template("demos/view.html").render(
        request=_Req("/d/tok"), title=title,
        steps=[{"caption": s["caption"], "x": s["x"], "y": s["y"], "src": f"/d/tok/steps/{s['id']}.jpg"} for s in steps])


def test_clip_tools_offer_the_demo_next_to_zoom_on_clicks_and_show_what_the_route_answers():
    tools = (TEMPLATES_DIR / "partials/ai_tools.html").read_text(encoding="utf-8")
    assert tools.index("/autozoom") < tools.index('hx-post="/api/clips/{{ selected_clip.id }}/demo"')
    form = tools.split('hx-post="/api/clips/{{ selected_clip.id }}/demo"')[1].split("</form>")[0]
    assert "Make an interactive demo" in form and "btn-secondary" in form
    assert 'hx-target="#demo-note"' in form and 'hx-swap="textContent"' in form and 'id="demo-note"' in form
    assert "hx-on::response-error" in form          # a 413 / 429 is not swapped by htmx, so the form writes it


def test_sidebar_lists_demos_after_recast(jinja_env):
    html = jinja_env.get_template("demos/index.html").render(request=_Req("/demos"), demos=[], fmt=str)
    assert html.index('href="/recast"') < html.index('href="/demos"')
    assert '<a href="/demos" class="nav-link active" aria-current="page">Demos</a>' in html


def test_list_page_says_how_to_make_one_and_marks_a_shared_demo_with_a_word(jinja_env):
    page = jinja_env.get_template("demos/index.html")
    empty = page.render(request=_Req("/demos"), demos=[], fmt=str)
    assert empty.count('<header class="vh">') == 1 and '<p class="empty">No demos yet.' in empty
    html = page.render(request=_Req("/demos"), fmt=str, demos=[
        _demo(share_token="tok", created_at="2026-12-01"), _demo(id="d2", steps=STEPS[:1], created_at="2026-12-01")])
    rows = html.split('<a href="/demos/d')[1:]
    assert '<span class="chip">Shared</span>' in rows[0] and "2 steps" in rows[0]
    assert "Shared" not in rows[1] and "1 step ·" in rows[1]
    assert "<b>one</b>" not in html and "Demo &lt;b&gt;one&lt;/b&gt;" in html
    assert "chip-ok" not in html.split('<main id="main"')[1]          # gray: colour is for errors only


def test_owner_page_escapes_the_title_and_captions_and_has_every_step_control(jinja_env):
    html = _page(jinja_env)
    assert XSS not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<b>one</b>" not in html
    assert 'alt="&lt;script&gt;alert(1)&lt;/script&gt;"' in html and 'src="/demos/d1/steps/s1.jpg"' in html
    assert 'style="left: 3.4%; top: 33.2%"' in html
    for action in ("caption", "up", "down", "delete"):
        assert html.count(f'name="action" value="{action}"') == 2, action
    first, second = html.split("<li ")[1:]
    assert 'aria-label="Move step 1 up"' in first and "disabled" in first.split("Move step 1 up")[0].rsplit("<button", 1)[1]
    assert "disabled" in second.split("Move step 2 down")[0].rsplit("<button", 1)[1]
    assert 'action="/api/demos/d1/edit"' in html and 'action="/api/demos/d1/delete"' in html
    one = _page(jinja_env, demo=_demo(steps=STEPS[:1]))
    assert 'value="delete"' not in one and "1 step." in one          # the last step cannot be deleted


def test_owner_page_has_one_primary_action_outside_the_confirms(jinja_env):
    private = _page(jinja_env)
    assert 'action="/api/demos/d1/share"' in private and "/revoke" not in private and ">Private</span>" in private
    shared = _page(jinja_env, demo=_demo(share_token="tok"), share_url="https://optic.example/d/tok")
    assert 'value="https://optic.example/d/tok" readonly' in shared and ">Shared</span>" in shared
    assert 'action="/api/demos/d1/revoke"' in shared and "/share" not in shared
    for html in (private, shared):
        outside = re.sub(r'<details class="confirm.*?</details>', "", html.split('<main id="main"')[1], flags=re.S)
        assert outside.count("btn-primary") <= 1


def test_viewer_is_a_standalone_document_with_no_inline_script_and_no_way_into_the_app(jinja_env):
    html = _view(jinja_env)
    assert html.lstrip().startswith("<!doctype html>") and 'id="app-sidebar"' not in html
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S)
    assert scripts == [""] and '<script src="/static/app/demo-viewer.js" defer></script>' in html
    assert not re.search(r"\son[a-z]+=", html) and "javascript:" not in html      # the CSP allows no inline handlers
    assert "<a " not in html and "<form" not in html and "htmx" not in html
    assert '<meta name="robots" content="noindex">' in html and '<meta name="referrer" content="no-referrer">' in html
    assert re.findall(r'(?:src|href)="(https?:)?//', html) == []                  # nothing loads from another site


def test_viewer_escapes_user_text_and_labels_every_hotspot_and_image(jinja_env):
    html = _view(jinja_env)
    assert XSS not in html and "<b>one</b>" not in html
    assert "<title>Demo &lt;b&gt;one&lt;/b&gt;</title>" in html
    assert html.count('alt="&lt;script&gt;alert(1)&lt;/script&gt;"') == 1
    assert 'alt="Open &#34;Settings&#34;"' in html
    buttons = re.findall(r'<button type="button" class="hotspot" data-next style="([^"]*)"\s+aria-label="([^"]*)">', html)
    assert buttons == [("left: 3.4%; top: 33.2%", "Click here to go to step 2"),
                       ("left: 50.0%; top: 50.0%", "Last step. Start the demo again")]
    assert html.count("data-step ") == 2 and 'aria-label="Step 1 of 2"' in html
    assert 'src="/d/tok/steps/s1.jpg" alt=' in html and 'loading="lazy"' in html.split("data-step ")[2]
    assert 'loading="lazy"' not in html.split("data-step ")[1]                     # the first image loads at once
    assert 'data-controls hidden' in html and 'aria-live="polite" data-live' in html
    assert "prefers-reduced-motion" in html


def test_viewer_with_no_steps_says_so_and_loads_no_script(jinja_env):
    html = _view(jinja_env, steps=[])
    assert "This demo has no steps." in html and "<script" not in html and "data-controls" not in html


def test_no_demo_template_marks_user_text_safe():
    for name in ("index.html", "demo.html", "view.html"):
        assert "|safe" not in (TEMPLATES_DIR / "demos" / name).read_text(encoding="utf-8").replace(" ", ""), name


def test_viewer_script_moves_text_only_with_textcontent_and_handles_the_arrow_keys():
    js = (STATIC_DIR / "app" / "demo-viewer.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js and "eval(" not in js and "document.write" not in js
    assert '"ArrowRight"' in js and '"ArrowLeft"' in js and "aria-disabled" in js
    for hook in ("data-step", "data-next", "data-back", "data-forward", "data-count", "data-live", "data-caption", "data-controls"):
        assert hook in js and hook in (TEMPLATES_DIR / "demos" / "view.html").read_text(encoding="utf-8"), hook
