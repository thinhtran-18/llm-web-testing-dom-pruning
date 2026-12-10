"""Chuẩn bị trạng thái đầu cho 25 ca thử trên AuraMart cục bộ."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from auramart_gh02 import IPHONE, IPHONE_NAME, SAMSUNG, SAMSUNG_NAME
from auramart_faults_remaining import checkout_review


CASES = {
    "DN-01": ("guest", "/vi/sign-in", None),
    "DN-02": ("guest", "/vi/sign-in", None),
    "DN-03": ("guest", "/vi/sign-in", None),
    "TK-01": ("user", "/vi/products", []),
    "TK-02": ("user", "/vi/products", []),
    "TK-03": ("user", "/vi/products", []),
    "TK-04": ("user", "/vi/products", []),
    "SP-01": ("user", "/vi/categories/mobile", []),
    "SP-02": ("user", "/vi/products/demo-galaxy-s24-ultra", []),
    "GH-01": ("user", "/vi/products/demo-galaxy-s24-ultra", []),
    "GH-02": ("user", "/vi/cart", [(SAMSUNG, 1), (IPHONE, 1)]),
    "GH-03": ("user", "/vi/products/demo-iphone-16", [(SAMSUNG, 1)]),
    "GH-04": ("user", "/vi/cart", [(SAMSUNG, 1), (IPHONE, 1)]),
    "GH-05": ("user", "/vi/cart", [(SAMSUNG, 3), (IPHONE, 1)]),
    "GH-06": ("user", "/vi/cart", [(SAMSUNG, 1), (IPHONE, 1)]),
    "GH-07": ("user", "/vi/cart", [(SAMSUNG, 1)]),
    "GH-08": ("user", "/vi/cart", [(SAMSUNG, 2)]),
    "TT-01": ("user", "/vi/checkout", [(SAMSUNG, 1)]),
    "TT-02": ("user", "/vi/checkout", [(SAMSUNG, 1)]),
    "TT-03": ("user", "/vi/checkout", [(SAMSUNG, 2), (IPHONE, 1)]),
    "TT-04": ("user", "/vi/checkout", [(SAMSUNG, 1)]),
    "TT-05": ("user", "/vi/cart", []),
    "CH-01": ("user", "/vi/products/demo-galaxy-s24-ultra", []),
    "CH-02": ("user", "/vi/products", []),
    "CH-03": ("user", "/vi/checkout", [(SAMSUNG, 1)]),
}


def prepare(context, page, origin, case_id):
    """Đưa trang, giỏ và biểu mẫu về trạng thái đầu của ca rồi xác nhận trên giao diện."""
    role, path, cart = CASES[case_id]
    if role == "user":
        items = [{"sku": sku, "quantity": count} for sku, count in cart]
        response = context.request.put(origin + "/api/cart?locale=vi", headers={"Origin": origin}, data={"items": items})
        if not response.ok:
            raise RuntimeError(f"Không reset được giỏ: HTTP {response.status}")
        observed = {item["sku"]: item["quantity"] for item in response.json().get("items", [])}
        if observed != dict(cart):
            raise RuntimeError(f"Trạng thái giỏ không khớp cho {case_id}")
    if case_id in ("TT-04", "CH-03"):
        checkout_review(page, origin)
    else:
        page.goto(origin + path, wait_until="domcontentloaded")
        if role == "guest":
            page.locator('input[name="email"]').wait_for(timeout=20000)
        elif path == "/vi/cart" and cart:
            for sku, _ in cart:
                name = SAMSUNG_NAME if sku == SAMSUNG else IPHONE_NAME
                page.get_by_role("link", name=name, exact=True).wait_for(timeout=20000)
                row = page.locator("article.cart-row").filter(has=page.get_by_role("link", name=name, exact=True))
                expected = dict(cart)[sku]
                value = int(row.locator('input[type="number"]').input_value())
                if value != expected:
                    raise RuntimeError(f"Giao diện giỏ không khớp cho {case_id}")
        elif path == "/vi/cart":
            page.get_by_role("heading", name="Giỏ hàng đang chờ những điều hữu ích.").wait_for(timeout=20000)
        elif path == "/vi/checkout":
            page.locator('[autocomplete="shipping street-address"]').wait_for(timeout=20000)
            if case_id == "TT-03":
                page.locator('[autocomplete="shipping name"]').fill("Khach thu nghiem")
                page.locator('[autocomplete="shipping tel"]').fill("0901234567")
                page.locator('[autocomplete="shipping street-address"]').fill("12 Duong thu nghiem Ha Noi")
            else:
                page.locator('[autocomplete="shipping name"]').clear()
                page.locator('[autocomplete="shipping tel"]').clear()
                page.locator('[autocomplete="shipping street-address"]').clear()
        elif path == "/vi/products":
            page.locator(".product-card").first.wait_for(timeout=20000)
        else:
            page.locator("h1").first.wait_for(timeout=20000)
    return {"case_id": case_id, "role": role, "url": page.url, "cart": dict(cart) if cart is not None else None,
            "checkout_state": "review" if case_id in ("TT-04", "CH-03") else "filled" if case_id == "TT-03" else "blank" if case_id in ("TT-01", "TT-02") else None}


def main():
    """Chuẩn bị mỗi ca trong context riêng và lưu ảnh trạng thái đầu hoặc lý do lỗi."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--storage-state", required=True)
    parser.add_argument("--case", choices=[*CASES, "all"], default="all")
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    url = urlparse(args.base_url)
    if url.scheme != "http" or url.hostname not in ("localhost", "127.0.0.1"):
        parser.error("Chỉ dùng môi trường thử cục bộ HTTP")
    origin = args.base_url.rstrip("/")
    output = Path(__file__).resolve().parents[1] / "runs" / "fixtures" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        for case_id in (CASES if args.case == "all" else [args.case]):
            role = CASES[case_id][0]
            # Context riêng giúp trạng thái và phiên từ ca trước không ảnh hưởng ca kế tiếp.
            context = browser.new_context(**({} if role == "guest" else {"storage_state": args.storage_state}))
            page = context.new_page()
            try:
                result = prepare(context, page, origin, case_id)
                page.screenshot(path=str(output / f"{case_id}.png"))
                result["status"] = "prepared"
            except Exception as error:
                result = {"case_id": case_id, "status": "failed", "reason": str(error).splitlines()[0]}
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            (output / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
            context.close()
        browser.close()
    print(f"Bằng chứng: {output}", flush=True)
    if any(result["status"] != "prepared" for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
