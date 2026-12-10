"""Trace Playwright riêng tư; bản mã vẫn có thể chứa dữ liệu nhạy cảm.

Không bật trace cho thao tác đăng nhập hoặc đưa tệp trace lên Git. Bản ZIP thô
chỉ tồn tại trong thư mục hạn chế quyền và được xóa sau khi xác thực DPAPI.
"""

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4


class TraceError(RuntimeError):
    """Lỗi trace chỉ chứa mã an toàn, không chứa dữ liệu hay bí mật."""


class _Blob(ctypes.Structure):
    """Mô tả vùng dữ liệu nhị phân truyền cho Windows DPAPI."""

    _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]


def _dpapi(data: bytes, *, protect: bool) -> bytes:
    """Mã hóa hoặc giải mã bytes bằng tài khoản Windows hiện tại."""
    if os.name != 'nt':
        raise TraceError('trace_dpapi_unavailable')
    data_buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source = _Blob(len(data), data_buffer)
    output = _Blob()
    operation = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    operation.argtypes = (ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                          ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob))
    operation.restype = wintypes.BOOL
    if not operation(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(output)):
        raise TraceError('trace_dpapi_failed')
    free = ctypes.windll.kernel32.LocalFree
    free.argtypes = (ctypes.c_void_p,)
    free.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(output.data, output.size)
    finally:
        ctypes.memset(output.data, 0, output.size)
        free(output.data)


def protect_bytes(data: bytes) -> bytes:
    """Mã hóa nội dung trace cho tài khoản Windows hiện tại."""
    return _dpapi(data, protect=True)


def unprotect_bytes(data: bytes) -> bytes:
    """Giải mã nội dung trace để xác minh hoặc xem cục bộ."""
    return _dpapi(data, protect=False)


def _restrict_directory(directory: Path) -> None:
    """Giới hạn quyền thư mục trước khi cho Playwright ghi ZIP thô."""
    directory.mkdir(parents=True, exist_ok=False)
    if os.name == 'nt':
        identity = subprocess.run(['whoami', '/user', '/fo', 'csv', '/nh'], capture_output=True, text=True, check=True,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        import csv
        sid = next(csv.reader([identity.stdout.strip()]))[1]
        result = subprocess.run(['icacls', str(directory), '/inheritance:r', '/grant:r',
                                 f'*{sid}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F'], capture_output=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:
            raise TraceError('trace_acl_failed')
    else:
        os.chmod(directory, 0o700)


class PrivateTrace:
    """Ghi trace thực, mã hóa DPAPI; caller quản lý phạm vi và dữ liệu giả."""

    def __init__(self, context, local_dir: Path, run_id: str):
        """Tạo tên tệp duy nhất, từ chối mã có ký tự đường dẫn."""
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', run_id):
            raise ValueError('invalid_trace_run_id')
        self.context = context
        self.name = f'{run_id}-{uuid4().hex}'
        self.directory = Path(local_dir) / self.name
        self.raw_path = self.directory / (self.name + '.zip')
        self.encrypted_path = self.directory / (self.name + '.dpapi')
        self.started = False

    def start(self):
        """Bảo vệ thư mục và bắt đầu trace không ảnh/snapshot/source."""
        if self.started:
            raise TraceError('trace_already_started')
        try:
            _restrict_directory(self.directory)
            self.context.tracing.start(screenshots=False, snapshots=False, sources=False)
        except Exception:
            raise TraceError('trace_start_failed') from None
        self.started = True

    def stop(self) -> Path:
        """Lưu, mã hóa, xác minh rồi xóa ZIP; giữ ZIP nếu lỗi mã hóa."""
        if not self.started:
            raise TraceError('trace_not_started')
        try:
            self.context.tracing.stop(path=str(self.raw_path))
        except Exception:
            raise TraceError('trace_capture_failed') from None
        finally:
            self.started = False
        try:
            raw = self.raw_path.read_bytes()
            ciphertext = protect_bytes(raw)
            if unprotect_bytes(ciphertext) != raw:
                raise TraceError('trace_verification_failed')
            with self.encrypted_path.open('xb') as stream:
                stream.write(ciphertext)
                stream.flush()
                os.fsync(stream.fileno())
            if unprotect_bytes(self.encrypted_path.read_bytes()) != raw:
                raise TraceError('trace_verification_failed')
        except Exception:
            raise TraceError('trace_encryption_failed') from None
        # Xóa bản thô chỉ khi bản mã đọc lại từ đĩa đã xác minh thành công.
        self.raw_path.unlink()
        return self.encrypted_path


class LoginTrace:
    """Trace hai đoạn ngoài khoảng nhập và gửi thông tin đăng nhập.

    Khoảng trống giữa hai đoạn là có chủ đích; trace không chứng minh được
    nội dung thao tác đăng nhập. Bản mã vẫn có thể chứa cookie hoặc dữ liệu khác.
    """

    def __init__(self, context, local_dir: Path, run_id: str):
        """Giữ ngữ cảnh và tạo danh sách kết quả riêng cho từng đoạn."""
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,50}', run_id):
            raise ValueError('invalid_trace_run_id')
        self.context, self.local_dir, self.run_id = context, local_dir, run_id
        self.current = None
        self.paths = []
        self.phase = 'new'

    @property
    def active(self):
        """Báo trace hiện đang ghi hay không."""
        return self.current is not None and self.current.started

    @property
    def started(self):
        """Cho caller biết phiên còn cần đóng, kể cả đang tạm dừng."""
        return self.phase not in {'new', 'closed'}

    def _start_segment(self, suffix):
        """Tạo đoạn trace mới với quyền truy cập giới hạn."""
        self.current = PrivateTrace(self.context, self.local_dir, self.run_id + '-' + suffix)
        self.current.start()

    def start(self):
        """Ghi trạng thái sau fixture, trước khi Agent thực hiện lệnh."""
        if self.phase != 'new':
            raise TraceError('trace_already_started')
        self._start_segment('before')
        self.phase = 'before'

    def before_action(self):
        """Dừng trace trước lệnh đầu tiên, không ghi cả giai đoạn nhập/gửi."""
        if self.phase == 'before':
            self.paths.append(self.current.stop())
            self.current = None
            self.phase = 'suspended'

    def after_action(self, result, observation):
        """Chỉ bật lại sau khi đăng nhập ổn định và thấy dấu hiệu tài khoản."""
        if self.phase != 'suspended' or result.get('status') != 'ok' or not result.get('stable'):
            return
        from urllib.parse import urlsplit
        path = urlsplit(observation.get('url', '')).path.rstrip('/')
        names = {str(n.get('name', '')).strip().casefold() for n in observation.get('nodes', [])}
        if path == '/vi/account' and {'hồ sơ', 'đăng xuất'} <= names:
            self._start_segment('after')
            self.phase = 'after'

    def stop(self):
        """Đóng đoạn còn hoạt động; trả danh sách tệp đã mã hóa."""
        if self.phase in {'new', 'closed'}:
            raise TraceError('trace_not_started')
        if self.active:
            self.paths.append(self.current.stop())
        self.phase = 'closed'
        return list(self.paths)
