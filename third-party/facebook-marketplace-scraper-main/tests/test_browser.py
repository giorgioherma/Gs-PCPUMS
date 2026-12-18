import importlib
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import pytest

from fb_scraper import browser as browser_mod
from fb_scraper.browser import (
    FacebookSession,
    LoginFailedError,
    detail_worker_context,
    is_logged_in,
    login_with_credentials,
)


def _route_marketplace_root(context, html):
    def handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)

    context.route("**/marketplace/", handler)


def test_is_logged_in_true_when_no_login_cta_and_no_email_field(mock_context_factory):
    context = mock_context_factory()
    _route_marketplace_root(context, "<html><body>Marketplace home, no login prompt here</body></html>")
    page = context.new_page()
    assert is_logged_in(page) is True
    page.close()


def test_is_logged_in_false_when_login_link_present(mock_context_factory):
    context = mock_context_factory()
    _route_marketplace_root(context, '<html><body><a role="link">Log In</a></body></html>')
    page = context.new_page()
    assert is_logged_in(page) is False
    page.close()


def test_is_logged_in_false_when_navbar_login_form_present(mock_context_factory):
    """Confirmed by testing against the real site: Facebook's logged-out
    Marketplace page renders its own login form directly in the top nav
    (real input[name="email"]/input[name="pass"] fields) - this is checked
    because the "Log In" link/text check alone false-positived "logged in"
    on a fresh, never-logged-in profile whose current layout didn't show a
    detectable link."""
    context = mock_context_factory()
    _route_marketplace_root(
        context,
        '<html><body><input name="email"><input name="pass" type="password"></body></html>',
    )
    page = context.new_page()
    assert is_logged_in(page) is False
    page.close()


def test_is_logged_in_false_when_redirected_to_login_url(mock_context_factory):
    # login_wall=True makes any /marketplace/ request 302-redirect to
    # /login/ - the same real-world condition LoginRequiredError detects in
    # scraper.py, exercised here against is_logged_in() itself.
    context = mock_context_factory(login_wall=True)
    page = context.new_page()
    assert is_logged_in(page) is False
    page.close()


def _fake_sync_playwright(browser):
    """FacebookSession.__enter__() calls sync_playwright().start() itself,
    but Playwright's sync API forbids a second concurrent instance in the
    same thread - and the `browser` fixture already keeps one running for
    the whole test session. This stands in for it, handing back a new
    context off that already-running browser instead of launching a real
    persistent-profile Chromium (which would also leave a profile dir
    behind and be much slower)."""

    class _FakeChromium:
        @staticmethod
        def launch_persistent_context(*_args, **_kwargs):
            return browser.new_context()

    class _FakePlaywright:
        chromium = _FakeChromium()

        def start(self):
            return self

        def stop(self):
            pass

    return _FakePlaywright()


def test_facebook_session_enters_and_exits_when_already_logged_in(tmp_path, monkeypatch, browser):
    monkeypatch.setattr(browser_mod, "PROFILE_DIR", tmp_path / "profile")
    monkeypatch.setattr(browser_mod, "is_logged_in", lambda page: True)
    monkeypatch.setattr(browser_mod, "sync_playwright", lambda: _fake_sync_playwright(browser))

    with FacebookSession(headless=True) as context:
        page = context.new_page()
        page.close()
    assert (tmp_path / "profile").exists()


def test_facebook_session_headless_not_logged_in_logs_warning(tmp_path, monkeypatch, caplog, browser):
    monkeypatch.setattr(browser_mod, "PROFILE_DIR", tmp_path / "profile")
    monkeypatch.setattr(browser_mod, "is_logged_in", lambda page: False)
    monkeypatch.setattr(browser_mod, "sync_playwright", lambda: _fake_sync_playwright(browser))

    with caplog.at_level("WARNING", logger="fb_scraper.browser"):
        with FacebookSession(headless=True):
            pass
    assert "continuing anonymously" in caplog.text


