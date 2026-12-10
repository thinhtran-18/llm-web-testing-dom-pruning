"""Kiểm thử snapshot và thực thi thao tác bằng Chromium ngoại tuyến."""

import json
import time
import unittest

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

from src.webtest.browser import executor, snapshot


def command(observation, node, action="click", **fields):
    """Tạo lệnh hợp đồng v0.1 cho phần tử đã quan sát."""
    return {"schema_version": "0.1", "observation_id": observation["observation_id"],
            "target_id": node["target_id"], "action": action, **fields}


class BrowserStep6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Khởi động Chromium một lần và đăng ký dọn tài nguyên."""
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        """Mở trang thử riêng cho mỗi ca."""
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)

    def test_https_navigation_requires_explicit_trusted_origin(self):
        """Xác nhận điều hướng HTTPS bị chặn khi chưa khai báo origin tin cậy."""
        self.page.route('https://shop.example.test/**', lambda route: route.fulfill(
            status=200, content_type='text/html', body='<a href="/next">Next</a>'))
        self.page.goto('https://shop.example.test/')
        obs, targets = snapshot.capture_snapshot(self.page)
        node = next(n for n in obs['nodes'] if n['name'] == 'Next')
        result = executor.execute_action(self.page, command(obs, node), targets, time.monotonic() + 5,
                                         expected_origin='https://shop.example.test')
        self.assertTrue(result['action_ok'])
        self.assertEqual(self.page.url, 'https://shop.example.test/next')

    def test_https_navigation_blocks_another_origin_even_when_configured(self):
        """Xác nhận origin được phép không cấp quyền điều hướng sang origin khác."""
        self.page.route('https://shop.example.test/**', lambda route: route.fulfill(
            status=200, content_type='text/html', body='<a href="https://other.example.test/">Other</a>'))
        self.page.goto('https://shop.example.test/')
        obs, targets = snapshot.capture_snapshot(self.page)
        node = next(n for n in obs['nodes'] if n['name'] == 'Other')
        result = executor.execute_action(self.page, command(obs, node), targets, time.monotonic() + 5,
                                         expected_origin='https://shop.example.test')
        self.assertEqual(result['reason'], 'unsafe_destination')
        self.assertFalse(result['dispatched'])

    def test_snapshot_targets_only_the_selected_duplicate(self):
        """Bấm đúng nút đã chọn khi hai nút có cùng tên."""
        self.page.set_content("""
            <article><h2>Samsung</h2><button onclick="window.clicked = 'samsung'">Tăng</button></article>
            <article><h2>iPhone</h2><button onclick="window.clicked = 'iphone'">Tăng</button></article>
            <button hidden>Tăng</button><p>Bằng chứng hiển thị</p>
        """)
        observation, targets = snapshot.capture_snapshot(self.page)
        buttons = [node for node in observation["nodes"] if node["name"] == "Tăng"]
        self.assertEqual([node["scope"] for node in buttons], ["Samsung", "iPhone"])
        self.assertTrue(any(node["name"] == "Bằng chứng hiển thị" for node in observation["nodes"]))
        self.assertTrue(all("handle" not in node and "selector" not in node for node in buttons))
        json.dumps(observation)
        result = executor.execute_action(self.page, command(observation, buttons[1]), targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["dispatched"], result["action_ok"]), ("ok", True, True))
        self.assertEqual(self.page.evaluate("window.clicked"), "iphone")

    def test_detached_target_cannot_retarget_to_identical_replacement(self):
        """Từ chối lệnh cũ khi nút được thay bằng nút giống hệt."""
        self.page.set_content('<button onclick="window.clicked = true">Lưu</button>')
        observation, targets = snapshot.capture_snapshot(self.page)
        self.page.locator("button").evaluate("node => node.replaceWith(node.cloneNode(true))")
        action = command(observation, observation["nodes"][0])
        result = executor.execute_action(self.page, action, targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertIsNone(self.page.evaluate("window.clicked"))

    def test_modified_hidden_and_disabled_targets_are_rejected(self):
        """Chặn nút đổi tên, ẩn hoặc bị vô hiệu sau khi quan sát."""
        for change in ("node.textContent = 'Xóa'", "node.hidden = true", "node.disabled = true"):
            with self.subTest(change=change):
                self.page.set_content('<button onclick="window.clicked = true">Lưu</button>')
                observation, targets = snapshot.capture_snapshot(self.page)
                self.page.locator("button").evaluate(f"node => {{ {change}; }}")
                action = command(observation, observation["nodes"][0])
                result = executor.execute_action(self.page, action, targets, time.monotonic() + 2)
                self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertIsNone(self.page.evaluate("window.clicked"))

    def test_stale_observation_cannot_dispatch(self):
        """Từ chối mã quan sát cũ dù cùng một nút vẫn còn hiển thị."""
        self.page.set_content('<button onclick="window.clicked = true">Lưu</button>')
        old, _ = snapshot.capture_snapshot(self.page)
        current, targets = snapshot.capture_snapshot(self.page)
        self.assertNotEqual(old["observation_id"], current["observation_id"])
        action = command(old, old["nodes"][0])
        result = executor.execute_action(self.page, action, targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertIsNone(self.page.evaluate("window.clicked"))

    def test_masks_private_values_in_controls_and_visible_text(self):
        """Che thông tin đăng nhập và giao hàng trong payload công khai."""
        self.page.set_content("""
            <label>Email <input type="email" value="hidden-email@example.test"></label>
            <label>Mật khẩu <input type="password" value="hidden-password"></label>
            <label>Tên nhận hàng <input autocomplete="shipping name" value="hidden-name"></label>
            <p>Xin chào hidden-email@example.test</p>
            <div class="review-address"><strong>hidden-name</strong><p>hidden-address</p><button>Sửa</button></div>
        """)
        observation, _ = snapshot.capture_snapshot(self.page)
        payload = json.dumps(observation, ensure_ascii=False)
        for private in ("hidden-email@example.test", "hidden-password", "hidden-name", "hidden-address"):
            self.assertNotIn(private, payload)
        self.assertEqual([node["value"] for node in observation["nodes"] if node["tag"] == "input"],
                         ["[REDACTED]"] * 3)
        self.assertTrue(any(node["name"] == "Sửa" for node in observation["nodes"]))

    def test_secret_references_fill_only_the_matching_login_field(self):
        """Giải bí danh đăng nhập vào đúng trường và từ chối bí danh khác."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body='<form method="post"><label>Email <input type="email"></label><label>Tên <input></label></form>',
        ))
        self.page.goto("http://localhost:6321/vi/sign-in")
        observation, targets = snapshot.capture_snapshot(self.page)
        email, name = [node for node in observation["nodes"] if node["tag"] == "input"]
        secrets = {"email": "offline@example.test", "password": "local-password", "token": "unused"}
        for node, alias in ((email, "token"), (name, "email"), (email, "password")):
            with self.subTest(alias=alias):
                action = command(observation, node, "fill", value="{{secret:" + alias + "}}")
                result = executor.execute_action(self.page, action, targets, time.monotonic() + 2, secrets=secrets)
                self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        action = command(observation, email, "fill", value="{{secret:email}}")
        result = executor.execute_action(self.page, action, targets, time.monotonic() + 2, secrets=secrets)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.page.locator('input[type="email"]').input_value(), "offline@example.test")
        self.assertNotIn("offline@example.test", json.dumps(result))

    def test_unhydrated_native_get_form_cannot_accept_or_submit_credentials(self):
        """Chặn điền bí danh và gửi thông tin đăng nhập bằng biểu mẫu GET gốc."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body='<form><input type="email" name="email"><input type="password" name="password">'
                 '<button type="submit">Đăng nhập</button></form>',
        ))
        address = "http://localhost:6321/vi/sign-in"
        self.page.goto(address)
        email = self.page.locator('input[type="email"]')
        observation, targets = snapshot.capture_snapshot(self.page)
        email_node = next(node for node in observation["nodes"] if node["role"] == "textbox")
        action = command(observation, email_node, "fill", value="{{secret:email}}")
        result = executor.execute_action(self.page, action, targets, time.monotonic() + 2,
                                         secrets={"email": "offline@example.test"})
        self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertEqual(email.input_value(), "")

        email.fill("offline@example.test")
        button = next(node for node in observation["nodes"] if node["role"] == "button")
        result = executor.execute_action(self.page, command(observation, button), targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertEqual(self.page.url, address)

        self.page.locator("form").evaluate("""form => {
            form.__reactProps$fixture = {onSubmit(event) {
                event.preventDefault();
                window.fixtureSubmitted = true;
            }};
            form.addEventListener('submit', form.__reactProps$fixture.onSubmit);
        }""")
        result = executor.execute_action(self.page, command(observation, button), targets, time.monotonic() + 2)
        self.assertEqual(result["status"], "ok")
        self.assertTrue(self.page.evaluate("window.fixtureSubmitted"))
        self.assertEqual(self.page.url, address)

    def test_expired_deadline_rejects_before_dispatch(self):
        """Trả timeout khi ngân sách đã hết trước thao tác."""
        self.page.set_content('<button onclick="window.clicked = true">Lưu</button>')
        observation, targets = snapshot.capture_snapshot(self.page)
        action = command(observation, observation["nodes"][0])
        result = executor.execute_action(self.page, action, targets, 12, clock=lambda: 12)
        self.assertEqual((result["status"], result["dispatched"]), ("timeout", False))
        self.assertIsNone(self.page.evaluate("window.clicked"))

    def test_external_link_is_blocked_before_dispatch(self):
        """Chặn liên kết ngoài origin trước khi kích hoạt sự kiện click."""
        self.page.set_content('<a href="https://external.invalid/" onclick="window.clicked = true">Ngoài</a>')
        observation, targets = snapshot.capture_snapshot(self.page)
        result = executor.execute_action(self.page, command(observation, observation["nodes"][0]),
                                         targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["dispatched"]), ("rejected", False))
        self.assertIsNone(self.page.evaluate("window.clicked"))

    def test_same_origin_click_navigates_with_shared_budget(self):
        """Cho phép đi theo liên kết nội bộ và ghi nhận điều hướng."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body='<a href="/cart">Giỏ hàng</a>' if route.request.url.endswith("/home") else "<h1>Giỏ hàng</h1>",
        ))
        self.page.goto("http://localhost:6321/home")
        observation, targets = snapshot.capture_snapshot(self.page, timeout_ms=2_000)
        action = command(observation, observation["nodes"][0])
        result = executor.execute_action(self.page, action, targets, time.monotonic() + 2)
        self.assertEqual((result["status"], result["navigation"]), ("ok", True))
        self.assertEqual(self.page.url, "http://localhost:6321/cart")

    def test_dispatch_timeout_is_uncertain_and_uses_remaining_time(self):
        """Hết giờ sau khi gọi Playwright cho thấy tác động chưa được xác nhận."""
        self.page.set_content("<button>Lưu</button>")
        observation, targets = snapshot.capture_snapshot(self.page)
        node = observation["nodes"][0]
        handle = targets[node["target_id"]]["handle"]
        timestamps = iter([10, 10.1, 10.25, 11.1])
        received = []

        def time_out(*, timeout):
            """Mô phỏng thao tác trình duyệt dừng mà chưa xác định được tác động."""
            received.append(timeout)
            raise PlaywrightTimeoutError("nội dung nội bộ")

        handle.click = time_out
        result = executor.execute_action(self.page, command(observation, node), targets, 11,
                                         clock=timestamps.__next__)
        self.assertEqual(received, [750])
        self.assertEqual((result["status"], result["dispatched"], result["action_ok"]),
                         ("uncertain", True, False))
        self.assertNotIn("nội dung nội bộ", json.dumps(result, ensure_ascii=False))

    def test_select_and_checkbox_update_native_controls(self):
        """Thực thi chọn giá trị, đánh dấu rồi bỏ đánh dấu theo hợp đồng."""
        self.page.set_content("""
            <label>Danh mục <select><option value="">Tất cả</option><option value="mobile">Điện thoại</option></select></label>
            <label>Đồng ý <input type="checkbox"></label>
        """)
        for action, tag, fields in (("select", "select", {"value": "mobile"}), ("check", "input", {}), ("uncheck", "input", {})):
            observation, targets = snapshot.capture_snapshot(self.page)
            node = next(node for node in observation["nodes"] if node["tag"] == tag)
            result = executor.execute_action(self.page, command(observation, node, action, **fields),
                                             targets, time.monotonic() + 2)
            self.assertEqual(result["status"], "ok")
            if action == "check":
                self.assertTrue(self.page.locator("input").is_checked())
        self.assertEqual(self.page.locator("select").input_value(), "mobile")
        self.assertFalse(self.page.locator("input").is_checked())

    def test_checkout_has_quantities_and_displayed_amounts(self):
        """Đọc số lượng và số tiền đang hiển thị để chấm điều kiện."""
        self.page.set_content("""
            <article class="cart-row"><h3>Samsung Galaxy S24 Ultra</h3><input type="number" value="2"></article>
            <article class="cart-row"><h3>iPhone 16</h3><input type="number" value="1"></article>
            <div class="order-items">
              <div class="order-item"><div><strong>Samsung Galaxy S24 Ultra</strong><span>2 × 5.000 ₫</span></div><div>10.000 ₫</div></div>
              <div class="order-item"><div><strong>iPhone 16</strong><span>1 × 2.000 ₫</span></div><div>2.000 ₫</div></div>
            </div>
            <aside class="summary">
              <div class="summary-row"><span>Tạm tính</span><strong>12.000 ₫</strong></div>
              <div class="summary-row"><span>Phí giao hàng</span><span>1.000 ₫</span></div>
              <div class="summary-row total"><span>Tổng cộng</span><span>13.000 ₫</span></div>
            </aside>
        """)
        observation, _ = snapshot.capture_snapshot(self.page)
        evidence = {node["target_object"]: node["value"] for node in observation["nodes"]
                    if node.get("target_object", "").startswith(("cart_", "checkout_"))}
        self.assertEqual(evidence, {"cart_item_quantity_samsung_s24_ultra": "2", "cart_item_quantity_iphone_16": "1",
                                    "checkout_item_quantity_samsung_s24_ultra": "2", "checkout_item_quantity_iphone_16": "1",
                                    "checkout_subtotal": "12000", "checkout_shipping": "1000", "checkout_total": "13000"})

    def test_path_and_confirmed_account_are_available_as_observed_evidence(self):
        """Đọc pathname và xác nhận phiên đăng nhập từ hai dấu hiệu hiển thị."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8", body="<h1>Hồ sơ</h1><button hidden>Đăng xuất</button>",
        ))
        self.page.goto("http://localhost:6321/vi/account?email=temporary@example.test")
        incomplete, _ = snapshot.capture_snapshot(self.page)
        self.assertFalse(any(node.get("target_object") == "account_logged_in" for node in incomplete["nodes"]))
        self.assertNotIn("temporary", json.dumps(incomplete, ensure_ascii=False))
        self.page.get_by_role("button", include_hidden=True).evaluate("node => node.hidden = false")
        observation, targets = snapshot.capture_snapshot(self.page)
        evidence = {node["target_object"]: node for node in observation["nodes"] if "target_object" in node}
        self.assertEqual(evidence["page_path"]["value"], "/vi/account")
        self.assertTrue(evidence["account_logged_in"]["present"])
        self.assertTrue(all(node["target_id"] not in targets and node["actions"] == [] for node in evidence.values()))

    def test_pageerror_is_separate_from_crash(self):
        """Ghi nhận JavaScript báo lỗi mà vẫn cho phép thao tác với trang."""
        snapshot.capture_snapshot(self.page)
        self.page.set_content('<button>Lưu</button><script>throw new Error("private error")</script>')
        observation, targets = snapshot.capture_snapshot(self.page)
        self.assertEqual(observation["signals"], {"pageerror": True, "crash": False})
        self.assertNotIn("private error", json.dumps(observation))
        result = executor.execute_action(self.page, command(observation, observation["nodes"][0]),
                                         targets, time.monotonic() + 2)
        self.assertEqual(result["status"], "ok")

    def test_crash_keeps_last_redacted_url_without_reading_dom(self):
        """Dùng URL đã che ở quan sát gần nhất nếu trang đã sập."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8", body="<h1>Account</h1>",
        ))
        self.page.goto("http://localhost:6321/vi/account?email=temporary@example.test")
        previous, _ = snapshot.capture_snapshot(self.page)
        snapshot.page_signals(self.page)["crash"] = True
        observation, targets = snapshot.capture_snapshot(self.page)
        self.assertEqual(observation["url"], previous["url"])
        self.assertNotIn("temporary", observation["url"])
        self.assertEqual(observation["signals"], {"crash": True, "pageerror": False})
        self.assertEqual((observation["nodes"], targets), ([], {}))
