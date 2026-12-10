"""Lưu khóa Gemini được chia sẻ riêng, mã hóa cho người dùng Windows hiện tại."""
import base64
import getpass
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from webtest.runner.private_trace import protect_bytes, unprotect_bytes

KEY_FILE = ROOT / '.local' / 'gemini-key.dpapi'


def main():
    """Kiểm tra khả năng giải mã DPAPI trước khi thay tệp khóa cục bộ."""
    if os.name != 'nt':
        print('Lệnh này cần Windows; trên hệ điều hành khác dùng biến môi trường GEMINI_API_KEY.')
        return 1
    key = getpass.getpass('Dán khóa Gemini được chia sẻ riêng, rồi nhấn Enter (ký tự sẽ không hiện): ').strip()
    if not key:
        print('Không có khóa; cấu hình cũ được giữ nguyên.')
        return 1
    encrypted = protect_bytes(key.encode('utf-8'))
    if unprotect_bytes(encrypted) != key.encode('utf-8'):
        raise RuntimeError('Không xác minh được khóa mã hóa; cấu hình cũ được giữ nguyên.')
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=KEY_FILE.parent, encoding='ascii', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(base64.b64encode(encrypted).decode('ascii'))
        os.replace(temporary, KEY_FILE)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print('Đã lưu khóa mã hóa trên máy này. Lệnh chưa kiểm tra khóa với Gemini.')
    if os.environ.get('GEMINI_API_KEY', '').strip():
        print('Lưu ý: biến GEMINI_API_KEY đang có giá trị và sẽ được ưu tiên hơn khóa vừa lưu.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
