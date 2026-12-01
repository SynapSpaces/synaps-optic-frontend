"""The Synaps design kit (docs/design-kit): the shell, the wordmark, the kit's tokens and classes, and the two
owner decisions that go beyond it (dark mode stays; the editor keeps its colours)."""
from optic_frontend import STATIC_DIR, TEMPLATES_DIR

BASE = (TEMPLATES_DIR / "base.html").read_text(encoding="utf-8")


class _Req:
    def __init__(self, path):
        self.url = type("U", (), {"path": path})()


def test_shell_is_a_top_bar_over_a_sidebar_with_the_current_page_marked(jinja_env):
    html = jinja_env.get_template("projects.html").render(request=_Req("/projects"), projects=[])
    assert html.index('class="skip" href="#main"') < html.index('<header class="topbar">') < html.index('id="app-sidebar"')
    assert '<main id="main"' in html
    assert html.count(' aria-current="page">') == 1
    assert '<a href="/projects" class="nav-link active" aria-current="page">Projects</a>' in html
    assert "grid-template-columns: 220px minmax(0, 1fr)" in BASE and "@media (max-width: 860px)" in BASE


def test_wordmark_shows_both_words_dark_beside_the_shared_mark(jinja_env):
    html = jinja_env.get_template("projects.html").render(request=_Req("/projects"), projects=[])
    assert '<span class="wordmark-name"><span>Synaps</span><span>Optic</span></span>' in html
    assert "wordmark-product" not in html and "wordmark-product" not in BASE
    assert 'viewBox="0 0 24 24"' in html and "M14.997 5.783A8 8 0 0 1 19.922 14.313" in html


def test_inner_pages_open_with_the_kit_header(jinja_env):
    """One `<header class="vh">` per page: the h1 first, then at most the one-sentence intro, nothing else."""
    pages = [("admin/invites.html", "/admin/invites", {"invites": []}),
             ("pricing.html", "/pricing", {"plans": [], "total": 28}),
             ("platform/inbox.html", "/inbox", {"runs": [], "polling": False, "modules_nav": []}),
             ("platform/approvals.html", "/approvals", {"items": [], "show": "needs_you", "modules_nav": []}),
             ("platform/board.html", "/m/knowledge/board",
              {"module": "knowledge", "mod": {"label": "Knowledge"}, "columns": [], "modules_nav": []})]
    for template, path, ctx in pages:
        html = jinja_env.get_template(template).render(request=_Req(path), is_owner=True, **ctx)
        assert html.count('<header class="vh">') == 1 and html.count("<h1") == 1, template
        inner = html.split('<header class="vh">')[1].split("</header>")[0].strip()
        assert inner.startswith("<h1>") and 'class="ss-h2"' not in html, template
        after_title = inner.split("</h1>")[1].strip()
        assert after_title == "" or (after_title.startswith("<p>") and after_title.count("<") == 2), template
    assert after_title == ""                                                     # the board has no sentence


def test_kit_tokens_and_classes_are_defined():
    assert "--fg-3: #6b6b6b;" in BASE and "--danger: #b42318;" in BASE
    for cls in (".vh ", ".metric ", ".fcard ", ".move ", ".tlink ", ".seg ", ".filters > .filter ", ".band ",
                ".tbl-wrap table ", ".empty ", ".progress ", ".field ", ".modal ", ".drawer ", ".toast ", ".err-text "):
        assert cls + "{" in BASE, cls
    assert "prefers-reduced-motion: reduce" in BASE


def test_pages_are_gray_and_the_editor_keeps_its_colours():
    gray = BASE[BASE.index("body:not(.keep-colour) {"):]
    gray = gray[:gray.index("}")]
    for token in ("--status-ok:", "--status-warn:", "--status-err:", "--status-info:", "--tint-sage:"):
        assert token in gray, token
    assert "--product-optic" not in gray      # the hero panel behind the opening question stays Optic's sage
    assert "body:not(.keep-colour) .chip-err" in BASE
    editor = (TEMPLATES_DIR / "editor.html").read_text(encoding="utf-8")
    assert "app-bg text-fg-1 keep-colour{% endblock %}" in editor


def test_dark_mode_survives_the_kit():
    assert ':root[data-theme="dark"] { --fg-3: #8f8f8f; --danger: #f97066;' in BASE
    assert "brand.theme_toggle()" in BASE


def test_non_latin_geist_is_served_and_cached_with_the_shell():
    css = (STATIC_DIR / "ds" / "fonts-ext.css").read_text(encoding="utf-8")
    assert css.count("@font-face") == 13 and "latin" not in css
    for line in css.splitlines():
        if "url(" in line:
            name = line.split("url(")[1].split(")")[0]
            assert (STATIC_DIR / "ds" / name).is_file(), name
    assert '/static/ds/fonts-ext.css' in BASE
    assert '"/static/ds/fonts-ext.css"' in (STATIC_DIR / "app" / "sw.js").read_text(encoding="utf-8")
