"""Fixture và biến thể lỗi bước 8, chỉ tác động AuraMart HTTP cục bộ."""

from copy import deepcopy
import time
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Error

from demo.agent_auramart import _local_origin, prepare_case, install_fault as install_legacy_fault
from demo.auramart_gh02 import IPHONE


def prepare(context, page, origin, case_id):
    """Reset bằng fixture hiện có; runner chịu trách nhiệm phiên đăng nhập."""
    return prepare_case(context, page, _local_origin(origin), case_id)


def matching_cart_delete(request, origin):
    """Nhận đúng yêu cầu xóa Samsung nhưng giữ iPhone số lượng một."""
    if request.method != 'PUT' or request.url != origin + '/api/cart?locale=vi':
        return False
    try:
        payload = request.post_data_json
    except (ValueError, Error):
        return False
    return (payload == {'items': [{'sku': IPHONE, 'quantity': 1}]}
            and type(payload['items'][0]['quantity']) is int)


def matches_filtered_catalog(request, origin):
    """Chỉ nhận GET danh sách sau khi áp dụng bộ lọc mobile ở đúng origin."""
    address = urlsplit(request.url)
    return (request.method == 'GET' and f'{address.scheme}://{address.netloc}' == origin
            and address.path == '/api/catalog' and parse_qs(address.query).get('category') == ['mobile'])


def catalog_variant(payload, variant):
    """Tạo bản lỗi trên bản sao, giữ metadata và các thuộc tính sản phẩm khác."""
    if not isinstance(payload, dict) or not isinstance(payload.get('products'), list):
        raise ValueError('invalid_catalog_payload')
    result = deepcopy(payload)
    if variant == 'LAST_ROW_WRONG':
        if len(result['products']) < 2 or not isinstance(result['products'][-1].get('category'), dict):
            raise ValueError('last_row_variant_requires_multiple_products')
        result['products'][-1]['category']['name'] = 'Sai danh mục nghiên cứu'
    elif variant == 'EMPTY_RESULTS':
        result.update(products=[], total=0, page=1, pages=1)
    else:
        raise ValueError('unsupported_catalog_variant')
    return result


class Step8FaultController:
    """Ghi đã tiêm lỗi khi có tác động hoặc tín hiệu thực sự, không chỉ khi yêu cầu."""

    def __init__(self, page, context, origin, case_id, variant):
        """Giữ trạng thái của một tab và một biến thể riêng biệt."""
        self.page, self.context, self.origin = page, context, origin
        self.case_id, self.variant = case_id, variant
        self.injected = False
        self.requested = False

    def metadata(self):
        """Trả metadata kiểm lỗi riêng cho harness, không đưa vào Agent."""
        return {'fault': self.variant, 'injected': self.injected}

    def mark_injected(self):
        """Nhận xác nhận từ móc giao diện sau khi thay màn hình."""
        self.injected = True

    def on_crash(self, *_):
        """Chỉ xác nhận crash nếu chính ca này đã yêu cầu gây crash."""
        if self.variant == 'CRASH' and self.requested:
            self.injected = True

    def on_pageerror(self, *_):
        """Lỗi JS xác nhận biến thể pageerror, không giả làm crash."""
        if self.variant == 'PAGEERROR_ONLY' and self.requested:
            self.injected = True

    def intercept_delete(self, route):
        """Trả giỏ trước khi xóa và không gửi yêu cầu thay đổi tới máy chủ."""
        if not matching_cart_delete(route.request, self.origin):
            route.continue_()
            return
        response = self.context.request.get(self.origin + '/api/cart?locale=vi')
        if not response.ok:
            route.continue_()
            return
        route.fulfill(status=200, content_type='application/json', body=response.text())
        self.injected = True

    def intercept_catalog(self, route):
        """Sửa phản hồi lọc ở đúng thời điểm, không sửa lượt tải danh sách đầu."""
        if not matches_filtered_catalog(route.request, self.origin):
            route.continue_()
            return
        response = route.fetch()
        if not response.ok:
            route.fulfill(response=response)
            return
        changed = catalog_variant(response.json(), self.variant)
        route.fulfill(response=response, json=changed)
        self.injected = True

    def after_action(self, page, action, observation, *, deadline=None):
        """Gây tín hiệu sau đúng cú bấm Xóa, trong phần ngân sách còn lại."""
        if self.requested or self.variant not in {'PAGEERROR_ONLY', 'CRASH'} or action.get('action') != 'click':
            return
        if urlsplit(observation.get('url', '')).path.rstrip('/') != '/vi/cart':
            return
        selected = next((n for n in observation.get('nodes', []) if n.get('target_id') == action.get('target_id')), {})
        if selected.get('role') != 'button' or selected.get('name') != 'Xóa':
            return
        if deadline is not None and time.monotonic() >= deadline:
            return
        self.requested = True
        if self.variant == 'PAGEERROR_ONLY':
            page.evaluate("() => setTimeout(() => { throw new Error('STEP8_PAGEERROR_ONLY'); }, 0)")
            return
        remaining_ms = 1000 if deadline is None else max(1, min(1000, (deadline - time.monotonic()) * 1000))
        try:
            page.goto('chrome://crash', timeout=remaining_ms)
        except Error:
            pass


def install_fault(page, context, origin, case_id, variant):
    """Cài biến thể theo ca và từ chối mọi origin bên ngoài máy cục bộ."""
    origin = _local_origin(origin)
    allowed = {'none': {'DN-01', 'GH-02', 'TT-03', 'GH-06', 'TK-03'},
               'DELETE_NO_EFFECT': {'GH-06'}, 'FATAL_SCREEN': {'GH-06'},
               'PAGEERROR_ONLY': {'GH-06'}, 'CRASH': {'GH-06'},
               'LAST_ROW_WRONG': {'TK-03'}, 'EMPTY_RESULTS': {'TK-03'}}
    if case_id in {'DN-01', 'GH-02', 'TT-03'} and variant in {'L-01', 'L-02', 'L-07', 'L-09', 'L-11', 'CRASH'}:
        return install_legacy_fault(page, context, origin, variant)
    if variant not in allowed or case_id not in allowed[variant]:
        raise ValueError('variant_requires_matching_case')
    controller = Step8FaultController(page, context, origin, case_id, variant)
    if variant == 'DELETE_NO_EFFECT':
        page.route(origin + '/api/cart?locale=vi', controller.intercept_delete)
    elif variant in {'LAST_ROW_WRONG', 'EMPTY_RESULTS'}:
        page.route(origin + '/api/catalog?**', controller.intercept_catalog)
    elif variant == 'PAGEERROR_ONLY':
        page.on('pageerror', controller.on_pageerror)
    elif variant == 'CRASH':
        page.on('crash', controller.on_crash)
    elif variant == 'FATAL_SCREEN':
        page.expose_function('__step8MarkInjected', controller.mark_injected)
        # Chặn sự kiện trước React để lỗi màn hình không làm mất hàng trên máy chủ.
        page.evaluate("""() => {
            for (const row of document.querySelectorAll('article.cart-row')) {
                if (!row.querySelector('h3')?.textContent.includes('Samsung Galaxy S24 Ultra')) continue;
                const button = [...row.querySelectorAll('button')].find(el => el.textContent.trim() === 'Xóa');
                button?.addEventListener('click', event => {
                    event.preventDefault(); event.stopImmediatePropagation();
                    document.open();
                    document.write('<!doctype html><html lang="vi"><body><main data-app-fatal="true"><h1>Lỗi máy chủ thử nghiệm</h1></main></body></html>');
                    document.close();
                    void window.__step8MarkInjected();
                }, true);
            }
        }""")
    return controller
