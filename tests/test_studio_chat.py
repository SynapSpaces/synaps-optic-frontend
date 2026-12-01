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


LINES = [{"t": 1.0, "text": "Okay, this is the one.", "asset_id": "a1", "start": 3.0},
         {"t": 64.5, "text": "It is <free>.", "asset_id": "a1", "start": 66.5}]


def test_transcript_tab_lists_lines_with_a_cut_form_each(render, jinja_env):
    html = render([], transcript_lines=LINES, fmt_time=lambda s: f"{int(s // 60)}:{s % 60:04.1f}")
    assert html.count('hx-post="/api/projects/p1/transcript/cut"') == 2
    assert 'name="asset_id" value="a1"' in html and 'name="start" value="66.5"' in html
    assert "0:01.0" in html and "1:04.5" in html and "It is &lt;free&gt;." in html
    assert 'value="Translate the captions to Spanish."' in html and 'value="Make 3 short clips." selected' in html
    assert 'data-chat-tab="chat"' in html and 'data-chat-tab="transcript"' in html


def test_translated_captions_offer_a_voice_in_their_language(render):
    kw = dict(transcript_lines=LINES, fmt_time=lambda s: str(s))
    assert "Add a voice" not in render([], **kw) and "Add a voice" not in render([], caption_language=None, **kw)
    html = render([], caption_language="Spanish", **kw)
    assert 'name="prompt" value="Add a voice in Spanish."' in html and ">Add a voice in Spanish</button>" in html
    assert "Captions are in Spanish." in html
    assert "Add the voice last. If you cut or trim afterwards, press this again to rebuild it." in html
    assert 'value="Add a voice in Español."' in render([], caption_language="Español", **kw)
    assert "Add a voice" not in render([], caption_language="Spanish")          # no lines on the timeline: no tools


def test_transcript_tab_without_captions_says_how_to_get_them(render):
    html = render([])
    assert "No transcript yet" in html and "transcript/cut" not in html and "Translate captions" not in html


def test_a_plan_without_studio_chat_gets_a_link_to_the_plans(render):
    html = render([], plan_has={"editor", "captions"})
    assert 'href="/pricing?need=studio_chat"' in html and 'name="prompt"' not in html
    assert 'name="prompt"' in render([], plan_has={"studio_chat"})


def test_pricing_page_shows_three_plans_and_the_callers_one(jinja_env):
    plans = [{"slug": s, "label": s.title(), "price": p, "storage_gb": g, "tagline": "t", "count": c,
              "adds": [f"{s} feature"], "checkout_url": url}
             for s, p, g, c, url in (("basic", 15, 2, 4, ""), ("pro", 39, 10, 18, "https://pay.example/pro"),
                                     ("studio", 99, 25, 27, ""))]
    html = jinja_env.get_template("pricing.html").render(
        request=type("R", (), {"url": type("U", (), {"path": "/pricing"})()})(), plans=plans, total=27,
        current_plan="basic", need_label="Recast", need_plan="Studio")
    assert "$15" in html and "$39" in html and "$99" in html and "4 of 27 features" in html
    assert html.count("Your plan") == 1 and 'href="https://pay.example/pro"' in html
    assert "Recast is part of the Studio plan." in html and "Everything in Pro, and:" in html
    # billing: nothing about it unless the backend says so
    assert "/billing/" not in html and "credits" not in html
    paid = jinja_env.get_template("pricing.html").render(
        request=type("R", (), {"url": type("U", (), {"path": "/pricing"})()})(), plans=plans, total=27,
        current_plan="pro", credits_out=True, manage_billing=True)
    assert 'href="/billing/portal"' in paid and "Manage billing" in paid
    assert "This month's credits are used up." in paid


def test_usage_panel_shows_the_months_credits_only_for_a_plan_that_has_them(jinja_env):
    ctx = dict(storage_used_bytes=0, storage_cap_bytes=2 * 1024 ** 3, storage_pct=0, svd_today=0, svd_cap=5,
               images_today=0, images_cap=30, render_minutes_today=0, render_minutes_cap=60)
    usage = jinja_env.get_template("partials/usage.html")
    assert "Credits" not in usage.render(**ctx) and "Credits" not in usage.render(**ctx, credits_used=0, credits_cap=0)
    html = usage.render(**ctx, credits_used=120, credits_cap=400)
    assert "Credits this month" in html and "120 / 400 used · 280 left" in html and "width: 30.0%" in html
    assert "reset on the first of the month" in html
    over = usage.render(**ctx, credits_used=410, credits_cap=400)        # a plan lowered mid-month
    assert "410 / 400 used · 0 left" in over and "width: 100%" in over
