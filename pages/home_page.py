from __future__ import annotations

from datetime import date
from typing import Iterable

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .base_page import BasePage


class HomePage(BasePage):
    URL = "https://www.enuygun.com/"

    COOKIE_ACCEPT_BUTTON = (By.CSS_SELECTOR, "[data-testid='CookiePolicy-acceptButton']")
    ONETRUST_ACCEPT_BUTTON = (By.ID, "onetrust-accept-btn-handler")
    ROUND_TRIP_RADIO = (By.CSS_SELECTOR, "input[data-testid='search-round-trip-input']")
    TRIP_TYPE_INPUTS = {
        "roundtrip": (By.CSS_SELECTOR, "input[data-testid='search-round-trip-input']"),
        "oneway": (By.CSS_SELECTOR, "input[data-testid='search-one-way-input']"),
        "multicity": (By.CSS_SELECTOR, "input[data-testid='search-multi-destination-input']"),
    }
    ORIGIN_INPUT = (By.CSS_SELECTOR, "input[data-testid='endesign-flight-origin-autosuggestion-input']")
    DESTINATION_INPUT = (By.CSS_SELECTOR, "input[data-testid='endesign-flight-destination-autosuggestion-input']")
    AUTOSUGGESTION_OPTION = "li[role='option'] button"
    DEPARTURE_DATE_POPOVER = (
        By.CSS_SELECTOR,
        "[data-testid='enuygun-homepage-flight-departureDate-datepicker-popover-button']",
    )
    RETURN_DATE_POPOVER = (
        By.CSS_SELECTOR,
        "[data-testid='enuygun-homepage-flight-returnDate-datepicker-popover-button']",
    )
    DATE_PICKER_ACTIVE_DAY = (By.CSS_SELECTOR, "button[data-testid='datepicker-active-day']")
    DATE_PICKER_NEXT_MONTH = (
        By.CSS_SELECTOR,
        "[data-testid='enuygun-homepage-flight-departureDate-month-forward-button']",
    )
    SEARCH_BUTTON = (By.CSS_SELECTOR, "[data-testid='enuygun-homepage-flight-submitButton']")

    def __init__(self, driver: WebDriver, timeout: int = 20) -> None:
        super().__init__(driver, timeout)
        self._wait = WebDriverWait(self.driver, timeout)

    def load(self) -> None:
        self.open(self.URL)

    def accept_cookies_if_present(self) -> None:
        try:
            button = self._wait.until(EC.element_to_be_clickable(self.COOKIE_ACCEPT_BUTTON))
            button.click()
            return
        except Exception:
            pass

        try:
            button = WebDriverWait(self.driver, 5).until(EC.element_to_be_clickable(self.ONETRUST_ACCEPT_BUTTON))
            button.click()
        except Exception:
            pass

    def select_trip_type(self, trip_type: str) -> None:
        trip_type = trip_type.lower()
        locator = self.TRIP_TYPE_INPUTS.get(trip_type)
        if not locator:
            raise ValueError(f"Unsupported trip type '{trip_type}'.")
        try:
            radio = self.wait_for_visibility(locator)
        except TimeoutException:
            return
        if not radio.is_selected():
            radio.click()

    def _select_from_autocomplete(self, container_test_id: str, query: str, match_keywords: Iterable[str]) -> None:
        input_locator = (
            By.CSS_SELECTOR,
            f"input[data-testid='{container_test_id}-input']",
        )
        input_box = self.wait_for_clickable(input_locator)
        input_box.click()
        input_box.send_keys(Keys.CONTROL, "a")
        input_box.send_keys(Keys.DELETE)
        input_box.send_keys(query)

        suggestion_locator = (
            By.CSS_SELECTOR,
            f"[data-testid='{container_test_id}'] {self.AUTOSUGGESTION_OPTION}",
        )
        self._wait.until(EC.visibility_of_any_elements_located(suggestion_locator))
        options = self.driver.find_elements(*suggestion_locator)

        lower_keywords = [keyword.lower() for keyword in match_keywords]
        chosen = None
        for option in options:
            text = option.text.lower()
            if all(keyword in text for keyword in lower_keywords):
                chosen = option
                break

        if chosen is None:
            chosen = options[0]
        chosen.click()

    def _pick_date(self, popover_locator: tuple[str, str], target_iso: str) -> None:
        self.wait_for_clickable(popover_locator).click()
        for _ in range(12):
            candidates = self.driver.find_elements(
                By.CSS_SELECTOR, f"{self.DATE_PICKER_ACTIVE_DAY[1]}[title='{target_iso}']"
            )
            if candidates:
                candidates[0].click()
                return
            self.wait_for_clickable(self.DATE_PICKER_NEXT_MONTH).click()
        raise RuntimeError(f"Unable to locate date {target_iso} in the date picker.")

    def set_departure_date(self, departure: date) -> None:
        self._pick_date(self.DEPARTURE_DATE_POPOVER, departure.isoformat())

    def set_travel_dates(self, departure: date, return_: date) -> None:
        self._pick_date(self.DEPARTURE_DATE_POPOVER, departure.isoformat())
        self._pick_date(self.RETURN_DATE_POPOVER, return_.isoformat())

    def set_origin(self, city_query: str, *keywords: str) -> None:
        self._select_from_autocomplete("endesign-flight-origin-autosuggestion", city_query, keywords or (city_query,))

    def set_destination(self, city_query: str, *keywords: str) -> None:
        self._select_from_autocomplete(
            "endesign-flight-destination-autosuggestion", city_query, keywords or (city_query,)
        )

    def submit_search(self) -> None:
        self.wait_for_clickable(self.SEARCH_BUTTON).click()

    def search_round_trip(
        self,
        origin_query: str,
        destination_query: str,
        departure_date: date,
        return_date: date,
        origin_keywords: Iterable[str] | None = None,
        destination_keywords: Iterable[str] | None = None,
    ) -> None:
        self.accept_cookies_if_present()
        self.select_trip_type("roundtrip")
        self.set_origin(origin_query, *(origin_keywords or (origin_query,)))
        self.set_destination(destination_query, *(destination_keywords or (destination_query,)))
        self.set_travel_dates(departure_date, return_date)
        self.submit_search()

    def search_one_way(
        self,
        origin_query: str,
        destination_query: str,
        departure_date: date,
        origin_keywords: Iterable[str] | None = None,
        destination_keywords: Iterable[str] | None = None,
    ) -> None:
        self.accept_cookies_if_present()
        self.set_origin(origin_query, *(origin_keywords or (origin_query,)))
        self.set_destination(destination_query, *(destination_keywords or (destination_query,)))
        self.set_departure_date(departure_date)
        self.submit_search()
