"""Kiểm tra ngân sách và tính khớp dữ liệu ở ranh giới mô hình."""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from webtest.agent.llm import LLMAgent, AgentError
from webtest.pruning.adapter import SnapshotPruner, serialize_dom


class TokenTests(unittest.TestCase):
    """Không gán byte thành token và không đếm dữ liệu trước che."""

    def snapshot(self):
        """Tạo snapshot có nội dung nhạy cảm cần che trước API."""
        return {'observation_id': 'obs-1', 'url': 'http://localhost/vi/cart', 'nodes': [
            {'target_id': 'n-1', 'role': 'button', 'name': 'Bấm synthetic-password', 'actions': ['click']},
            {'target_id': 'n-2', 'role': 'text', 'name': 'Số lượng', 'actions': [],
             'target_object': 'quantity', 'value': '1'}], 'signals': {}}

    def test_counted_dom_equals_sent_dom_after_redaction(self):
        """Chuỗi đếm phải bằng JSON DOM trích ra từ prompt thực tế."""
        seen = []
        prompts = []
        counter = lambda text, **kw: seen.append(text) or 12
        pruner = SnapshotPruner(counter=counter, secrets=('synthetic-password',), model_token_budget=20)
        obs = pruner.prune(self.snapshot(), {})
        models = SimpleNamespace(generate_content=lambda **kw: prompts.append(kw['contents']) or SimpleNamespace(text='{"kind":"observe"}'))
        LLMAgent(SimpleNamespace(models=models), secrets=('synthetic-password',)).decide(obs, {})
        sent = json.loads(prompts[0])['observation']
        self.assertEqual(seen[-1], serialize_dom(sent))
        self.assertNotIn('synthetic-password', seen[-1])

    def test_token_budget_trims_optional_nodes_instead_of_byte_proxy(self):
        """Vừa trần token thật thì giữ, quá trần thì bỏ đuôi phụ trợ."""
        def count(text, **kw):
            """Bộ đếm kiểm soát được để thử ranh giới 10 token mỗi nút."""
            return 1 + len(json.loads(text)['nodes']) * 10
        pruner = SnapshotPruner(counter=count, model_token_budget=11)
        obs = pruner.prune(self.snapshot(), {})
        self.assertEqual(len(obs['nodes']), 1)
        self.assertEqual(obs['token_count'], 11)

    def test_offline_count_is_unknown_not_byte_count(self):
        """Không có bộ đếm thì để token chưa biết, byte có trường riêng."""
        obs = SnapshotPruner().prune(self.snapshot(), {})
        self.assertIsNone(obs['token_count'])

    def test_required_cluster_cannot_be_partially_dropped(self):
        """Bằng chứng điều kiện không vừa trần phải báo lỗi ngân sách."""
        snapshot = self.snapshot()
        step = {'task': 'Bấm', 'target': {'role': 'button', 'name': 'Bấm synthetic-password'},
                'conditions': [{'target_object': 'quantity'}]}
        pruner = SnapshotPruner(mode='task_condition', counter=lambda text, **kw: 50, model_token_budget=20)
        with self.assertRaisesRegex(AgentError, 'minimal_cluster_budget'):
            pruner.prune(snapshot, step)

    def test_count_api_failure_propagates_without_estimate(self):
        """API lỗi phải giữ lỗi gốc, không thay bằng byte hoặc regex."""
        def count(text, **kw):
            """Mô phỏng lỗi dịch vụ an toàn."""
            raise AgentError('rate_limited')
        with self.assertRaisesRegex(AgentError, 'rate_limited'):
            SnapshotPruner(counter=count).prune(self.snapshot(), {})
