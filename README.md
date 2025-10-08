# Selenium UI Automation Framework

This repository contains a Selenium based UI automation framework built with Pytest and the Page Object Model (POM) pattern.

## Getting Started

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Run the tests (examples below use headless mode to avoid opening browser windows):
   ```bash
   pytest --browser chrome --headless
   pytest --browser firefox --headless
   ```

## Features

- Page Object Model structure (`pages/`, `tests/`, `utils/`, `reports/`).
- Browser selection via `--browser` CLI option (`chrome` / `firefox`) and optional `--headless`.
- WebDriver creation handled through `webdriver-manager` (no manual driver downloads).
- Explicit waits via `WebDriverWait` helpers (no `time.sleep` usage).
- Automatic screenshots for failed tests saved under `reports/screenshots/`.
- HTML test report generated with `pytest-html` at `reports/report.html`.

## Project Structure

```
reports/               # HTML reports and screenshots
pages/                 # Page Objects (e.g., BasePage, PythonHomePage)
tests/                 # Test suites, fixtures, and examples
utils/                 # Shared utilities (e.g., browser factory)
requirements.txt       # Python dependencies
pytest.ini             # Pytest configuration
```

Extend the framework by adding new Page Objects to `pages/` and corresponding tests under `tests/`. Reuse the explicit wait helpers in `BasePage` to keep interactions stable and reliable.