# The headed + not-logged-in branch (interactive "please log in, press
# Enter" prompt) needs a real display and a human at the keyboard - it's
# marked `# pragma: no cover` in browser.py rather than faked here, same
# reasoning AutoScout24Scraper uses for its own couple of untestable lines
# (see README -> Testing).


def _login_form_html(action):
    return f"""
    <html><body>
      <form action="{action}" method="get">
        <input name="email">
        <input name="pass" type="password">
        <input type="submit" value="Login">
      </form>
    </body></html>
    """


def _route_login_form(context, result_path):
    """Serves a login form at /login/ that "submits" (GET) to `result_path`,
    and routes that path to a bare success page - simulating Facebook's real
    login flow without needing real credentials or network access. Test
    credentials used throughout are fake/made up, never real ones."""

    def form_handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=_login_form_html(result_path))

    def result_handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html><body>ok</body></html>")

    context.route("**/login/", form_handler)
    context.route(f"**{result_path}*", result_handler)


def _remembered_account_html(continue_href):
    """A "Weiter"/"Continue" account-chooser screen (no email field) - the
    real Facebook UI state confirmed by testing that used to be
    misclassified as a hard failure."""
    return f"""
    <html><body>
      <img src="https://scontent.example.net/avatar.jpg">
      <div>Han Fanous</div>
      <a role="button" href="{continue_href}">Weiter</a>
      <a role="button" href="/login/">Anderes Profil verwenden</a>
    </body></html>
    """


def test_login_with_credentials_clicks_through_remembered_account_straight_to_success(mock_context_factory):
    context = mock_context_factory()

    def chooser_handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=_remembered_account_html("/home"))

    def home_handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html><body>home</body></html>")

    context.route("**/login/", chooser_handler)
    context.route("**/home*", home_handler)
    page = context.new_page()
    login_with_credentials(page, "test@example.com", "fake-password-123")  # must not raise
    assert "login" not in page.url
    page.close()


def _password_only_confirm_html(action):
    """A password-confirmation prompt for a remembered account - only a
    password field, no email (Facebook already knows who you are)."""
    return f"""
    <html><body>
      <form action="{action}" method="get">
        <input name="pass" type="password">
        <input type="submit" value="Weiter">
      </form>
    </body></html>
    """


def test_login_with_credentials_remembered_account_then_confirms_password(mock_context_factory):
    context = mock_context_factory()

    def chooser_handler(route):
        route.fulfill(
            status=200, content_type="text/html; charset=utf-8", body=_remembered_account_html("/confirm_password")
        )

    def confirm_handler(route):
        route.fulfill(
            status=200, content_type="text/html; charset=utf-8", body=_password_only_confirm_html("/after_confirm")
        )

    def after_confirm_handler(route):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html><body>ok</body></html>")

    context.route("**/login/", chooser_handler)
    context.route("**/confirm_password*", confirm_handler)
    context.route("**/after_confirm*", after_confirm_handler)
    page = context.new_page()
    login_with_credentials(page, "test@example.com", "fake-password-123")  # must not raise
    assert "login" not in page.url
    page.close()


def test_login_with_credentials_success(mock_context_factory):
    context = mock_context_factory()
    _route_login_form(context, "/after_auth")
    page = context.new_page()
    login_with_credentials(page, "test@example.com", "fake-password-123")
    assert "login" not in page.url
    page.close()


def test_login_with_credentials_raises_on_checkpoint(mock_context_factory):
    context = mock_context_factory()
    _route_login_form(context, "/checkpoint/500")
    page = context.new_page()
    with pytest.raises(LoginFailedError, match="2FA|checkpoint"):
        login_with_credentials(page, "test@example.com", "fake-password-123")
    page.close()


def test_login_with_credentials_raises_on_two_step_verification(mock_context_factory):
    """Confirmed against the real site during development: repeated
    automated logins can make Facebook demand extra verification on a
    correct email/password, landing on /two_step_verification/... rather
    than /checkpoint/ - must not be misreported as a wrong-password failure."""
    context = mock_context_factory()
    _route_login_form(context, "/two_step_verification/authentication/")
    page = context.new_page()
    with pytest.raises(LoginFailedError, match="two-step verification"):
        login_with_credentials(page, "test@example.com", "fake-password-123")
    page.close()


