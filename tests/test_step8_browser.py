"""Kiểm bằng chứng vắng mặt, danh sách và tín hiệu trong Chromium ngoại tuyến."""

import unittest

from playwright.sync_api import sync_playwright
from src.webtest.browser.snapshot import capture_snapshot, page_signals


class Step8BrowserTests(unittest.TestCase):
    """Bằng chứng chỉ được tạo khi phạm vi quan sát có nguồn rõ ràng."""

    @classmethod
    def setUpClass(cls):
        """Dùng một Chromium cho bộ thử và luôn dọn tài nguyên."""
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        """Tạo tab riêng để các sự kiện không lẫn giữa ca."""
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)

    def capture(self, markup, path='/'):
        """Phục vụ HTML tại origin local giả mà không gửi mạng."""
        self.page.route('http://127.0.0.1:3338/**', lambda route: route.fulfill(content_type='text/html; charset=utf-8', body=markup))
        self.page.goto('http://127.0.0.1:3338' + path)
        return capture_snapshot(self.page)

    def evidence(self, observation, name):
        """Lấy nút bằng chứng theo định danh nghiệp vụ."""
        return next(n for n in observation['nodes'] if n.get('target_object') == name)

    def test_cart_absence_has_complete_provenance(self):
        """Không có Samsung trong vùng giỏ đã tải đủ có bằng chứng vắng thật."""
        obs, _ = self.capture('<main><article class="cart-row"><h3>Điện thoại Apple iPhone 16</h3></article></main>', '/vi/cart')
        node = self.evidence(obs, 'cart_item_presence_samsung_s24_ultra')
        self.assertFalse(node['present'])
        self.assertFalse(node['visible'])
        self.assertTrue(node['proof']['complete'])
        self.assertEqual(node['proof']['observation_id'], obs['observation_id'])
        self.assertEqual(node['source_observation_id'], obs['observation_id'])

    def test_loading_cart_does_not_prove_absence(self):
        """Vùng giỏ đang tải không được khai báo phần tử không tồn tại."""
        obs, _ = self.capture('<main><div class="loading-state">Đang tải</div></main>', '/vi/cart')
        self.assertFalse(any(n.get('target_object', '').startswith('cart_item_presence_') for n in obs['nodes']))

    def test_declared_presence_distinguishes_hidden_from_absent(self):
        """Phần tử ẩn vẫn có mặt trong DOM, chứng minh khác phần tử bị xóa."""
        obs, targets = self.capture('<section data-observation-region="cart" data-loaded="true" data-expected-keys="present-item,missing-item"><div data-object-key="present-item" hidden>Hàng A</div></section>')
        hidden = self.evidence(obs, 'present-item')
        absent = self.evidence(obs, 'missing-item')
        self.assertTrue(hidden['present'])
        self.assertFalse(hidden['visible'])
        self.assertFalse(absent['present'])
        self.assertNotIn(hidden['target_id'], targets)

    def test_hidden_declared_target_is_readonly_witness(self):
        """Không tạo handle thao tác cho phần tử bị ẩn được khai báo."""
        obs, targets = self.capture('<button hidden data-target-object="dialog-control">Ẩn</button>')
        node = self.evidence(obs, 'dialog-control')
        self.assertTrue(node['present'])
        self.assertFalse(node['visible'])
        self.assertEqual(node['actions'], [])
        self.assertNotIn(node['target_id'], targets)

    def test_collection_keeps_every_row_and_complete_proof(self):
        """Dòng sai cuối danh sách vẫn có trong giá trị đưa cho bộ lọc."""
        obs, _ = self.capture('<div data-collection="search_results" data-loaded="true"><p data-row-id="a">Samsung A</p><p data-row-id="b">iPhone B</p></div>')
        node = self.evidence(obs, 'search_results')
        self.assertEqual(node['value'], ['Samsung A', 'iPhone B'])
        self.assertEqual(node['proof']['ids'], ['a', 'b'])
        self.assertEqual(node['proof']['total'], 2)
        self.assertTrue(node['proof']['complete'])

    def test_empty_collection_requires_loaded_marker(self):
        """Rỗng đã tải đủ khác với danh sách đang tải dở."""
        obs, _ = self.capture('<div data-collection="search_results" data-loaded="false"></div>')
        self.assertFalse(self.evidence(obs, 'search_results')['proof']['complete'])
        self.page.locator('[data-collection]').evaluate("el => el.dataset.loaded = 'true'")
        obs, _ = capture_snapshot(self.page)
        node = self.evidence(obs, 'search_results')
        self.assertEqual(node['value'], [])
        self.assertTrue(node['proof']['complete'])

    def test_duplicate_row_ids_are_not_complete_evidence(self):
        """Hai dòng trùng định danh không được xác nhận danh sách đầy đủ."""
        obs, _ = self.capture('<div data-collection="results" data-loaded="true"><p data-row-id="a">A</p><p data-row-id="a">B</p></div>')
        self.assertFalse(self.evidence(obs, 'results')['proof']['complete'])

    def test_fatal_screen_witness_is_explicit(self):
        """Màn hình lỗi được khai báo có nguồn khác lỗi JS đơn lẻ."""
        obs, _ = self.capture('<main data-app-fatal="true"><h1>Lỗi máy chủ thử nghiệm</h1></main>')
        node = self.evidence(obs, 'application_fatal')
        self.assertTrue(node['proof']['complete'])
        self.assertTrue(node['present'])
        self.assertIn('Lỗi máy chủ thử nghiệm', node['value'])

    def test_pageerror_does_not_set_crash(self):
        """Ngoại lệ JS chưa xử lý không được coi là trang đã sập."""
        self.page.set_content('<main>Trang vẫn chạy</main>')
        signals = page_signals(self.page)
        self.page.evaluate("() => setTimeout(() => { throw new Error('synthetic'); }, 0)")
        self.page.wait_for_timeout(30)
        self.assertTrue(signals['pageerror'])
        self.assertFalse(signals['crash'])

    def test_catalog_loaded_grid_keeps_current_page_scope(self):
        """Adapter AuraMart lấy cả dòng cuối với định danh URL ổn định."""
        markup = '<main><div class="catalog-products"><div class="product-grid"><article class="product-card"><h3><a href="/vi/products/a">Samsung A</a></h3></article><article class="product-card"><h3><a href="/vi/products/b">iPhone B</a></h3></article></div></div></main>'
        obs, _ = self.capture(markup, '/vi/products?q=Samsung')
        node = self.evidence(obs, 'search_results')
        self.assertEqual(node['value'], ['Samsung A', 'iPhone B'])
        self.assertEqual(node['proof']['scope'], 'current_page:catalog')
        self.assertEqual(node['proof']['ids'], ['http://127.0.0.1:3338/vi/products/a', 'http://127.0.0.1:3338/vi/products/b'])
        self.assertTrue(node['proof']['complete'])

    def test_catalog_grid_during_loading_is_incomplete(self):
        """Grid cũ trong lúc tải không được xem là danh sách sau thao tác đã đủ."""
        obs, _ = self.capture('<main><div class="catalog-products"><div class="loading-state">Đang tải</div><div class="product-grid"><article class="product-card"><h3><a href="/vi/products/a">Samsung A</a></h3></article></div></div></main>', '/vi/products')
        self.assertFalse(self.evidence(obs, 'search_results')['proof']['complete'])

    def test_empty_cart_known_state_can_prove_absence(self):
        """Giỏ rỗng đã render là bằng chứng, trang trắng thì không."""
        obs, _ = self.capture('<main><div class="empty-state"><h2>Giỏ hàng đang chờ những điều hữu ích.</h2></div></main>', '/vi/cart')
        self.assertFalse(self.evidence(obs, 'cart_item_presence_samsung_s24_ultra')['present'])
        self.page.set_content('<main></main>')
        obs, _ = capture_snapshot(self.page)
        self.assertFalse(any(n.get('target_object', '').startswith('cart_item_presence_') for n in obs['nodes']))
