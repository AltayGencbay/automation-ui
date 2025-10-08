from __future__ import annotations

from typing import List
from urllib.parse import quote_plus

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .base_page import BasePage


class PythonHomePage(BasePage):
    URL = "https://www.python.org/"
    SEARCH_FIELD = (By.ID, "id-search-field")
    SEARCH_BUTTON = (By.ID, "submit")
    NAV_MENU_ITEMS = (By.CSS_SELECTOR, "#mainnav ul.navigation.menu > li > a")
    SEARCH_RESULTS = (By.CSS_SELECTOR, ".list-recent-events.menu li h3")

    def load(self) -> None:
        self.open(self.URL)

    def search(self, keyword: str) -> None:
        search_box = self.wait_for_visibility(self.SEARCH_FIELD)
        search_box.clear()
        search_box.send_keys(keyword + Keys.ENTER)
        try:
            self.wait_for_clickable(self.SEARCH_BUTTON).click()
        except Exception:
            pass
        search_url = f"{self.URL}search/?q={quote_plus(keyword)}"
        self.driver.get(search_url)
        WebDriverWait(self.driver, self.timeout).until(EC.url_contains("/search/"))
        try:
            WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_all_elements_located(self.SEARCH_RESULTS)
            )
        except Exception:
            pass

    def get_search_results(self) -> List[str]:
        try:
            elements = self.wait_for_all_visible(self.SEARCH_RESULTS)
        except Exception:
            return []
        return [element.text.strip() for element in elements]

    def get_navigation_items(self) -> List[WebElement]:
        return self.wait_for_all_visible(self.NAV_MENU_ITEMS)

    def get_title(self) -> str:
        return self.driver.title
