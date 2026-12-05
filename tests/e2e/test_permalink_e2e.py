"""Playwright E2E tests for shareable URL state round-trip in CLT and Joint Matrix workspaces."""

from __future__ import annotations

from playwright.sync_api import Browser


def test_permalink_roundtrip_joint_and_clt(browser: Browser, live_server: str) -> None:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    try:
        # Load custom Independent 2x2 joint matrix directly via URL query params
        url = f"{live_server}/?ws=simulators&sim=joint&jx=%5B0%2C1%5D&jy=%5B0%2C1%5D&jm=%5B%5B0.25%2C0.25%5D%2C%5B0.25%2C0.25%5D%5D"
        page.goto(url, wait_until="networkidle")
        page.wait_for_selector("#sim-extra table")
        assert page.locator("#tab-simulators").get_attribute("aria-selected") == "true"
        assert "Independent" in page.locator("#sim-chart-title").inner_text()

        # Switch to CLT, change population to uniform and n=15, verify URL updates and round-trips
        page.click('#sim-subtabs [data-sim="clt"]')
        page.select_option("#sim-clt-pop", "uniform")
        page.fill("#sim-clt-n", "15")
        page.click('#sim-form-clt button[type="submit"]')
        page.wait_for_timeout(250)
        shared_url = page.url
        assert "ws=simulators" in shared_url and "sim=clt" in shared_url and "uniform" in shared_url

        page2 = ctx.new_page()
        page2.goto(shared_url, wait_until="networkidle")
        page2.wait_for_selector("#sim-svg rect")
        assert page2.locator("#sim-clt-pop").input_value() == "uniform"
        assert page2.locator("#sim-clt-n").input_value() == "15"
    finally:
        ctx.close()
