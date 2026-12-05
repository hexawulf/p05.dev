"""End-to-end Playwright suite: workspaces, SVG charts, About modal, shortcuts, CSP, axe-core, 390px layout."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from app.api import APP_VERSION

AXE_JS = (Path(__file__).resolve().parent / "vendor" / "axe.min.js").read_text(encoding="utf-8")


def _new_tracked_page(browser: Browser, url: str, width: int = 1440, height: int = 900, theme: str = "light"):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    console_errors: list[str] = []
    page_errors: list[str] = []
    csp_violations: list[dict] = []

    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.add_init_script(f"localStorage.setItem('p05-theme', '{theme}');")
    page.add_init_script(
        "window.__cspViolations = []; "
        "document.addEventListener('securitypolicyviolation', (e) => { "
        "window.__cspViolations.push({directive: e.violatedDirective, blocked: e.blockedURI}); });"
    )
    resp = page.goto(url, wait_until="networkidle")
    assert resp is not None and resp.status == 200
    assert "default-src 'self'" in resp.headers.get("content-security-policy", "")
    page.wait_for_selector("#exp-svg path")
    csp_violations.extend(page.evaluate("() => window.__cspViolations"))
    return ctx, page, console_errors, page_errors, csp_violations


def test_all_workspaces_compute_and_render_svg(browser: Browser, live_server: str) -> None:
    ctx, page, console_errors, page_errors, _ = _new_tracked_page(browser, live_server)
    try:
        # Workspace 1: Explorer
        prob_text = page.locator("#exp-prob-val").inner_text()
        assert prob_text.startswith("0.05"), f"Unexpected explorer probability: {prob_text}"
        assert page.locator("#exp-svg path").count() >= 1

        # Workspace 2: Inference
        page.click("#tab-inference")
        page.wait_for_selector("#inf-svg path")
        assert "p =" in page.locator("#inf-main-stat").inner_text()
        assert page.locator("#inf-svg path").count() >= 1

        # Workspace 3: Fitting
        page.click("#tab-fitting")
        page.wait_for_selector("#fit-hist-svg rect")
        assert page.locator("#fit-ranking-table tbody tr").count() >= 1
        assert page.locator("#fit-qq-svg circle").count() >= 3

        # Workspace 4: CLT + Joint Matrix
        page.click("#tab-simulators")
        page.wait_for_selector("#sim-svg rect")
        assert page.locator("#sim-metrics .metric-cell").count() >= 4

        page.click('#sim-subtabs [data-sim="joint"]')
        page.wait_for_selector("#sim-extra table")
        assert "Joint Distribution" in page.locator("#sim-chart-title").inner_text()
        assert page.locator("#sim-svg rect").count() >= 4

        csp_violations = page.evaluate("() => window.__cspViolations")
        assert csp_violations == [], f"CSP violations: {csp_violations}"
        assert console_errors == [], f"Console errors: {console_errors}"
        assert page_errors == [], f"Page errors: {page_errors}"
    finally:
        ctx.close()


def test_about_modal_and_keyboard_shortcuts(browser: Browser, live_server: str) -> None:
    ctx, page, console_errors, page_errors, _ = _new_tracked_page(browser, live_server)
    try:
        # Keyboard navigation 1-4
        page.keyboard.press("2")
        assert page.locator("#tab-inference").get_attribute("aria-selected") == "true"
        page.keyboard.press("3")
        assert page.locator("#tab-fitting").get_attribute("aria-selected") == "true"
        page.keyboard.press("4")
        assert page.locator("#tab-simulators").get_attribute("aria-selected") == "true"
        page.keyboard.press("1")
        assert page.locator("#tab-explorer").get_attribute("aria-selected") == "true"

        # Theme toggle (d)
        page.keyboard.press("d")
        assert page.locator("html").get_attribute("data-theme") == "dark"
        page.keyboard.press("d")
        assert page.locator("html").get_attribute("data-theme") == "light"

        # Code drawer (c)
        page.keyboard.press("c")
        assert "hidden" not in (page.locator("#code-drawer").get_attribute("class") or "")
        page.keyboard.press("c")
        assert "hidden" in (page.locator("#code-drawer").get_attribute("class") or "")

        # About modal (?)
        page.keyboard.press("?")
        page.wait_for_selector("#help-modal:not(.hidden)")
        modal_text = page.locator("#help-modal").inner_text()
        assert APP_VERSION in modal_text
        assert "Erling Wulf Weinreich (0xWulf) · dev@0xwulf.dev" in modal_text
        rel_link = page.locator('#help-modal a[href*="releases"], #help-modal a[href*="CHANGELOG"]')
        assert rel_link.count() >= 1, "About modal must contain a release-notes link"

        page.keyboard.press("Escape")
        assert "hidden" in (page.locator("#help-modal").get_attribute("class") or "")

        assert page.evaluate("() => window.__cspViolations") == []
        assert console_errors == []
        assert page_errors == []
    finally:
        ctx.close()


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_axe_wcag21_aa_zero_serious_or_critical(
    browser: Browser, live_server: str, width: int, height: int, theme: str
) -> None:
    ctx, page, console_errors, page_errors, _ = _new_tracked_page(
        browser, live_server, width=width, height=height, theme=theme
    )
    try:
        # Inject axe via evaluate (bypasses script-src 'self' cleanly in Playwright)
        page.evaluate(AXE_JS)
        results = page.evaluate(
            """async () => {
                const res = await axe.run(document, {
                    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }
                });
                return res.violations
                    .filter(v => v.impact === 'serious' || v.impact === 'critical')
                    .map(v => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.map(n => n.target) }));
            }"""
        )
        assert results == [], f"axe violations ({width}px {theme}): {results}"
        assert console_errors == []
        assert page_errors == []
    finally:
        ctx.close()


def test_mobile_390px_no_overflow_and_hit_tests(browser: Browser, live_server: str) -> None:
    ctx, page, console_errors, page_errors, _ = _new_tracked_page(browser, live_server, width=390, height=844)
    try:
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 0, f"Horizontal overflow at 390px: {overflow}px"

        # Key controls inside 390px viewport horizontally and hittable via elementFromPoint
        for sel in ("#btn-theme", "#btn-help", "#tab-explorer", "#exp-dist-select", "#exp-svg"):
            box = page.locator(sel).bounding_box()
            assert box is not None, f"Control {sel} has no bounding box"
            assert box["x"] >= 0 and box["x"] + box["width"] <= 390.5, f"{sel} outside 390px width: {box}"

        for sel in ("#btn-theme", "#btn-help"):
            hit_ok = page.evaluate(
                """(selector) => {
                    const el = document.querySelector(selector);
                    const r = el.getBoundingClientRect();
                    const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                    return top === el || el.contains(top);
                }""",
                sel,
            )
            assert hit_ok, f"elementFromPoint did not hit {sel}"

        assert console_errors == []
        assert page_errors == []
    finally:
        ctx.close()
