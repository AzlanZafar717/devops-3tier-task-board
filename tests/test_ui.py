import os
import re
import tempfile
import shutil
from urllib.parse import urlparse
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

APP_URL = os.getenv("APP_URL", "http://localhost:8081")


def _resolve_target_url(raw_url: str) -> tuple[str, str | None]:
    parsed = urlparse(raw_url)
    host = parsed.hostname
    if host and re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", host):
        alias = "taskboard.local"
        port = f":{parsed.port}" if parsed.port else ""
        netloc = f"{alias}{port}"
        resolved = parsed._replace(netloc=netloc).geturl()
        return resolved, f"MAP {alias} {host}"
    return raw_url, None


@pytest.fixture
def driver():
    _, resolver_rule = _resolve_target_url(APP_URL)
    profile_dir = tempfile.mkdtemp(prefix="chrome-ui-")

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(f"--user-data-dir={profile_dir}")
    if resolver_rule:
        opts.add_argument(f"--host-resolver-rules={resolver_rule}")

    drv = webdriver.Chrome(options=opts)
    drv.set_window_size(1280, 800)
    try:
        yield drv
    finally:
        drv.quit()
        shutil.rmtree(profile_dir, ignore_errors=True)


def test_add_and_delete_task(driver):
    target_url, _ = _resolve_target_url(APP_URL)
    driver.get(target_url)
    wait = WebDriverWait(driver, 15)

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

    li = item_span.find_element(By.XPATH, "./ancestor::li")
    li.find_element(By.XPATH, ".//button[text()='Delete']").click()
    wait.until(EC.staleness_of(item_span))
