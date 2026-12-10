"""Xác thực origin dùng khi thiết lập môi trường kiểm thử.

Các trình chạy dùng cùng quy tắc khi đối chiếu cổng và miền đích.
"""
from urllib.parse import urlsplit


def origin_key(value: str) -> tuple[str, str, int]:
    """Chuẩn hóa scheme, host và cổng của URL tuyệt đối."""
    try:
        url = urlsplit(value)
        if url.scheme not in {'http', 'https'} or not url.hostname or url.username is not None or url.password is not None:
            raise ValueError('invalid_origin')
        port = url.port if url.port is not None else (443 if url.scheme == 'https' else 80)
        # Chỉ môi trường thử nghiệm loopback được phép dùng HTTP.
        if port == 0 or (url.scheme == 'http' and url.hostname not in {'localhost', '127.0.0.1', '::1'}):
            raise ValueError('invalid_origin')
        return url.scheme, url.hostname, port
    except ValueError as exc:
        raise ValueError('invalid_origin') from exc


def normalize_origin(value: str) -> str:
    """Chỉ nhận origin không chứa path, query hoặc fragment."""
    url = urlsplit(value)
    scheme, host, port = origin_key(value)
    if url.path not in {'', '/'} or url.query or url.fragment:
        raise ValueError('invalid_origin')
    host = f'[{host}]' if ':' in host else host
    default = 443 if scheme == 'https' else 80
    return f'{scheme}://{host}' + (f':{port}' if port != default else '')
