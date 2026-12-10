"""Kiểm tra tích hợp bộ holdout độc lập SauceDemo (schema, không lộ nhãn, ánh xạ DOM, select)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from playwright.sync_api import sync_playwright

from webtest.agent.llm import _public_observation
from webtest.browser.snapshot import capture_snapshot
from webtest.pruning.adapter import SnapshotPruner
from webtest.runner.cases import load_case
from webtest.runner.loop import is_business_action, milestone_reached
from webtest.runner.oracle_adapter import evaluate_step

HOLDOUT = ROOT / 'datasets/holdout/saucedemo'


class SauceDemoHoldoutTests(unittest.TestCase):
    def test_check_holdout_script_passes_without_label_leak(self):
        """Chạy trình kiểm tra schema và ranh giới nhãn bằng dữ liệu holdout cục bộ."""
        proc = subprocess.run(
            [sys.executable, '-X', 'utf8', '-I', str(HOLDOUT / 'check_holdout.py'), str(ROOT), str(HOLDOUT)],
            capture_output=True, text=True, encoding='utf-8', check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('KẾT LUẬN: ĐẠT', proc.stdout)
        for p in sorted((HOLDOUT / 'cases').glob('*.json')):
            loaded = load_case(p)
            self.assertTrue(loaded['case_id'].startswith('SD-'))

    def test_sd07_select_is_business_action_and_milestones(self):
        """Đối chiếu thao tác chọn sắp xếp SD-07 và các mốc quan sát trong đặc tả."""
        obs = {'url': 'https://www.saucedemo.com/inventory.html', 'nodes': []}
        select_action = {'action': 'select', 'value': 'lohi'}
        combo = {'role': 'combobox', 'name': 'Name (A to Z)'}
        self.assertTrue(is_business_action('SD-07', select_action, combo, obs))
        self.assertTrue(milestone_reached('SD-07', obs, True))
        self.assertTrue(milestone_reached('SD-01', obs, True))
        self.assertFalse(milestone_reached('SD-01', {'url': 'https://www.saucedemo.com/'}, True))

    def test_saucedemo_snapshot_extracts_evidence_and_absence_proof_offline(self):
        """Kiểm tra bằng chứng DOM và chứng cứ vắng mặt trên fixture SauceDemo ngoại tuyến."""
        inventory_html = """
        <html><body data-app-fixture="saucedemo">
          <a data-test="shopping-cart-link" href="/cart.html"><span data-test="shopping-cart-badge">1</span></a>
          <select data-test="product-sort-container"><option value="az">Name (A to Z)</option><option value="lohi">Price (low to high)</option></select>
          <div data-test="inventory-list">
            <div class="inventory_item">
              <a data-test="item-4-title-link" href="/inventory-item.html?id=4"><div class="inventory_item_name" data-test="inventory-item-name">Sauce Labs Backpack</div></a>
              <div class="inventory_item_price" data-test="inventory-item-price">$29.99</div>
              <button data-test="add-to-cart-sauce-labs-backpack">Add to cart</button>
            </div>
            <div class="inventory_item">
              <a data-test="item-1-title-link" href="/inventory-item.html?id=1"><div class="inventory_item_name" data-test="inventory-item-name">Sauce Labs Bolt T-Shirt</div></a>
              <div class="inventory_item_price" data-test="inventory-item-price">$15.99</div>
              <button data-test="add-to-cart-sauce-labs-bolt-t-shirt">Add to cart</button>
            </div>
          </div>
        </body></html>
        """
        cart_after_remove_html = """
        <html><body data-app-fixture="saucedemo">
          <a data-test="shopping-cart-link" href="/cart.html"></a>
          <div data-test="cart-list">
            <div class="cart_item">
              <div class="inventory_item_name" data-test="inventory-item-name">Sauce Labs Bike Light</div>
              <button data-test="remove-sauce-labs-bike-light">Remove</button>
            </div>
          </div>
        </body></html>
        """
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                page.route('https://www.saucedemo.com/**', lambda route: route.fulfill(
                    status=200, content_type='text/html',
                    body=cart_after_remove_html if '/cart.html' in route.request.url else inventory_html,
                ))
                page.goto('https://www.saucedemo.com/inventory.html')
                snap_inv, _ = capture_snapshot(page)
                pruner = SnapshotPruner('task_condition', 6000)
                case_sd02 = load_case(HOLDOUT / 'cases/sd-02.json')
                pruned_inv = pruner.prune(snap_inv, case_sd02['steps'][0])
                self.assertIn('cart_badge_count', pruned_inv['evidence'])
                self.assertEqual(pruned_inv['evidence']['cart_badge_count']['value'], '1')
                self.assertEqual(pruned_inv['evidence']['inventory_button_label_bolt_t_shirt']['value'], 'Add to cart')
                case_sd07 = load_case(HOLDOUT / 'cases/sd-07.json')
                pruned_sd07 = pruner.prune(snap_inv, case_sd07['steps'][0])
                self.assertEqual(pruned_sd07['evidence']['first_item_name']['value'], 'Sauce Labs Backpack')
                self.assertEqual(pruned_sd07['evidence']['first_item_price']['value'], '$29.99')
                bolt_btn = next(n for n in snap_inv['nodes'] if n.get('target_object') == 'inventory_button_label_bolt_t_shirt')
                self.assertEqual(bolt_btn['scope'], 'Sauce Labs Bolt T-Shirt')

                page.goto('https://www.saucedemo.com/cart.html')
                snap_cart, _ = capture_snapshot(page)
                case_sd05 = load_case(HOLDOUT / 'cases/sd-05.json')
                pruned_cart = pruner.prune(snap_cart, case_sd05['steps'][0])
                self.assertFalse(pruned_cart['evidence']['cart_item_presence_onesie']['present'])
                self.assertTrue(pruned_cart['evidence']['cart_item_presence_bike_light']['present'])
                badge_node = next(n for n in snap_cart['nodes'] if n.get('target_object') == 'cart_badge_count')
                self.assertFalse(badge_node['present'])
                # Kiểm tra Oracle chấp nhận chứng cứ vắng mặt hợp lệ cho SD-05 (sau pha before có onesie).
                before_ev = {
                    'cart_item_presence_onesie': {
                        'present': True, 'visible': True, 'source_id': 'm-1',
                        'source_observation_id': 'obs-prev',
                        'proof': {'kind': 'presence', 'scope': 'current_page:cart', 'complete': True, 'observation_id': 'obs-prev'},
                    },
                    'cart_item_presence_bike_light': {
                        'present': True, 'visible': True, 'source_id': 'm-2',
                        'source_observation_id': 'obs-prev',
                        'proof': {'kind': 'presence', 'scope': 'current_page:cart', 'complete': True, 'observation_id': 'obs-prev'},
                    },
                }
                verdict = evaluate_step(
                    case_sd05['steps'][0],
                    {'before': before_ev, 'after': pruned_cart['evidence'],
                     'before_observation_id': 'obs-prev', 'after_observation_id': pruned_cart['observation_id']},
                    {'action_ok': True, 'stable': True, 'milestone_reached': True, 'signals': {'crash': False}},
                )
                self.assertEqual(verdict['verdict'], 'PASS')
                # Không có tên tài khoản nào lọt vào public observation.
                public_text = json.dumps(_public_observation(snap_inv), ensure_ascii=False)
                for forbidden in ('standard_user', 'problem_user', 'error_user', 'performance_glitch_user'):
                    self.assertNotIn(forbidden, public_text)
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
