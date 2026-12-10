"""Kiểm thử phiên quan sát và ổn định trong một ngân sách chung."""

import time
import unittest
from unittest.mock import patch

from playwright.sync_api import Error, sync_playwright

from src.webtest.browser import session


def action_for(observation, name, operation="click", **fields):
    """Tạo lệnh v0.1 cho đích được xác định từ quan sát."""
    node = next(node for node in observation["nodes"] if node["name"] == name and operation in node["actions"])
    return {"schema_version": "0.1", "observation_id": observation["observation_id"],
            "target_id": node["target_id"], "action": operation, **fields}


class BrowserSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Tạo một trình duyệt Chromium dùng chung cho các tình huống ngoại tuyến."""
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        """Dùng trang mới và dọn tài nguyên cho mỗi ca thử."""
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)

    def test_review_heading_is_identified_as_evidence(self):
        """Dấu hiệu xem lại cần mã riêng để bộ lọc B có thể giữ."""
        self.page.set_content('<h2>Kiểm tra đơn hàng</h2>')
        observed, _ = session.capture_snapshot(self.page)
        self.assertTrue(any(n.get('target_object') == 'checkout_review_heading' for n in observed['nodes']))

    def test_login_secrets_blocked_after_origin_change(self):
        """Không gửi thông tin thử sang cổng khác sau chuyển hướng."""
        from unittest.mock import patch
        self.page.route('http://localhost:6321/**', lambda route: route.fulfill(
            content_type='text/html', body='<form method=post><input name=email type=email aria-label=Email></form>'))
        self.page.route('http://localhost:6322/**', lambda route: route.fulfill(
            content_type='text/html', body='<form method=post><input name=email type=email aria-label=Email></form>'))
        self.page.goto('http://localhost:6321/')
        driver = session.BrowserSession(self.page, 'DN-01', secrets={'email':'test@example.test'})
        self.page.goto('http://localhost:6322/')
        with self.assertRaisesRegex(ValueError, 'origin_changed'):
            driver.observe()

    def test_fixture_redirect_cannot_redefine_trusted_origin(self):
        """Origin từ cấu hình không bị thay bằng trang sau redirect."""
        self.page.route('http://localhost:6322/**', lambda route: route.fulfill(
            content_type='text/html', body='<form method=post><input name=email type=email aria-label=Email></form>'))
        self.page.goto('http://localhost:6322/')
        with self.assertRaises(ValueError):
            session.BrowserSession(self.page, 'DN-01', expected_origin='http://localhost:6321')

    def test_https_default_port_equivalence(self):
        """Xác nhận cổng HTTPS 443 tường minh tương đương cổng mặc định."""
        self.page.route('https://shop.example.test/**', lambda route: route.fulfill(
            content_type='text/html', body='<main>Online</main>'))
        self.page.goto('https://shop.example.test/')
        driver = session.BrowserSession(self.page, 'TK-03', expected_origin='https://shop.example.test:443')
        self.assertIsNotNone(driver)

    def test_add_waits_for_success_notice_and_returns_current_target_map(self):
        """Chờ thông báo thêm giỏ đến muộn và giữ đúng các đích quan sát mới."""
        self.page.set_content("""
            <button onclick="setTimeout(() => this.insertAdjacentHTML('afterend',
                '<p>Đã thêm</p><button>Lưu</button>'), 160)">Thêm vào giỏ</button>
        """)
        driver = session.BrowserSession(self.page, "GH-02", settle_ms=25)
        before, targets = driver.observe()
        action = action_for(before, "Thêm vào giỏ")
        handle = targets[action["target_id"]]["handle"]
        result = driver.execute(action, targets, time.monotonic() + 2)
        self.assertTrue(result["stable"])
        observed = result["post_snapshot"]
        self.assertTrue(any(node["name"] == "Đã thêm" for node in observed["nodes"]))
        self.assertTrue(all(entry["observation_id"] == observed["observation_id"]
                            for entry in result["post_targets"].values()))
        with self.assertRaises(Error):
            handle.evaluate("el => el.tagName")
        follow_up = driver.execute(action_for(observed, "Lưu"), result["post_targets"], time.monotonic() + 2)
        self.assertEqual(follow_up["status"], "ok")

    def test_review_waits_for_heading_and_settled_visible_total(self):
        """Chờ bước xem lại và thay đổi DOM đến trong giai đoạn ổn định."""
        self.page.set_content("""
            <button onclick="setTimeout(() => {
              document.body.insertAdjacentHTML('beforeend','<h2>Kiểm tra đơn hàng</h2><p>Tổng tạm thời</p>');
              setTimeout(() => document.querySelector('p').textContent = 'Tổng đã cập nhật', 45);
            }, 140)">Xem lại đơn hàng</button>
        """)
        driver = session.BrowserSession(self.page, "TT-03", settle_ms=100)
        before, targets = driver.observe()
        result = driver.execute(action_for(before, "Xem lại đơn hàng"), targets, time.monotonic() + 2)
        self.assertTrue(result["stable"])
        self.assertTrue(any(node["name"] == "Tổng đã cập nhật" for node in result["post_snapshot"]["nodes"]))

    def test_secret_fill_waits_for_react_hydration_with_remaining_budget(self):
        """Chỉ điền bí danh khi React đã gắn bộ xử lý gửi biểu mẫu."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body='<form><label>Email <input type="email" name="email"></label><button>Đăng nhập</button></form>',
        ))
        self.page.goto("http://localhost:6321/vi/sign-in")
        driver = session.BrowserSession(self.page, "DN-01", secrets={"email": "offline@example.test"}, settle_ms=0)
        before, targets = driver.observe(deadline=time.monotonic() + 2)
        self.page.evaluate("""() => setTimeout(() => {
            document.querySelector('form').__reactProps$fixture = {onSubmit() {}};
        }, 120)""")
        result = driver.execute(action_for(before, "Email", "fill", value="{{secret:email}}"),
                                targets, time.monotonic() + 2)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(self.page.locator("input").input_value(), "offline@example.test")
        self.assertEqual(next(node["value"] for node in result["post_snapshot"]["nodes"] if node["tag"] == "input"),
                         "[REDACTED]")

    def test_only_login_button_waits_for_route_change(self):
        """Chờ chuyển route cho nút đăng nhập nhưng vẫn ổn định sau bấm liên kết cùng trang."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body="""
                <form method="post"><input name="email" type="email"></form>
                <a href="/vi/sign-in" onclick="event.preventDefault()">Đăng nhập</a>
                <button onclick="setTimeout(() => history.pushState({}, '', '/vi/account'), 160)">Đăng nhập</button>
            """,
        ))
        self.page.goto("http://localhost:6321/vi/sign-in")
        driver = session.BrowserSession(self.page, "DN-01", settle_ms=25)
        before, targets = driver.observe()
        link = driver.execute(action_for(before, "Đăng nhập"), targets, time.monotonic() + 0.6)
        self.assertTrue(link["stable"])
        target = next(node["target_id"] for node in link["post_snapshot"]["nodes"] if node["role"] == "button")
        command = {"schema_version": "0.1", "observation_id": link["post_snapshot"]["observation_id"],
                   "target_id": target, "action": "click"}
        result = driver.execute(command, link["post_targets"], time.monotonic() + 2)
        self.assertTrue(result["stable"])
        self.assertTrue(result["post_snapshot"]["url"].endswith("/vi/account"))

    def test_next_link_waits_for_hydration_before_dispatch(self):
        """Không bấm Link Next trước khi React gắn xử lý điều hướng."""
        self.page.route("http://localhost:6321/**", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8", body="""
            <script id="__NEXT_DATA__" type="application/json">{}</script>
            <a href="/vi/product" onclick="event.preventDefault()">Samsung</a>
            <script>setTimeout(() => {
                const link = document.querySelector('a');
                link.__reactProps$fixture = {onClick() {}};
                link.addEventListener('click', () => history.pushState({}, '', '/vi/product'));
            }, 250);</script>
            """))
        self.page.goto("http://localhost:6321/vi/cart")
        driver = session.BrowserSession(self.page, "GH-02", settle_ms=20)
        before, targets = driver.observe()
        result = driver.execute(action_for(before, "Samsung"), targets, time.monotonic() + 2)
        self.assertTrue(result['stable'])
        self.assertTrue(result['post_snapshot']['url'].endswith('/vi/product'))

    def test_observe_retries_destroyed_execution_context(self):
        """Chuyển trang trong lúc chụp cho phép thử lại trong cùng hạn."""
        self.page.set_content('<button>Được</button>')
        real_capture = session.capture_snapshot
        count = 0
        def capture(page, *, timeout_ms=None):
            """Giả lập đúng lỗi ngữ cảnh bị hủy của Playwright một lần."""
            nonlocal count
            count += 1
            if count == 1:
                raise Error('Execution context was destroyed, most likely because of a navigation')
            return real_capture(page, timeout_ms=timeout_ms)
        with patch.object(session, 'capture_snapshot', capture):
            driver = session.BrowserSession(self.page, 'TT-03')
            obs, targets = driver.observe(deadline=time.monotonic() + 2)
        self.assertEqual(count, 2)
        self.assertTrue(obs['nodes'])

    def test_observe_does_not_hide_unrelated_browser_error(self):
        """Lỗi khác không bị thăm dò lại hoặc biến mất trong chẩn đoán."""
        self.page.set_content('<button>Được</button>')
        with patch.object(session, 'capture_snapshot', side_effect=Error('Unexpected script failure')) as capture:
            with self.assertRaises(Error):
                session.BrowserSession(self.page, 'TT-03').observe(deadline=time.monotonic() + 1)
        self.assertEqual(capture.call_count, 1)


class SessionBudgetTests(unittest.TestCase):
    def test_polling_and_fault_hook_share_original_deadline(self):
        """Dùng ngân sách gốc cho móc lỗi và mọi lần chụp sau thao tác."""
        timestamp = 10.0
        calls = []
        next_index = 0
        observations = []

        def clock():
            """Đọc bộ đếm thời gian giả có thể kiểm soát trong ca thử."""
            return timestamp

        class FakePage:
            url = 'http://localhost:6321/'

            def on(self, _event, _listener):
                """Nhận đăng ký theo dõi sự kiện trình duyệt."""

            def wait_for_timeout(self, timeout):
                """Tiêu thụ đúng thời gian được cấp trong nhịp thăm dò."""
                nonlocal timestamp
                calls.append((timestamp, timeout))
                timestamp += timeout / 1000

        def capture(_page, *, timeout_ms=None):
            """Mô phỏng việc đọc DOM mất 20 ms và vẫn thiếu thông báo."""
            nonlocal next_index, timestamp
            calls.append((timestamp, timeout_ms))
            timestamp += 0.020
            next_index += 1
            public = {"observation_id": f"obs-{next_index}", "url": "http://localhost/",
                      "signals": {"pageerror": True, "crash": False},
                      "nodes": [{"target_id": "n-1", "name": "Thêm vào giỏ", "role": "button", "actions": ["click"]}]}
            observations.append((timestamp, public))
            return public, {}

        def dispatch(_page, _action, _targets, deadline, **_kwargs):
            """Mô phỏng Playwright xác nhận đã gửi thao tác."""
            nonlocal timestamp
            self.assertEqual(deadline, 10.2)
            timestamp += 0.060
            return {"status": "ok", "action_ok": True, "dispatched": True, "reason": "completed",
                    "started": 10.02, "finished": timestamp, "navigation": False}

        class FakeFault:
            def after_action(self, _page, _action, observation, *, deadline):
                """Ghi bằng chứng trước thao tác và dùng thêm một phần ngân sách."""
                nonlocal timestamp
                self.observation = observation
                self.deadline = deadline
                timestamp += 0.020

        page, fault = FakePage(), FakeFault()
        with patch.object(session, "capture_snapshot", capture), patch.object(session, "execute_action", dispatch):
            driver = session.BrowserSession(page, "GH-02", settle_ms=300, clock=clock, fault_controller=fault)
            before, targets = driver.observe(deadline=10.2)
            result = driver.execute(action_for(before, "Thêm vào giỏ"), targets, 10.2)
        self.assertEqual(fault.deadline, 10.2)
        self.assertIs(fault.observation, before)
        self.assertEqual((result["status"], result["action_ok"], result["stable"], result["reason"]),
                         ("ok", True, False, "observation_timeout"))
        self.assertTrue(result["signals"]["pageerror"])
        self.assertFalse(result["signals"]["crash"])
        self.assertTrue(all(0 < timeout <= (10.2 - start) * 1000 + 1e-7 for start, timeout in calls))
        self.assertIs(result["post_snapshot"], [value for stamp, value in observations if stamp < 10.2][-1])
