import os
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

APP_URL = os.getenv("APP_URL", "http://localhost:8081")


@pytest.fixture
def driver():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    drv = webdriver.Chrome(options=opts)
    drv.set_window_size(1280, 800)
    yield drv
    drv.quit()


def test_add_and_delete_task(driver):
    driver.get(APP_URL)
    wait = WebDriverWait(driver, 10)

    banner = wait.until(EC.presence_of_element_located((By.ID, "status-banner")))
    wait.until(lambda d: "Checking API" not in banner.text)

    task_text = "DevOps Pipeline Patch Check"
    inp = driver.find_element(By.ID, "task-input")
    inp.clear()
    inp.send_keys(task_text)
    driver.find_element(By.ID, "add-btn").click()

    item_span = wait.until(
        EC.presence_of_element_located((By.XPATH, f"//ul[@id='task-list']//li/span[text()='{task_text}']"))
    )
    assert item_span.text == task_text

    # Clean up test task via its Delete button
    li = item_span.find_element(By.XPATH, "./ancestor::li")
    li.find_element(By.XPATH, ".//button[text()='Delete']").click()
    wait.until(EC.staleness_of(item_span))