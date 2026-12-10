"""Oracle trực tiếp cho demo Playwright, kèm lớp tương thích chấm nhiều điều kiện.

Các hàm demo tự chờ trên trang; runner chính chấm bằng chứng đã giữ qua evaluate_step.
"""

import re
from typing import List, TypedDict, Optional, Any, Dict
from playwright.sync_api import Page, Locator, ConsoleMessage, Response, TimeoutError

class TraceLog(TypedDict, total=False):
    """Các trường sự kiện có thể khác nhau giữa lỗi trang, mạng và Oracle."""

    type: str
    condition_id: Optional[str]
    message: Optional[str]
    text: Optional[str]
    status: Optional[int]
    url: Optional[str]
    expected: Optional[Any]
    actual: Optional[Any]
    expectedPath: Optional[str]
    actualUrl: Optional[str]


class TestOracle:
    """Oracle trực tiếp và nhật ký chẩn đoán của một trang Playwright."""

    def __init__(self, page: Page):
        """Gắn trang và khởi tạo cửa sổ chờ cùng nhật ký của lượt chạy."""
        self.page: Page = page
        # Cửa sổ chờ (đơn vị: milliseconds)
        self.ACTION_WAIT: int = 5000
        self.ORACLE_WAIT: int = 10000
        self.NAVIGATION_WAIT: int = 30000

        self.trace_logs: List[TraceLog] = []

    # PHẦN 1: GHI SỰ KIỆN CỦA TRANG (EVENT LISTENERS)
    def attach_event_listeners(self) -> None:
        """Đăng ký callback để thu sự kiện trang, console và phản hồi HTTP."""

        # Ngoại lệ JavaScript được ghi riêng với sự kiện trang sập.
        def handle_page_error(exception: Exception) -> None:
            """Lưu ngoại lệ JavaScript để đối soát hành vi của trang."""
            self.trace_logs.append({
                "type": "PageError",
                "message": str(exception)
            })

        def handle_crash(*_args: Any) -> None:
            """Đánh dấu trình duyệt báo sập để phân biệt với hết thời hạn chờ."""
            self.trace_logs.append({"type": "Crash", "message": "Trang trình duyệt bị sập"})

        def handle_console(msg: ConsoleMessage) -> None:
            """Chỉ lưu thông báo console ở mức lỗi."""
            if msg.type == "error":
                self.trace_logs.append({
                    "type": "ConsoleError",
                    "text": msg.text
                })

        def handle_response(response: Response) -> None:
            """Lưu URL và mã phản hồi HTTP từ 400 trở lên."""
            if response.status >= 400:
                self.trace_logs.append({
                    "type": "NetworkError",
                    "status": response.status,
                    "url": response.url
                })

        self.page.on("pageerror", handle_page_error)
        self.page.on("crash", handle_crash)
        self.page.on("console", handle_console)
        self.page.on("response", handle_response)

    def get_traces(self) -> List[TraceLog]:
        """Trả nhật ký chẩn đoán đã thu theo thứ tự xảy ra."""
        return self.trace_logs


    # PHẦN 2: CÁC HÀM ORACLE ĐỐI CHIẾU TRẠNG THÁI

    def oracle_presence(self, selector: str, expect_visible: bool = True) -> str:
        """Chờ phần tử đầu tiên hiển thị hoặc ẩn theo kỳ vọng."""
        try:
            locator: Locator = self.page.locator(selector).first
            state = "visible" if expect_visible else "hidden"

            locator.wait_for(state=state, timeout=self.ORACLE_WAIT)
            return "PASS"
        except TimeoutError:
            return "ONR"

    def oracle_text_match(self, selector: str, expected_text: str, exact_match: bool = False) -> str:
        """Đối chiếu văn bản phần tử đầu tiên theo chế độ bằng hoặc chứa."""
        try:
            locator: Locator = self.page.locator(selector).first
            locator.wait_for(state="visible", timeout=self.ORACLE_WAIT)

            actual_text = locator.inner_text().strip()
            is_match = (actual_text == expected_text) if exact_match else (expected_text in actual_text)

            if is_match:
                return "PASS"
            else:
                self.trace_logs.append({
                    "type": "OracleMismatch",
                    "expected": expected_text,
                    "actual": actual_text
                })
                return "ONR"
        except TimeoutError:
            return "NLE"

    def oracle_text_match_all(self, selector: str, expected_text: str, exact_match: bool = False) -> str:
        """Kiểm tất cả kết quả và ghi vị trí của phần tử đầu tiên không khớp."""
        try:
            locator: Locator = self.page.locator(selector)
            locator.first.wait_for(state="visible", timeout=self.ORACLE_WAIT)

            all_texts = [t.strip() for t in locator.all_inner_texts()]
            if not all_texts:
                return "ONR"

            for idx, actual_text in enumerate(all_texts):
                is_match = (actual_text == expected_text) if exact_match else (expected_text in actual_text)
                if not is_match:
                    self.trace_logs.append({
                        "type": "OracleMismatch",
                        "message": f"Phần tử thứ {idx + 1} không khớp",
                        "expected": expected_text,
                        "actual": actual_text
                    })
                    return "ONR"
            return "PASS"
        except TimeoutError:
            return "NLE"

    def oracle_increase_decrease(self, selector: str, before_value: int, expected_diff: int) -> str:
        """So sánh số đầu tiên trong văn bản với giá trị sau thay đổi kỳ vọng."""
        try:
            locator: Locator = self.page.locator(selector).first
            locator.wait_for(state="visible", timeout=self.ORACLE_WAIT)

            actual_text = locator.inner_text().strip()
            # Chỉ số đầu tiên tham gia phép so sánh; không cần thu các số còn lại.
            number = re.search(r"\d+", actual_text)
            if number is None:
                return "ONR"

            after_value = int(number.group())
            expected_after = before_value + expected_diff

            if after_value == expected_after:
                return "PASS"
            else:
                self.trace_logs.append({
                    "type": "OracleMismatch",
                    "expected": expected_after,
                    "actual": after_value
                })
                return "ONR"
        except TimeoutError:
            return "NLE"

    def oracle_url(self, expected_path: str) -> str:
        """Chờ mạng ổn định rồi phân biệt sai đường dẫn, crash và hết hạn chờ."""
        try:
            self.page.wait_for_load_state("networkidle", timeout=self.NAVIGATION_WAIT)
            current_url = self.page.url

            if expected_path in current_url:
                return "PASS"
            else:
                self.trace_logs.append({
                    "type": "OracleMismatch",
                    "expectedPath": expected_path,
                    "actualUrl": current_url
                })
                return "NLE"
        except TimeoutError:
            has_crash = any(
                log.get("type") == "Crash"
                for log in self.trace_logs
            )
            if has_crash:
                return "Crash"

            self.trace_logs.append({
                "type": "NavigationTimeout",
                "message": "Hết hạn Navigation Wait (30s) nhưng trang chưa đạt trạng thái ổn định",
                "actualUrl": self.page.url
            })
            return "INCONCLUSIVE"


    # PHẦN 3: CHẤM CA NHIỀU ĐIỀU KIỆN & GHI LỖI HỆ THỐNG (ĐỐI SOÁT GĐ 3 & 4)

    def record_system_issue(self, issue_type: str, expected: Any = None, actual: Any = None, message: str = "") -> str:
        """
        Ghi nhận các lượt Agent bấm sai phần tử ('AgentWrongAction')
        hoặc bộ lọc DOM cắt mất bằng chứng ('MissingEvidence').
        """
        self.trace_logs.append({
            "type": issue_type,
            "message": message,
            "expected": expected,
            "actual": actual
        })
        return "INCONCLUSIVE"

    def evaluate_conditions(
        self,
        conditions: List[Dict[str, Any]],
        pruned_dom_targets: Optional[List[str]] = None,
        *,
        before: Optional[Dict[str, Dict[str, Any]]] = None,
        after: Optional[Dict[str, Dict[str, Any]]] = None,
        action_ok: Optional[bool] = None,
    ) -> str:
        """Ủy quyền cùng Oracle chính; đường gọi cũ được hiểu là đã hết cửa sổ chờ."""
        # pruned_dom_targets giữ tương thích; kết luận cần bằng chứng before/after.
        from src.webtest.runner.oracle_adapter import evaluate_step
        result = evaluate_step({'conditions': conditions},
                               {'before': before or {}, 'after': after or {}},
                               {'action_ok': action_ok, 'stable': True, 'milestone_reached': True,
                                'deadline_exhausted': True,
                                'signals': {'crash': any(log.get('type') == 'Crash' for log in self.trace_logs)}})
        self.trace_logs.extend(result.get('details', []))
        if result['verdict'] == 'INCONCLUSIVE':
            self.record_system_issue('MissingEvidence', message=result['reason'])
        return 'Crash' if result['verdict'] == 'CRASH' else result['verdict']
