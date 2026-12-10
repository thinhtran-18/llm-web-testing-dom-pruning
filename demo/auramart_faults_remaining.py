"""Mô phỏng các lỗi giao diện có kiểm soát trên AuraMart thử cục bộ."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Error, TimeoutError, sync_playwright

from auramart_gh02 import IPHONE, IPHONE_NAME, SAMSUNG, SAMSUNG_NAME


FAULTS = [f"L-{number:02d}" for number in range(6, 16)]


def reset_cart(context, origin, samsung=1, iphone=1):
    """Ghi hai sản phẩm thử với số lượng đã chỉ định vào giỏ cục bộ."""
    items = [{"sku": SAMSUNG, "quantity": samsung}, {"sku": IPHONE, "quantity": iphone}]
    response = context.request.put(origin + "/api/cart?locale=vi", headers={"Origin": origin}, data={"items": items})
    if not response.ok:
        raise RuntimeError(f"Reset giỏ thất bại: HTTP {response.status}")


def open_cart(page, origin):
    """Mở giỏ và chờ đủ hai dòng sản phẩm thử trước khi quan sát."""
    page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
    page.get_by_role("link", name=SAMSUNG_NAME, exact=True).wait_for(timeout=20000)
    page.get_by_role("link", name=IPHONE_NAME, exact=True).wait_for(timeout=20000)


def amount(text):
    """Đọc số tiền nguyên từ chuỗi hiển thị có dấu phân cách hoặc ký hiệu tiền."""
    return int("".join(c for c in text if c.isdigit()))


def checkout_review(page, origin, fault=None):
    """Điền địa chỉ thử và chờ màn hình xem lại hoặc đích sai của ca L-11."""
    page.goto(origin + "/vi/checkout", wait_until="domcontentloaded")
    page.locator('[autocomplete="shipping name"]').fill("Khach thu nghiem")
    page.locator('[autocomplete="shipping tel"]').fill("0901234567")
    page.locator('[autocomplete="shipping street-address"]').fill("12 Duong thu nghiem Ha Noi")
    page.get_by_role("button", name="Kiểm tra đơn hàng", exact=True).wait_for(state="visible", timeout=20000)
    # Ca L-11 chủ động thay đổi điểm đến trong fixture cục bộ.
    if fault == "L-11":
        page.locator("form").filter(has=page.locator('[autocomplete="shipping name"]')).evaluate("""form => form.addEventListener('submit', event => {
            event.preventDefault(); event.stopImmediatePropagation(); location.assign('/vi/cart');
        }, true)""")
    page.get_by_role("button", name="Kiểm tra đơn hàng", exact=True).click()
    if fault == "L-11":
        page.wait_for_url("**/vi/cart", timeout=20000)
    else:
        page.locator(".order-items").wait_for(timeout=20000)


def run_variant(page, context, origin, fault, inject):
    """Chạy thao tác nghiệp vụ và thu các tín hiệu cần xác minh cho một biến thể."""
    if fault == "L-09":
        login_file = Path(os.environ.get("TEMP", ".")) / "auramart-research-login.json"
        credentials = json.loads(login_file.read_text(encoding="utf-8"))
        page.goto(origin + "/vi/sign-in", wait_until="domcontentloaded")
        page.wait_for_function("""() => {
            const form = document.querySelector('input[name=email]')?.form;
            return form && Object.keys(form).some(key => key.startsWith('__reactProps'));
        }""", timeout=20000)
        page.locator('input[name="email"]').locator("xpath=ancestor::form").evaluate(
            "form => form.addEventListener('submit', event => event.preventDefault(), true)"
        )
        page.locator('input[name="email"]').fill(credentials["email"])
        page.locator('input[name="password"]').fill(credentials["password"])
        if inject:
            page.evaluate("""() => {
                for (const method of ['pushState', 'replaceState']) {
                    const original = history[method].bind(history);
                    history[method] = function(state, title, url) {
                        if (String(url).includes('/vi/account')) {
                            setTimeout(() => location.assign('/vi/cart'), 0);
                            return;
                        }
                        return original(state, title, url);
                    };
                }
            }""")
        page.get_by_role("button", name="Đăng nhập", exact=True).click()
        expected_path = "/vi/cart" if inject else "/vi/account"
        page.wait_for_url("**" + expected_path, timeout=20000)
        return {"destination": expected_path, "url": page.url}

    if fault == "L-06":
        reset_cart(context, origin)
        open_cart(page, origin)
        row = page.locator("article.cart-row").filter(has=page.get_by_role("link", name=SAMSUNG_NAME, exact=True))
        previous = row.locator(".cart-item-end .price").inner_text()
        if inject:
            row.evaluate("""row => {
                const price = row.querySelector('.cart-item-end .price').textContent;
                const observer = new MutationObserver(() => {
                    const total = row.querySelector('.cart-item-end .price');
                    if (row.querySelector('input[type=number]')?.value === '2' && total && total.textContent !== price) total.textContent = price;
                });
                observer.observe(row, {childList:true, subtree:true, characterData:true, attributes:true});
            }""")
        row.get_by_role("button", name="Tăng số lượng").click()
        page.wait_for_function("""() => [...document.querySelectorAll('article.cart-row')].some(row =>
          row.textContent.includes('Samsung Galaxy S24 Ultra') && row.querySelector('input[type=number]')?.value === '2')""", timeout=10000)
        current = row.locator(".cart-item-end .price").inner_text()
        if inject != (amount(current) == amount(previous)):
            raise AssertionError(f"Thành tiền trước={previous}, sau={current}")
        return {"quantity": 2, "line_before": previous, "line_after": current}

    if fault == "L-07":
        reset_cart(context, origin, samsung=2)
        checkout_review(page, origin)
        summary = page.locator("aside.summary")
        total = summary.locator(".summary-row.total span").last
        normal_total = amount(total.inner_text())
        if inject:
            first = amount(page.locator(".order-item").first.locator("div").last.inner_text())
            shipping = amount(summary.locator(".summary-row").nth(1).locator("span").last.inner_text())
            total.evaluate("(node, value) => { node.textContent = value.toLocaleString('vi-VN') + ' ₫'; }", first + shipping)
        actual = amount(total.inner_text())
        if inject != (actual < normal_total):
            raise AssertionError(f"Tổng chuẩn={normal_total}, hiển thị={actual}")
        return {"expected": normal_total, "displayed": actual}

    if fault == "L-08":
        page.goto(origin + "/vi/products", wait_until="domcontentloaded")
        page.locator(".product-card").first.wait_for(timeout=20000)
        if inject:
            def unfiltered(route):
                """Cung cấp dữ liệu đối chứng không áp bộ lọc cho biến thể danh mục."""
                response = context.request.get(origin + "/api/catalog?locale=vi")
                if not response.ok:
                    raise RuntimeError("Không tải được danh sách gốc")
                route.fulfill(status=200, content_type="application/json", body=response.text())
            page.route("**/api/catalog?**", unfiltered)
        page.locator('select[name="category"]').select_option("mobile")
        page.get_by_role("button", name="Áp dụng", exact=True).click()
        page.wait_for_url("**/vi/products?*category=mobile*", timeout=20000)
        page.locator(".product-card").first.wait_for(timeout=20000)
        expected_category = "Dụng cụ kỹ thuật" if inject else "Thiết bị di động"
        page.wait_for_function("""expected =>
            document.querySelector('.product-card .product-meta')?.textContent.includes(expected)
        """, arg=expected_category, timeout=20000)
        first_category = page.locator(".product-card .product-meta").first.inner_text()
        if inject == ("Thiết bị di động" in first_category):
            raise AssertionError(f"Danh mục dòng đầu không như dự kiến: {first_category}")
        return {"selected": "Thiết bị di động", "first": first_category}

    if fault == "L-10":
        page.goto(origin + "/vi/categories/mobile", wait_until="domcontentloaded")
        link = page.get_by_role("link", name=SAMSUNG_NAME, exact=True)
        link.first.wait_for(timeout=20000)
        if inject:
            link.first.evaluate("""link => link.addEventListener('click', event => {
                event.preventDefault(); event.stopImmediatePropagation(); location.assign('/vi/products/demo-iphone-16');
            }, true)""")
        link.first.click()
        name = IPHONE_NAME if inject else SAMSUNG_NAME
        path = "demo-iphone-16" if inject else "demo-galaxy-s24-ultra"
        page.wait_for_url(f"**/vi/products/{path}", timeout=20000)
        page.get_by_role("heading", name=name, exact=True).wait_for(timeout=20000)
        return {"clicked": SAMSUNG_NAME, "heading": name, "url": page.url}

    if fault == "L-11":
        reset_cart(context, origin)
        checkout_review(page, origin, fault if inject else None)
        return {"url": page.url, "review": not inject}

    if fault in ("L-12", "L-13"):
        reset_cart(context, origin)
        checkout_review(page, origin)
        button = page.get_by_role("button", name="Đặt hàng", exact=True)
        button.wait_for(state="visible", timeout=20000)
        if inject and fault == "L-12":
            page.evaluate("""() => {
                for (const method of ['pushState', 'replaceState']) {
                    const original = history[method].bind(history);
                    history[method] = function(state, title, url) {
                        if (String(url).includes('/vi/orders/')) {
                            setTimeout(() => location.assign('/vi'), 0);
                            return;
                        }
                        return original(state, title, url);
                    };
                }
            }""")
        if inject and fault == "L-13":
            def fail_order(route):
                """Mô phỏng phản hồi đặt hàng thất bại trong ca kiểm thử cục bộ."""
                route.fulfill(status=500, content_type="application/json", body='{"error":"RESEARCH_FATAL"}')
                page.evaluate("""() => {
                    document.open();
                    document.write('<!doctype html><html lang="vi"><body><main><h1>Lỗi máy chủ thử nghiệm</h1><p>Ứng dụng không thể tiếp tục đặt hàng.</p></main></body></html>');
                    document.close();
                }""")
            page.route("**/api/orders", fail_order)
        with page.expect_response(
            lambda response: response.url.endswith("/api/orders") and response.request.method == "POST",
            timeout=20000,
        ) as request_result:
            button.click(timeout=10000)
        response = request_result.value
        order_id = response.json().get("id") if response.ok else None
        if inject and fault == "L-13":
            page.get_by_role("heading", name="Lỗi máy chủ thử nghiệm").wait_for(timeout=20000)
            return {"screen": "fatal", "heading": "Lỗi máy chủ thử nghiệm"}
        expected = "**/vi" if inject else "**/vi/orders/*"
        page.wait_for_url(expected, timeout=20000)
        observed_url = page.url
        if not order_id:
            raise RuntimeError("Không xác nhận được mã đơn thử đã tạo")
        cancelled = context.request.post(origin + f"/api/orders/{order_id}/cancel", headers={"Origin": origin})
        if not cancelled.ok:
            raise RuntimeError(f"Không hủy được đơn thử để trả tồn kho: HTTP {cancelled.status}")
        return {"url": observed_url, "test_order_cancelled": True}

    if fault == "L-14":
        reset_cart(context, origin)
        page.goto(origin + "/vi/products/demo-iphone-16", wait_until="domcontentloaded")
        page.get_by_role("heading", name=IPHONE_NAME, exact=True).wait_for(timeout=20000)
        button = page.get_by_role("button", name="Thêm vào giỏ", exact=True)
        if inject:
            button.evaluate("""button => button.addEventListener('click', event => {
                event.preventDefault(); event.stopImmediatePropagation();
                document.open(); document.write('<!doctype html><html><body></body></html>'); document.close();
            }, true)""")
        button.click()
        if inject:
            page.wait_for_function("document.body && document.body.children.length === 0", timeout=10000)
            return {"screen": "blank", "interactive_elements": page.locator("button,a,input").count()}
        page.get_by_text("Đã thêm", exact=False).first.wait_for(timeout=10000)
        return {"screen": "product", "message": "Đã thêm"}

    if fault == "L-15":
        page.goto(origin + "/vi", wait_until="domcontentloaded")
        search = page.get_by_role("searchbox", name="Bạn đang tìm sản phẩm gì?")
        search.fill("Samsung")
        search.press("Enter")
        if inject:
            crashes = []
            page.on("crash", lambda _: crashes.append(True))
            try:
                page.goto("chrome://crash", timeout=10000)
            except Error:
                pass
            if not crashes:
                try:
                    page.wait_for_event("crash", timeout=5000)
                except (Error, TimeoutError):
                    pass
            if not crashes:
                raise AssertionError("Không nhận được sự kiện page.crash")
            return {"event": "page.crash", "cause": "harness_triggered_chrome_crash"}
        page.wait_for_url("**/vi/products?q=Samsung", timeout=20000)
        page.locator(".product-card").first.wait_for(timeout=20000)
        return {"url": page.url, "results_visible": True}

    raise NotImplementedError(f"{fault} chưa có kịch bản kiểm tra")


def main():
    """Chạy từng biến thể cục bộ và ghi bằng chứng cho hai lượt chuẩn bao quanh."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--storage-state", required=True)
    parser.add_argument("--fault", choices=FAULTS, required=True)
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--keep-open", action="store_true", help="Giữ cửa sổ cuối để xem sau khi chạy")
    args = parser.parse_args()
    url = urlparse(args.base_url)
    if url.scheme != "http" or url.hostname not in ("localhost", "127.0.0.1"):
        parser.error("Chỉ dùng môi trường thử cục bộ HTTP")
    origin = args.base_url.rstrip("/")
    results = []
    output = Path(__file__).resolve().parents[1] / "runs" / "faults"
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    evidence_dir = output / f"{args.fault}-{stamp}"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        for index, inject in enumerate((False, True, False)):
            context = browser.new_context(**({} if args.fault == "L-09" else {"storage_state": args.storage_state}))
            page = context.new_page()
            result = run_variant(page, context, origin, args.fault, inject)
            screenshot = None
            if not (args.fault == "L-15" and inject):
                screenshot = f"{index + 1}.png"
                page.screenshot(path=str(evidence_dir / screenshot))
            results.append({"variant": args.fault if inject else "normal", "observation": result, "screenshot": screenshot})
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
            if not args.keep_open or index < 2:
                context.close()
        path = output / f"{args.fault}-{stamp}.json"
        path.write_text(json.dumps({"base_url": origin, "method": "browser_fault_injection", "evidence_dir": str(evidence_dir), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã lưu: {path}", flush=True)
        if args.keep_open:
            try:
                input("Nhấn Enter khi muốn kết thúc: ")
            except EOFError:
                pass
        browser.close()


if __name__ == "__main__":
    main()
