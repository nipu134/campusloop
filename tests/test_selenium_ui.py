"""Browser test of the web UI. Skipped automatically when selenium or Chrome is missing."""
import threading

import pytest

pytestmark = pytest.mark.selenium

selenium = pytest.importorskip("selenium")

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402


@pytest.fixture
def live_server(tmp_path):
    server = make_server("127.0.0.1", 0, create_app(str(tmp_path / "ui.db")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"):
        opts.add_argument(arg)
    try:
        drv = webdriver.Chrome(options=opts)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Chrome/driver not available: {exc}")
    yield drv
    drv.quit()


def test_borrow_and_return_through_ui(live_server, driver):
    wait = WebDriverWait(driver, 10)
    driver.get(live_server)

    driver.find_element(By.ID, "user-name").send_keys("Nipu")
    driver.find_element(By.ID, "user-email").send_keys("nipu@ruet.ac.bd")
    driver.find_element(By.ID, "add-user-btn").click()
    wait.until(EC.text_to_be_present_in_element((By.ID, "msg"), "User added"))

    driver.find_element(By.ID, "eq-name").send_keys("Oscilloscope")
    driver.find_element(By.ID, "eq-category").send_keys("electronics")
    driver.find_element(By.ID, "add-eq-btn").click()
    wait.until(EC.text_to_be_present_in_element((By.ID, "msg"), "Equipment added"))
    wait.until(lambda d: len(Select(d.find_element(By.ID, "loan-equipment")).options) == 1)

    driver.find_element(By.ID, "borrow-btn").click()
    wait.until(EC.text_to_be_present_in_element((By.ID, "loans-body"), "Oscilloscope"))

    driver.find_element(By.CSS_SELECTOR, ".return-btn").click()
    wait.until(EC.text_to_be_present_in_element((By.ID, "msg"), "Returned"))
