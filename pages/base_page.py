from __future__ import annotations

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class BasePage:

    def __init__(self, driver: WebDriver, timeout: int = 10) -> None:
        self.driver = driver
        self.timeout = timeout

    def open(self, url: str) -> None:
        self.driver.get(url)

    def wait_for_visibility(self, locator):
        """Wait until the given locator is visible and return the element."""
        wait = WebDriverWait(self.driver, self.timeout)
        return wait.until(EC.visibility_of_element_located(locator))

    def wait_for_clickable(self, locator):
        """Wait until the given locator is clickable and return the element."""
        wait = WebDriverWait(self.driver, self.timeout)
        return wait.until(EC.element_to_be_clickable(locator))

    def wait_for_all_visible(self, locator):
        """Wait until all elements matching locator are visible and return them."""
        wait = WebDriverWait(self.driver, self.timeout)
        return wait.until(EC.visibility_of_all_elements_located(locator))
