import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By

BASE = "http://localhost:5050"

@pytest.fixture(scope="module")
def browser():
    driver = webdriver.Chrome()
    driver.implicitly_wait(5)
    driver.maximize_window()
    yield driver
    driver.quit()


@pytest.mark.parametrize("page,word", [
    ("/households", "household"),
    ("/meters", "meter"),
    ("/readings", "reading"),
    ("/tariffs", "tariff"),
    ("/bills", "bill"),
    ("/reports", "report")
])
def test_navigation(browser, page, word):
    browser.get(BASE + "/")
    browser.find_element(
        By.CSS_SELECTOR,
        f'nav a[href="{page}"]'
    ).click()

    assert browser.current_url == BASE + page
    assert word in browser.find_element(
        By.TAG_NAME, "h1"
    ).text.lower()


def test_export_buttons(browser):
    browser.get(BASE + "/reports")
    buttons = browser.find_elements(
        By.CLASS_NAME, "export-link"
    )
    assert len(buttons) == 12


def test_monitoring(browser):
    browser.get(BASE + "/monitoring")
    assert "Connected" in browser.find_element(
        By.CLASS_NAME, "cards"
    ).text


def test_refresh(browser):
    browser.get(BASE + "/monitoring")
    browser.find_element(
        By.CLASS_NAME, "refresh-btn"
    ).click()
    assert "System monitoring" in browser.page_source


def test_return_dashboard(browser):
    browser.get(BASE + "/monitoring")
    browser.find_element(
        By.CSS_SELECTOR, 'nav a[href="/"]'
    ).click()
    assert browser.current_url == BASE + "/"
    assert "GridWatch" in browser.title