def test_login_with_credentials_raises_when_still_on_login_page(mock_context_factory):
    context = mock_context_factory()
    _route_login_form(context, "/login_failed")
    page = context.new_page()
    with pytest.raises(LoginFailedError, match="did not succeed"):
        login_with_credentials(page, "test@example.com", "wrong-password")
    page.close()


def test_login_with_credentials_raises_when_form_fields_missing_but_still_on_login(mock_context_factory):
    """A login-ish page with no email field and no redirect away from
    /login/ is a genuine failure (unexpected page layout), not "already
    logged in" (see browser.py::login_with_credentials for that fast path -
    not unit-tested here, see the comment there for why)."""
    context = mock_context_factory()

    def handler(route):
        route.fulfill(
            status=200,
            content_type="text/html; charset=utf-8",
            body="<html><body>no form here</body></html>",
        )

    context.route("**/login/", handler)
    page = context.new_page()
    with pytest.raises(LoginFailedError, match="didn't show the expected email field"):
        login_with_credentials(page, "test@example.com", "fake-password-123", timeout_ms=500)
    page.close()


def test_facebook_session_attempts_login_when_not_logged_in(
    tmp_path,
    monkeypatch,
    browser,
    mock_context_factory,
):
    context = mock_context_factory()
    _route_login_form(context, "/after_auth")
    monkeypatch.setattr(browser_mod, "PROFILE_DIR", tmp_path / "profile")
    monkeypatch.setattr(browser_mod, "sync_playwright", lambda: _fake_sync_playwright_with_context(context))

    calls = {"is_logged_in": 0}

    def _fake_is_logged_in(page):
        calls["is_logged_in"] += 1
        return calls["is_logged_in"] > 1  # not logged in first, logged in after login attempt

    monkeypatch.setattr(browser_mod, "is_logged_in", _fake_is_logged_in)

    login_attempted = {"value": False}
    real_login = browser_mod.login_with_credentials

    def _tracking_login(page, email, password, **kwargs):
        login_attempted["value"] = True
        return real_login(page, email, password, **kwargs)

    monkeypatch.setattr(browser_mod, "login_with_credentials", _tracking_login)

    with FacebookSession(headless=True, email="test@example.com", password="fake-password-123") as ctx:
        assert ctx is context
    assert login_attempted["value"] is True


def test_facebook_session_does_not_attempt_login_when_already_logged_in(
    tmp_path,
    monkeypatch,
    browser,
    mock_context_factory,
):
    """Regression test: unconditionally re-attempting credential login even
    when a session cookie already has us logged in can hit a "remembered
    browser"/account-chooser UI state that isn't the plain email/password
    form, turning a working session into a failed login (confirmed against
    the real site during development) - so this must not be attempted once
    is_logged_in() (now checking for the login form's own fields, not just
    a possibly-absent "Log In" link) already says True."""
    context = mock_context_factory()
    monkeypatch.setattr(browser_mod, "PROFILE_DIR", tmp_path / "profile")
    monkeypatch.setattr(browser_mod, "is_logged_in", lambda page: True)
    monkeypatch.setattr(browser_mod, "sync_playwright", lambda: _fake_sync_playwright_with_context(context))

    def _boom(*a, **kw):
        raise AssertionError("must not attempt login when already logged in")

    monkeypatch.setattr(browser_mod, "login_with_credentials", _boom)

    with FacebookSession(headless=True, email="test@example.com", password="fake-password-123") as ctx:
        assert ctx is context


def _fake_sync_playwright_with_context(context):
    class _FakeChromium:
        @staticmethod
        def launch_persistent_context(*_args, **_kwargs):
            return context

    class _FakePlaywright:
        chromium = _FakeChromium()

        def start(self):
            return self

        def stop(self):
            pass

    return _FakePlaywright()


