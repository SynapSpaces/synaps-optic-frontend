"""The owner's audit log page, the sign-in domain field on the invites page and the Google button on the
login card (backend: state.audit, auth.email_domain_ok, AUTH_GOOGLE)."""


class _Req:
    def __init__(self, path):
        self.url = type("U", (), {"path": path})()


EVENT = {"created_at": "2026-12-01T10:00:00+00:00", "actor": "user-1", "action": "item.approve",
         "target_type": "item", "target_id": "it-1", "detail": {"title": "<b>Launch</b> plan", "to": "approved"}}
GROUPS = ("plan.", "invite.", "auth.")


def _audit(jinja_env, **ctx):
    base = {"request": _Req("/admin/audit"), "is_owner": True, "events": [], "action": "", "groups": GROUPS,
            "workspace": "ws-1", "workspaces": [], "limit": 500, "fmt": lambda v: v}
    return jinja_env.get_template("admin/audit.html").render(**{**base, **ctx})


def test_audit_page_lists_events_in_a_kit_table_and_escapes_what_users_typed(jinja_env):
    html = _audit(jinja_env, events=[EVENT])
    assert html.count('<header class="vh">') == 1 and "<h1>Audit log</h1>" in html
    assert '<div class="tbl-wrap"' in html and '<span class="chip">item.approve</span>' in html
    assert "user-1" in html and "it-1" in html and "to: approved" in html
    assert "<b>Launch</b>" not in html and "&lt;b&gt;Launch&lt;/b&gt; plan" in html
    main = html.split('<main id="main"')[1]
    assert "chip-ok" not in main and "chip-err" not in main          # gray: colour is for errors only
    assert '<a href="/admin/audit" class="nav-link active" aria-current="page">Audit log</a>' in html
    assert '<a href="/admin/invites" class="nav-link ">Invites</a>' in html


def test_audit_page_filters_keep_the_workspace_and_the_csv_link_keeps_both(jinja_env):
    html = _audit(jinja_env, events=[EVENT], action="auth.",
                  workspaces=[{"id": "ws-1", "name": "Mine"}, {"id": "ws-2", "name": "Theirs"}])
    assert 'href="/admin/audit?workspace=ws-1&amp;action=auth." aria-current="true">Auth</a>' in html
    assert 'href="/admin/audit?workspace=ws-1" >All</a>' in html
    assert 'href="/admin/audit.csv?workspace=ws-1&amp;action=auth."' in html
    assert '<option value="ws-1" selected>Mine</option>' in html and '<option value="ws-2" >Theirs</option>' in html
    assert 'name="workspace"' not in _audit(jinja_env)               # one workspace: nothing to choose


def test_audit_page_says_what_will_appear_when_there_is_nothing(jinja_env):
    html = _audit(jinja_env)
    assert '<p class="empty">Nothing recorded yet.' in html and "<table" not in html
    assert 'for actions that start with "plan."' in _audit(jinja_env, action="plan.")


def test_sidebar_shows_the_audit_log_to_the_owner_only(jinja_env):
    page = jinja_env.get_template("projects.html")
    owner = page.render(request=_Req("/projects"), projects=[], is_owner=True)
    assert owner.index('href="/admin/invites"') < owner.index('href="/admin/audit"')
    assert 'href="/admin/audit"' not in page.render(request=_Req("/projects"), projects=[], is_owner=False)


def test_invites_page_has_a_sign_in_domain_field_per_workspace(jinja_env):
    html = jinja_env.get_template("admin/invites.html").render(
        request=_Req("/admin/invites"), is_owner=True, invites=[], fmt=lambda v: v, plans=["basic"],
        plan_labels={"basic": "Basic"},
        workspaces=[{"id": "ws-1", "name": "Mine", "plan": "basic", "created_at": "", "allowed_email_domain": "example.com"},
                    {"id": "ws-2", "name": "Theirs", "plan": "basic", "created_at": ""}])
    assert 'action="/admin/workspaces/ws-1/domain"' in html and 'name="domain" value="example.com"' in html
    assert 'action="/admin/workspaces/ws-2/domain"' in html and 'name="domain" value=""' in html
    assert 'action="/admin/workspaces/ws-1/plan"' in html


def test_login_card_shows_google_only_when_the_backend_says_so(jinja_env):
    login = jinja_env.get_template("auth/login.html")
    plain = login.render(request=_Req("/auth/login"))
    assert "Google" not in plain and "/auth/google" not in plain
    assert "Google" not in login.render(request=_Req("/auth/login"), google=False, invite_code="STUDIO-1")
    html = login.render(request=_Req("/auth/login"), google=True)
    assert 'href="/auth/google"' in html and "Continue with Google" in html and "Send magic link" in html
    invited = login.render(request=_Req("/auth/login"), google=True, invite_code="STUDIO A&B")
    assert 'href="/auth/google?invite=STUDIO%20A%26B"' in invited
    for error, text in (("google", "did not finish"), ("unverified", "has not verified"), ("domain", "email domain")):
        assert text in login.render(request=_Req("/auth/login"), error=error), error
