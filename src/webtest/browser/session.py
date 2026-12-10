"""Điều phối quan sát Playwright và thời gian ổn định sau thao tác."""

import json
import time
from urllib.parse import urlsplit

from playwright.sync_api import Error, TimeoutError

from ..runner.security import redact
from .executor import execute_action
from .snapshot import capture_snapshot, page_signals

_POLL_MS = 50
_INITIAL_HYDRATION_MS = 250
_HYDRATED_LINK = r"""el => {
    if (!el.isConnected) return true;
    if (!document.querySelector('script[src*="/_next/"], script#__NEXT_DATA__')) return true;
    const key = Object.keys(el).find(name => name.startsWith('__reactProps$'));
    return Boolean(key && typeof el[key]?.onClick === 'function');
}"""
_HYDRATED_FORM = r"""target => {
    const node = typeof target === 'string' ? document.querySelector(target) : target;
    if (!node) return false;
    if (!node.isConnected) return true;
    const form = node.form;
    if (!form) return false;
    const key = Object.keys(form).find(name => name.startsWith('__reactProps$') || name.startsWith('__reactEventHandlers$'));
    return form.method === 'post' || Boolean(key && typeof form[key]?.onSubmit === 'function');
}"""


def _control_name(action, observation):
    """Lấy nhãn nút từ quan sát trước thao tác để nhận biết nút nghiệp vụ."""
    if action.get("action") != "click":
        return ""
    return next((node["name"].casefold() for node in observation["nodes"]
                 if node["target_id"] == action.get("target_id") and node["role"] == "button"), "")


def _ready(case_id, label, before, after):
    """Kiểm tra URL hoặc phản hồi UI sau nút nghiệp vụ để bắt đầu tính ổn định."""
    old_path = urlsplit(before["url"]).path
    path = urlsplit(after["url"]).path
    if case_id == "DN-01" and label in {"đăng nhập", "sign in"} and old_path.endswith("/sign-in"):
        return path != old_path
    if case_id == "SD-01" and label == "login" and old_path == "/":
        return path != old_path
    if case_id == "SD-10" and label == "continue shopping" and old_path.endswith("/cart.html"):
        return path != old_path
    if case_id == "GH-02" and label.startswith(("thêm vào giỏ", "add to cart")):
        return any(node["name"].casefold().startswith(("đã thêm", "added")) for node in after["nodes"])
    if case_id == "TT-03" and label.startswith(("kiểm tra đơn hàng", "xem lại", "review order")):
        return path != old_path or any(
            node.get("role") == "heading" and node["name"].casefold() in {"kiểm tra đơn hàng", "review order"}
            for node in after["nodes"]
        )
    return True


def _fingerprint(observation):
    """So sánh URL và nội dung quan sát, bỏ qua các mã cấp riêng mỗi lần."""
    nodes = []
    for node in observation['nodes']:
        public = {key: value for key, value in node.items() if key not in {'target_id', 'source_observation_id'}}
        if isinstance(public.get('proof'), dict):
            public['proof'] = {key: value for key, value in public['proof'].items() if key != 'observation_id'}
        nodes.append(public)
    return json.dumps([observation["url"], nodes], sort_keys=True, ensure_ascii=False, separators=(",", ":"))


