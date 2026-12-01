"""The app shell (left sidebar), the public landing page and the "what kind of video" question."""
from optic_frontend import TEMPLATES_DIR


class _Req:
    def __init__(self, path):
        self.url = type("U", (), {"path": path})()


NAV = [("knowledge", "Knowledge"), ("marketing", "Marketing")]


def test_signed_in_pages_get_the_sidebar_with_workspace_then_departments(jinja_env):
    jinja_env.globals["modules_nav"] = NAV
    html = jinja_env.get_template("projects.html").render(request=_Req("/projects"), projects=[], is_owner=True)
    assert 'id="app-sidebar"' in html and "opticNav.toggle()" in html
    assert '<a href="/projects" class="nav-link active" aria-current="page">Projects</a>' in html
    order = [html.index(f'href="{h}"') for h in ("/projects", "/inbox", "/approvals", "/brief", "/runs", "/recast",
                                                 "/m/knowledge", "/m/marketing", "/pricing", "/admin/invites")]
    assert order == sorted(order)
    assert html.index("Workspace") < html.index("Departments") < html.index("Account")
    assert 'href="/auth/login"' not in html
    plain = jinja_env.get_template("projects.html").render(request=_Req("/projects"), projects=[], is_owner=False)
    assert 'href="/admin/invites"' not in plain


def test_public_pages_have_a_plain_top_bar_and_no_sidebar(jinja_env):
    for name, ctx in (("landing.html", {}), ("auth/login.html", {}), ("pricing.html", {"plans": [], "total": 28})):
        html = jinja_env.get_template(name).render(request=_Req("/"), **ctx)
        assert 'id="app-sidebar"' not in html and 'href="/inbox"' not in html, name
        assert 'href="/auth/login"' in html and 'href="/pricing"' in html, name
    signed_in = jinja_env.get_template("pricing.html").render(request=_Req("/pricing"), plans=[], total=28,
                                                              current_plan="pro")
    assert 'id="app-sidebar"' in signed_in


def test_landing_page_has_sign_in_how_it_works_and_the_question(jinja_env):
    html = jinja_env.get_template("landing.html").render(request=_Req("/"))
    assert html.count('href="/auth/login" class="mt-') == 2 and "Sign up" in html and "Log in" in html
    # the Plexus hero, in Optic's own product colour (the gray-pages rule does not reach --product-optic)
    assert 'bg-[var(--product-optic)] px-4' in html and "card-float" in html and "Design your video" in html
    assert 'id="how-it-works"' in html
    steps = ["Describe your video", "The AI plans the shot list", "Review", "Render with narration",
             "Translate, subtitle, clip"]
    at = [html.index(s) for s in steps]
    assert at == sorted(at)
    assert "What kind of video are you making?" in html and 'data-next="/auth/login"' in html


def test_landing_page_with_sign_in_off_opens_the_studio_directly(jinja_env):
    html = jinja_env.get_template("landing.html").render(request=_Req("/"), open_access=True)
    assert html.count('href="/projects"') >= 2 and "Open the studio" in html and 'data-next="/projects"' in html
    assert 'href="/auth/login"' not in html and "invite code" not in html and 'id="how-it-works"' in html
    with_stats = jinja_env.get_template("landing.html").render(request=_Req("/"), stats=[(14, "edits you can ask for")])
    assert "edits you can ask for" in with_stats and ">14<" in with_stats


def test_video_kind_choices_carry_mode_style_and_aspect_the_forms_accept(jinja_env):
    html = jinja_env.get_template("projects.html").render(request=_Req("/projects"), projects=[])
    assert html.count('aria-pressed="false"') == 5 and 'data-next=""' in html
    assert 'bg-[var(--product-optic)] px-4' in html and html.index("What kind of video are you making?") < html.index('action="/api/ai/generate"')
    for label in ("Product demo", "Explainer", "Cinematic or story", "Social ad", "Tutorial"):
        assert label in html
    assert 'data-kind="ad" data-mode="mixed" data-style="cinematic" data-aspect="9:16"' in html
    forms = (TEMPLATES_DIR / "projects.html").read_text(encoding="utf-8")
    kinds = (TEMPLATES_DIR / "partials" / "video_kind.html").read_text(encoding="utf-8")
    for value in ("mixed", "explainer", "ai_video", "photoreal", "cartoon", "cinematic", "16:9", "9:16"):
        assert f"'{value}'" in kinds and f'value="{value}"' in forms, value


def test_captions_card_offers_the_article_and_the_item_page_the_markdown_file():
    tools = (TEMPLATES_DIR / "partials" / "ai_tools.html").read_text(encoding="utf-8")
    assert 'action="/api/assets/{{ selected_asset.id }}/article"' in tools and "Write a help article" in tools
    item = (TEMPLATES_DIR / "platform" / "item.html").read_text(encoding="utf-8")
    assert "/m/{{ module }}/items/{{ item.id }}/export.md" in item
