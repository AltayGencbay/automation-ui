from __future__ import annotations

from datetime import date, timedelta

import pytest
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.flights_page import FlightsPage
from pages.home_page import HomePage


def _future_date(days_ahead: int) -> date:
    return date.today() + timedelta(days=days_ahead)


@pytest.mark.parametrize(
    "departure_offset,return_offset",
    [
        (30, 37),
        (45, 52),
    ],
    ids=["30d_outbound", "45d_outbound"],
)
def test_flight_search_time_filter(driver, departure_offset: int, return_offset: int) -> None:
    departure_date = _future_date(departure_offset)
    return_date = _future_date(return_offset)

    home = HomePage(driver)
    home.load()
    home.search_round_trip(
        origin_query="İstanbul",
        destination_query="Ankara",
        departure_date=departure_date,
        return_date=return_date,
        origin_keywords=("İstanbul",),
        destination_keywords=("Ankara",),
    )

    WebDriverWait(driver, 30).until(EC.url_contains("/ucak-bileti/arama/"))

    flights_page = FlightsPage(driver)
    flights_page.wait_for_results()
    flights_page.apply_departure_time_filter("10:00", "18:00")

    assert flights_page.is_flight_list_visible(), "Flight results should be visible after applying filters."
    assert flights_page.departure_times_within(
        "10:00", "18:00"
    ), "All displayed outbound flights should depart within the selected time range."
    assert flights_page.routes_match(
        origin_codes={"IST", "ISTA", "SAW", "ISL"},
        destination_codes={"ESB"},
    ), "Displayed flights should match the Istanbul–Ankara route."


def test_price_sorting_thy(driver) -> None:
    departure_date = _future_date(30)
    return_date = _future_date(37)

    home = HomePage(driver)
    home.load()
    home.search_round_trip(
        origin_query="İstanbul",
        destination_query="Ankara",
        departure_date=departure_date,
        return_date=return_date,
        origin_keywords=("İstanbul",),
        destination_keywords=("Ankara",),
    )

    WebDriverWait(driver, 30).until(EC.url_contains("/ucak-bileti/arama/"))

    flights_page = FlightsPage(driver)
    flights_page.wait_for_results()
    flights_page.apply_departure_time_filter("10:00", "18:00")
    flights_page.filter_by_airline("TK")

    assert flights_page.is_flight_list_visible(), "Flight list should remain visible after airline filtering."
    assert flights_page.airlines_match(
        ("Türk Hava Yolları", "Turkish Airlines")
    ), "All flights should belong to Turkish Airlines."
    assert flights_page.prices_sorted_ascending(), "Flight prices should be sorted in ascending order."


def test_critical_path_booking(driver) -> None:
    origin = "İstanbul"
    destination = "Ankara"
    departure_date = _future_date(30)

    home = HomePage(driver)
    home.load()
    home.search_one_way(
        origin_query=origin,
        destination_query=destination,
        departure_date=departure_date,
        origin_keywords=(origin,),
        destination_keywords=(destination,),
    )

    WebDriverWait(driver, 30).until(EC.url_contains("/ucak-bileti/arama/"))

    flights_page = FlightsPage(driver)
    flights_page.wait_for_results()

    selected_card = flights_page.get_visible_flights()[0]
    listing_airline = selected_card.airline_name()
    listing_departure_time = selected_card.departure_time()
    listing_flight_number = selected_card.flight_number()
    listing_price = selected_card.price_value() or 0

    selected_card.select()
    flights_page.wait_for_provider_options()
    provider_extra = flights_page.choose_provider_package(0)
    passenger_page = flights_page.confirm_provider_selection()

    assert passenger_page.airline_name() == listing_airline
    assert passenger_page.flight_number() == listing_flight_number
    assert listing_departure_time in passenger_page.departure_text()
    assert origin.lower() in passenger_page.departure_text().lower()
    assert destination.lower() in passenger_page.arrival_text().lower()

    total_price = passenger_page.total_price_value()
    assert total_price > 0, "Total price should be greater than zero."
    expected_min = listing_price + provider_extra - 10
    expected_max = listing_price + provider_extra + 10
    assert expected_min <= total_price <= expected_max, "Total price should align with selected offer."
    assert passenger_page.total_price_text().strip().endswith("TL"), "Total price should display Turkish Lira currency."
