"""End-to-end checks against the real Flask app and disposable SQLite databases."""
import os
from threading import Thread

import pytest
from alembic import command
from alembic.config import Config
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import app, _engines


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        engine = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        yield engine
        engine.close()


@pytest.fixture
def page(browser, tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "qa.db"))
    command.upgrade(Config("alembic.ini"), "head")
    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    context = browser.new_context(base_url=f"http://127.0.0.1:{server.server_port}")
    try:
        tab = context.new_page()
        tab.goto("/app")
        yield tab
    finally:
        context.close()
        server.shutdown()
        thread.join()
        server.server_close()
        for engine in _engines.values():
            engine.dispose()
        _engines.clear()


def register(page, name="Sam"):
    page.fill("#name", name)
    page.click("#register-form [type=submit]")
    key = page.locator("#new-key-value")
    expect(key).to_be_visible()
    page.fill("#api-key", key.inner_text())
    page.click("#login-form button")
    expect(page.locator("#snippet-list")).to_have_text("No snippets yet.")


def save(page, code="git status"):
    page.fill("#title", "Changes")
    page.fill("#category", "git")
    page.fill("#code", code)
    page.click("#snippet-form [type=submit]")
    expect(page.locator("#snippet-list code")).to_have_text(code)


def test_edit_survives_reload_without_duplicates(page):
    register(page)
    save(page)
    page.click(".edit")
    page.fill("#title", "Working tree")
    page.click("#snippet-form [type=submit]")
    expect(page.locator("h3")).to_have_text("Working tree")
    page.reload()
    expect(page.locator("h3")).to_have_text(["Working tree"])


def test_cancel_restores_original(page):
    register(page)
    save(page)
    page.click(".edit")
    page.fill("#code", "discard me")
    page.click("#cancel-edit")
    page.click(".edit")
    expect(page.locator("#code")).to_have_value("git status")


def test_delete_requires_confirmation(page):
    register(page)
    save(page)
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.click(".delete-snippet")
    expect(page.locator("h3")).to_have_text("Changes")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click(".delete-snippet")
    expect(page.locator("#snippet-list")).to_have_text("No snippets yet.")
    page.reload()
    expect(page.locator("#snippet-list")).to_have_text("No snippets yet.")


def test_sign_out_clears_session(page):
    register(page)
    save(page)
    page.click("#sign-out")
    page.reload()
    expect(page.locator("#api-key")).to_be_visible()
    expect(page.locator("#api-key")).to_have_value("")
    expect(page.locator("#snippet-form")).not_to_be_visible()


def test_second_account_starts_empty(page):
    register(page)
    save(page)
    page.click("#sign-out")
    register(page, "Mira")
    expect(page.locator("#snippet-list code")).to_have_count(0)


def test_mobile_preserves_literal_markup(page):
    page.set_viewport_size({"width": 375, "height": 740})
    register(page)
    save(page, "<strong>Hello</strong>")
    expect(page.locator("#snippet-list code strong")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
