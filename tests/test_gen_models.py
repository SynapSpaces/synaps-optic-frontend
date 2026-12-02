"""The model choice: the Stills and Video selects with their help lines on projects.html, and the
"Stills: X, Video: Y" line on gen/plan.html. Rendered with minimal fake contexts.

Context keys the templates read:
    projects page: gen_still_models, gen_video_models ([(id, name, help)] of the models the lane can run now,
                   default first; missing, [] or one entry = no select for that kind)
    plan page:     models (None or missing = nothing; {still, video} = the two names)
"""
from test_gen_templates import _ctx as _plan_ctx
from test_platform_templates import MODULES_NAV, _Req

STILLS = [("flux-schnell", "FLUX.1 schnell", "FLUX.1 schnell: the standard."),
          ("sdxl", "Stable <XL>", "Stable <XL>: softer. About twice as slow per still.")]
VIDEOS = [("ltx-2b", "LTX-Video", "LTX-Video: the standard."),
          ("svd-xt", "Stable Video Diffusion", "Stable Video Diffusion: about four times slower per shot.")]


def _projects(jinja_env, **ctx):
    base = dict(projects=[], fmt=lambda x: str(x), request=_Req("/projects"), is_owner=True, modules_nav=MODULES_NAV)
    html = jinja_env.get_template("projects.html").render(**base, **ctx)
    return html, html.split('action="/api/gen/plans"')[1].split("</form>")[0]


def test_projects_page_offers_the_models_the_lane_can_run(jinja_env):
    html, form = _projects(jinja_env, gen_still_models=STILLS, gen_video_models=VIDEOS)
    assert '<select name="still_model"' in form and '<select name="video_model"' in form
    # the default is first and selected; names and help lines are escaped
    assert '<option value="flux-schnell" selected>FLUX.1 schnell</option>' in form
    assert '<option value="sdxl">Stable &lt;XL&gt;</option>' in form and "<XL>" not in html
    assert '<option value="ltx-2b" selected>LTX-Video</option><option value="svd-xt">Stable Video Diffusion</option>' in form
    assert "FLUX.1 schnell: the standard. Stable &lt;XL&gt;: softer. About twice as slow per still." in form
    assert "LTX-Video: the standard. Stable Video Diffusion: about four times slower per shot." in form


def test_a_kind_with_one_model_or_none_has_no_select_and_no_help(jinja_env):
    html, form = _projects(jinja_env)
    assert "_model" not in form
    # the second video model is not available: only the stills choice is shown
    html, form = _projects(jinja_env, gen_still_models=STILLS, gen_video_models=VIDEOS[:1])
    assert '<select name="still_model"' in form and 'name="video_model"' not in form
    assert "LTX-Video" not in form and "Stable Video Diffusion" not in html


def test_plan_page_names_the_models(jinja_env):
    tpl = jinja_env.get_template("gen/plan.html")
    ctx = _plan_ctx("plan_review", [])
    ctx["request"] = _Req("/gen/plans/p1")
    assert "Stills:" not in tpl.render(**ctx) and "Stills:" not in tpl.render(**ctx, models=None)
    html = tpl.render(**ctx, models={"still": "Stable <XL>", "video": "LTX-Video"})
    assert '<span class="ss-meta">Stills: Stable &lt;XL&gt;, Video: LTX-Video</span>' in html.split('id="gen-plan"')[0]
