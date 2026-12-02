"""The package must ship every template and static asset the backend serves,
and every template must at least compile under the backend's Jinja2 setup."""
from optic_frontend import MUSIC_DIR, STATIC_DIR, TEMPLATES_DIR

EXPECTED_TEMPLATE_COUNT = 56  # +partials/persona_face.html (a persona's Face card); +error.html (what a browser gets for a refused or failed page request),
                              # +demos/index.html, demos/demo.html and demos/view.html (interactive demos; view is standalone),
                              # +admin/audit.html (the owner's audit log),
                              #+partials/brand.html (logo), +gen/plan.html and partials/gen_plan.html (generated-video plan review),
                              # +platform/module.html, platform/item.html, platform/approvals.html and partials/platform_runs.html (platform modules),
                              # +platform/ask.html and partials/platform_ask_runs.html (ask the wiki),
                              # +platform/brief.html (the daily owner brief),
                              # +platform/board.html, platform/people.html and platform/ledger.html (board view, people directory, ledger),
                              # +platform/integrations.html (the GitHub integration of the dev module),
                              # +platform/deck_slides.html and platform/preview.html (a deck as slides, a page mockup; standalone documents)
                              # +platform/runs.html (the run dashboard across modules)
                              # +platform/inbox.html and partials/platform_inbox_runs.html (the inbox and the triage agent)


def test_core_files_present():
    assert (TEMPLATES_DIR / "base.html").is_file()
    assert (STATIC_DIR / "htmx.min.js").is_file()
    assert MUSIC_DIR.is_dir()


def test_every_template_compiles(jinja_env):
    names = sorted(p.relative_to(TEMPLATES_DIR).as_posix() for p in TEMPLATES_DIR.rglob("*.html"))
    assert len(names) == EXPECTED_TEMPLATE_COUNT, names
    for name in names:
        jinja_env.get_template(name)  # raises TemplateSyntaxError on a broken template
