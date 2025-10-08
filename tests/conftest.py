from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Generator

import pytest

from selenium.webdriver.remote.webdriver import WebDriver

from utils.browser_factory import create_driver

try:
    from pytest_html import extras as html_extras
except ImportError:
    html_extras = None


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--browser",
        action="store",
        default="chrome",
        choices=("chrome", "firefox"),
        help="Browser to run tests against.",
    )
    parser.addoption(
        "--headless",
        action="store_true",
        default=False,
        help="Run browsers in headless mode.",
    )


@pytest.fixture
def driver(request: pytest.FixtureRequest) -> Generator[WebDriver, None, None]:
    browser = request.config.getoption("--browser")
    headless = request.config.getoption("--headless")
    driver_instance = create_driver(browser, headless=headless)
    yield driver_instance
    driver_instance.quit()


def _capture_screenshot(driver, name: str) -> Path | None:
    sanitized = name.replace("/", "_").replace("::", "_")
    screenshot_dir = Path("reports") / "screenshots"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = screenshot_dir / f"{sanitized}_{timestamp}.png"
    success = driver.save_screenshot(str(file_path))
    return file_path if success else None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    extra = getattr(report, "extra", [])

    if report.when == "call":
        driver = item.funcargs.get("driver")
        if report.failed and driver is not None:
            screenshot_path = _capture_screenshot(driver, item.nodeid)
            if screenshot_path and html_extras:
                extra.append(
                    html_extras.image(driver.get_screenshot_as_base64(), name="Screenshot", mime_type="image/png")
                )
        report.extra = extra


if html_extras:

    @pytest.hookimpl(optionalhook=True)
    def pytest_html_report_title(report):
        report.title = "UI Automation Test Report"
