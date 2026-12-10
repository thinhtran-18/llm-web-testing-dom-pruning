"""Tạo tài khoản nghiên cứu dùng riêng trên AuraMart cục bộ."""

import argparse
import json
import os
import re
import secrets
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def main():
    """Tạo và xác nhận một tài khoản thử trên bản AuraMart cục bộ."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3338")
    parser.add_argument("--mail-dir", type=Path, required=True)
    args = parser.parse_args()
    parsed = urlparse(args.base_url)
    if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1"):
        parser.error("Chỉ dùng môi trường thử cục bộ HTTP")
    origin = args.base_url.rstrip("/")
    email = f"research-{secrets.token_hex(6)}@example.test"
    password = secrets.token_urlsafe(24)
    temp = Path(os.environ.get("TEMP", "."))
    with sync_playwright() as playwright:
        request = playwright.request.new_context(base_url=origin, extra_http_headers={"Origin": origin})
        response = request.post("/api/auth/sign-up/email", data={
            "name": "Nghien cuu", "email": email, "password": password, "callbackURL": "/vi/account"
        })
        if not response.ok:
            raise RuntimeError(f"Không tạo được tài khoản thử: HTTP {response.status}")
        verify_url = None
        for _ in range(50):
            for path in args.mail_dir.glob("*.json"):
                try:
                    mail = json.loads(path.read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    continue
                if mail.get("to") == email:
                    match = re.search(r"http://\S+", mail.get("text", ""))
                    if match:
                        verify_url = match.group(0)
                        break
            if verify_url:
                break
            time.sleep(0.2)
        if not verify_url or not verify_url.startswith(origin + "/"):
            raise RuntimeError("Không nhận được liên kết xác minh nội bộ hợp lệ")
        response = request.get(verify_url)
        if not response.ok:
            raise RuntimeError(f"Không xác minh được tài khoản thử: HTTP {response.status}")
        response = request.post("/api/auth/sign-in/email", data={"email": email, "password": password})
        if not response.ok:
            raise RuntimeError(f"Không đăng nhập được tài khoản thử: HTTP {response.status}")
        request.storage_state(path=str(temp / "auramart-research-state.json"))
        (temp / "auramart-research-login.json").write_text(
            json.dumps({"email": email, "password": password}), encoding="utf-8"
        )
        request.dispose()
    print("Đã chuẩn bị tài khoản thử và phiên đăng nhập trong thư mục tạm.")


if __name__ == "__main__":
    main()
