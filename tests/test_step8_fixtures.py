"""Kiểm điều kiện tiêm lỗi và bảo toàn dữ liệu fixture bước 8."""

from copy import deepcopy
from types import SimpleNamespace
import unittest

from demo.step8_auramart import catalog_variant, matching_cart_delete, matches_filtered_catalog, install_fault, Step8FaultController
from demo.auramart_gh02 import SAMSUNG, IPHONE


class Step8FixtureTests(unittest.TestCase):
    """Chỉ tiêm đúng yêu cầu trong phạm vi ca đã chọn."""

    def request(self, method, path, payload=None):
        """Tạo yêu cầu công khai để kiểm bộ nhận diện."""
        return SimpleNamespace(method=method, url='http://127.0.0.1:3338' + path, post_data_json=payload)

    def test_delete_matches_only_drop_samsung_keep_iphone_one(self):
        """Không chặn nhầm reset hoặc tăng/giảm dòng hàng."""
        origin = 'http://127.0.0.1:3338'
        good = {'items': [{'sku': IPHONE, 'quantity': 1}]}
        self.assertTrue(matching_cart_delete(self.request('PUT', '/api/cart?locale=vi', good), origin))
        for body in ({'items': [{'sku': IPHONE, 'quantity': 2}]},
                     {'items': [{'sku': IPHONE, 'quantity': True}]},
                     {'items': [{'sku': SAMSUNG, 'quantity': 1}]},
                     {'items': [{'sku': SAMSUNG, 'quantity': 1}, {'sku': IPHONE, 'quantity': 1}]},
                     {'items': [{'sku': IPHONE, 'quantity': 1}], 'unexpected': True}):
            self.assertFalse(matching_cart_delete(self.request('PUT', '/api/cart?locale=vi', body), origin))
        self.assertFalse(matching_cart_delete(self.request('GET', '/api/cart?locale=vi', good), origin))

    def test_catalog_matches_only_filtered_get_same_origin(self):
        """Lỗi danh sách chỉ áp dụng sau khi lọc mobile, không tác động lượt đầu."""
        origin = 'http://127.0.0.1:3338'
        self.assertTrue(matches_filtered_catalog(self.request('GET', '/api/catalog?locale=vi&category=mobile'), origin))
        for method, path in [('GET', '/api/catalog?locale=vi'), ('POST', '/api/catalog?category=mobile'),
                             ('GET', '/api/catalog?category=mobile&category=other'), ('GET', '/api/catalog/x?category=mobile')]:
            self.assertFalse(matches_filtered_catalog(self.request(method, path), origin))
        remote = self.request('GET', '/api/catalog?category=mobile')
        remote.url = 'http://example.test/api/catalog?category=mobile'
        self.assertFalse(matches_filtered_catalog(remote, origin))

    def payload(self):
        """Danh sách hai dòng đủ để phân biệt kiểm dòng đầu với toàn danh sách."""
        return {'products': [{'id': 'a', 'name': 'A', 'category': {'name': 'Thiết bị di động', 'slug': 'mobile'}},
                             {'id': 'b', 'name': 'B', 'category': {'name': 'Thiết bị di động', 'slug': 'mobile'}}],
                'total': 2, 'page': 1, 'pages': 1, 'categories': [{'slug': 'mobile'}], 'brands': [{'slug': 'x'}]}

    def test_last_row_variant_changes_only_last_category_name(self):
        """Giữ nguyên phản hồi nguồn, sản phẩm đầu và các trường không liên quan."""
        payload = self.payload()
        original = deepcopy(payload)
        changed = catalog_variant(payload, 'LAST_ROW_WRONG')
        self.assertEqual(payload, original)
        self.assertEqual(changed['products'][0], payload['products'][0])
        self.assertEqual(changed['products'][1]['category']['name'], 'Sai danh mục nghiên cứu')
        self.assertEqual(changed['products'][1]['id'], 'b')
        self.assertEqual(changed['categories'], payload['categories'])

    def test_empty_variant_keeps_filter_metadata_and_is_explicitly_empty(self):
        """Danh sách rỗng vẫn có metadata tải hoàn tất và dropdown hoạt động."""
        payload = self.payload()
        changed = catalog_variant(payload, 'EMPTY_RESULTS')
        self.assertEqual(changed['products'], [])
        self.assertEqual((changed['total'], changed['page'], changed['pages']), (0, 1, 1))
        self.assertEqual(changed['categories'], payload['categories'])
        self.assertEqual(len(payload['products']), 2)

    def test_wrong_case_variant_is_rejected_before_installation(self):
        """Không âm thầm gắn lỗi xóa vào tìm kiếm hoặc origin bên ngoài."""
        with self.assertRaises(ValueError):
            install_fault(None, None, 'http://127.0.0.1:3338', 'TK-03', 'DELETE_NO_EFFECT')
        with self.assertRaises(ValueError):
            install_fault(None, None, 'https://example.test', 'GH-06', 'none')

    def test_requested_crash_requires_real_event_before_marking(self):
        """Yêu cầu gây crash không được tự xem là đã tiêm thành công."""
        controller = Step8FaultController(None, None, 'http://127.0.0.1:3338', 'GH-06', 'CRASH')
        controller.on_crash()
        self.assertFalse(controller.metadata()['injected'])
        controller.requested = True
        self.assertFalse(controller.metadata()['injected'])
        controller.on_crash()
        self.assertTrue(controller.metadata()['injected'])

    def test_expired_deadline_prevents_signal_injection(self):
        """Hết thời gian thì không yêu cầu lỗi JS hoặc crash mới."""
        controller = Step8FaultController(None, None, 'http://127.0.0.1:3338', 'GH-06', 'PAGEERROR_ONLY')
        observation = {'url': 'http://127.0.0.1:3338/vi/cart',
                       'nodes': [{'target_id': 'a', 'role': 'button', 'name': 'Xóa'}]}
        controller.after_action(None, {'target_id': 'a', 'action': 'click'}, observation, deadline=0)
        self.assertFalse(controller.requested)
