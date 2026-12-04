"""Chuẩn bị fixture và gây lỗi có kiểm soát cho Agent trên AuraMart cục bộ."""

from inspect import signature
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

from playwright.sync_api import Error, TimeoutError

from demo.auramart_gh02 import IPHONE, SAMSUNG


_CART_PATH = "/api/cart?locale=vi"
_SAMSUNG_PATH = "/vi/products/demo-galaxy-s24-ultra"
_DOM_PATHS = {"L-07": "/vi/checkout", "L-09": "/vi/sign-in", "L-11": "/vi/checkout"}
_FAULTS = {"none", "L-01", "L-02", "L-07", "L-09", "L-11", "CRASH"}


def _local_origin(origin):
    """Chuẩn hóa origin HTTP cục bộ và từ chối mọi đường dẫn hoặc thông tin xác thực."""
    parsed = urlsplit(origin)
    try:
        port = parsed.port
    except ValueError as error:
        raise ValueError("Origin AuraMart có cổng không hợp lệ.") from error
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.username is not None or parsed.path not in {"", "/"}
            or parsed.query or parsed.fragment or port == 0):
        raise ValueError("Chỉ dùng origin HTTP AuraMart cục bộ.")
    return f"http://{parsed.hostname}" + (f":{port}" if port not in {None, 80} else "")


def authenticate_local(context, origin, login):
    """Làm mới phiên thử bằng API cục bộ, không ghi thông tin tài khoản."""
    origin = _local_origin(origin)
    email, password = login.get('email'), login.get('password')
    if not isinstance(email, str) or not email or not isinstance(password, str) or not password:
        raise ValueError('invalid_local_credentials')
    response = context.request.post(origin + '/api/auth/sign-in/email', headers={'Origin': origin},
                                    data={'email': email, 'password': password})
    if not response.ok:
        raise RuntimeError(f'local_auth_failed_http_{response.status}')


def prepare_case(context, page, origin, case_id):
    """Dùng fixture sẵn có và trả siêu dữ liệu cho ca đã chuẩn bị."""
    origin = _local_origin(origin)
    if case_id == "DN-01":
        page.goto(origin + "/vi/sign-in?next=%2Fvi%2Faccount", wait_until="domcontentloaded")
        # Chờ ứng dụng gắn xử lý gửi form trước khi Agent nhận trường đăng nhập.
        page.wait_for_function("""() => {
            const form = document.querySelector('input[name="email"]')?.form;
            return form && Object.keys(form).some(key => key.startsWith('__reactProps'));
        }""", timeout=20000)
        return {"case_id": case_id, "role": "guest", "url": page.url, "cart": None, "checkout_state": None}
    # Các script fixture cũ cũng chạy trực tiếp và nhập các module cùng thư mục.
    demo_directory = str(Path(__file__).resolve().parent)
    sys.path.insert(0, demo_directory)
    try:
        from auramart_fixtures import prepare
    finally:
        sys.path.remove(demo_directory)
    return prepare(context, page, origin, case_id)


def _cart_quantities(items):
    """Đọc đúng hai dòng SKU và số lượng nguyên trong kịch bản giỏ."""
    if not isinstance(items, list) or len(items) != 2:
        return None
    quantities = {}
    for item in items:
        if (not isinstance(item, dict) or item.get("sku") not in (SAMSUNG, IPHONE)
                or type(item.get("quantity")) is not int):
            return None
        quantities[item["sku"]] = item["quantity"]
    return quantities


