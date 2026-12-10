"""Kiểm tra và thực thi lệnh v0.1 trong phạm vi trang và ảnh chụp đã được xác nhận."""

import re
import time
from urllib.parse import urlsplit

from playwright.sync_api import Error, TimeoutError

from .snapshot import _PREFLIGHT, current_observation, page_signals
from ..runner.environment import origin_key, normalize_origin

_OPERATIONS = {"click", "fill", "select", "check", "uncheck"}
_VALUE_OPERATIONS = {"fill", "select"}
_LOGIN_REFS = {"{{secret:email}}": "email", "{{secret:username}}": "username", "{{secret:password}}": "password"}
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def _valid_command(action):
    """Kiểm tra cấu trúc lệnh và kiểu dữ liệu trước khi tìm đích."""
    if not isinstance(action, dict) or action.get("schema_version") != "0.1":
        return False
    operation = action.get("action")
    if not isinstance(operation, str) or operation not in _OPERATIONS:
        return False
    fields = {"schema_version", "observation_id", "target_id", "action"}
    if operation in _VALUE_OPERATIONS:
        fields.add("value")
        if not isinstance(action.get("value"), str):
            return False
    return action.keys() == fields and all(
        isinstance(action[field], str) and _IDENTIFIER.fullmatch(action[field])
        for field in ("observation_id", "target_id")
    )


def _local_origin(url):
    """Trả bộ ba origin HTTP cục bộ để đối chiếu trước điều hướng."""
    try:
        parsed = urlsplit(url)
        if (parsed.scheme not in {"http", "https"} or parsed.username is not None
                or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}):
            return None
        port = parsed.port if parsed.port is not None else {"http": 80, "https": 443}[parsed.scheme]
        return parsed.scheme, parsed.hostname, port
    except ValueError:
        return None


def execute_action(page, action, target_map, deadline, *, secrets=None, clock=time.monotonic, expected_origin=None):
    """Xác minh và thực thi lệnh trong ngân sách còn lại."""
    started = clock()
    dispatched = False
    navigation = False

    def result(status, reason, *, finished=None):
        """Tạo biên bản chứa mã kết quả và thời điểm, bỏ dữ liệu nhập."""
        return {
            "status": status, "dispatched": dispatched, "action_ok": status == "ok",
            "reason": reason, "navigation": navigation, "started": started,
            "finished": clock() if finished is None else finished,
        }

    if started >= deadline:
        return result("timeout", "deadline_expired")
    if not _valid_command(action):
        return result("rejected", "invalid_action")
    signals = page_signals(page)
    if signals["crash"]:
        return result("crash", "page_crashed")
    if page.is_closed():
        return result("rejected", "page_closed")
    entry = target_map.get(action["target_id"])
    observation_id = action["observation_id"]
    if observation_id != current_observation(page):
        return result("rejected", "stale_observation")
    if not entry or entry["observation_id"] != observation_id:
        return result("rejected", "unknown_target")
    operation = action["action"]
    if operation not in entry["actions"]:
        return result("rejected", "unsupported_action")
    value = action.get("value")
    secret_fill = False
    if value is not None and "{{secret:" in value:
        kind = _LOGIN_REFS.get(value)
        if (operation != "fill" or not kind or kind != entry["fingerprint"]["secretKind"]
                or not isinstance((secrets or {}).get(kind), str) or not secrets[kind]):
            return result("rejected", "invalid_secret_reference")
        value = secrets[kind]
        secret_fill = True

    # Kiểm tra lại đúng phần tử ngay trước thao tác vì DOM có thể đổi sau khi chụp.
    handle = entry["handle"]
    remaining = (deadline - clock()) * 1000
    if remaining < 1:
        return result("timeout", "deadline_expired")
    try:
        probe = page.wait_for_function(_PREFLIGHT, arg=handle, timeout=remaining)
        try:
            actual = probe.json_value()
        finally:
            probe.dispose()
    except TimeoutError:
        return result("timeout", "preflight_timeout")
    except Error:
        if signals["crash"]:
            return result("crash", "page_crashed")
        return result("rejected", "target_unavailable")
    if not actual["connected"]:
        return result("rejected", "target_detached")
    if not actual["displayed"]:
        return result("rejected", "target_hidden")
    if actual["disabled"]:
        return result("rejected", "target_disabled")
    if actual["fingerprint"] != entry["fingerprint"] or operation not in actual["actions"]:
        return result("rejected", "target_changed")

    url_before = page.url
    fingerprint = actual["fingerprint"]
    local_origin = _local_origin(url_before)

    def allowed_origin(destination):
        """Chấp nhận đích cùng origin đã cấu hình hoặc cùng origin cục bộ."""
        if expected_origin is None:
            return local_origin is not None and _local_origin(destination) == local_origin
        try:
            trusted = origin_key(normalize_origin(expected_origin))
            return origin_key(url_before) == trusted == origin_key(destination)
        except ValueError:
            return False
    if secret_fill or (operation == "click" and actual.get("credentialSubmit")):
        if not actual.get("credentialFormReady"):
            return result("rejected", "unsafe_credential_form")
        if secret_fill and not allowed_origin(actual["credentialFormAction"]):
            return result("rejected", "unsafe_destination")
    if operation == "click":
        for destination in (fingerprint["href"], fingerprint["formAction"]):
            if destination and not allowed_origin(destination):
                return result("rejected", "unsafe_destination")
    remaining = (deadline - clock()) * 1000
    if remaining < 1:
        return result("timeout", "deadline_expired")

    navigation = operation == "click" and bool(entry["navigation"])
    # Sau bước này timeout không chứng minh rằng thao tác chưa tác động lên ứng dụng.
    dispatched = True
    try:
        if operation == "fill":
            handle.fill(value, timeout=remaining)
        elif operation == "select":
            handle.select_option(value=value, timeout=remaining)
        else:
            getattr(handle, operation)(timeout=remaining)
    except TimeoutError:
        navigation = navigation or page.url != url_before
        return result("uncertain", "dispatch_timeout")
    except Error:
        navigation = navigation or page.url != url_before
        if signals["crash"]:
            return result("crash", "page_crashed")
        return result("uncertain", "dispatch_error")

    navigation = navigation or page.url != url_before
    finished = clock()
    if signals["crash"]:
        return result("crash", "page_crashed", finished=finished)
    if finished >= deadline:
        return result("uncertain", "deadline_expired", finished=finished)
    return result("ok", "completed", finished=finished)
