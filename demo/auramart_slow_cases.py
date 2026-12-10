"""Kiểm tra CH-01 đến CH-03 bằng độ trễ mạng có kiểm soát trên localhost."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from auramart_gh02 import SAMSUNG, SAMSUNG_NAME
from auramart_faults_remaining import checkout_review


DELAY_SECONDS = 4


def remaining(start, limit):
    """Tính số mili giây còn lại của thời hạn chung cho các thao tác kế tiếp."""
    milliseconds = int((limit - (time.monotonic() - start)) * 1000)
    if milliseconds <= 0:
        raise TimeoutError(f"Đã vượt thời hạn chung {limit} giây")
    return milliseconds


def write_cart(context, origin, items):
    """Ghi trạng thái đầu và đối chiếu số lượng trả về trước khi chạy ca chậm."""
    response = context.request.put(origin + "/api/cart?locale=vi", headers={"Origin": origin}, data={"items": items})
    if not response.ok:
        raise RuntimeError(f"Reset giỏ thất bại: HTTP {response.status}")
    actual = {item["sku"]: item["quantity"] for item in response.json().get("items", [])}
    expected = {item["sku"]: item["quantity"] for item in items}
    if actual != expected:
        raise RuntimeError("Không xác nhận được trạng thái đầu của giỏ")


def delayed(route):
    """Giữ phản hồi đã tải trong thời gian giả lập rồi mới chuyển tiếp."""
    response = route.fetch(timeout=20000)
    time.sleep(DELAY_SECONDS)
    route.fulfill(response=response)


def run_case(context, origin, case_id, output):
    """Đo một ca phản hồi chậm trong giới hạn chung và xác minh trạng thái cuối."""
    page = context.new_page()
    page.set_default_timeout(20000)
    started = 0.0
    if case_id == "CH-01":
        write_cart(context, origin, [])
        page.goto(origin + "/vi/cart", wait_until="domcontentloaded")
        page.get_by_role("heading", name="Giỏ hàng đang chờ những điều hữu ích.").wait_for(timeout=20000)
        page.screenshot(path=str(output / "CH-01-before.png"))
        page.goto(origin + "/vi/products/demo-galaxy-s24-ultra", wait_until="domcontentloaded")
        page.get_by_role("heading", name=SAMSUNG_NAME, exact=True).wait_for()
        button = page.get_by_role("button", name="Thêm vào giỏ", exact=True)
        button.wait_for(state="visible")
        def slow_cart(route):
            """Chỉ trì hoãn yêu cầu ghi giỏ của ca, giữ nguyên các yêu cầu đọc."""
            if route.request.method == "PUT":
                delayed(route)
            else:
                route.continue_()
        page.route("**/api/cart?**", slow_cart)
        started = time.monotonic()
        button.click(timeout=remaining(started, 10))
        page.get_by_text("Đã thêm", exact=False).first.wait_for(timeout=remaining(started, 10))
        badge = page.get_by_role("link", name="Giỏ hàng", exact=True).locator("b")
        badge.wait_for(timeout=remaining(started, 10))
        if badge.inner_text(timeout=remaining(started, 10)).strip() != "1":
            raise AssertionError("Số trên biểu tượng giỏ không bằng 1")
        elapsed = time.monotonic() - started
        page.unroute("**/api/cart?**", slow_cart)
        response = context.request.get(origin + "/api/cart?locale=vi")
        items = {item["sku"]: item["quantity"] for item in response.json().get("items", [])}
        if items != {SAMSUNG: 1}:
            raise AssertionError("Giỏ sau thao tác không có đúng một Samsung")
        observation = {"cart_before": "Màn hình giỏ trống", "cart_after": items,
                       "signal": "Đã thêm", "visible_cart_badge": "1"}
    elif case_id == "CH-02":
        page.goto(origin + "/vi/products", wait_until="domcontentloaded")
        page.locator(".product-card").first.wait_for(timeout=20000)
        search = page.get_by_role("searchbox", name="Bạn đang tìm sản phẩm gì?")
        search.fill("Samsung")
        search_delayed = False
        def slow_search(route):
            """Chỉ trì hoãn truy vấn Samsung đầu tiên để đo đúng một lần chờ."""
            nonlocal search_delayed
            if "q=Samsung" in route.request.url and not search_delayed:
                search_delayed = True
                delayed(route)
            else:
                route.continue_()
        page.route("**/api/catalog?**", slow_search)
        started = time.monotonic()
        search.press("Enter", timeout=remaining(started, 20))
        page.wait_for_url("**/vi/products?q=Samsung", timeout=remaining(started, 20))
        page.locator(".product-card h3").first.wait_for(timeout=remaining(started, 20))
        first = page.locator(".product-card h3").first.inner_text(timeout=remaining(started, 20))
        elapsed = time.monotonic() - started
        if not search_delayed or "samsung" not in first.lower():
            raise AssertionError("Kết quả đầu không chứa Samsung")
        observation = {"query": "Samsung", "first_result": first, "url": page.url}
    else:
        write_cart(context, origin, [{"sku": SAMSUNG, "quantity": 1}])
        checkout_review(page, origin)
        button = page.get_by_role("button", name="Đặt hàng", exact=True)
        def slow_order(route):
            """Ghi bằng chứng trạng thái đang xử lý trong lúc trì hoãn phản hồi đặt hàng."""
            if route.request.method == "POST":
                response = route.fetch(timeout=20000)
                page.evaluate("""() => {
                    const screen = document.createElement('div');
                    screen.dataset.researchWait = 'true';
                    screen.setAttribute('role', 'status');
                    screen.textContent = 'Đang xử lý đơn hàng…';
                    Object.assign(screen.style, {position:'fixed', inset:'0', zIndex:'2147483647',
                        background:'white', display:'grid', placeItems:'center', fontSize:'28px'});
                    document.body.append(screen);
                }""")
                page.screenshot(path=str(output / "CH-03-wait.png"))
                time.sleep(DELAY_SECONDS)
                route.fulfill(response=response)
            else:
                route.continue_()
        page.route("**/api/orders", slow_order)
        started = time.monotonic()
        with page.expect_response(lambda r: r.url.endswith("/api/orders") and r.request.method == "POST", timeout=remaining(started, 20)) as order_response:
            button.click(timeout=remaining(started, 20))
        response = order_response.value
        if not response.ok:
            raise RuntimeError(f"Tạo đơn thử thất bại: HTTP {response.status}")
        order_id = response.json()["id"]
        page.wait_for_url("**/vi/orders/*", timeout=remaining(started, 20))
        page.get_by_role("heading", name="Chi tiết đơn hàng").wait_for(timeout=remaining(started, 20))
        elapsed = time.monotonic() - started
        page.locator('[data-research-wait="true"]').evaluate_all("nodes => nodes.forEach(node => node.remove())")
        observation = {"url": page.url, "order_id": order_id, "intermediate": "Đang xử lý đơn hàng…"}
    limit = 10 if case_id == "CH-01" else 20
    if elapsed < DELAY_SECONDS or elapsed > limit:
        raise AssertionError(f"Thời gian {elapsed:.3f}s ngoài khoảng kiểm tra")
    page.screenshot(path=str(output / f"{case_id}.png"))
    if case_id == "CH-03":
        cancelled = context.request.post(origin + f"/api/orders/{order_id}/cancel", headers={"Origin": origin})
        if not cancelled.ok:
            raise RuntimeError(f"Hủy đơn thử thất bại: HTTP {cancelled.status}")
        observation["test_order_cancelled"] = True
    page.close()
    return {"case_id": case_id, "verdict": "PASS", "delay_seconds": DELAY_SECONDS,
            "elapsed_seconds": round(elapsed, 3), "deadline_seconds": limit, "observation": observation}


def main():
    """Tạo context cho các ca chậm đã chọn và ghi báo cáo xác minh cục bộ."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--storage-state", required=True)
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    url = urlparse(args.base_url)
    if url.scheme != "http" or url.hostname not in ("localhost", "127.0.0.1"):
        parser.error("Chỉ chạy trên môi trường thử cục bộ HTTP")
    origin = args.base_url.rstrip("/")
    output = Path(__file__).resolve().parents[1] / "runs" / "slow" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(storage_state=args.storage_state)
        results = []
        for case_id in ("CH-01", "CH-02", "CH-03"):
            result = run_case(context, origin, case_id, output)
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            (output / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        browser.close()
    print(f"Bằng chứng: {output}", flush=True)


if __name__ == "__main__":
    main()
