"""Mở trình duyệt cho thành viên đăng nhập và lưu phiên thử cục bộ."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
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


def chrome_export_script(origin, output):
    """Mã chạy qua browser-use; chỉ xuất phiên của origin đang xác thực."""
    return f'''\
import json
from pathlib import Path
from urllib.parse import urlsplit
origin = {json.dumps(origin)}
output = Path({json.dumps(str(Path(output).resolve()))})
tabs = [tab for tab in list_tabs() if urlsplit(tab.get('url', '')).scheme == 'https'
        and urlsplit(tab.get('url', '')).netloc == urlsplit(origin).netloc]
if tabs:
    target = tabs[0]['targetId']
    switch_tab(target)
else:
    new_tab(origin + '/vi/sign-in')
    target = current_tab()
activate_tab(target)
status = js("fetch('/api/cart?locale=vi').then(r => r.status)")
if status == 200:
    allowed = {{'name', 'value', 'domain', 'path', 'expires', 'httpOnly', 'secure', 'sameSite'}}
    cookies = cdp('Network.getCookies', urls=[origin])['cookies']
    cookies = [{{k:v for k,v in c.items() if k in allowed}} for c in cookies
               if c['domain'].lstrip('.').lower() == urlsplit(origin).hostname]
    storage = js('Object.entries(localStorage).map(([name,value])=>({{name,value}}))')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({{'cookies':cookies,'origins':[{{'origin':origin,'localStorage':storage}}]}}), encoding='utf-8')
print('AURAMART_SESSION_STATUS=' + str(status))
'''


def export_from_chrome(origin, output):
    """Kết nối Chrome đang mở qua browser-use, không in state hay token."""
    command = shutil.which('browser-use') or next((str(p) for p in
              (Path(sys.executable).parent / 'browser-use.exe', Path(sys.executable).parent / 'browser-use')
              if p.is_file()), None)
    if not command:
        raise SystemExit('Cần cài browser-use để dùng --from-chrome; xem hướng dẫn online.')
    script = chrome_export_script(origin, output)
    for attempt in range(2):
        result = subprocess.run([command], input=script, text=True, capture_output=True, encoding='utf-8')
        if result.returncode != 0:
            raise SystemExit('Không kết nối được Chrome; kiểm tra browser-use --doctor và quyền remote debugging.')
        if 'AURAMART_SESSION_STATUS=200' in result.stdout:
            print('Đã lưu phiên AuraMart cục bộ; không chia sẻ tệp phiên.')
            return
        if attempt == 0:
            input('Đăng nhập tài khoản thử trong Chrome rồi nhấn Enter tại terminal: ')
    raise SystemExit('Chưa xác nhận được phiên AuraMart trong Chrome; không lưu phiên mới.')


def main():
    """Xác minh phiên của tài khoản thử trước khi lưu trạng thái cục bộ."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='https://aura-mart-seven.vercel.app')
    parser.add_argument('--output', type=Path, default=ROOT / '.local/auramart-online/storage-state.json')
    parser.add_argument('--from-chrome', action='store_true', help='Dùng Chrome đang đăng nhập qua browser-use.')
    args = parser.parse_args()
    origin = normalize_origin(args.base_url)
    if origin != 'https://aura-mart-seven.vercel.app':
        raise SystemExit('Chế độ online hiện chỉ hỗ trợ AuraMart đã cấu hình.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.from_chrome:
        export_from_chrome(origin, args.output)
        return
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
