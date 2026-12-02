"""What the review of list items A1 to A4 changed on the pages: the login card's message for an invite that
cannot be used, the demo page without "Create share link" while sign-in is off (and its line about the frames
being copies), and the note on an approved persona that an edit sends it back to review."""
from test_demos import _demo, _page
from test_personas import _persona_ctx
from test_platform_templates import _Req


def test_login_card_says_when_an_invite_can_no_longer_be_used(jinja_env):
    login = jinja_env.get_template("auth/login.html")
    assert "can no longer be used" in login.render(request=_Req("/auth/login"), error="invite")
    assert "can no longer be used" not in login.render(request=_Req("/auth/login"), error="domain")


def test_pricing_page_says_when_a_checkout_is_already_open(jinja_env):
    page = jinja_env.get_template("pricing.html")
    ctx = {"request": _Req("/pricing"), "plans": [], "total": 28}
    assert "was opened in the last half hour" in page.render(**ctx, checkout_open=True)
    assert "was opened in the last half hour" not in page.render(**ctx)


def test_demo_page_hides_create_share_link_while_sign_in_is_off(jinja_env):
    private = _page(jinja_env, can_share=False)
    assert "Create share link" not in private and "/share" not in private
    assert "Sharing is off while sign-in is off" in private
    # a link made before is still shown and can still be revoked
    shared = _page(jinja_env, can_share=False, demo=_demo(share_token="tok"), share_url="https://app.test/d/tok")
    assert "https://app.test/d/tok" in shared and 'action="/api/demos/d1/revoke"' in shared
    assert "Sharing is off" not in shared
    # sign-in on, or a backend that does not send the flag yet: the button as before
    for ctx in ({"can_share": True}, {}):
        html = _page(jinja_env, **ctx)
        assert 'action="/api/demos/d1/share"' in html and "Create share link" in html and "Sharing is off" not in html


def test_demo_page_says_the_demo_outlives_the_clip_it_was_made_from(jinja_env):
    for html in (_page(jinja_env), _page(jinja_env, demo=_demo(share_token="tok"), share_url="https://app.test/d/tok")):
        assert "keeps its own copies of the frames" in html and "deleting the project does" in html


def test_an_approved_persona_says_that_an_edit_sends_it_back_to_review(jinja_env):
    page = jinja_env.get_template("platform/item.html")
    approved = page.render(**_persona_ctx(status="approved"))
    card = approved.split('id="persona"')[1].split("</form>")[0]
    assert 'id="persona-approved-note"' in card and "goes back to review" in card
    for status in ("draft", "review"):
        assert "persona-approved-note" not in page.render(**_persona_ctx(status=status))
