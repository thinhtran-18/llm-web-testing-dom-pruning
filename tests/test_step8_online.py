"""Kiểm tra DN-01 và TT-03 online mà không gọi website thật."""
import os
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import run_step8


ORIGIN = 'https://aura-mart-seven.vercel.app'
LOGIN = {'email': 'fixture@example.test', 'password': 'mock-secret'}


class Step8OnlineTests(unittest.TestCase):
    def test_login_requires_both_environment_variables(self):
        """Xác nhận thông tin đăng nhập chỉ hợp lệ khi đủ cả hai biến môi trường."""
        with patch.dict(os.environ, {'AURAMART_TEST_EMAIL': LOGIN['email']}, clear=True):
            self.assertEqual(run_step8.online_login('TT-03:none'), {})
            with self.assertRaisesRegex(ValueError, '^online_login_credentials_required$'):
                run_step8.online_login('DN-01:none')
            os.environ['AURAMART_TEST_PASSWORD'] = LOGIN['password']
            self.assertEqual(run_step8.online_login('DN-01:none'), LOGIN)

    def test_checkout_network_guard_blocks_order_and_payment_paths(self):
        """Kiểm tra hàng rào lưu lượng của checkout từ chối đường dẫn đặt hàng và thanh toán."""
        for method, path, navigation, blocked in (
            ('GET', '/vi/checkout', True, False),
            ('GET', '/api/cart?locale=vi', False, False),
            ('GET', '/api/orders/demo', False, True),
            ('POST', '/api/orders', False, True),
            ('POST', '/api/orders/demo/cancel', False, True),
            ('POST', '/api/payments/mock', False, True),
            ('POST', '/vi/checkout', False, True),
            ('GET', '/vi/orders/demo', True, True),
        ):
            with self.subTest(method=method, path=path):
                route = Mock()
                route.request.method, route.request.url = method, ORIGIN + path
                route.request.is_navigation_request.return_value = navigation
                run_step8.guard_online_case(route, ORIGIN, 'TT-03')
                (route.abort if blocked else route.continue_).assert_called_once()
                (route.continue_ if blocked else route.abort).assert_not_called()

    def test_password_post_requires_exact_auramart_origin(self):
        """Xác nhận lệnh gửi mật khẩu chỉ hợp lệ trên đúng origin AuraMart."""
        for url, blocked in ((ORIGIN + '/api/auth/sign-in/email', False),
                             (ORIGIN + '.example.test/api/auth/sign-in/email', True),
                             (ORIGIN + '/api/auth/sign-up/email', True)):
            route = Mock()
            route.request.method, route.request.url = 'POST', url
            route.request.is_navigation_request.return_value = False
            run_step8.guard_online_case(route, ORIGIN, 'DN-01')
            (route.abort if blocked else route.continue_).assert_called_once()

    def test_login_audit_requires_matching_account_before_optional_export(self):
        """Xác nhận hậu kiểm không xuất trạng thái nếu tài khoản đăng nhập không khớp."""
        page = Mock(url=ORIGIN + '/vi/account')
        page.get_by_role.return_value.is_visible.return_value = True
        context = Mock()
        context.request.get.return_value = SimpleNamespace(status=200)
        with tempfile.TemporaryDirectory() as directory, patch.object(run_step8, 'online_user') as user:
            path = Path(directory) / 'dn-01-storage-state.json'
            user.return_value = {'email': 'wrong@example.test'}
            result = run_step8.audit_online_login(page, context, ORIGIN, LOGIN, path)
            self.assertIsNone(result[0])
            self.assertFalse(path.exists())
            context.storage_state.assert_not_called()
            user.return_value = {'email': LOGIN['email']}
            self.assertEqual(run_step8.audit_online_login(page, context, ORIGIN, LOGIN, None)[0], 'PASS')
            self.assertFalse(path.exists())
            context.storage_state.assert_not_called()
            context.storage_state.return_value = {'cookies': [
                {'domain': 'aura-mart-seven.vercel.app', 'name': 'session', 'value': 'mock-session'},
                {'domain': 'other.test', 'name': 'other', 'value': 'unrelated-cookie'}], 'origins': []}
            result = run_step8.audit_online_login(page, context, ORIGIN, LOGIN, path)
            self.assertEqual(result[0], 'PASS')
            saved = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual([cookie['name'] for cookie in saved['cookies']], ['session'])
            self.assertNotIn(LOGIN['password'], path.read_text(encoding='utf-8'))

    def test_checkout_fixture_stops_before_reset_on_shipping_mismatch(self):
        """Xác nhận fixture checkout dừng trước khi đặt lại giỏ nếu địa chỉ giao hàng không khớp."""
        context, page = Mock(), Mock()
        case = run_step8.load_case(run_step8.ROOT / 'datasets/cases/tt-03-auramart.json')
        config = Mock(ok=True)
        config.json.return_value = {'shippingFee': 1}
        context.request.get.return_value = config
        with patch.object(run_step8, 'prepare') as prepare:
            with self.assertRaisesRegex(RuntimeError, '^online_checkout_shipping_mismatch$'):
                run_step8.prepare_online_checkout(context, page, ORIGIN, case)
            prepare.assert_not_called()

    def test_checkout_fixture_requires_the_dataset_products_and_costs(self):
        """Đối chiếu sản phẩm và chi phí của fixture checkout với bộ dữ liệu nghiên cứu."""
        context, page = Mock(), Mock()
        case = run_step8.load_case(run_step8.ROOT / 'datasets/cases/tt-03-auramart.json')
        config = {'shippingFee': 30000}
        samsung = {'sku': run_step8.SAMSUNG, 'name': run_step8.SAMSUNG_NAME, 'price': 19990000, 'available': 2}
        iphone = {'sku': run_step8.IPHONE, 'name': run_step8.IPHONE_NAME, 'price': 17990000, 'available': 1}
        with patch.object(run_step8, 'prepare') as prepare, patch('playwright.sync_api.expect') as expect:
            for variants in (({**samsung, 'available': 1}, iphone), (samsung, {**iphone, 'price': 17990001})):
                with patch.object(run_step8, 'online_json', side_effect=[config, *variants]):
                    with self.assertRaisesRegex(RuntimeError, '^online_checkout_(product|price)_mismatch$'):
                        run_step8.prepare_online_checkout(context, page, ORIGIN, case)
            prepare.assert_not_called()
            with patch.object(run_step8, 'online_json', side_effect=[config, samsung, iphone]):
                fixture = run_step8.prepare_online_checkout(context, page, ORIGIN, case)
            self.assertIs(fixture, prepare.return_value)
            prepare.assert_called_once_with(context, page, ORIGIN, 'TT-03')
            expect.return_value.to_be_enabled.assert_called_once()
