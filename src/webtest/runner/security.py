"""Đọc khóa cục bộ và che dữ liệu xác thực trước khi tuần tự hóa.

Lớp ghi log và lớp gửi quan sát dùng chung quy tắc che dữ liệu; chỉ lớp gửi quan sát cần giữ định danh hợp lệ.
"""

import base64
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
from urllib.parse import quote, quote_plus


_MASK = "[REDACTED]"
_SECRET_REFERENCES = {"{{secret:email}}", "{{secret:password}}"}
_REFERENCE_FIELDS = {"target_id", "observation_id", "source_id", "source_observation_id", "condition_id", "target_object"}
_REFERENCE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
_SENSITIVE_FIELDS = {
    "accesstoken", "apikey", "auth", "authorization", "clientsecret", "cookie", "cookies",
    "credential", "credentials", "email", "geminiapikey", "googleapikey", "idtoken", "loginkey",
    "loginemail", "loginpassword", "password", "passwordhash", "passwd", "privatekey", "proxyauthorization",
    "pwd", "rawerror", "rawresponse", "refreshtoken", "secret", "sessionid", "sessiontoken", "setcookie",
    "token", "traceback", "xapikey", "xgoogapikey",
}
_EMAIL = re.compile(r"[\w.!#$%'*+^`{|}~-]+(?:@|%40)[\w-]+(?:\.[\w-]+)*", re.IGNORECASE)
_GOOGLE_KEY = re.compile(r"AIza[0-9A-Za-z_-]{35}")
_BEARER = re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+", re.IGNORECASE)
_URL_AUTH = re.compile(r"(https?://)[^/?#@\s]+@", re.IGNORECASE)
_QUERY_SECRET = re.compile(
    r"([?&](?:key|api[-_]?key|(?:access|id|refresh|session)[-_]?token|token|secret|password|email|auth)=)"
    r"[^&#\s\"']+",
    re.IGNORECASE,
)
_ASSIGNED_SECRET = re.compile(
    r"(\b(?:api[-_]?key|(?:access|id|refresh|session)[-_]?token|authorization|cookie|password|passwd|pwd|token)"
    r"[\"']?\s*[:=]\s*)(?:\[REDACTED\]|\"[^\"\n]*\"|'[^'\n]*'|[^,\s;&}\]]+)",
    re.IGNORECASE,
)


def redact(value, secrets=(), *, preserve_references=False):
    """Trả bản sao của dữ liệu với trường nhạy cảm và bí mật đã được che."""
    # Dữ liệu xác thực có thể xuất hiện ở dạng gốc hoặc đã mã hóa cho URL.
    variants = {
        variant
        for secret in secrets if secret
        for variant in (secret, quote(secret, safe=""), quote_plus(secret))
    }
    replacements = sorted(variants, key=len, reverse=True)

    def mask_text(text):
        """Che nội dung xác thực xuất hiện bên trong một chuỗi."""
        if text in _SECRET_REFERENCES:
            return text
        for secret in replacements:
            text = text.replace(secret, _MASK)
        text = _URL_AUTH.sub(r"\1" + _MASK + "@", text)
        text = _BEARER.sub(_MASK, text)
        text = _ASSIGNED_SECRET.sub(r"\1" + _MASK, text)
        text = _QUERY_SECRET.sub(r"\1" + _MASK, text)
        text = _GOOGLE_KEY.sub(_MASK, text)
        return _EMAIL.sub(_MASK, text)

    def public_reference(text):
        """Giữ định danh công khai hợp lệ để Agent có thể trả đúng tham chiếu."""
        return preserve_references and isinstance(text, str) and _REFERENCE_ID.fullmatch(text) and not _GOOGLE_KEY.search(text)

    def mask_value(item):
        """Áp dụng cùng quy tắc cho các giá trị lồng nhau."""
        if isinstance(item, dict):
            safe = {}
            for key, content in item.items():
                if isinstance(key, str):
                    safe_key = key if public_reference(key) else mask_text(key)
                    if re.sub(r"[^a-z0-9]", "", key.casefold()) in _SENSITIVE_FIELDS:
                        safe[safe_key] = _MASK
                        continue
                    if key in _REFERENCE_FIELDS and public_reference(content):
                        safe[safe_key] = content
                        continue
                else:
                    safe_key = key
                safe[safe_key] = mask_value(content)
            return safe
        if isinstance(item, (list, tuple)):
            return [mask_value(entry) for entry in item]
        if isinstance(item, str):
            return mask_text(item)
        if isinstance(item, BaseException):
            return _MASK
        return item

    return mask_value(value)


class CredentialError(RuntimeError):
    """Báo lỗi đọc khóa với mã an toàn cho nhật ký."""


class _DataBlob(ctypes.Structure):
    """Mô tả vùng dữ liệu của Windows DPAPI."""

    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def _decrypt_dpapi(ciphertext: bytes) -> str:
    """Giải mã blob DPAPI bằng phiên Windows hiện tại và giải phóng bộ nhớ."""
    if os.name != "nt":
        raise CredentialError("api_key_unavailable")

    buffer = (ctypes.c_ubyte * len(ciphertext)).from_buffer_copy(ciphertext)
    encrypted = _DataBlob(len(ciphertext), buffer)
    decrypted = _DataBlob()
    unprotect = ctypes.windll.crypt32.CryptUnprotectData
    unprotect.argtypes = (
        ctypes.POINTER(_DataBlob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DataBlob),
    )
    unprotect.restype = wintypes.BOOL
    if not unprotect(ctypes.byref(encrypted), None, None, None, None, 1, ctypes.byref(decrypted)):
        raise CredentialError("api_key_unavailable")

    free = ctypes.windll.kernel32.LocalFree
    free.argtypes = (ctypes.c_void_p,)
    free.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(decrypted.data, decrypted.size).decode("utf-8")
    finally:
        ctypes.memset(decrypted.data, 0, decrypted.size)
        free(decrypted.data)


def load_api_key(path: str | Path | None = None) -> str | None:
    """Đọc GEMINI_API_KEY hoặc giải mã tệp DPAPI cục bộ khi tệp có mặt."""
    supplied = os.environ.get("GEMINI_API_KEY", "").strip()
    if supplied:
        return supplied

    local_file = Path(path) if path is not None else Path(__file__).resolve().parents[3] / ".local/gemini-key.dpapi"
    try:
        encoded = local_file.read_text(encoding="utf-8-sig").strip()
        plaintext = _decrypt_dpapi(base64.b64decode(encoded, validate=True)).strip()
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        raise CredentialError("api_key_unavailable") from None

    if not plaintext:
        raise CredentialError("api_key_unavailable")
    return plaintext
