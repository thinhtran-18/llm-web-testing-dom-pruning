"""Lưu sự kiện đã che bí mật và kết luận gốc cho một lượt chạy.

Sự kiện được nối vào JSONL; kết luận gốc dùng tệp chỉ tạo một lần.
"""

import json
from pathlib import Path

from .security import redact


class RunLogger:
    """Ghi sự kiện nối tiếp và tạo kết quả gốc đúng một lần."""

    def __init__(self, directory: str | Path, *, secrets=()):
        """Tạo thư mục và xác định hai tệp đầu ra của lượt chạy."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.events_path = directory / "events.jsonl"
        self.result_path = directory / "result.json"
        self._secrets = tuple(secrets)

    def write(self, event: dict) -> None:
        """Nối một dòng sự kiện đã che bí mật vào nhật ký."""
        line = json.dumps(redact(event, self._secrets), ensure_ascii=False)
        with self.events_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(line + "\n")

    def save_result(self, result: dict) -> None:
        """Lưu kết luận đã che bí mật, báo lỗi nếu kết luận gốc đã có."""
        payload = json.dumps(redact(result, self._secrets), ensure_ascii=False, indent=2)
        # Chế độ x từ chối ghi đè ngay cả khi hai tiến trình dùng cùng thư mục.
        with self.result_path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload + "\n")
