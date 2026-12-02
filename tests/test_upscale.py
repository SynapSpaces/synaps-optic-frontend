"""The Upscale card of the clip's AI tools (backend dashboard.py POST /api/clips/{id}/upscale, gen_video/upscale.py):
a button for the clip and one for a still, the limits in one line, and what the card says while the job waits,
runs, has failed or is done. `upscale` is the asset's newest upscale job; `kaggle_online` the lane's heartbeat."""
import pytest

HELP = "Twice the size, as a new asset. A clip: up to 1280x720 and 5 seconds."


@pytest.fixture
def tools(jinja_env):
    tpl = jinja_env.get_template("partials/ai_tools.html")

    def _render(**over):
        ctx = {"request": None, "selected_clip": {"id": "c1"}, "selected_asset": {"id": "a1"}, "project_id": "p1",
               "transcript": None, "animation": None, "active_animations": 0, "has_srt": False,
               "selected_asset_analyzed": False, "gpu_online": True, "upscale": None, "kaggle_online": True,
               "upscale_help": HELP}
        return tpl.render(**{**ctx, **over})
    return _render


def _card(html: str) -> str:
    return html.split("Upscale <span")[1]


def test_the_card_has_both_buttons_the_limits_line_and_a_place_for_a_refusal(tools):
    html = tools()
    card = _card(html)
    assert 'hx-post="/api/clips/c1/upscale"' in card and 'hx-target="#ai-tools-card"' in card
    assert 'name="mode" value="clip"' in card and 'name="mode" value="still"' in card
    assert "Upscale clip" in card and "Upscale still" in card and "disabled" not in card
    assert HELP in card
    assert 'id="upscale-note"' in card and "hx-on::response-error" in card
    assert "chip" not in card.split("</h3>")[1].split("</div>")[0]        # no status chip before the first job
    assert 'hx-trigger="every 3s"' not in html                              # nothing to poll for


def test_a_queued_job_polls_and_says_when_the_lane_is_offline(tools):
    job = {"status": "queued", "error": None, "kind": "upscale_clip"}
    on = tools(upscale=job)
    assert 'hx-trigger="every 3s"' in on and "Queued…" in _card(on)
    assert _card(on).count("disabled") == 2                                 # no second job for the same asset
    off = _card(tools(upscale=job, kaggle_online=False))
    assert "Queued until the studio is back online" in off and "Queued…" not in off


def test_running_failed_and_done(tools):
    running = tools(upscale={"status": "running", "error": None})
    assert "Working on the cloud GPU" in _card(running) and 'hx-trigger="every 3s"' in running
    failed = tools(upscale={"status": "failed", "error": "upscale failed: <b>CUDA out of memory</b>"})
    card = _card(failed)
    assert "chip-err" in card and "status-err" in card and "&lt;b&gt;CUDA out of memory" in card
    assert "disabled" not in card and 'hx-trigger="every 3s"' not in failed  # it can be tried again
    done = _card(tools(upscale={"status": "done", "error": None}))
    assert "chip-ok" in done and "asset library" in done and 'href="/projects/p1?clip=c1"' in done