class BrowserSession:
    """Giữ trang và đích thao tác của quan sát hiện tại."""

    def __init__(self, page, case_id, *, secrets=None, fault_controller=None, settle_ms=300, clock=time.monotonic, expected_origin=None, login_trace=None):
        """Tạo phiên làm việc cho một trang."""
        self.page = page
        initial_url = urlsplit(page.url)
        trusted = urlsplit(expected_origin or page.url)
        self._initial_origin = (trusted.scheme, trusted.hostname, trusted.port or (443 if trusted.scheme == 'https' else 80 if trusted.scheme == 'http' else None))
        self._expected_origin = expected_origin
        if (initial_url.scheme, initial_url.hostname, initial_url.port or (443 if initial_url.scheme == 'https' else 80 if initial_url.scheme == 'http' else None)) != self._initial_origin:
            raise ValueError('origin_changed')
        self._case_id = case_id
        self._secrets = secrets or {}
        self._fault = fault_controller
        self._login_trace = login_trace
        self._settle_ms = settle_ms
        self._clock = clock
        self._signals = page_signals(page)
        self._last_snapshot = None
        self._last_targets = {}
        self._retired = {}

    def _remaining_ms(self, deadline):
        """Quy đổi phần ngân sách gốc còn lại sang mili giây."""
        return (deadline - self._clock()) * 1000

    def wait(self, seconds):
        """Chờ ngắn và cho Playwright nhận sự kiện, không cấp lại thời hạn."""
        self.page.wait_for_timeout(max(0, seconds * 1000))

    def observe_evidence(self, *, deadline):
        """Thu cùng DOM công khai khi chờ kết quả, không dựng map thao tác chưa dùng."""
        current = urlsplit(self.page.url)
        if (current.scheme, current.hostname, current.port or (443 if current.scheme == 'https' else 80 if current.scheme == 'http' else None)) != self._initial_origin:
            raise ValueError('origin_changed')
        raw, _ = capture_snapshot(self.page, timeout_ms=self._remaining_ms(deadline), with_targets=False)
        if self._clock() >= deadline:
            raise TimeoutError('observation_timeout')
        if self._secrets:
            raw = redact(raw, self._secrets.values(), preserve_references=True)
        self._last_snapshot = raw
        return raw, {}

    def _wait_hydrated(self, target, timeout_ms):
        """Chờ điều kiện gửi biểu mẫu hợp lệ trong thời gian được cấp."""
        probe = self.page.wait_for_function(_HYDRATED_FORM, arg=target, timeout=timeout_ms)
        probe.dispose()

    def _dispose_targets(self, old, keep, deadline):
        """Giải phóng đích cũ theo ngân sách, giữ đích đang còn sử dụng."""
        for entry in old.values():
            handle = entry["handle"]
            self._retired[id(handle)] = handle
        for entry in keep.values():
            self._retired.pop(id(entry["handle"]), None)
        while self._retired and (deadline is None or self._remaining_ms(deadline) >= 1):
            _, handle = self._retired.popitem()
            try:
                handle.dispose()
            except Error:
                # Điều hướng hoặc crash có thể đã hủy execution context.
                continue

    def _capture(self, deadline):
        """Cập nhật cặp quan sát và bản đồ nếu hoàn tất trong ngân sách."""
        remaining = None if deadline is None else self._remaining_ms(deadline)
        if remaining is not None and remaining < 1:
            raise TimeoutError("observation_timeout")
        raw, targets = capture_snapshot(self.page, timeout_ms=remaining)
        if self._secrets:
            raw = redact(raw, self._secrets.values(), preserve_references=True)
        if deadline is not None and self._clock() >= deadline:
            self._dispose_targets(targets, self._last_targets, deadline)
            raise TimeoutError("observation_timeout")
        previous = self._last_targets
        self._last_snapshot, self._last_targets = raw, targets
        self._dispose_targets(previous, targets, deadline)
        return raw, targets

    def observe(self, *, deadline=None):
        """Đọc DOM hiện tại và cho form ban đầu thời gian ngắn để hydrate."""
        current = urlsplit(self.page.url)
        if (current.scheme, current.hostname, current.port or (443 if current.scheme == 'https' else 80 if current.scheme == 'http' else None)) != self._initial_origin:
            raise ValueError('origin_changed')
        if self._last_snapshot is None and self._case_id in {"DN-01", "TT-03"} and not self._signals["crash"]:
            path = urlsplit(self.page.url).path
            selector = None
            if self._case_id == "DN-01" and path.endswith("/sign-in"):
                selector = 'input[name="email"]'
            if self._case_id == "TT-03" and path.endswith("/checkout"):
                selector = '[autocomplete^="shipping "]'
            remaining = _INITIAL_HYDRATION_MS if deadline is None else min(
                _INITIAL_HYDRATION_MS, self._remaining_ms(deadline),
            )
            if selector and remaining >= 1:
                try:
                    self._wait_hydrated(selector, remaining)
                except Error:
                    pass
        while True:
            try:
                return self._capture(deadline)
            except Error as error:
                # Chỉ thử lại lỗi chuyển trang; không che lỗi JS khác hoặc tạo hạn mới.
                if ('Execution context was destroyed' not in str(error)
                        or deadline is None or self._remaining_ms(deadline) < 1):
                    raise

    def execute(self, action, target_map, deadline):
        """Thực thi, chạy móc lỗi và ổn định UI trong cùng deadline."""
        started = self._clock()
        before = self._last_snapshot or {"url": "", "nodes": []}
        label = _control_name(action, before)
        selected = next((n for n in before['nodes'] if n['target_id'] == action.get('target_id')), {})
        link_navigation = action.get('action') == 'click' and selected.get('role') == 'link' and bool(selected.get('href'))
        post = None
        stable = False

        def finish(execution):
            """Trả trạng thái công khai và cặp quan sát riêng dùng cho runner."""
            signals = dict(self._signals)
            if post is not None:
                observed, targets = post
                for key, value in observed.get("signals", {}).items():
                    signals[key] = signals.get(key, False) or value
                execution.update(post_snapshot=observed, post_targets=targets)
            if execution["status"] == "crash" or signals["crash"]:
                signals["crash"] = True
                execution.update(status="crash", action_ok=False, reason="page_crashed")
            execution.update(stable=stable and not signals["crash"], signals=signals, finished=self._clock())
            if self._login_trace is not None and post is not None:
                self._login_trace.after_action(execution, post[0])
            return execution

        current_url = urlsplit(self.page.url)
        if (current_url.scheme, current_url.hostname, current_url.port or (443 if current_url.scheme == 'https' else 80 if current_url.scheme == 'http' else None)) != self._initial_origin:
            return finish({'status': 'rejected', 'action_ok': False, 'dispatched': False,
                           'reason': 'origin_changed', 'navigation': False, 'started': started})

        # Dừng trước mọi lệnh đầu tiên để không ghi thông tin đăng nhập vào trace.
        if self._login_trace is not None:
            self._login_trace.before_action()

        value = action.get("value")
        target = target_map.get(action.get("target_id"))
        if (link_navigation and self._case_id == 'GH-02' and target
                and before.get('observation_id') == target['observation_id'] == action.get('observation_id')):
            remaining = self._remaining_ms(deadline)
            if remaining < 1:
                return finish({'status': 'timeout', 'action_ok': False, 'dispatched': False,
                               'reason': 'deadline_expired', 'navigation': True, 'started': started})
            try:
                probe = self.page.wait_for_function(_HYDRATED_LINK, arg=target['handle'], timeout=remaining)
                probe.dispose()
            except TimeoutError:
                return finish({'status': 'timeout', 'action_ok': False, 'dispatched': False,
                               'reason': 'link_hydration_timeout', 'navigation': True, 'started': started})
            except Error:
                return finish({'status': 'rejected', 'action_ok': False, 'dispatched': False,
                               'reason': 'target_unavailable', 'navigation': True, 'started': started})
        if (action.get("action") == "fill" and value in ("{{secret:email}}", "{{secret:username}}", "{{secret:password}}")
                and target and before.get("observation_id") == target["observation_id"] == action.get("observation_id")
                and not self._signals["crash"]):
            remaining = self._remaining_ms(deadline)
            if remaining >= 1:
                try:
                    self._wait_hydrated(target["handle"], remaining)
                except TimeoutError:
                    return finish({"status": "timeout", "action_ok": False, "dispatched": False,
                                   "reason": "credential_form_timeout", "navigation": False, "started": started})
                except Error:
                    return finish({"status": "rejected", "action_ok": False, "dispatched": False,
                                   "reason": "target_unavailable", "navigation": False, "started": started})

        options = {'secrets': self._secrets, 'clock': self._clock}
        if self._expected_origin is not None:
            options['expected_origin'] = self._expected_origin
        execution = execute_action(self.page, action, target_map, deadline, **options)
        execution["started"] = started
        if self._fault is not None and execution["dispatched"] and self._remaining_ms(deadline) >= 1:
            try:
                self._fault.after_action(self.page, action, before, deadline=deadline)
            except Error:
                execution.update(status="uncertain", action_ok=False, reason="fault_hook_error")
        if execution["status"] != "ok" or self._signals["crash"]:
            return finish(execution)

        # Tính cửa sổ ổn định chỉ sau khi hiệu ứng nghiệp vụ dự kiến xuất hiện.
        last = None
        since = None
        while self._remaining_ms(deadline) >= 1 and not self._signals["crash"]:
            try:
                post = self._capture(deadline)
            except TimeoutError:
                break
            except Error:
                if self._signals["crash"] or self.page.is_closed():
                    break
                # Ngữ cảnh JS có thể biến mất đổi đường dẫn; thăm dò lại trong ngân sách.
                last, since = None, None
            else:
                observed = post[0]
                stamp = self._clock()
                changed = not link_navigation or observed['url'] != before['url'] or selected.get('href') == before['url']
                if changed and _ready(self._case_id, label, before, observed):
                    fingerprint = _fingerprint(observed)
                    if fingerprint != last:
                        last, since = fingerprint, stamp
                    if self._clock() < deadline and (stamp - since) * 1000 >= self._settle_ms:
                        stable = True
                        break
                else:
                    last, since = None, None
            remaining = self._remaining_ms(deadline)
            if remaining < 1 or self._signals["crash"]:
                break
            try:
                self.page.wait_for_timeout(min(_POLL_MS, remaining))
            except Error:
                if self._signals["crash"] or self.page.is_closed():
                    break
        if not stable:
            execution["reason"] = "observation_timeout"
        return finish(execution)
