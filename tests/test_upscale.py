"""The Upscale card of the clip's AI tools (backend dashboard.py POST /api/clips/{id}/upscale, gen_video/upscale.py):
a button for the clip and one for a still, the limits in one line, and what the card says while the job waits,
runs, has failed or is done. `upscale` is the asset's newest upscale job; `kaggle_online` the lane's heartbeat.
The card's poll replaces its status regions only (review fixes, B3)."""
from html.parser import HTMLParser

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
    assert "Nothing was charged for it." in card                           # a failed job's credits went back
    done = _card(tools(upscale={"status": "done", "error": None}))
    # the link opens the panel the new asset is in (editor.html reads ?panel=), not the one the card sits in
    assert "chip-ok" in done and "in Uploads" in done and 'href="/projects/p1?clip=c1&amp;panel=media"' in done
    assert "Open Uploads to see it" in done and "Reload to see it" not in done


def test_a_running_job_whose_worker_went_silent_says_so_and_frees_the_buttons_after_the_bound(tools):
    job = {"status": "running", "error": None, "kind": "upscale_clip"}
    offline = _card(tools(upscale=job, upscale_offline=True))
    assert "The studio went offline while this was running; it will resume when it is back" in offline
    assert "Working on the cloud GPU" not in offline and offline.count("disabled") == 2
    stuck = tools(upscale=job, upscale_offline=True, upscale_stuck=True)
    assert "Press a button to start it again" in _card(stuck) and "disabled" not in _card(stuck)
    assert 'hx-trigger="every 3s"' in stuck                                 # still watched: the lane may come back


def test_a_second_press_is_answered_in_the_note(tools):
    card = _card(tools(upscale={"status": "queued", "error": None},
                       upscale_note="A still upscale of this clip is already waiting. Another can start when it is done."))
    assert 'role="status">A still upscale of this clip is already waiting.' in card
    assert 'role="status"></p>' in _card(tools())


class _Ancestors(HTMLParser):
    """For every element: the ids of the elements it sits in."""
    VOID = {"input", "br", "img", "hr", "meta", "link", "path"}

    def __init__(self):
        super().__init__()
        self.stack, self.seen = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.seen.append((a.get("id") or a.get("name"), [i for i in self.stack if i]))
        if tag not in self.VOID:
            self.stack.append(a.get("id"))

    def handle_startendtag(self, tag, attrs):
        self.seen.append((dict(attrs).get("id") or dict(attrs).get("name"), [i for i in self.stack if i]))

    def handle_endtag(self, tag):
        if tag not in self.VOID:
            self.stack.pop()


def test_the_poll_replaces_the_status_regions_only_so_what_is_typed_in_the_card_stays(tools):
    html = tools(upscale={"status": "queued", "error": None})
    root = html.split(">")[0]
    assert 'id="ai-tools-card"' in root and "hx-get" not in root and "hx-trigger" not in root   # the card is not swapped by a poll
    poll = html.split('id="ai-tools-poll"')[1].split(">")[0]
    assert 'hx-get="/partials/clips/c1/ai_tools"' in poll and 'hx-trigger="every 3s"' in poll and 'hx-swap="none"' in poll
    regions = poll.split('hx-select-oob="')[1].split('"')[0].split(",")
    assert regions[0] == "#ai-tools-poll" and len(regions) == 7             # the poller replaces itself: it stops when idle
    for region in regions:
        assert html.count(f'id="{region[1:]}"') == 1, region
    walk = _Ancestors()
    walk.feed(html)
    assert walk.stack == []                                                 # the markup is balanced
    inside = {name: ids for name, ids in walk.seen if name}
    ids = {r[1:] for r in regions}
    for typed in ("threshold", "noise_db", "anim-motion", "anim-seed", "upscale-note", "demo-note"):
        assert inside[typed][0] == "ai-tools-card" and not ids & set(inside[typed]), typed
    for watched in ("ai-captions", "ai-srt-actions", "ai-animate-status", "ai-animate-actions", "ai-upscale-status",
                    "ai-upscale-actions"):
        assert inside[watched][0] == "ai-tools-card"
    idle = tools()                                                          # the element is there, with nothing to do
    assert 'id="ai-tools-poll"' in idle and "hx-select-oob" not in idle and 'hx-trigger="every 3s"' not in idle
