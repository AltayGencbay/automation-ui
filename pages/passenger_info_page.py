from __future__ import annotations

from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .base_page import BasePage


class PassengerInfoPage(BasePage):
    TOTAL_PRICE = (By.ID, "priceInfoGrandTotal")
    FLIGHT_CARD = (By.CSS_SELECTOR, ".flight-item")
    DEPARTURE_SECTION = (By.CSS_SELECTOR, ".flight-item .departure")
    ARRIVAL_SECTION = (By.CSS_SELECTOR, ".flight-item .arrive")

    def __init__(self, driver, timeout: int = 20) -> None:
        super().__init__(driver, timeout)
        self._wait = WebDriverWait(driver, timeout)

    def wait_until_loaded(self) -> None:
        self._wait.until(EC.presence_of_element_located(self.TOTAL_PRICE))
        self._wait.until(EC.presence_of_element_located(self.FLIGHT_CARD))

    def _flight_card(self) -> WebElement:
        def _resolve(driver):
            cards = driver.find_elements(*self.FLIGHT_CARD)
            for card in cards:
                if card.get_attribute("data-testid"):
                    return card
                if card.text.strip():
                    return card
            return None

        card = self._wait.until(_resolve)
        return card

    def total_price_value(self) -> float:
        elem = self.wait_for_visibility(self.TOTAL_PRICE)
        raw = elem.get_attribute("data-price") or "0"
        try:
            return float(raw)
        except ValueError:
            return 0.0

    def total_price_text(self) -> str:
        elem = self.wait_for_visibility(self.TOTAL_PRICE)
        return elem.text.strip()

    def airline_name(self) -> str:
        card = self._flight_card()
        candidates = card.find_elements(By.CSS_SELECTOR, "[data-testid='departureAirlineName']")
        if not candidates:
            candidates = card.find_elements(By.CSS_SELECTOR, ".airline-name span")
        if not candidates:
            return ""
        return candidates[0].text.strip()

    def flight_number(self) -> Optional[str]:
        card = self._flight_card()
        number_elem = card.find_elements(By.CSS_SELECTOR, "[data-testid='flightNumber']")
        if number_elem:
            number_attr = number_elem[0].get_attribute("data-flight-number")
            if number_attr:
                return number_attr.strip()
            text = number_elem[0].text.strip()
            if text:
                return text
        info_blocks = card.find_elements(By.CSS_SELECTOR, ".ticket-info")
        for block in reversed(info_blocks):
            text = block.text.strip()
            if text and any(ch.isdigit() for ch in text):
                return text
        return None

    def departure_text(self) -> str:
        card = self._flight_card()
        elem = card.find_elements(By.CSS_SELECTOR, "[data-testid='departureTime']")
        if elem:
            return elem[0].text.strip()
        return card.find_element(By.CSS_SELECTOR, ".departure").text.strip()

    def arrival_text(self) -> str:
        card = self._flight_card()
        elem = card.find_elements(By.CSS_SELECTOR, "[data-testid='arrivalTime']")
        if elem:
            return elem[0].text.strip()
        return card.find_element(By.CSS_SELECTOR, ".arrive").text.strip()
