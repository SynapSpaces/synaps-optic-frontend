"""Editor templates for four editor features: zoom on clicks (the clip tool and the timeline's one-line result),
the brand kit's colour as the default of a new title, and the transparent export (its button and how a
transparent render reads in the renders card). The backend routes these post to are dashboard.py's
/api/clips/{id}/autozoom and /api/projects/{id}/render."""
import pytest

from optic_frontend import TEMPLATES_DIR

PROJECT = {"id": "p1"}


def _source(name: str) -> str:
    return (TEMPLATES_DIR / name).read_text(encoding="utf-8")


# --- zoom on clicks -------------------------------------------------------------------------------------

def test_clip_tools_have_zoom_on_clicks_and_say_it_is_a_guess():
    tools = _source("partials/ai_tools.html")
    form = tools.split('hx-post="/api/clips/{{ selected_clip.id }}/autozoom"')[1].split("</form>")[0]
    assert 'hx-target="#timeline-container"' in form and "Zoom in on clicks" in form
    assert "Finds where the pointer rests before the screen changes" in form
    assert "!" not in form.replace("<!--", "")


def test_timeline_shows_the_result_line_only_when_there_is_one():
    timeline = _source("partials/timeline.html")
    assert '{% if timeline_notice %}<span class="ml-3 text-xs text-fg-2" role="status">{{ timeline_notice }}</span>{% endif %}' in timeline


# --- brand kit ------------------------------------------------------------------------------------------

@pytest.fixture
def text_panel(jinja_env):
    tpl = jinja_env.get_template("partials/text_panel.html")

    def _render(**over):
        return tpl.render(request=None, selected_clip={"id": "c1"}, selected_effects=[], **over)
    return _render


def test_new_title_colour_is_white_without_a_kit(text_panel):
    for html in (text_panel(), text_panel(brand_kit=lambda: {}), text_panel(brand_kit=lambda: {"font": "Geist"})):
        assert '<input type="color" name="color" value="#ffffff"' in html


def test_new_title_colour_is_the_kit_colour(text_panel):
    html = text_panel(brand_kit=lambda: {"color": "#1a2b3c", "font": "Geist"})
    add_form = html.split('name="effect_type" value="text_overlay"')[1].split("</form>")[0]
    assert '<input type="color" name="color" value="#1a2b3c"' in add_form and "#ffffff" not in add_form


# --- transparent export ---------------------------------------------------------------------------------

def test_editor_offers_the_transparent_export_as_a_secondary_action():
    editor = _source("editor.html")
    form = editor.split('name="format" value="webm_alpha"')[0].rsplit("<form", 1)[1] + \
        editor.split('name="format" value="webm_alpha"')[1].split("</form>")[0]
    assert 'hx-post="/api/projects/{{ project.id }}/render"' in form and 'hx-target="#renders-card"' in form
    assert "btn-secondary" in form and "btn-primary" not in form
    assert "Export with a transparent background (WebM)" in form
    # the route's 422 says what is missing; htmx swaps nothing on an error, so the form writes it out
    assert "hx-on::response-error" in form and 'id="alpha-export-note"' in form
    assert editor.count('name="format"') == 1                      # the ordinary render buttons send no format


def _render_row(rid: str, status: str, fmt: str | None) -> dict:
    row = {"id": rid, "status": status, "progress": 100, "error": None, "started_at": None, "created_at": "now"}
    if fmt:
        row["format"] = fmt
    return row


def test_renders_card_marks_a_transparent_render(jinja_env):
    tpl = jinja_env.get_template("partials/renders.html")
    html = tpl.render(request=None, project=PROJECT, fmt=lambda x: str(x), renders=[
        _render_row("aaaaaaaa1", "done", "webm_alpha"), _render_row("bbbbbbbb2", "done", "mp4"),
        _render_row("cccccccc3", "running", "webm_alpha"), _render_row("dddddddd4", "done", None)])
    rows = html.split("<li")[1:]
    assert "Transparent WebM" in rows[0] and 'href="/api/renders/aaaaaaaa1/download"' in rows[0]
    assert "Download WebM" in rows[0]
    assert "Transparent WebM" not in rows[1] and "Download WebM" not in rows[1] and "Download" in rows[1]
    assert "Transparent WebM" in rows[2] and "Download" not in rows[2]            # still rendering
    assert "Transparent WebM" not in rows[3]                                       # a row from before the column
