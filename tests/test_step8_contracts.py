"""Bằng chứng mới phải đi nguyên vẹn qua lọc, đếm và prompt công khai."""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from webtest.agent.llm import LLMAgent
from webtest.pruning.adapter import SnapshotPruner, serialize_dom


class EvidenceContractTests(unittest.TestCase):
    """Không làm mất chứng cứ phạm vi hoặc đổi list thành chuỗi."""

    def test_collection_proof_survives_count_and_send(self):
        """Cùng danh sách và chứng cứ phải tới bộ đếm, Agent và Oracle."""
        proof = {'kind': 'collection', 'scope': 'current_page', 'complete': True,
                 'observation_id': 'obs-1', 'total': 2, 'ids': ['a', 'b']}
        snap = {'observation_id': 'obs-1', 'url': 'http://localhost/vi/products', 'signals': {},
                'nodes': [{'target_id': 'list', 'role': 'text', 'name': 'Kết quả', 'actions': [],
                           'target_object': 'search_results', 'present': True, 'visible': True,
                           'value': ['Samsung', 'iPhone'], 'proof': proof, 'source_observation_id': 'obs-1'}]}
        seen, prompts = [], []
        pruner = SnapshotPruner(counter=lambda s, **kw: seen.append(s) or 50, model_token_budget=100)
        obs = pruner.prune(snap, {})
        self.assertEqual(obs['evidence']['search_results']['proof'], proof)
        self.assertEqual(obs['evidence']['search_results']['value'], ['Samsung', 'iPhone'])
        models = SimpleNamespace(generate_content=lambda **kw: prompts.append(kw['contents']) or SimpleNamespace(text='{"kind":"observe"}'))
        LLMAgent(SimpleNamespace(models=models)).decide(obs, {})
        sent = json.loads(prompts[0])['observation']
        self.assertEqual(serialize_dom(sent), seen[-1])
        self.assertEqual(sent['evidence'], obs['evidence'])

    def test_absence_witness_dropped_by_filter_does_not_become_false_presence(self):
        """Bị lọc thì mất bản ghi, không được sinh bản ghi vắng giả."""
        snap = {'observation_id': 'obs-1', 'url': 'http://localhost/', 'signals': {}, 'nodes': [
            {'target_id': 'a', 'role': 'text', 'name': 'A', 'actions': [], 'target_object': 'item',
             'present': False, 'proof': {'kind': 'presence', 'scope': 'cart', 'complete': True,
                                        'observation_id': 'obs-1'}, 'source_observation_id': 'obs-1'}]}
        obs = SnapshotPruner(token_budget=30).prune(snap, {})
        self.assertNotIn('item', obs['evidence'])

    def test_condition_filter_keeps_declared_fatal_witness(self):
        """Điều kiện khả dụng phải có quyền giữ bằng chứng màn hình nghiêm trọng."""
        snap = {'observation_id': 'obs-1', 'url': 'http://localhost/vi/cart', 'signals': {}, 'nodes': [
            {'target_id': 'f', 'role': 'text', 'name': 'Màn hình lỗi nghiêm trọng', 'value': 'Lỗi máy chủ thử nghiệm',
             'actions': [], 'target_object': 'application_fatal', 'present': True}]}
        step = {'task': 'Xóa Samsung', 'conditions': [{'target_object': 'cart_heading',
                'comparison_operator': 'ui_available', 'fatal_markers': ['Lỗi máy chủ thử nghiệm']}]}
        obs = SnapshotPruner(mode='task_condition').prune(snap, step)
        self.assertIn('application_fatal', obs['evidence'])
