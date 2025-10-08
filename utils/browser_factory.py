"""Browser factory utilities for Selenium WebDriver instances."""

from __future__ import annotations

from typing import Literal

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager

BrowserName = Literal["chrome", "firefox"]


def create_driver(browser: BrowserName, headless: bool = False) -> webdriver.Remote:
    """Create a configured WebDriver instance for the requested browser."""
    browser = browser.lower()

    if browser == "chrome":
        options = ChromeOptions()
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-extensions")
        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--disable-gpu")
        else:
            options.add_argument("--start-maximized")
        service = ChromeService(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)

    if browser == "firefox":
        options = FirefoxOptions()
        options.headless = headless
        service = FirefoxService(GeckoDriverManager().install())
        driver = webdriver.Firefox(service=service, options=options)
        if not headless:
            driver.maximize_window()
        else:
            driver.set_window_size(1920, 1080)
        return driver

    raise WebDriverException(f"Unsupported browser '{browser}'. Valid options are 'chrome' and 'firefox'.")
