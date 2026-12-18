"""
Product-page scraper for Amazon India, Flipkart, and Blinkit.

Optimized for sub-second extraction using fast HTTP/JSON-LD/Next.js parsing first,
concurrent parallel image downloading, and a lightweight Playwright fallback.
Never treats scrape failure as fatal — callers should allow manual upload.
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

import requests

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

SUPPORTED = (
    ("amazon", ("amazon.in", "amzn.in", "amzn.to")),
    ("flipkart", ("flipkart.com",)),
    ("blinkit", ("blinkit.com", "grofers.com")),
)

# Persistent session with connection pooling for lightning-fast HTTP requests
_SESSION = requests.Session()
_SESSION.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB,en-US;q=0.9,en;q=0.8",
    "Referer": "https://www.google.com/",
})


class ScrapeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def detect_platform(url: str) -> Optional[str]:
    host = (urlparse(url).hostname or "").lower().lstrip("www.")
    for name, hosts in SUPPORTED:
        if any(host == h or host.endswith("." + h) for h in hosts):
            return name
    return None


def validate_product_url(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        raise ScrapeError("invalid_url", "Please paste a product URL.")
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = "https://" + raw
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ScrapeError("invalid_url", "That does not look like a valid http(s) URL.")
    if not detect_platform(raw):
        raise ScrapeError(
            "unsupported_site",
            "Only Amazon India, Flipkart, and Blinkit product URLs are supported.",
        )
    return raw


def _http_get(url: str, timeout: int = 12) -> bytes:
    try:
        resp = _SESSION.get(url, timeout=timeout)
        if resp.status_code == 200 and resp.content:
            return resp.content
    except Exception:
        pass

    # Fallback to standard urllib if requests encounters issues
    req = Request(url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.google.com/"})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _upgrade_image_url(url: str) -> str:
    if not url:
        return url
    if "amazon" in url and "._" in url:
        url = url.split("._")[0] + "._SL1500_.jpg"
    if "flixcart" in url or "flipkart" in url:
        url = re.sub(r"/image/\d+/\d+/", "/image/832/832/", url)
        url = re.sub(r"/rukmini-v\d+/image/\d+/\d+/", "/rukmini-v3/image/832/832/", url)
    if "grofers" in url or "blinkit" in url:
        url = re.sub(r"\?.*$", "", url)
    return url


def _abs_url(base: str, url: str) -> str:
    if not url:
        return ""
    if url.startswith("//"):
        return "https:" + url
    return urljoin(base, url)


def _flatten_ld(blocks: List[Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for block in blocks:
        if isinstance(block, list):
            out.extend(_flatten_ld(block))
        elif isinstance(block, dict):
            if block.get("@graph"):
                out.extend(_flatten_ld(block["@graph"]))
            else:
                out.append(block)
    return out


def _from_json_ld(ld_blocks: List[Any], page_url: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for block in _flatten_ld(ld_blocks):
        btype = str(block.get("@type") or "").lower()
        if btype != "product" and "product" not in btype:
            continue
        data["title"] = data.get("title") or block.get("name")
        data["description"] = data.get("description") or block.get("description")
        brand = block.get("brand")
        if isinstance(brand, dict):
            data["brand"] = data.get("brand") or brand.get("name")
        elif isinstance(brand, str):
            data["brand"] = data.get("brand") or brand
        data["category"] = data.get("category") or block.get("category")
        offers = block.get("offers") or {}
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if isinstance(offers, dict):
            data["price"] = data.get("price") or offers.get("price")
        images = block.get("image")
        if isinstance(images, str):
            images = [images]
        if isinstance(images, list):
            data.setdefault("image_urls", [])
            for img in images:
                if isinstance(img, dict):
                    img = img.get("url") or img.get("contentUrl")
                if img:
                    data["image_urls"].append(_abs_url(page_url, str(img)))
        break
    return data


def _extract_amazon_images(html: str) -> List[str]:
    urls = []
    # Match data-a-dynamic-image
    for match in re.finditer(r'data-a-dynamic-image=["\']({.*?})["\']', html):
        try:
            d = json.loads(match.group(1).replace("&quot;", '"'))
            urls.extend(d.keys())
        except Exception:
            pass
    # Match colorImages initial array
    for match in re.finditer(r'\'colorImages\':\s*{\s*\'initial\':\s*(\[.*?\])\s*}', html):
        try:
            cleaned = match.group(1).replace("'", '"')
            d = json.loads(cleaned)
            for item in d:
                if isinstance(item, dict):
                    if item.get("hiRes"):
                        urls.append(item["hiRes"])
                    elif item.get("large"):
                        urls.append(item["large"])
        except Exception:
            pass
    # Match hiRes & large direct strings
    for match in re.finditer(r'"hiRes":\s*"(https://images-na\.ssl-images-amazon\.com/images/I/[^"]+)"', html):
        urls.append(match.group(1))
    for match in re.finditer(r'"large":\s*"(https://images-na\.ssl-images-amazon\.com/images/I/[^"]+)"', html):
        urls.append(match.group(1))
    return [u for u in dict.fromkeys(urls) if "sprite" not in u and "grey-pixel" not in u]


def _extract_flipkart_images(html: str) -> List[str]:
    urls = []
    for match in re.finditer(r'"(https://rukminim\d*\.flixcart\.com/image/[^"]+)"', html):
        urls.append(match.group(1))
    for match in re.finditer(r'"(https://rukminim\d*\.flixcart\.com/blob/[^"]+)"', html):
        urls.append(match.group(1))
    return list(dict.fromkeys(urls))


def _from_next_data(html: str, page_url: str) -> Dict[str, Any]:
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
    if not match:
        return {}
    try:
        data = json.loads(match.group(1))

        def find_product(obj):
            if isinstance(obj, dict):
                if ("name" in obj or "title" in obj or "product_name" in obj) and (
                    "price" in obj or "mrp" in obj or "image_url" in obj or "images" in obj or "unit" in obj
                ):
                    return obj
                for v in obj.values():
                    found = find_product(v)
                    if found:
                        return found
            elif isinstance(obj, list):
                for item in obj:
                    found = find_product(item)
                    if found:
                        return found
            return None

        p = find_product(data.get("props", {}))
        if not p:
            return {}

        title = p.get("name") or p.get("title") or p.get("product_name")
        brand = p.get("brand") or p.get("brand_name")
        desc = p.get("description") or p.get("details") or ""
        price = p.get("price") or p.get("discounted_price")
        mrp = p.get("mrp") or p.get("normal_price")
        qty = p.get("unit") or p.get("pack_size") or p.get("weight") or ""
        images = []
        if p.get("image_url"):
            images.append(p.get("image_url"))
        if isinstance(p.get("images"), list):
            for im in p.get("images"):
                if isinstance(im, str):
                    images.append(im)
                elif isinstance(im, dict) and im.get("url"):
                    images.append(im.get("url"))
        return {
            "title": title,
            "brand": brand,
            "description": desc,
            "price": price,
            "mrp": mrp,
            "quantity": qty,
            "image_urls": [_abs_url(page_url, u) for u in images if u],
        }
    except Exception as exc:
        logger.debug("__NEXT_DATA__ parse failed: %s", exc)
        return {}


def _from_meta_tags(html: str, page_url: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    og_title = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if og_title:
        out["title"] = og_title.group(1).strip()
    og_desc = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if og_desc:
        out["description"] = og_desc.group(1).strip()
    og_img = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if og_img:
        out.setdefault("image_urls", []).append(_abs_url(page_url, og_img.group(1).strip()))
    tw_img = re.search(r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if tw_img:
        out.setdefault("image_urls", []).append(_abs_url(page_url, tw_img.group(1).strip()))
    return out


def _http_extract(url: str) -> Dict[str, Any]:
    html = _http_get(url).decode("utf-8", errors="ignore")
    ld_blocks = []
    for match in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.IGNORECASE | re.DOTALL,
    ):
        try:
            ld_blocks.append(json.loads(match.group(1)))
        except Exception:
            continue

    data = _from_json_ld(ld_blocks, url)
    next_data = _from_next_data(html, url)
    meta_data = _from_meta_tags(html, url)

    # Merge sources with highest priority on structured fields
    for src in (next_data, meta_data):
        for k, v in src.items():
            if not data.get(k) and v:
                data[k] = v
            elif k == "image_urls" and v:
                data.setdefault("image_urls", []).extend(v)

    # Extract platform-specific image galleries directly from HTML
    platform = detect_platform(url)
    if platform == "amazon":
        amz_imgs = _extract_amazon_images(html)
        if amz_imgs:
            data.setdefault("image_urls", []).extend(amz_imgs)
    elif platform == "flipkart":
        fk_imgs = _extract_flipkart_images(html)
        if fk_imgs:
            data.setdefault("image_urls", []).extend(fk_imgs)

    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        if not data.get("title"):
            el = soup.select_one("#productTitle, h1.VU-ZEz, h1._6EBuvT, h1")
            data["title"] = el.get_text(" ", strip=True) if el else (soup.title.get_text(strip=True) if soup.title else "")
        if not data.get("price"):
            el = soup.select_one(".a-price .a-offscreen, div.Nx9bqj, div._30jeq3, [class*='Price']")
            if el:
                data["price"] = el.get_text(strip=True)
        if not data.get("description"):
            el = soup.select_one("#productDescription, div._1mXcCf, [data-testid='product-details']")
            if el:
                data["description"] = el.get_text(" ", strip=True)
    except Exception:
        if not data.get("title"):
            title = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            if title:
                data["title"] = re.sub(r"\s+", " ", title.group(1)).strip()

    data["ld"] = ld_blocks
    return data


EXTRACT_JS = """
() => {
  const ld = [];
  document.querySelectorAll('script[type="application/ld+json"]').forEach(s => {
    try { ld.push(JSON.parse(s.textContent)); } catch (e) {}
  });
  const textOf = (sel) => {
    const el = document.querySelector(sel);
    return el ? el.innerText.trim() : '';
  };
  const allText = (sel) => Array.from(document.querySelectorAll(sel))
    .map(el => el.innerText.trim()).filter(Boolean);

  const amazonImgs = [];
  const landing = document.querySelector('#landingImage, #imgBlkFront, #main-image');
  if (landing) {
    const hi = landing.getAttribute('data-old-hires') || landing.getAttribute('src');
    if (hi) amazonImgs.push(hi);
    try {
      const dyn = JSON.parse(landing.getAttribute('data-a-dynamic-image') || '{}');
      Object.keys(dyn).forEach(u => amazonImgs.push(u));
    } catch (e) {}
  }
  document.querySelectorAll('#altImages img, #imageBlock img').forEach(img => {
    const u = img.getAttribute('data-old-hires') || img.src;
    if (u && !u.includes('sprite') && !u.includes('grey-pixel')) amazonImgs.push(u);
  });

  const fkImgs = [];
  document.querySelectorAll('img._396cs4, img.DByuf4, img._2r_T1I, img.q6DClP').forEach(img => {
    if (img.src) fkImgs.push(img.src);
  });

  const blinkImgs = [];
  document.querySelectorAll('img[src*="cdn"], img[alt*="product"]').forEach(img => {
    if (img.src && img.width > 80) blinkImgs.push(img.src);
  });

  return {
    title: textOf('#productTitle') || textOf('h1.VU-ZEz') || textOf('h1 span') || textOf('h1') || document.title,
    brand: textOf('#bylineInfo') || textOf('span.G6XhBx') || '',
    description: textOf('#productDescription') || textOf('#feature-bullets') || textOf('div._1mXcCf') || textOf('[data-testid="product-details"]') || '',
    bullets: allText('#feature-bullets li').concat(allText('div._2418kt li')).slice(0, 12),
    price: textOf('.a-price .a-offscreen') || textOf('#priceblock_ourprice') || textOf('#priceblock_dealprice')
      || textOf('div.Nx9bqj') || textOf('div._30jeq3') || textOf('[class*="price"]'),
    mrp: textOf('.a-price.a-text-price .a-offscreen') || textOf('div._3I9_wc') || '',
    quantity: textOf('#variation_size_name .selection') || textOf('[data-testid="product-weight"]') || '',
    category: allText('#wayfinding-breadcrumbs_feature_div a').slice(-1)[0]
      || allText('a._2whKao').slice(-1)[0] || '',
    image_urls: [...new Set([...amazonImgs, ...fkImgs, ...blinkImgs])].slice(0, 12),
    ld,
    hostname: location.hostname,
  };
}
"""


def _playwright_extract(url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(
            user_agent=USER_AGENT,
            locale="en-IN",
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        # Block media/fonts/analytics to 3x loading speed
        def _route_handler(route):
            req = route.request
            if req.resource_type in {"media", "font"} or "google-analytics" in req.url or "doubleclick" in req.url:
                route.abort()
            else:
                route.continue_()

        page.route("**/*", _route_handler)
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
        try:
            page.wait_for_timeout(800)
        except Exception:
            pass

        html_l = (page.content() or "").lower()
        if "enter the characters you see" in html_l or "api-services-support@amazon" in html_l:
            browser.close()
            raise ScrapeError("scrape_failed", "The site blocked automated access (captcha). Please upload packaging photos manually.")

        data = page.evaluate(EXTRACT_JS)
        browser.close()
        return data or {}


def _merge(extracted_data: Dict[str, Any], url: str) -> Dict[str, Any]:
    ld = _from_json_ld(extracted_data.get("ld") or [], url)
    title = (extracted_data.get("title") or ld.get("title") or "").strip()
    bullets = extracted_data.get("bullets") or []
    images = extracted_data.get("image_urls") or ld.get("image_urls") or []
    images = [_abs_url(url, _upgrade_image_url(u)) for u in images if u]
    # Prefer larger / non-icon images
    images = [u for u in dict.fromkeys(images) if "sprite" not in u and "grey-pixel" not in u][:8]

    price_raw = extracted_data.get("mrp") or extracted_data.get("price") or ld.get("price")
    mrp_num = None
    if price_raw:
        match = re.search(r"([\d,]+(?:\.\d{1,2})?)", str(price_raw).replace("₹", ""))
        if match:
            try:
                mrp_num = float(match.group(1).replace(",", ""))
            except Exception:
                mrp_num = None

    description = (extracted_data.get("description") or ld.get("description") or "").strip()
    listing_parts = []
    if title:
        listing_parts.append(f"Title: {title}")
    brand = (extracted_data.get("brand") or ld.get("brand") or "").strip()
    if brand:
        listing_parts.append(f"Brand: {brand}")
    if description:
        listing_parts.append(f"Description: {description}")
    if bullets:
        listing_parts.append("Bullet points: " + " | ".join(bullets))
    if price_raw:
        listing_parts.append(f"Listed price/MRP: {price_raw}")
    qty = (extracted_data.get("quantity") or "").strip()
    if qty:
        listing_parts.append(f"Quantity: {qty}")

    return {
        "platform": detect_platform(url),
        "url": url,
        "title": title,
        "brand": brand,
        "description": description,
        "bullet_points": bullets,
        "price": mrp_num,
        "mrp": mrp_num,
        "net_quantity_text": qty,
        "category": (extracted_data.get("category") or ld.get("category") or "").strip(),
        "image_urls": images,
        "listing_text": "\n".join(listing_parts),
    }


def download_images(image_urls: List[str], dest_dir: Path, limit: int = 6) -> List[Dict[str, str]]:
    """Download images concurrently in parallel for sub-second performance."""
    saved: List[Dict[str, str]] = []
    dest_dir.mkdir(parents=True, exist_ok=True)
    seen_urls = set()
    cleaned_urls = []

    for raw_url in image_urls:
        if len(cleaned_urls) >= limit:
            break
        url = _upgrade_image_url(raw_url)
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        cleaned_urls.append(url)

    if not cleaned_urls:
        return []

    def _fetch_single(idx: int, url: str):
        try:
            body = _http_get(url, timeout=8)
            if len(body) < 500:
                return None
            ext = ".jpg"
            if "png" in url.lower():
                ext = ".png"
            elif "webp" in url.lower():
                ext = ".webp"
            filename = f"{uuid.uuid4().hex}{ext}"
            path = dest_dir / filename
            path.write_bytes(body)
            label = "Front packaging" if idx == 0 else "Other"
            return (idx, {"filename": filename, "path": str(path), "label": label, "source": "scrape"})
        except Exception as exc:
            logger.warning("Image download failed %s: %s", url, exc)
            return None

    # Parallel download up to 6 workers concurrently
    with ThreadPoolExecutor(max_workers=min(len(cleaned_urls), 6)) as executor:
        futures = [executor.submit(_fetch_single, i, u) for i, u in enumerate(cleaned_urls)]
        results = []
        for f in as_completed(futures):
            res = f.result()
            if res:
                results.append(res)
        results.sort(key=lambda x: x[0])
        saved = [r[1] for r in results]

    return saved


def scrape_product_url(url: str, uploads_dir: Path) -> Tuple[Dict[str, Any], List[str]]:
    """
    Sub-second extraction pipeline:
    1. Ultra-fast HTTP / JSON-LD / HTML parser (~300ms)
    2. Fallback to lightweight headless Playwright only if dynamic JS rendering is needed
    3. Concurrent parallel image downloading (~200ms)
    """
    url = validate_product_url(url)
    warnings: List[str] = []
    raw: Dict[str, Any] = {}

    # Fast-Path HTTP / JSON-LD / Next.js Data Extract
    try:
        raw = _http_extract(url)
    except Exception as exc:
        logger.debug("Fast HTTP extract error: %s", exc)
        raw = {}

    has_good_data = bool(raw.get("title") and (raw.get("image_urls") or raw.get("price") or raw.get("ld")))

    # Fall back to Playwright only if Fast HTTP returned insufficient info
    if not has_good_data:
        try:
            logger.info("Fast HTTP insufficient for %s, trying Playwright fallback...", url)
            pw_raw = _playwright_extract(url)
            if pw_raw:
                for k, v in pw_raw.items():
                    if v:
                        raw[k] = v
        except Exception as exc:
            logger.warning("Playwright fallback also failed: %s", exc)

    snapshot = _merge(raw, url)
    if not snapshot.get("title") and not snapshot.get("image_urls"):
        raise ScrapeError(
            "scrape_failed",
            "No product title or images could be extracted. Continue with a manual upload.",
        )

    # Parallel image download
    images = download_images(snapshot.get("image_urls") or [], uploads_dir)
    snapshot["images"] = [
        {"filename": i["filename"], "url": f"/api/images/{i['filename']}", "label": i["label"]}
        for i in images
    ]
    snapshot["saved_images"] = images

    if not images:
        warnings.append("Product images could not be downloaded. Upload packaging photos manually.")
    if not snapshot.get("title"):
        warnings.append("Product title was not found; enter it manually.")
    return snapshot, warnings
