"""Playwright E2E tests for CSV export across workspaces."""

from __future__ import annotations

from playwright.sync_api import Browser


def test_csv_export_download_explorer_and_joint(browser: Browser, live_server: str) -> None:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    page = ctx.new_page()
    try:
        page.goto(live_server, wait_until="networkidle")
        page.wait_for_selector("#exp-svg path")
        with page.expect_download() as dl_info:
            page.click("#exp-export-csv")
        dl = dl_info.value
        assert dl.suggested_filename.endswith(".csv")
        csv_bytes = dl.path().read_bytes()
        assert csv_bytes.startswith(b"x,density,cdf\r\n")
        assert len(csv_bytes.decode("utf-8").splitlines()) > 50

        # Joint matrix CSV export
        page.click("#tab-simulators")
        page.click('#sim-subtabs [data-sim="joint"]')
        page.wait_for_selector("#sim-extra table")
        with page.expect_download() as dl2_info:
            page.click("#sim-export-csv")
        dl2 = dl2_info.value
        assert dl2.suggested_filename == "p05-joint.csv"
        csv2 = dl2.path().read_text(encoding="utf-8")
        assert "P(X=x)" in csv2 and "P(Y=y)" in csv2
    finally:
        ctx.close()
