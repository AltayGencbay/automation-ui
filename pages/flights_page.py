from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Sequence

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .base_page import BasePage
from .passenger_info_page import PassengerInfoPage


@dataclass
class FlightCard:
    element: WebElement

    def departure_time(self) -> str:
        return self.element.find_element(By.CSS_SELECTOR, "[data-testid='departureTime']").text.strip()

    def airline_name(self) -> str:
        return self.element.find_element(By.CSS_SELECTOR, ".summary-marketing-airlines").text.strip()

    def price_value(self) -> int | None:
        price_text = self.element.find_element(By.CSS_SELECTOR, "[data-testid='flightInfoPrice']").text
        numeric = "".join(ch for ch in price_text if ch.isdigit())
        return int(numeric) if numeric else None

    def flight_number(self) -> str | None:
        flight_id = self.element.get_attribute("data-flight-id")
        if not flight_id:
            return None
        return flight_id.split(":")[0]

    def select(self) -> None:
        select_button = self.element.find_element(By.CSS_SELECTOR, "button.action-select-btn")
        select_button.click()

    def airport_codes(self) -> List[str]:
        codes = []
        for node in self.element.find_elements(
            By.CSS_SELECTOR, "[data-testid='airportSummarySteps'] .itemAirport"
        ):
            text = node.text.strip()
            if text and not text.endswith(">"):
                codes.append(text)
        return codes


