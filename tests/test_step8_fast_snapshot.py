"""Quan sát kết quả không cần dựng lại các handle thao tác mỗi lần thăm dò."""

import unittest
from playwright.sync_api import sync_playwright
from src.webtest.browser.snapshot import capture_snapshot
from src.webtest.browser.session import _fingerprint


class ReadOnlySnapshotTests(unittest.TestCase):
    """Cách thu nhanh giữ nguyên dữ liệu công khai và nguồn chứng cứ."""

    def test_public_snapshot_matches_actionable_snapshot_without_handles(self):
        """Chỉ bỏ bản đồ handle riêng, không bỏ node hoặc proof khỏi DOM."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.set_content('<button>Bấm</button><section data-collection="results" data-loaded="true"><div data-row-id="a">Samsung</div></section>')
            full, handles = capture_snapshot(page)
            public, empty = capture_snapshot(page, with_targets=False)
            self.assertTrue(handles)
            self.assertFalse(empty)
            self.assertEqual(_fingerprint(full), _fingerprint(public))
            proof = next(n['proof'] for n in public['nodes'] if n.get('target_object') == 'results')
            self.assertEqual(proof['observation_id'], public['observation_id'])
            browser.close()
