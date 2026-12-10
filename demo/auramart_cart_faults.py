"""Kiểm tra các lỗi L-03 đến L-05 trên AuraMart cục bộ."""

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from auramart_gh02 import IPHONE, IPHONE_NAME, SAMSUNG, SAMSUNG_NAME, cart_values


def main():
    """Kiểm biến thể giỏ hàng được chọn theo chuỗi chuẩn, lỗi, rồi chuẩn để đối chứng."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--storage-state", help="Phiên tài khoản thử cục bộ")
    parser.add_argument("--variant", required=True, choices=("L-03", "L-04", "L-05"))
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
        output = Path(__file__).resolve().parents[1] / "runs" / "cart"
        output.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        evidence_dir = output / stamp
        evidence_dir.mkdir(parents=True, exist_ok=True)
        # Hai lượt chuẩn quanh lượt lỗi cho phép kiểm tra việc phục hồi fixture.
        for index, variant in enumerate(("normal", args.variant, "normal"), start=1):
            initial_samsung = 3 if args.variant == "L-04" else 1
            reset = context.request.put(
                origin + "/api/cart?locale=vi", headers={"Origin": origin},
                data={"items": [{"sku": SAMSUNG, "quantity": initial_samsung}, {"sku": IPHONE, "quantity": 1}]},
            )
            if not reset.ok:
                raise RuntimeError(f"Không reset được giỏ: HTTP {reset.status}.")
            page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
            page.get_by_role("link", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
            before = cart_values(page)
            if before != {SAMSUNG_NAME: initial_samsung, IPHONE_NAME: 1}:
                raise RuntimeError("Giỏ chưa về trạng thái đầu.")
            page.screenshot(path=str(evidence_dir / f"{index}-before.png"))
            row = page.locator("article.cart-row").filter(has=page.get_by_role("link", name=SAMSUNG_NAME, exact=True))

            if variant != "normal":
                def inject(route):
                    """Áp biến thể giỏ hàng chỉ khi yêu cầu thử khớp với trạng thái đã lên lịch."""
                    if route.request.method != "PUT":
                        route.continue_()
                        return
                    payload = route.request.post_data_json
                    items = payload.get("items", [])
                    values = {item.get("sku"): item.get("quantity") for item in items}
                    expected = {SAMSUNG: 2, IPHONE: 1} if variant in ("L-03", "L-04") else {IPHONE: 1}
                    if values != expected:
                        raise RuntimeError("Yêu cầu giỏ không khớp kịch bản lỗi.")
                    if variant == "L-03":
                        response = context.request.get(origin + "/api/cart?locale=vi")
                        if not response.ok:
                            raise RuntimeError("Không đọc được giỏ ban đầu.")
                        route.fulfill(status=200, content_type="application/json", body=response.text())
                    else:
                        if variant == "L-04":
                            for item in items:
                                if item["sku"] == SAMSUNG:
                                    item["quantity"] = 1
                        else:
                            payload["items"] = []
                        route.continue_(post_data=json.dumps(payload))
                page.route("**/api/cart?**", inject)

            label = "Tăng số lượng" if args.variant == "L-03" else "Giảm số lượng" if args.variant == "L-04" else "Xóa"
            with page.expect_response(lambda response: "/api/cart?" in response.url and response.request.method == "PUT", timeout=10000):
                row.get_by_role("button", name=label, exact=True).click(timeout=10000)
            if variant != "normal":
                page.unroute("**/api/cart?**", inject)
            page.reload(wait_until="domcontentloaded")
            if args.variant == "L-05" and variant == "L-05":
                page.get_by_role("heading", name="Giỏ hàng đang chờ những điều hữu ích.").wait_for(timeout=20000)
                after = {}
            elif args.variant == "L-05":
                page.get_by_role("link", name=IPHONE_NAME, exact=True).wait_for(timeout=20000)
                if page.get_by_role("link", name=SAMSUNG_NAME, exact=True).count():
                    raise RuntimeError("Dòng Samsung chưa được xóa.")
                after = {IPHONE_NAME: int(page.locator("article.cart-row").locator('input[type="number"]').input_value())}
            else:
                page.get_by_role("link", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
                after = cart_values(page)
            expected_after = {
                "L-03": {SAMSUNG_NAME: 1, IPHONE_NAME: 1},
                "L-04": {SAMSUNG_NAME: 1, IPHONE_NAME: 1},
                "L-05": {},
            }[args.variant] if variant != "normal" else (
                {SAMSUNG_NAME: 2, IPHONE_NAME: 1} if args.variant in ("L-03", "L-04") else {IPHONE_NAME: 1}
            )
            if after != expected_after:
                raise RuntimeError(f"Kết quả {variant} không khớp: {after}")
            page.screenshot(path=str(evidence_dir / f"{index}-after.png"))
            result = {"variant": variant, "before": before, "after": after}
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
        path = output / f"{stamp}.json"
        path.write_text(json.dumps({"base_url": origin, "evidence_dir": str(evidence_dir), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã lưu kết quả: {path}", flush=True)
        try:
            input("Nhấn Enter khi muốn kết thúc: ")
        except EOFError:
            pass
        browser.close()


if __name__ == "__main__":
    main()
