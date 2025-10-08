from __future__ import annotations

import pytest

from pages.python_home_page import PythonHomePage


@pytest.mark.smoke
def test_python_homepage_navigation_includes_downloads(driver):
    page = PythonHomePage(driver)
    page.load()
    navigation_texts = [item.text.strip() for item in page.get_navigation_items()]

    assert "Downloads" in navigation_texts, "Downloads link should be visible in the navigation bar."


def test_python_search_returns_results(driver):
    page = PythonHomePage(driver)
    page.load()
    page.search("Selenium")

    results = page.get_search_results()
    assert results, "Search should return at least one result."
    assert any("selenium" in result.lower() for result in results), "Search results should mention Selenium."
