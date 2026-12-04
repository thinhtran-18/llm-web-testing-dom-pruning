"""Chạy thử thủ công có hỗ trợ Playwright cho ca GH-02 trên AuraMart."""

import json
from pathlib import Path
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright
from test_oracle import TestOracle

BASE_URL = "https://aura-mart-seven.vercel.app"
SAMSUNG = "Điện thoại Samsung Galaxy S24 Ultra"
IPHONE = "Điện thoại Apple iPhone 16"
SAMSUNG_KEY = "cart_item_quantity_samsung_s24_ultra"
IPHONE_KEY = "cart_item_quantity_iphone_16"


def cart_snapshot(page):
    result = {}
    rows = page.locator("article.cart-row")
    if rows.count() != 2:
        raise ValueError("Giỏ cần đúng hai dòng sản phẩm trước khi kiểm tra.")
    for name, key in ((SAMSUNG, SAMSUNG_KEY), (IPHONE, IPHONE_KEY)):
        row = rows.filter(has=page.get_by_role("link", name=name, exact=True))
        if row.count() != 1:
            raise ValueError(f"Không tìm thấy duy nhất dòng {name}.")
        value = row.locator('input[type="number"]').input_value(timeout=10000)
        result[key] = {"present": True, "value": value}
    return result


def main():
    case_path = Path(__file__).parent / "datasets/cases/gh-02-auramart.json"
    case = json.loads(case_path.read_text(encoding="utf-8-sig"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()
        oracle = TestOracle(page)
        oracle.attach_event_listeners()
        try:
            page.goto(BASE_URL + "/vi/cart", wait_until="domcontentloaded")
            print("Đăng nhập trong cửa sổ Chromium vừa mở, đưa giỏ về Samsung 1 và iPhone 1.")
            input("Khi giỏ hiển thị đúng hai sản phẩm, quay lại terminal và nhấn Enter: ")
            page.goto(BASE_URL + "/vi/cart", wait_until="domcontentloaded")
            page.get_by_role("link", name=SAMSUNG, exact=True).wait_for(timeout=20000)
            before = cart_snapshot(page)
            if any(item["value"] != "1" for item in before.values()):
                raise ValueError("Trạng thái đầu chưa đúng. Mỗi sản phẩm cần số lượng 1.")
            print("Trước thao tác: Samsung = 1, iPhone = 1")

            page.goto(BASE_URL + "/vi/products/demo-galaxy-s24-ultra", wait_until="domcontentloaded")
            page.get_by_role("heading", name=SAMSUNG, exact=True).wait_for(timeout=20000)
            quantity = page.locator('.quantity-control input[type="number"]')
            if quantity.count() != 1 or quantity.input_value() != "1":
                raise ValueError("Số lượng chọn tại trang sản phẩm cần là 1.")
            page.get_by_role("button", name="Thêm vào giỏ", exact=True).click(timeout=10000)
            page.get_by_text("Đã thêm", exact=False).first.wait_for(timeout=10000)
            page.goto(BASE_URL + "/vi/cart", wait_until="domcontentloaded")
            page.get_by_role("link", name=SAMSUNG, exact=True).wait_for(timeout=20000)
            try:
                page.locator("article.cart-row").filter(
                    has=page.get_by_role("link", name=SAMSUNG, exact=True)
                ).locator('input[type="number"]').wait_for(state="visible", timeout=10000)
                page.wait_for_function(
                    """() => [...document.querySelectorAll('article.cart-row')].some(
                        row => row.textContent.includes('Điện thoại Samsung Galaxy S24 Ultra') &&
                        row.querySelector('input[type=number]')?.value === '2')""",
                    timeout=10000,
                )
            except PlaywrightTimeoutError:
                pass
            after = cart_snapshot(page)
            result = oracle.evaluate_conditions(case["steps"][0]["conditions"], before=before, after=after, action_ok=True)
            print(f"Sau thao tác: Samsung = {after[SAMSUNG_KEY]['value']}, iPhone = {after[IPHONE_KEY]['value']}")
            print(f"Kết luận GH-02: {result}")
            print("Dấu vết:", oracle.get_traces())
        except (PlaywrightTimeoutError, ValueError) as error:
            print(f"Chưa kết luận được: {error}")
        finally:
            input("Nhấn Enter để kết thúc chương trình và đóng cửa sổ kiểm thử! ")
            browser.close()


if __name__ == "__main__":
    main()
