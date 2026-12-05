"""Mở trình duyệt cho thành viên đăng nhập và lưu phiên thử cục bộ."""
import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from webtest.runner.environment import normalize_origin
from playwright.sync_api import sync_playwright


def target_state(state, origin):
    """Chỉ xuất cookie và localStorage thuộc website thử."""
    host = urlsplit(origin).hostname
    return {'cookies': [c for c in state['cookies'] if c['domain'].lstrip('.').lower() == host],
            'origins': [o for o in state['origins'] if o['origin'] == origin]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='https://aura-mart-seven.vercel.app')
    parser.add_argument('--output', type=Path, default=ROOT / '.local/auramart-online/storage-state.json')
    args = parser.parse_args()
    origin = normalize_origin(args.base_url)
    if origin != 'https://aura-mart-seven.vercel.app':
        raise SystemExit('Chế độ online hiện chỉ hỗ trợ AuraMart đã cấu hình.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(origin + '/vi/sign-in', wait_until='domcontentloaded')
        input('Đăng nhập tài khoản thử trên trình duyệt, rồi quay lại đây nhấn Enter: ')
        status = context.request.get(origin + '/api/cart?locale=vi').status
        if status != 200:
            raise SystemExit(f'Chưa xác nhận được đăng nhập (HTTP {status}); không lưu phiên.')
        args.output.write_text(json.dumps(target_state(context.storage_state(), origin)), encoding='utf-8')
        print('Đã lưu phiên cục bộ. Không chia sẻ hoặc commit tệp phiên.')
        print('Có thể đóng trình duyệt sau khi xem.')
        while browser.is_connected() and not page.is_closed():
            page.wait_for_timeout(1000)


if __name__ == '__main__':
    main()
