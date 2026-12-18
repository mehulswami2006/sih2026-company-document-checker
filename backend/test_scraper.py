import sys
sys.path.insert(0, '.')
from pathlib import Path
import scraper

print("Testing Playwright import...")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://example.com")
    title = page.title()
    print(f"Playwright successfully launched Chromium! Page title: {title}")
    browser.close()

print("Testing scraper image download and static path...")
res = scraper.download_images(["https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=500"], Path("uploads"), limit=1)
print(f"Downloaded test images: {res}")
assert len(res) > 0, "Failed to download image"
assert Path(res[0]["path"]).exists(), "Downloaded file does not exist"
print("ALL PLAYWRIGHT & SCRAPER TESTS PASSED!")