# --- PROFILE_DIR resolution --------------------------------------------------
#
# Confirmed by testing (installing this package into a separate project's
# own Poetry-managed virtualenv): PROFILE_DIR used to be derived from
# `__file__`, which put it inside that virtualenv's site-packages/ - wiped on
# every reinstall, shared across unrelated projects, and forcing a fresh,
# checkpoint-prone login every time. These tests pin down the replacement:
# a stable, install-location-independent default, overridable via
# FB_SCRAPER_PROFILE_DIR for deployments that want it somewhere specific
# (e.g. a shared volume in a container).


def test_default_profile_dir_is_under_home_not_package_install_path():
    result = browser_mod._default_profile_dir()
    assert result == Path.home() / ".fb_scraper" / "browser_profile"


def test_default_profile_dir_is_not_derived_from_package_install_path():
    """Regression guard for the exact bug reported: PROFILE_DIR used to be
    `Path(__file__).resolve().parent.parent / "browser_profile"` - fine for
    a local git checkout where that happens to be the project root, but for
    a pip/poetry install it resolves to e.g. `.../site-packages/
    browser_profile` instead (confirmed by reproducing it in a separate
    project's own Poetry-managed virtualenv) - wiped on every reinstall/
    upgrade and shared across every unrelated project using that virtualenv.
    Pinned as an invariant independent of whatever the "correct" default
    happens to be (currently `~/.fb_scraper/browser_profile` - see the test
    above), so this still catches a regression even if that default location
    changes later: the profile directory must never be computed from where
    this package itself lives on disk."""
    package_install_dir = Path(browser_mod.__file__).resolve().parent.parent
    buggy_old_default = package_install_dir / "browser_profile"
    result = browser_mod._default_profile_dir()
    assert result != buggy_old_default
    assert package_install_dir not in result.parents


def test_profile_dir_uses_default_when_env_var_unset(monkeypatch):
    monkeypatch.delenv("FB_SCRAPER_PROFILE_DIR", raising=False)
    reloaded = importlib.reload(browser_mod)
    try:
        assert reloaded.PROFILE_DIR == Path.home() / ".fb_scraper" / "browser_profile"
    finally:
        importlib.reload(browser_mod)


def test_profile_dir_honors_env_var_override(monkeypatch, tmp_path):
    override = tmp_path / "custom_profile_location"
    monkeypatch.setenv("FB_SCRAPER_PROFILE_DIR", str(override))
    reloaded = importlib.reload(browser_mod)
    try:
        assert reloaded.PROFILE_DIR == override
    finally:
        monkeypatch.delenv("FB_SCRAPER_PROFILE_DIR", raising=False)
        importlib.reload(browser_mod)


EMPTY_STATE = {"cookies": [], "origins": []}


@contextmanager
def _local_site(files):
    """Serves `files` (path -> (content_type, body, headers)) from 127.0.0.1 on
    a thread, and counts the requests for each path. Only localhost is ever
    contacted by the tests that use it."""
    hits: dict[str, int] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            hits[self.path] = hits.get(self.path, 0) + 1
            if self.path not in files:
                self.send_error(404)
                return
            content_type, body, headers = files[self.path]
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # keep test output quiet
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", hits
    finally:
        server.shutdown()
        server.server_close()


def _in_worker_thread(function):
    """Runs function(context) inside a detail worker context on its own
    thread, the way a detail worker starts it; re-raises what it raised."""
    result = {}

    def worker():
        try:
            with detail_worker_context(EMPTY_STATE) as context:
                result["value"] = function(context)
        except BaseException as exc:  # reported on the main thread below
            result["error"] = exc

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    if "error" in result:
        raise result["error"]
    return result["value"]


def test_detail_worker_context_downloads_no_image_but_keeps_image_urls():
    """Images are switched off in the worker's Chromium, so the server never
    gets a request for one - yet the <img> keeps its src, which is how the
    image URLs are still read."""
    page_html = b'<html><body><img id="pic" src="/photo.jpg"></body></html>'
    files = {
        "/page.html": ("text/html; charset=utf-8", page_html, {}),
        "/photo.jpg": ("image/jpeg", b"\xff\xd8\xff\xe0 not really a jpeg", {}),
    }
    with _local_site(files) as (base, hits):

        def load(context):
            page = context.new_page()
            page.goto(f"{base}/page.html", wait_until="load")
            src = page.get_attribute("#pic", "src")
            page.close()
            return src

        src = _in_worker_thread(load)
    assert src == "/photo.jpg"
    assert "/photo.jpg" not in hits


