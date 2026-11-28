import shutil
import time
from typing import Tuple
from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service


def _clean_text(raw_html: str) -> str:
    """Script, stil ve fazla boşlukları temizleyip düz metin üretir."""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "footer", "nav"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def scrape_with_bs4(url: str, timeout: int = 15) -> Tuple[bool, str]:
    """Statik HTML sayfalar için hızlı ve hafif veri çekme yöntemi."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        cleaned = _clean_text(response.text)
        if not cleaned:
            return False, "Sayfadan anlamlı metin çıkarılamadı (içerik JS ile yükleniyor olabilir)."
        return True, cleaned
    except requests.RequestException as exc:
        return False, f"BeautifulSoup/Requests hatası: {exc}"


def _build_chrome_options() -> Options:
    """Hem yerel ortamda hem Streamlit Cloud'da headless çalışacak ayarlar."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,800")

    chromium_path = shutil.which("chromium") or shutil.which("chromium-browser")
    if chromium_path:
        options.binary_location = chromium_path

    return options


def scrape_with_selenium(url: str, wait_seconds: int = 3) -> Tuple[bool, str]:
    """JavaScript ile dinamik yüklenen sayfalar için tarayıcı tabanlı çekme yöntemi."""
    driver = None
    try:
        options = _build_chrome_options()
        driver_path = shutil.which("chromedriver") or shutil.which("chromium-driver")

        if driver_path:
            service = Service(executable_path=driver_path)
            driver = webdriver.Chrome(service=service, options=options)
        else:
            driver = webdriver.Chrome(options=options)

        driver.set_page_load_timeout(25)
        driver.get(url)
        time.sleep(wait_seconds)

        cleaned = _clean_text(driver.page_source)
        if not cleaned:
            return False, "Selenium ile sayfa yüklendi ancak metin içeriği boş döndü."
        return True, cleaned
    except Exception as exc:
        return False, f"Selenium hatası: {exc}"
    finally:
        if driver is not None:
            driver.quit()