class FaultController:
    """Theo dõi tác động thực sự của móc gây lỗi trong một lượt thử."""

    def __init__(self, context, origin, fault):
        """Lưu ngữ cảnh riêng và mã lỗi dành cho nhật ký của harness."""
        self._context = context
        self._origin = origin
        self._fault = fault
        self._injected = False
        self._cart_confirmed = False
        self._crash_requested = False

    def _mark_injected(self):
        """Đánh dấu khi đã áp dụng lỗi hoặc nhận sự kiện trình duyệt bị crash."""
        self._injected = True

    def metadata(self):
        """Trả trạng thái gây lỗi cho harness lưu riêng."""
        return {"fault": self._fault, "injected": self._injected}

    def _matching_cart_request(self, request):
        """Nhận đúng yêu cầu tăng Samsung và giữ nguyên iPhone."""
        if request.method != "PUT" or request.url != self._origin + _CART_PATH:
            return False
        try:
            payload = request.post_data_json
        except ValueError:
            return False
        return (isinstance(payload, dict) and payload.keys() == {"items"}
                and _cart_quantities(payload["items"]) == {SAMSUNG: 2, IPHONE: 1})

    def _intercept_cart(self, page, route):
        """Giữ giỏ cũ hoặc cập nhật nhầm SKU sau lần thêm hàng từ trang Samsung."""
        if not self._matches_product_page(page.url) or not self._matching_cart_request(route.request):
            route.continue_()
            return
        if self._fault == "L-01":
            response = self._context.request.get(self._origin + _CART_PATH)
            if not response.ok or _cart_quantities(response.json().get("items")) != {SAMSUNG: 1, IPHONE: 1}:
                route.continue_()
                return
            route.fulfill(status=200, content_type="application/json", body=response.text())
        else:
            items = [{"sku": item["sku"], "quantity": 1 if item["sku"] == SAMSUNG else 2}
                     for item in route.request.post_data_json["items"]]
            route.continue_(post_data=json.dumps({"items": items}))
        self._mark_injected()

    def _matches_product_page(self, url):
        """Kiểm tra đúng origin và đường dẫn chi tiết Samsung."""
        parsed = urlsplit(url)
        return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == self._origin + _SAMSUNG_PATH

    def _cart_response(self, response):
        """Ghi nhận API đã xử lý thành công đúng yêu cầu thêm Samsung."""
        matched = response.ok and self._matching_cart_request(response.request)
        self._cart_confirmed = self._cart_confirmed or matched
        return matched

    def _page_crashed(self, _):
        """Ghi nhận crash quan sát được sau khi harness đã yêu cầu."""
        if self._crash_requested:
            self._mark_injected()

    def after_action(self, page, action, observation, *, deadline=None):
        """Gây crash Chromium sau cú bấm thêm Samsung và phản hồi giỏ thành công."""
        if self._fault != "CRASH" or self._crash_requested or action.get("action") != "click":
            return
        if not self._matches_product_page(observation.get("url", "")):
            return
        if not any(node.get("target_id") == action.get("target_id")
                   and node.get("role") == "button" and node.get("name") == "Thêm vào giỏ"
                   for node in observation.get("nodes", [])):
            return
        if deadline is None:
            deadline = time.monotonic() + 2.5
        if not self._cart_confirmed:
            remaining_ms = min(1000, (deadline - time.monotonic()) * 1000)
            if remaining_ms <= 0:
                return
            try:
                page.wait_for_event("response", predicate=self._cart_response, timeout=remaining_ms)
            except TimeoutError:
                return
        if time.monotonic() >= deadline:
            return
        session = self._context.new_cdp_session(page)
        timeout_ms = min(500, (deadline - time.monotonic()) * 1000)
        if timeout_ms <= 0:
            return
        self._crash_requested = True
        try:
            # Renderer có thể dừng trước khi xác nhận lệnh CDP.
            if "timeout" in signature(session.send).parameters:
                session.send("Page.crash", timeout=timeout_ms)
            else:
                page.goto("chrome://crash", timeout=timeout_ms)
        except Error:
            pass
        remaining_ms = min(1500, (deadline - time.monotonic()) * 1000)
        if not self._injected and remaining_ms > 0:
            try:
                page.wait_for_event("crash", timeout=remaining_ms)
            except Error:
                pass


_DOM_HOOK = """({origin, path, fault}) => {
    if (location.origin !== origin || location.pathname !== path) return;
    const report = () => window.__auraStep6Report();
    const redirect = () => { void report().finally(() => location.assign('/vi/cart')); };

    if (fault === 'L-09') {
        let submitted = false;
        let redirected = false;
        document.addEventListener('submit', event => {
            if (event.target.querySelector('input[name="email"]') &&
                event.target.querySelector('input[name="password"]')) submitted = true;
        }, true);
        for (const method of ['pushState', 'replaceState']) {
            const go = history[method];
            history[method] = function (state, title, url) {
                if (submitted && location.pathname === path && url != null) {
                    const destination = new URL(url, location.href);
                    if (destination.origin === origin && destination.pathname === '/vi/account') {
                        if (!redirected) {
                            redirected = true;
                            redirect();
                        }
                        return;
                    }
                }
                return go.apply(this, arguments);
            };
        }
    }

    if (fault === 'L-11') {
        document.addEventListener('submit', event => {
            if (location.pathname !== path ||
                !event.target.querySelector('[autocomplete="shipping name"]') ||
                event.submitter?.textContent.trim() !== 'Kiểm tra đơn hàng') return;
            event.preventDefault();
            event.stopImmediatePropagation();
            redirect();
        }, true);
    }

    if (fault === 'L-07') {
        let reported = false;
        const amount = node => Number.parseInt(node?.textContent.replace(/[^0-9]/g, ''), 10);
        const update = () => {
            if (location.pathname !== path) return;
            const rows = document.querySelectorAll('.order-items .order-item');
            if (rows.length !== 2) return;
            const summary = document.querySelector('aside.summary');
            const shipping = summary?.querySelectorAll('.summary-row')[1]?.lastElementChild;
            const total = summary?.querySelector('.summary-row.total')?.lastElementChild;
            const wrongTotal = amount(rows[0].lastElementChild) + amount(shipping);
            if (!total || !Number.isFinite(wrongTotal) || amount(total) === wrongTotal) return;
            total.textContent = wrongTotal.toLocaleString('vi-VN') + ' ₫';
            if (!reported) {
                reported = true;
                void report();
            }
        };
        new MutationObserver(update).observe(document, {subtree: true, childList: true, characterData: true});
        update();
    }
}"""


def install_fault(page, context, origin, fault):
    """Cài móc thụ động sau fixture và trả bộ theo dõi của lượt thử."""
    origin = _local_origin(origin)
    if fault not in _FAULTS:
        raise ValueError(f"Biến thể lỗi AuraMart chưa được hỗ trợ: {fault}")
    controller = FaultController(context, origin, fault)
    if fault in {"L-01", "L-02"}:
        page.route(origin + _CART_PATH, lambda route: controller._intercept_cart(page, route))
    elif fault == "CRASH":
        page.on("response", controller._cart_response)
        page.on("crash", controller._page_crashed)
    elif fault in _DOM_PATHS:
        page.expose_function("__auraStep6Report", controller._mark_injected)
        args = {"origin": origin, "path": _DOM_PATHS[fault], "fault": fault}
        page.evaluate(_DOM_HOOK, args)
        page.add_init_script(script=f"({_DOM_HOOK})({json.dumps(args)})")
    return controller
