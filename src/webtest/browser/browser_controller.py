"""Khởi tạo Chromium và thực thi thao tác dựa trên ảnh chụp DOM của bộ điều phối tích hợp."""

import time
from typing import Any, Dict, List, Optional

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from .dom_extractor import DOMExtractor
from .models import DOMNode, DOMSnapshot
from .target_mapper import TargetObjectMapper


class BrowserController:
    """Quản lý vòng đời một phiên Chromium và các định danh của lần quan sát mới nhất."""

    def __init__(
        self,
        headless: bool = True,
        target_mapper: Optional[TargetObjectMapper] = None,
        slow_mo: int = 0,
    ):
        """Lưu cấu hình Chrome và khởi tạo bộ thu DOM dùng chung ánh xạ đích."""
        self.headless = headless
        self.slow_mo = slow_mo
        self.target_mapper = target_mapper or TargetObjectMapper()
        self.extractor = DOMExtractor(self.target_mapper)

        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self.current_snapshot: Optional[DOMSnapshot] = None
        self._snapshot_handles = {}

        # Lưu riêng cảnh báo giao diện, lỗi JavaScript và lỗi HTTP để đối soát.
        self.console_logs: List[Dict[str, Any]] = []
        self.page_errors: List[str] = []
        self.network_errors: List[Dict[str, Any]] = []

    def start(self) -> Page:
        """Khởi chạy Chromium một lần và trả trang của phiên hiện tại."""
        if not self._playwright:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=self.headless,
                slow_mo=self.slow_mo,
            )
            self._context = self._browser.new_context()
            self._page = self._context.new_page()
            self._setup_listeners(self._page)
        return self._page

    def _setup_listeners(self, page: Page) -> None:
        """Thu cảnh báo console, lỗi JavaScript và phản hồi HTTP từ 400 trở lên."""
        page.on(
            "console",
            lambda msg: self.console_logs.append({
                "type": msg.type,
                "text": msg.text,
                "time": time.time(),
            }) if msg.type in ("error", "warning") else None
        )
        page.on(
            "pageerror",
            lambda exc: self.page_errors.append(str(exc))
        )
        page.on(
            "response",
            lambda res: self.network_errors.append({
                "url": res.url,
                "status": res.status,
                "time": time.time(),
            }) if res.status >= 400 else None
        )

    @property
    def page(self) -> Page:
        """Mở phiên Chromium theo nhu cầu nếu chưa có trang hiện hành."""
        if not self._page:
            self.start()
        return self._page

    def navigate(self, url: str, wait_until: str = "load") -> None:
        """Điều hướng và chờ trạng thái tải mà bên gọi yêu cầu."""
        self.page.goto(url, wait_until=wait_until)

    def capture_snapshot(self, observation_id: Optional[str] = None) -> DOMSnapshot:
        """Chụp DOM và giữ handle của các đích tương tác định vị được duy nhất."""
        # Handle chỉ có nghĩa với ảnh chụp hiện tại, kể cả khi CSS selector không đổi.
        for handle in self._snapshot_handles.values():
            handle.dispose()
        self._snapshot_handles = {}
        snapshot = self.extractor.extract_from_page(self.page, observation_id)
        for node in snapshot.nodes:
            if node.is_interactive:
                locator = self.page.locator(node.selector)
                if locator.count() == 1:
                    self._snapshot_handles[node.node_id] = locator.element_handle()
        self.current_snapshot = snapshot
        return snapshot

    def locate_node_by_target(
        self,
        role: str,
        name: str,
        scope: Optional[str] = None,
        entity: Optional[str] = None,
    ) -> Optional[DOMNode]:
        """Chọn đích theo vai trò, nhãn và phạm vi; trả None nếu còn nhập nhằng.
        """
        if not self.current_snapshot:
            self.capture_snapshot()

        candidates = self.current_snapshot.find_nodes(
            role=role,
            name=name,
            scope=scope,
            entity=entity,
        )
        if len(candidates) == 1:
            return candidates[0]
        elif len(candidates) > 1:
            # Nếu nhãn trùng, ưu tiên phạm vi khớp chính xác.
            if scope:
                for cand in candidates:
                    if cand.scope and scope.lower() == cand.scope.lower():
                        return cand
            return None
        return None

    def execute_action(self, action_cmd: Dict[str, Any]) -> Dict[str, Any]:
        """Thực thi lệnh khi ID quan sát và phần tử còn khớp với ảnh chụp."""
        target_id = action_cmd.get("target_id")
        action = action_cmd.get("action")
        value = action_cmd.get("value", "")
        obs_id = action_cmd.get("observation_id")

        if not self.current_snapshot:
            raise RuntimeError("No active snapshot available to execute action")

        if obs_id != self.current_snapshot.observation_id:
            raise ValueError("Stale observation_id")

        node = self.current_snapshot.get_node_by_id(target_id)
        if not node:
            raise ValueError(f"Target node {target_id} not found in current snapshot {self.current_snapshot.observation_id}")

        selector = node.selector
        locator = self.page.locator(selector)
        if locator.count() != 1:
            raise ValueError("Target selector is missing or ambiguous")

        # Một selector đúng vẫn có thể trỏ vào phần tử khác sau khi trang kết xuất lại.
        handle = self._snapshot_handles.get(target_id)
        if not handle or not locator.evaluate("(el, original) => el === original", handle):
            raise ValueError("Target changed since observation")

        if action == "click":
            locator.click()
        elif action == "fill":
            locator.fill(value)
        elif action == "select":
            locator.select_option(value)
        elif action == "check":
            locator.check()
        elif action == "uncheck":
            locator.uncheck()
        else:
            raise ValueError(f"Unsupported action: {action}")

        return {
            "status": "success",
            "action": action,
            "target_id": target_id,
            "selector": selector,
            "scope": node.scope,
        }

    def wait_for_settle(self, settle_ms: int = 200, timeout_ms: int = 3000) -> None:
        """Chờ khoảng ổn định cấu hình; giữ tham số timeout_ms để tương thích."""
        self.page.wait_for_timeout(settle_ms)

    def close(self) -> None:
        """Đóng context, trình duyệt và Playwright theo thứ tự phụ thuộc."""
        if self._context:
            self._context.close()
            self._context = None
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
        self._page = None
        self.current_snapshot = None

