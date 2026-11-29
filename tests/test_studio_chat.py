"""partials/studio_chat.html: the editor's chat panel. Pins what the backend (edit_chat_routes.py) relies on:
the send form, polling only while a turn is active (with that turn's id), the step rows, and one Undo."""
import pytest

from optic_frontend import TEMPLATES_DIR

PROJECT = {"id": "p1"}


def _turn(tid, status, **over):
    base = {"id": tid, "prompt": f"prompt {tid}", "status": status, "steps": None, "reply": None, "error": None}
    base.update(over)
    return base


@pytest.fixture
def render(jinja_env):
    tpl = jinja_env.get_template("partials/studio_chat.html")

    def _render(turns, **over):
        ctx = dict(request=None, project=PROJECT, chat_turns=turns, agent_online=True, chat_undo_id=None,
                   chat_running=next((t for t in turns if t["status"] in ("queued", "running")), None))
        ctx.update(over)
        return tpl.render(**ctx)
    return _render


def test_empty_panel_has_the_send_form_and_does_not_poll(render):
    html = render([])
    assert 'id="studio-chat"' in html and 'hx-post="/api/projects/p1/chat"' in html
    assert 'name="prompt"' in html and 'hx-target="#studio-chat"' in html
    assert "hx-trigger" not in html and "disabled" not in html
    assert "Cut the pauses" in html and "studio offline" not in html


def test_active_turn_polls_with_its_id_and_locks_the_form(render):
    html = render([_turn("t1", "running", steps=[{"label": "Read footage", "ok": True, "detail": "2 clips"}])])
    assert 'hx-get="/partials/projects/p1/chat?running=t1"' in html and 'hx-trigger="every 3s"' in html
    assert "Working on it" in html and "Read footage" in html and "2 clips" in html
    assert html.count("disabled") == 2                           # the textarea and Send


def test_queued_turn_says_when_the_studio_is_offline(render):
    html = render([_turn("t1", "queued")], agent_online=False)
    assert "studio offline" in html and "Queued until the studio is back online" in html


def test_finished_turns_show_steps_reply_and_one_undo(render):
    turns = [
        _turn("t1", "done", reply="Cut the pauses.", steps=[{"label": "Cut silences", "ok": True, "detail": "removed 3.2 s"}]),
        _turn("t2", "undone", reply="Added a title."),
        _turn("t3", "failed", error="the studio model did not answer (URLError)"),
        _turn("t4", "done", reply="Added lofi.", steps=[{"label": "Music · lofi-early-fields", "ok": True, "detail": "ducked"},
                                                       {"label": "Skipped", "ok": False, "detail": "unknown operation fly"}]),
    ]
    html = render(turns, chat_undo_id="t4")
    assert "hx-trigger" not in html
    for text in ("prompt t1", "Cut silences", "removed 3.2 s", "Cut the pauses.", "Undone.",
                 "the studio model did not answer", "Music · lofi-early-fields", "unknown operation fly"):
        assert text in html
    assert html.count("/undo") == 1 and 'hx-post="/api/chat/turns/t4/undo"' in html
    assert html.count("✓") == 2 and html.count("✕") == 1


def test_prompt_text_is_escaped(render):
    html = render([_turn("t1", "done", prompt="<script>alert(1)</script>", reply="<b>x</b>")])
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html and "&lt;b&gt;" in html


def test_editor_includes_the_panel():
    editor = (TEMPLATES_DIR / "editor.html").read_text(encoding="utf-8")
    assert '{% include "partials/studio_chat.html" %}' in editor and "chatToEnd" in editor
