"""Kiểm thử fixture và các móc gây lỗi AuraMart trên Chromium ngoại tuyến."""

import json
import unittest
from unittest.mock import Mock

from playwright.sync_api import sync_playwright

from demo.agent_auramart import install_fault, prepare_case
from demo.auramart_gh02 import IPHONE, SAMSUNG


ORIGIN = "http://127.0.0.1:3338"
CART_API = ORIGIN + "/api/cart?locale=vi"
PRODUCT_PATH = "/vi/products/demo-galaxy-s24-ultra"


def items(samsung, iphone):
    """Tạo hai dòng giỏ hàng thử."""
    return [{"sku": SAMSUNG, "quantity": samsung}, {"sku": IPHONE, "quantity": iphone}]


class AuraMartFixtureTests(unittest.TestCase):
    def test_fresh_auth_local_and_failure_avoids_secret_echo(self):
        """Làm mới phiên cục bộ theo API thử, lỗi chỉ ghi mã trạng thái."""
        from demo.agent_auramart import authenticate_local
        context = Mock()
        response = context.request.post.return_value
        response.ok = True
        authenticate_local(context, ORIGIN, {'email': 'research@example.test', 'password': 'test-password'})
        context.request.post.assert_called_once_with(
            ORIGIN + '/api/auth/sign-in/email', headers={'Origin': ORIGIN},
            data={'email': 'research@example.test', 'password': 'test-password'})
        context.request.post.reset_mock()
        with self.assertRaises(ValueError):
            authenticate_local(context, 'https://example.com', {'email': 'a', 'password': 'b'})
        context.request.post.assert_not_called()
        response.ok = False
        response.status = 401
        with self.assertRaises(RuntimeError) as error:
            authenticate_local(context, ORIGIN, {'email': 'research@example.test', 'password': 'test-password'})
        self.assertNotIn('test-password', str(error.exception))
        self.assertNotIn('research@example.test', str(error.exception))

    def test_rejects_nonlocal_or_nonorigin_urls(self):
        """Chặn các địa chỉ nằm ngoài origin HTTP cục bộ trước khi thao tác."""
        context, page = Mock(), Mock()
        for origin in (
            "https://127.0.0.1:3338", "http://auramart.example", "http://127.0.0.1:3338/api",
            "http://test@127.0.0.1:3338", "http://127.0.0.1:bad", "http://127.0.0.1:3338?q=1",
        ):
            with self.subTest(origin=origin):
                with self.assertRaises(ValueError):
                    prepare_case(context, page, origin, "GH-02")
                with self.assertRaises(ValueError):
                    install_fault(page, context, origin, "none")
        self.assertEqual(page.mock_calls, [])
        self.assertEqual(context.mock_calls, [])

    def test_guest_fixture_waits_for_login_form_at_explicit_destination(self):
        """Mở đích đăng nhập đã khai báo và chờ trình xử lý của ứng dụng."""
        context, page = Mock(), Mock()
        page.url = ORIGIN + "/vi/sign-in?next=%2Fvi%2Faccount"
        metadata = prepare_case(context, page, ORIGIN + "/", "DN-01")
        self.assertEqual(metadata, {
            "case_id": "DN-01", "role": "guest", "url": page.url,
            "cart": None, "checkout_state": None,
        })
        page.goto.assert_called_once_with(page.url, wait_until="domcontentloaded")
        page.wait_for_function.assert_called_once()
        context.request.put.assert_not_called()

    def test_checkout_fixture_reuses_cart_and_shipping_form_setup(self):
        """Tái dùng fixture TT-03 để cài giỏ và điền biểu mẫu giao hàng."""
        context, page = Mock(), Mock()
        page.url = ORIGIN + "/vi/checkout"
        response = context.request.put.return_value
        response.ok = True
        response.json.return_value = {"items": items(2, 1)}
        metadata = prepare_case(context, page, ORIGIN, "TT-03")
        self.assertEqual(metadata, {
            "case_id": "TT-03", "role": "user", "url": page.url,
            "cart": {SAMSUNG: 2, IPHONE: 1}, "checkout_state": "filled",
        })
        context.request.put.assert_called_once_with(CART_API, headers={"Origin": ORIGIN}, data={"items": items(2, 1)})
        page.goto.assert_called_once_with(page.url, wait_until="domcontentloaded")
        self.assertEqual(page.locator.return_value.fill.call_count, 3)

    def test_no_fault_is_passive(self):
        """Biến thể chuẩn giữ nguyên trang và yêu cầu."""
        context, page = Mock(), Mock()
        controller = install_fault(page, context, ORIGIN, "none")
        controller.after_action(page, {"action": "click"}, {})
        self.assertFalse(controller.metadata()["injected"])
        self.assertEqual(page.mock_calls, [])
        self.assertEqual(context.mock_calls, [])

    def test_cart_hooks_pass_nonmatching_requests_and_change_only_exact_payload(self):
        """Bỏ qua cập nhật ngoài kịch bản và chỉ gây lỗi với yêu cầu tăng Samsung."""
        for fault in ("L-01", "L-02"):
            with self.subTest(fault=fault):
                context, page = Mock(), Mock()
                page.url = ORIGIN + PRODUCT_PATH
                response = context.request.get.return_value
                response.ok = True
                response.json.return_value = {"items": items(1, 1)}
                response.text.return_value = json.dumps(response.json.return_value)
                controller = install_fault(page, context, ORIGIN, fault)
                handler = page.route.call_args.args[1]
                self.assertFalse(controller.metadata()["injected"])
                page.goto.assert_not_called()
                page.click.assert_not_called()
                for method, payload in (
                    ("GET", None), ("PUT", {"items": items(1, 1)}),
                    ("PUT", {"items": items(2, 1) + [items(2, 1)[0]]}),
                ):
                    route = Mock()
                    route.request.method = method
                    route.request.url = CART_API
                    route.request.post_data_json = payload
                    handler(route)
                    route.continue_.assert_called_once_with()
                    route.fulfill.assert_not_called()
                    self.assertFalse(controller.metadata()["injected"])
                route = Mock()
                route.request.method = "PUT"
                route.request.url = CART_API
                route.request.post_data_json = {"items": items(2, 1)}
                handler(route)
                self.assertTrue(controller.metadata()["injected"])
                if fault == "L-01":
                    route.fulfill.assert_called_once_with(
                        status=200, content_type="application/json", body=response.text.return_value,
                    )
                else:
                    self.assertEqual(json.loads(route.continue_.call_args.kwargs["post_data"]),
                                     {"items": items(1, 2)})
                self.assertEqual(route.request.post_data_json, {"items": items(2, 1)})


class AuraMartBrowserFaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Mở một Chromium để chạy toàn bộ các ca ngoại tuyến."""
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        """Tạo ngữ cảnh mới với toàn bộ tài nguyên được cấp trong bộ nhớ."""
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.documents = {}
        self.context.route(f"{ORIGIN}/**", self.reply)

    def reply(self, route):
        """Cấp tài liệu kiểm thử cho đúng đường dẫn cục bộ."""
        route.fulfill(status=200, content_type="text/html; charset=utf-8",
                      body=self.documents.get(route.request.url, "<p>Không có nội dung</p>"))

    def open_fixture(self, path, html):
        """Đăng ký và mở tài liệu kiểm thử trong trình duyệt."""
        url = ORIGIN + path
        self.documents[url] = html
        self.page.goto(url)
        return url

    def test_checkout_total_changes_only_after_review_and_remains_changed(self):
        """Giữ tiền trước khi xem lại và chỉ ghi đè đúng tổng ở màn xem lại."""
        self.open_fixture("/vi/checkout", """
            <aside class="summary">
                <div class="summary-row"><span>Tạm tính</span><span>9.000 ₫</span></div>
                <div class="summary-row"><span>Phí giao hàng</span><span>100 ₫</span></div>
                <div class="summary-row total"><span>Tổng cộng</span><span id="total">9.100 ₫</span></div>
            </aside>
            <button onclick="document.querySelector('#review').innerHTML =
                '<div class=order-items><div class=order-item><div>Samsung</div><div>6.000 ₫</div></div><div class=order-item><div>iPhone</div><div>3.000 ₫</div></div></div>'">Kiểm tra đơn hàng</button>
            <div id="review"></div>
        """)
        controller = install_fault(self.page, self.context, ORIGIN, "L-07")
        self.assertFalse(controller.metadata()["injected"])
        self.assertEqual(self.page.locator("#total").inner_text(), "9.100 ₫")
        self.page.get_by_role("button", name="Kiểm tra đơn hàng").click()
        self.page.wait_for_function("document.querySelector('#total').textContent === '6.100 ₫'")
        self.assertTrue(controller.metadata()["injected"])
        self.page.locator("#total").evaluate("(node) => node.textContent = '9.100 ₫'")
        self.page.wait_for_function("document.querySelector('#total').textContent === '6.100 ₫'")
        self.assertEqual(self.page.locator(".summary-row").nth(1).locator("span").last.inner_text(), "100 ₫")

    def test_checkout_submit_redirect_only_follows_target_form(self):
        """Chuyển sai sau lần gửi biểu mẫu giao hàng do người kiểm thử thực hiện."""
        checkout = self.open_fixture("/vi/checkout", """
            <form onsubmit="event.preventDefault()"><button>Khác</button></form>
            <form onsubmit="event.preventDefault()">
                <input autocomplete="shipping name">
                <button>Kiểm tra đơn hàng</button>
            </form>
        """)
        controller = install_fault(self.page, self.context, ORIGIN, "L-11")
        self.page.get_by_role("button", name="Khác").click()
        self.assertEqual(self.page.url, checkout)
        self.assertFalse(controller.metadata()["injected"])
        self.page.get_by_role("button", name="Kiểm tra đơn hàng").click()
        self.page.wait_for_url(ORIGIN + "/vi/cart")
        self.assertTrue(controller.metadata()["injected"])

    def test_sign_in_only_rewrites_exact_account_destination(self):
        """Giữ đích khác và chuyển sai khi luồng đăng nhập đi tới tài khoản."""
        original = self.open_fixture("/vi/sign-in", """
            <button onclick="history.replaceState({}, '', '/vi/sign-in?notice=1')">Khác</button>
            <form onsubmit="event.preventDefault(); history.pushState({}, '', '/vi/account')">
                <input name="email"><input name="password" type="password">
                <button>Đăng nhập</button>
            </form>
        """)
        controller = install_fault(self.page, self.context, ORIGIN, "L-09")
        self.assertEqual(self.page.url, original)
        self.page.get_by_role("button", name="Khác").click()
        self.assertEqual(self.page.url, original + "?notice=1")
        self.assertFalse(controller.metadata()["injected"])
        self.page.get_by_role("button", name="Đăng nhập").click()
        self.page.wait_for_url(ORIGIN + "/vi/cart")
        self.assertTrue(controller.metadata()["injected"])

    def test_crash_requires_matching_cart_success_and_user_click(self):
        """Phát sự kiện crash Chromium sau yêu cầu thành công từ nút thêm hàng."""
        url = self.open_fixture(PRODUCT_PATH, """
            <button>Khác</button>
            <button id="add">Thêm vào giỏ</button>
        """)
        self.page.locator("#add").evaluate("""(button, body) => {
            button.addEventListener('click', () => fetch('/api/cart?locale=vi', {
                method: 'PUT', headers: {'Content-Type': 'application/json'}, body
            }));
        }""", json.dumps({"items": items(2, 1)}))
        controller = install_fault(self.page, self.context, ORIGIN, "CRASH")
        observation = {"url": url, "nodes": [
            {"target_id": "other", "role": "button", "name": "Khác"},
            {"target_id": "add", "role": "button", "name": "Thêm vào giỏ"},
        ]}
        self.page.get_by_role("button", name="Khác").click()
        controller.after_action(self.page, {"action": "click", "target_id": "other"}, observation)
        self.assertFalse(controller.metadata()["injected"])
        self.page.get_by_role("button", name="Thêm vào giỏ").click()
        with self.page.expect_event("crash", timeout=5000):
            controller.after_action(self.page, {"action": "click", "target_id": "add"}, observation)
        self.assertTrue(controller.metadata()["injected"])


if __name__ == "__main__":
    unittest.main()
