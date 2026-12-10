"""Reset và thử GH-02 trên AuraMart cục bộ với biến thể L-01 hoặc L-02."""

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


SAMSUNG = "PHOTO-GALAXY-S24-ULTRA"
IPHONE = "PHOTO-IPHONE-16"
SAMSUNG_NAME = "Điện thoại Samsung Galaxy S24 Ultra"
IPHONE_NAME = "Điện thoại Apple iPhone 16"


def cart_values(page):
    """Đọc số lượng hai sản phẩm theo đúng dòng; từ chối giỏ thừa hoặc thiếu dòng."""
    values = {}
    for name in (SAMSUNG_NAME, IPHONE_NAME):
        row = page.locator("article.cart-row").filter(has=page.get_by_role("link", name=name, exact=True))
        if row.count() != 1:
            raise RuntimeError(f"Không tìm thấy duy nhất dòng {name} trong giỏ.")
        values[name] = int(row.locator('input[type="number"]').input_value())
    if page.locator("article.cart-row").count() != 2:
        raise RuntimeError("Giỏ phải chỉ có hai sản phẩm thử.")
    return values


def main():
    """Đối chứng thao tác thêm vào giỏ GH-02 với các lượt chuẩn trước và sau biến thể."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--storage-state", help="Phiên tài khoản thử đã lưu trên máy")
    parser.add_argument("--variant", choices=("L-01", "L-02"), default="L-01")
    args = parser.parse_args()
    address = urlparse(args.base_url)
    if address.scheme != "http" or address.hostname not in ("127.0.0.1", "localhost"):
        parser.error("Chỉ chạy trên môi trường thử cục bộ HTTP.")
    origin = args.base_url.rstrip("/")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False, slow_mo=200)
        options = {"storage_state": args.storage_state} if args.storage_state else {}
        context = browser.new_context(**options)
        page = context.new_page()
        page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
        if not args.storage_state:
            input("Đăng nhập tài khoản thử cục bộ, rồi nhấn Enter tại terminal: ")

        results = []
        output = Path(__file__).resolve().parents[1] / "runs" / "gh02"
        output.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        evidence_dir = output / stamp
        evidence_dir.mkdir(parents=True, exist_ok=True)
        for index, variant in enumerate(("normal", args.variant, "normal"), start=1):
            reset = context.request.put(
                origin + "/api/cart?locale=vi", headers={"Origin": origin},
                data={"items": [{"sku": SAMSUNG, "quantity": 1}, {"sku": IPHONE, "quantity": 1}]},
            )
            if not reset.ok:
                raise RuntimeError(f"Không reset được giỏ: HTTP {reset.status}.")
            page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
            page.get_by_role("link", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
            before = cart_values(page)
            if before != {SAMSUNG_NAME: 1, IPHONE_NAME: 1}:
                raise RuntimeError("Giỏ chưa trở về trạng thái 1–1.")
            page.screenshot(path=str(evidence_dir / f"{index}-before.png"))

            page.goto(origin + "/vi/products/demo-galaxy-s24-ultra", wait_until="domcontentloaded")
            page.get_by_role("heading", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
            button = page.get_by_role("button", name="Thêm vào giỏ", exact=True)
            if variant == "L-01":
                def suppress_update(route):
                    """Trả lại trạng thái giỏ cũ để mô phỏng thao tác không có hiệu ứng."""
                    if route.request.method != "PUT":
                        route.continue_()
                        return
                    response = context.request.get(origin + "/api/cart?locale=vi")
                    if not response.ok:
                        raise RuntimeError(f"Không đọc được giỏ: HTTP {response.status}.")
                    route.fulfill(status=200, content_type="application/json", body=response.text())
                page.route("**/api/cart?**", suppress_update)
            if variant == "L-02":
                def update_wrong_item(route):
                    """Mô phỏng cập nhật nhầm sản phẩm khi yêu cầu khớp ca đối chứng."""
                    if route.request.method != "PUT":
                        route.continue_()
                        return
                    payload = route.request.post_data_json
                    items = payload.get("items", [])
                    if {item.get("sku"): item.get("quantity") for item in items} != {SAMSUNG: 2, IPHONE: 1}:
                        raise RuntimeError("L-02 nhận dữ liệu giỏ ngoài kịch bản.")
                    for item in items:
                        item["quantity"] = 1 if item["sku"] == SAMSUNG else 2
                    route.continue_(post_data=json.dumps(payload))
                page.route("**/api/cart?**", update_wrong_item)
            button.click(timeout=10000)
            page.get_by_text("Đã thêm", exact=False).first.wait_for(timeout=10000)
            page.screenshot(path=str(evidence_dir / f"{index}-message.png"))
            if variant == "L-01":
                page.unroute("**/api/cart?**", suppress_update)
            if variant == "L-02":
                page.unroute("**/api/cart?**", update_wrong_item)
            page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
            page.get_by_role("link", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
            after = cart_values(page)
            expected_samsung = 1 if variant != "normal" else 2
            expected_iphone = 2 if variant == "L-02" else 1
            if after != {SAMSUNG_NAME: expected_samsung, IPHONE_NAME: expected_iphone}:
                raise RuntimeError(f"Kết quả {variant} không khớp: {after}")
            page.screenshot(path=str(evidence_dir / f"{index}-after.png"))
            result = {"variant": variant, "before": before, "after": after}
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)

        path = output / f"{stamp}.json"
        path.write_text(json.dumps({"base_url": origin, "evidence_dir": str(evidence_dir), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã lưu kết quả: {path}", flush=True)
        print(f"Đã kiểm tra chuỗi chuẩn → {args.variant} → chuẩn. Cửa sổ sẽ mở để xem.", flush=True)
        try:
            input("Nhấn Enter khi muốn kết thúc: ")
        except EOFError:
            pass
        browser.close()


if __name__ == "__main__":
    main()
