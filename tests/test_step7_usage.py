"""Tổng hợp tài nguyên không đếm trùng token DOM vào usage Gemini."""

import unittest
from report_step7 import resource_totals


class UsageTests(unittest.TestCase):
    """Giữ rõ dữ liệu thiếu và phản hồi bị runner từ chối."""

    def test_counts_rejected_usage_and_preserves_unknown_calls(self):
        """Usage của phản hồi sai vẫn đã tiêu tài nguyên và cần tính."""
        events = [{'event': 'observation', 'pruning': {'dom_tokens': 10, 'dom_bytes': 40}},
                  {'event': 'decision', 'usage': {'prompt_token_count': 15, 'total_token_count': 20}},
                  {'event': 'decision_rejected', 'usage': {'prompt_token_count': 18, 'total_token_count': 23}},
                  {'event': 'decision_rejected', 'usage': None}]
        totals = resource_totals(events)
        self.assertEqual(totals['observed_total_tokens'], 43)
        self.assertEqual(totals['dom_tokens_sum'], 10)
        self.assertEqual(totals['calls_missing_usage'], 1)