def test_detail_worker_context_caches_scripts_across_page_loads():
    """No request interception in the worker, so Chromium's HTTP cache works:
    a cacheable script is fetched from the server once over two page loads
    (with request routing it was fetched every time)."""
    page_html = b'<html><head><script src="/app.js"></script></head><body>x</body></html>'
    files = {
        "/page.html": ("text/html; charset=utf-8", page_html, {}),
        "/app.js": ("application/javascript", b"window.loaded = true;", {"Cache-Control": "max-age=3600"}),
    }
    with _local_site(files) as (base, hits):

        def load_twice(context):
            page = context.new_page()
            for _ in range(2):
                page.goto(f"{base}/page.html", wait_until="load")
            page.close()

        _in_worker_thread(load_twice)
    assert hits["/page.html"] == 2
    assert hits["/app.js"] == 1


def test_detail_worker_context_starts_logged_in_from_the_storage_state():
    """A real headless Chromium, started in its own thread the way a detail
    worker starts it, with the session cookie from the storage state."""
    state = {
        "cookies": [
            {
                "name": "c_user",
                "value": "100012345",
                "domain": ".facebook.com",
                "path": "/",
                "expires": -1,
                "httpOnly": False,
                "secure": True,
                "sameSite": "Lax",
            }
        ],
        "origins": [],
    }
    result = {}

    def worker():
        try:
            with detail_worker_context(state) as context:
                result["cookies"] = context.cookies()
        except BaseException as exc:  # reported on the main thread below
            result["error"] = exc

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    if "error" in result:
        raise result["error"]
    assert {c["name"]: c["value"] for c in result["cookies"]}["c_user"] == "100012345"


def _with_session_cookie(context):
    context.add_cookies([{"name": "c_user", "value": "100012345", "url": "https://www.facebook.com"}])


def test_is_logged_in_true_straight_away_with_session_cookie_on_a_plain_page(mock_context_factory, monkeypatch):
    """A c_user cookie, a non-login URL and no email field are enough: the
    settle wait is skipped entirely."""
    monkeypatch.setattr(browser_mod, "LOGGED_IN_CHECK_SETTLE_MS", 7777)
    context = mock_context_factory()
    _route_marketplace_root(context, "<html><body>Marketplace</body></html>")
    _with_session_cookie(context)
    page = context.new_page()
    with mock.patch.object(page, "wait_for_timeout", wraps=page.wait_for_timeout) as wait:
        assert is_logged_in(page) is True
    page.close()
    assert 7777 not in [c.args[0] for c in wait.call_args_list]


def test_is_logged_in_settles_before_trusting_a_page_without_session_cookie(mock_context_factory, monkeypatch):
    monkeypatch.setattr(browser_mod, "LOGGED_IN_CHECK_SETTLE_MS", 7777)
    context = mock_context_factory()
    _route_marketplace_root(context, "<html><body>Marketplace</body></html>")
    page = context.new_page()
    with mock.patch.object(page, "wait_for_timeout", wraps=page.wait_for_timeout) as wait:
        assert is_logged_in(page) is True
    page.close()
    assert 7777 in [c.args[0] for c in wait.call_args_list]


def test_is_logged_in_session_cookie_but_email_field_still_false(mock_context_factory):
    context = mock_context_factory()
    _route_marketplace_root(context, '<html><body><input name="email"></body></html>')
    _with_session_cookie(context)
    page = context.new_page()
    assert is_logged_in(page) is False
    page.close()


def test_is_logged_in_session_cookie_but_redirected_to_login_still_false(mock_context_factory):
    context = mock_context_factory(login_wall=True)  # Marketplace sends the visitor on to /login/
    _with_session_cookie(context)
    page = context.new_page()
    assert is_logged_in(page) is False
    page.close()
