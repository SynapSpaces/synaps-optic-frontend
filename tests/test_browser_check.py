"""What the first look at Part A and B1 in a browser changed: the click marker on the demo page's step
pictures in the dark theme, and the plan page's heading while the planner is still writing."""
import re

from test_demos import _page
from test_gen_templates import _ctx as _plan_ctx
from test_gen_templates import DOC, _plan
from test_platform_templates import _Req


def test_demo_step_marker_keeps_its_colour_in_the_dark_theme(jinja_env):
    """The step picture is a screenshot, usually a light one, and the marker has a white ring: a dot in the ink
    token turns white in the dark theme and disappears. Its fill is a fixed colour."""
    markers = re.findall(r'<span aria-hidden="true" class="([^"]*)" style="left: [\d.]+%; top: [\d.]+%">', _page(jinja_env))
    assert len(markers) == 2
    for classes in markers:
        assert "bg-[#0d0d0d]" in classes.split() and "ring-white" in classes.split()
        assert "bg-ink" not in classes.split()


def test_plan_heading_is_the_first_line_of_the_prompt_until_the_planner_names_it(jinja_env):
    """The backend appends style, character and persona paragraphs to the prompt for the planner; the heading
    and the tab title stop before them."""
    tpl = jinja_env.get_template("gen/plan.html")
    prompt = "How a heat pump moves warmth\n\nVisual style: Soft watercolour\n\nPresenter: Mara <b>."
    ctx = _plan_ctx("planning", [], plan=_plan("planning", prompt=prompt), doc=None)
    ctx["request"] = _Req("/gen/plans/p1")
    html = tpl.render(**ctx)
    assert '<h1 class="min-w-0 break-words">How a heat pump moves warmth</h1>' in html
    assert "<title>How a heat pump moves warmth · Synaps Optic</title>" in html
    # a long first line is still cut, and the planner's own title wins once it exists
    long = tpl.render(**{**ctx, "plan": _plan("planning", prompt="x" * 60 + "\nmore")})
    assert f'<h1 class="min-w-0 break-words">{"x" * 48}</h1>' in long
    named = tpl.render(**{**ctx, "doc": {**DOC, "title": "Heat pumps"}})
    assert '<h1 class="min-w-0 break-words">Heat pumps</h1>' in named and "<title>Heat pumps · Synaps Optic</title>" in named