class FlightsPage(BasePage):
    LOADER = (By.CSS_SELECTOR, "[data-testid='weg-loader']")
    FLIGHT_ITEMS = (By.CSS_SELECTOR, ".flight-item")
    FLIGHT_LIST_CONTAINER = (By.CSS_SELECTOR, ".flight-list-body")
    INFO_MODAL_CLOSE = (By.CSS_SELECTOR, "[data-testid='infoModalCloseButton']")

    DEPARTURE_TIME_FILTER_HEADER = (By.CSS_SELECTOR, ".ctx-filter-departure-return-time.card-header")
    DEPARTURE_SLIDER = (By.CSS_SELECTOR, "[data-testid='departureDepartureTimeSlider'] .rc-slider")
    DEPARTURE_SLIDER_HANDLES = (By.CSS_SELECTOR, "[data-testid='departureDepartureTimeSlider'] .rc-slider-handle")

    AIRLINE_FILTER_HEADER = (By.CSS_SELECTOR, ".ctx-filter-airline.card-header")
    AIRLINE_COLLAPSE = (By.CSS_SELECTOR, ".ctx-filter-airline.card-header + .collapse")
    AIRLINE_LABEL_SELECTOR = "label.filter-label"
    PROVIDER_PACKAGES = (By.CSS_SELECTOR, ".provider-package__item")
    PROVIDER_PRICE = (By.CSS_SELECTOR, "[data-testid='flightInfoPrice']")
    PROVIDER_CONTINUE_BUTTON = (By.CSS_SELECTOR, "button.provider-select-btn")

    def __init__(self, driver, timeout: int = 20) -> None:
        super().__init__(driver, timeout)
        self._wait = WebDriverWait(driver, timeout)

    def wait_for_results(self) -> None:
        try:
            self._wait.until(EC.invisibility_of_element_located(self.LOADER))
        except Exception:
            pass
        self._wait.until(EC.presence_of_element_located(self.FLIGHT_LIST_CONTAINER))
        self._wait.until(EC.presence_of_all_elements_located(self.FLIGHT_ITEMS))
        self._close_info_modal_if_present()

    def _close_info_modal_if_present(self) -> None:
        try:
            close_button = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable(self.INFO_MODAL_CLOSE)
            )
            close_button.send_keys(Keys.ENTER)
        except Exception:
            pass

    def is_flight_list_visible(self) -> bool:
        try:
            container = self.wait_for_visibility(self.FLIGHT_LIST_CONTAINER)
        except Exception:
            return False
        return container.is_displayed()

    def get_visible_flights(self) -> List[FlightCard]:
        elements = self.driver.find_elements(*self.FLIGHT_ITEMS)
        visible: List[FlightCard] = []
        for el in elements:
            try:
                if el.is_displayed():
                    visible.append(FlightCard(el))
            except StaleElementReferenceException:
                return []
        return visible

    @staticmethod
    def _time_str_to_minutes(value: str) -> int:
        dt = datetime.strptime(value, "%H:%M")
        return dt.hour * 60 + dt.minute

    def apply_departure_time_filter(self, start: str, end: str) -> None:
        self._wait.until(EC.element_to_be_clickable(self.DEPARTURE_TIME_FILTER_HEADER)).click()
        slider = self._wait.until(EC.visibility_of_element_located(self.DEPARTURE_SLIDER))
        handles = slider.find_elements(*self.DEPARTURE_SLIDER_HANDLES)

        if len(handles) < 2:
            raise RuntimeError("Unable to locate both slider handles for the time filter.")

        slider_rect = slider.rect
        slider_left = slider_rect["x"]
        slider_width = slider_rect["width"]

        def drag_handle(handle: WebElement, target_minutes: int) -> None:
            target_ratio = target_minutes / 1439
            target_x = slider_left + slider_width * target_ratio
            handle_rect = handle.rect
            current_x = handle_rect["x"] + handle_rect["width"] / 2
            offset = target_x - current_x
            ActionChains(self.driver).move_to_element(handle).click_and_hold(handle).move_by_offset(offset, 0).release().perform()

        drag_handle(handles[0], self._time_str_to_minutes(start))
        drag_handle(handles[1], self._time_str_to_minutes(end))

        self._wait.until(EC.invisibility_of_element_located(self.LOADER))
        self._close_info_modal_if_present()
        try:
            WebDriverWait(self.driver, self.timeout * 3).until(
                lambda _: self.departure_times_within(start, end)
            )
        except Exception:
            drag_handle(handles[0], self._time_str_to_minutes(start))
            drag_handle(handles[1], self._time_str_to_minutes(end))
            self._wait.until(EC.invisibility_of_element_located(self.LOADER))
            WebDriverWait(self.driver, self.timeout * 2).until(
                lambda _: self.departure_times_within(start, end)
            )

    def filter_by_airline(self, code: str) -> None:
        self._wait.until(EC.element_to_be_clickable(self.AIRLINE_FILTER_HEADER)).click()
        collapse = self._wait.until(EC.visibility_of_element_located(self.AIRLINE_COLLAPSE))

        options: list[tuple[str, bool]] = []
        for label in collapse.find_elements(By.CSS_SELECTOR, self.AIRLINE_LABEL_SELECTOR):
            input_elem = label.find_element(By.TAG_NAME, "input")
            options.append((input_elem.get_attribute("value"), input_elem.is_selected()))

        target_found = any(value == code for value, _ in options)
        if not target_found:
            raise RuntimeError(f"Airline code '{code}' not found in filters.")

        for value, selected in options:
            label_selector = f"label[for='{value}airlines']"
            try:
                label = collapse.find_element(By.CSS_SELECTOR, label_selector)
            except StaleElementReferenceException:
                collapse = self._wait.until(EC.visibility_of_element_located(self.AIRLINE_COLLAPSE))
                label = collapse.find_element(By.CSS_SELECTOR, label_selector)

            input_elem = label.find_element(By.TAG_NAME, "input")
            should_select = value == code
            if should_select and not selected:
                label.click()
                self._wait.until(EC.invisibility_of_element_located(self.LOADER))
            if not should_select and selected:
                label.click()
                self._wait.until(EC.invisibility_of_element_located(self.LOADER))

        self._close_info_modal_if_present()

    def departure_times_within(self, start: str, end: str) -> bool:
        start_minutes = self._time_str_to_minutes(start)
        end_minutes = self._time_str_to_minutes(end)
        flights = self.get_visible_flights()
        if not flights:
            return False

        for card in flights:
            try:
                minutes = self._time_str_to_minutes(card.departure_time())
            except StaleElementReferenceException:
                return False
            if not (start_minutes <= minutes <= end_minutes):
                return False
        return True

    def routes_match(self, origin_codes: Iterable[str], destination_codes: Iterable[str]) -> bool:
        expected_origins = {code.upper() for code in origin_codes}
        expected_destinations = {code.upper() for code in destination_codes}

        for card in self.get_visible_flights():
            codes = card.airport_codes()
            if len(codes) < 2:
                return False
            if codes[0].upper() not in expected_origins:
                return False
            if codes[-1].upper() not in expected_destinations:
                return False
        return True

    def airlines_match(self, acceptable_names: Sequence[str]) -> bool:
        expected = {name.lower() for name in acceptable_names}
        flights = self.get_visible_flights()
        if not flights:
            return False
        for card in flights:
            if card.airline_name().lower() not in expected:
                return False
        return True

    def prices_sorted_ascending(self) -> bool:
        prices = [card.price_value() for card in self.get_visible_flights()]
        prices = [price for price in prices if price is not None]
        if len(prices) < 2:
            return True
        return prices == sorted(prices)

    def select_flight(self, index: int = 0) -> FlightCard:
        cards = self.get_visible_flights()
        if not cards:
            raise RuntimeError("No flights available to select.")
        card = cards[index]
        card.select()
        return card

    def wait_for_provider_options(self) -> None:
        self._wait.until(EC.presence_of_all_elements_located(self.PROVIDER_PACKAGES))

    def choose_provider_package(self, package_index: int = 0) -> float:
        packages = self.driver.find_elements(*self.PROVIDER_PACKAGES)
        if not packages:
            raise RuntimeError("No provider packages available for the selected flight.")
        package = packages[package_index]
        package.click()
        price_elem = package.find_element(*self.PROVIDER_PRICE)
        price_raw = price_elem.get_attribute("data-price") or "0"
        try:
            return float(price_raw)
        except ValueError:
            return 0.0

    def confirm_provider_selection(self) -> PassengerInfoPage:
        self._wait.until(EC.element_to_be_clickable(self.PROVIDER_CONTINUE_BUTTON)).click()
        passenger_page = PassengerInfoPage(self.driver, max(self.timeout, 60))
        passenger_page.wait_until_loaded()
        return passenger_page
