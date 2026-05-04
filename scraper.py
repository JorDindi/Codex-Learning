import json
import os
import re
from dataclasses import dataclass
from typing import Any

from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


@dataclass
class ScrapedOrder:
    external_order_id: str
    source_url: str
    customer_name: str | None
    customer_email: str | None
    customer_phone: str | None
    order_status: str | None
    total_price: str | None
    currency: str | None
    shipment_details: str | None
    invoice_details: str | None
    items: list[dict[str, Any]]
    raw_payload: str


def _extract_label_value(soup: BeautifulSoup) -> dict[str, str]:
    data: dict[str, str] = {}
    for node in soup.select("div, td, th, span, p, li"):
        text = " ".join(node.get_text(" ", strip=True).split())
        if ":" in text and len(text) < 180:
            left, right = text.split(":", 1)
            key = left.strip().lower()
            val = right.strip()
            if key and val and key not in data:
                data[key] = val
    return data


def _first_text(soup: BeautifulSoup, selectors: list[str]) -> str | None:
    for sel in selectors:
        el = soup.select_one(sel)
        if el:
            txt = " ".join(el.get_text(" ", strip=True).split())
            if txt:
                return txt
    return None


def _selectors(key: str, defaults: list[str]) -> list[str]:
    env_val = os.getenv(key, "").strip()
    if not env_val:
        return defaults
    return [x.strip() for x in env_val.split(",") if x.strip()]


def _extract_items(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for row in soup.select("table tr"):
        tds = [" ".join(td.get_text(" ", strip=True).split()) for td in row.select("td")]
        if len(tds) < 2:
            continue
        joined = " | ".join(tds).lower()
        if "sku" in joined or "מקט" in joined or any(re.search(r"\b\d+\s*[xX]\b", c) for c in tds):
            items.append(
                {
                    "sku": next((c for c in tds if "sku" in c.lower() or "מקט" in c.lower()), None),
                    "name": tds[0],
                    "qty": next((c for c in tds if re.fullmatch(r"\d+", c)), None),
                    "price": next((c for c in tds if any(ch in c for ch in ["₪", "$", "€"]) or re.search(r"\d+[\.,]\d{2}", c)), None),
                }
            )
    return items[:100]


def scrape_order(order_id: str) -> ScrapedOrder:
    username = os.getenv("KONIMBO_USERNAME")
    password = os.getenv("KONIMBO_PASSWORD")
    login_url = os.getenv("KONIMBO_LOGIN_URL", "https://secure.konimbo.co.il/admin/login")
    base_url = os.getenv("KONIMBO_ORDER_BASE_URL", "https://secure.konimbo.co.il/admin/orders")
    headless = os.getenv("KONIMBO_HEADLESS", "true").lower() == "true"

    if not username or not password:
        raise ValueError("חסרים KONIMBO_USERNAME / KONIMBO_PASSWORD בקובץ .env")

    order_url = f"{base_url.rstrip('/')}/{order_id}"
    user_sel = _selectors("KONIMBO_LOGIN_USER_SELECTOR", ['input[type="text"]', 'input[name="username"]', 'input[name="email"]'])
    pass_sel = _selectors("KONIMBO_LOGIN_PASS_SELECTOR", ['input[type="password"]', 'input[name="password"]'])
    submit_sel = _selectors("KONIMBO_LOGIN_SUBMIT_SELECTOR", ['button[type="submit"]', 'input[type="submit"]'])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto(login_url, wait_until="domcontentloaded")

        filled = False
        for sel in user_sel:
            if page.locator(sel).count() > 0:
                page.fill(sel, username)
                filled = True
                break
        if not filled:
            raise ValueError("לא נמצא שדה משתמש. עדכן KONIMBO_LOGIN_USER_SELECTOR")

        filled = False
        for sel in pass_sel:
            if page.locator(sel).count() > 0:
                page.fill(sel, password)
                filled = True
                break
        if not filled:
            raise ValueError("לא נמצא שדה סיסמה. עדכן KONIMBO_LOGIN_PASS_SELECTOR")

        clicked = False
        for sel in submit_sel:
            if page.locator(sel).count() > 0:
                page.click(sel)
                clicked = True
                break
        if not clicked:
            raise ValueError("לא נמצא כפתור התחברות. עדכן KONIMBO_LOGIN_SUBMIT_SELECTOR")

        try:
            page.wait_for_url(re.compile(r"/admin"), timeout=10000)
        except PlaywrightTimeoutError:
            pass

        page.goto(order_url, wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    kv = _extract_label_value(soup)

    customer_name = _first_text(soup, [".customer-name", "[data-customer-name]"]) or kv.get("customer") or kv.get("לקוח")
    customer_email = _first_text(soup, ["a[href^='mailto:']", ".customer-email"]) or kv.get("email")
    customer_phone = _first_text(soup, ["a[href^='tel:']", ".customer-phone"]) or kv.get("phone") or kv.get("טלפון")
    order_status = _first_text(soup, [".order-status", "[data-order-status]"]) or kv.get("status") or kv.get("סטטוס")

    total_price = _first_text(soup, [".order-total", "[data-order-total]"]) or kv.get("total") or kv.get("order total") or kv.get("סהכ")
    currency = "ILS" if total_price and "₪" in total_price else None

    shipment_details = kv.get("shipment") or kv.get("shipping") or kv.get("משלוח")
    invoice_details = kv.get("invoice") or kv.get("חשבונית")
    items = _extract_items(soup)

    raw_payload = json.dumps({"kv": kv, "preview": soup.get_text(" ", strip=True)[:4000]}, ensure_ascii=False)

    return ScrapedOrder(order_id, order_url, customer_name, customer_email, customer_phone, order_status, total_price, currency, shipment_details, invoice_details, items, raw_payload)
