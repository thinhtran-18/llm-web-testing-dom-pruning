"""Kiểm tra ranh giới bằng chứng và kết luận trên dữ liệu đã lọc."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


class PruningOracleTests(unittest.TestCase):
    """Bộ lọc không đưa bằng chứng bị loại sang Oracle."""

    def setUp(self):
        """Tạo DOM có nút thao tác và bằng chứng số lượng độc lập."""
        from webtest.pruning.adapter import SnapshotPruner
        from webtest.runner.oracle_adapter import evaluate_step
        self.pruner_type = SnapshotPruner
        self.evaluate = evaluate_step
        self.snapshot = {'observation_id': 'obs-1', 'url': 'http://127.0.0.1:3338/vi/cart',
                         'signals': {}, 'nodes': [
            {'target_id': 'n-1', 'tag': 'button', 'role': 'button', 'name': 'Thêm Samsung',
             'scope': 'Samsung', 'value': None, 'actions': ['click']},
            {'target_id': 'n-2', 'tag': 'input', 'role': 'spinbutton', 'name': 'Số lượng',
             'scope': 'Apple iPhone', 'value': '1', 'actions': ['fill'],
             'target_object': 'iphone_quantity', 'present': True},
        ]}
        self.condition = {'condition_id': 'q', 'target_object': 'iphone_quantity',
                          'comparison_operator': 'text_equals', 'expected_value': '1',
                          'observation_milestone': 'cart_stable'}
        self.step = {'task': 'Thêm Samsung', 'conditions': [self.condition]}

    def test_checkout_review_heading_survives_condition_filter(self):
        """Cách B giữ dấu hiệu bước xem lại nếu ca yêu cầu dấu hiệu này."""
        from webtest.pruning.adapter import SnapshotPruner
        snap = {'observation_id':'review-1','url':'http://127.0.0.1:3338/vi/checkout','signals':{},'nodes':[
            {'target_id':'h','tag':'h2','role':'heading','name':'Kiểm tra đơn hàng',
             'scope':'', 'value':'Kiểm tra đơn hàng','actions':[], 'target_object':'checkout_review_heading', 'present':True}]}
        step = {'task':'Kiểm tra đơn hàng', 'target':{'entity':'đơn hàng','role':'button','name':'Kiểm tra đơn hàng'},
                'conditions':[{'target_object':'checkout_review_heading'}]}
        obs = SnapshotPruner(mode='task_condition',token_budget=1000).prune(snap,step)
        self.assertEqual(obs['evidence']['checkout_review_heading']['source_id'],'h')

    def test_budget_counts_entire_dom_serialization(self):
        """Ngân sách tính cả giá trị bằng chứng và metadata trong DOM JSON."""
        from webtest.pruning.adapter import serialize_dom
        pruner = self.pruner_type(mode='task_condition', token_budget=1000)
        obs = pruner.prune(self.snapshot, self.step)
        self.assertLessEqual(len(serialize_dom(obs).encode('utf-8')), 1000)
        self.assertIsNone(obs['token_count'])
        self.assertEqual(pruner.last_pruning['dom_bytes'], len(serialize_dom(obs).encode('utf-8')))
        self.assertEqual(obs['evidence']['iphone_quantity']['source_id'], 'n-2')

    def test_metrics_distinguish_bytes_from_model_tokens(self):
        """Nhật ký phải phân biệt kích thước byte với số token Gemini."""
        from webtest.pruning.adapter import serialize_dom
        pruner = self.pruner_type(mode='task_condition', token_budget=1000,
                                  counter=lambda text, **kw: 12)
        obs = pruner.prune(self.snapshot, self.step)
        self.assertEqual(pruner.last_pruning['dom_bytes'], len(serialize_dom(obs).encode('utf-8')))
        self.assertEqual(pruner.last_pruning['dom_tokens'], 12)
        self.assertEqual(pruner.last_pruning['byte_budget'], 1000)

    def test_token_budget_rejects_model_count_above_limit(self):
        """Không gửi DOM vượt trần token thật tới Agent hoặc Oracle."""
        from webtest.agent.llm import AgentError
        pruner = self.pruner_type(mode='task_condition', token_budget=1000,
                                  counter=lambda text, **kw: 21, model_token_budget=20)
        with self.assertRaises(AgentError) as error:
            pruner.prune(self.snapshot, self.step)
        self.assertEqual(error.exception.code, 'minimal_cluster_budget')

    def test_task_only_is_independent_of_conditions(self):
        """Đổi riêng điều kiện không đổi kết quả chọn DOM của A."""
        a = self.pruner_type(mode='task_only', token_budget=1000)
        one = a.prune(self.snapshot, self.step)
        other = deepcopy(self.step)
        other['conditions'] = []
        self.assertEqual(one, a.prune(self.snapshot, other))

    def test_huy_selector_drives_modes_and_preserves_evidence_provenance(self):
        """Dùng bộ lọc Huy thật và nối lại giá trị từ đúng nút giữ."""
        from unittest.mock import patch
        from webtest.pruning.pruner import DOMPruner
        original = DOMPruner.prune
        calls = []

        def spy(instance, snapshot, **kwargs):
            """Ghi nhận chế độ và ủy quyền đúng thuật toán của Huy."""
            calls.append(kwargs)
            return original(instance, snapshot, **kwargs)

        with patch.object(DOMPruner, 'prune', spy):
            a = self.pruner_type(mode='task_only', token_budget=1000).prune(self.snapshot, self.step)
            b = self.pruner_type(mode='task_condition', token_budget=1000).prune(self.snapshot, self.step)
        self.assertEqual([call['mode'] for call in calls], ['task_only', 'task_condition'])
        self.assertFalse(calls[0].get('conditions'))
        self.assertEqual(calls[1]['conditions'], self.step['conditions'])
        self.assertEqual(b['evidence']['iphone_quantity'], {'present': True, 'value': '1', 'source_id': 'n-2'})
        self.assertEqual(b['observation_id'], self.snapshot['observation_id'])
        self.assertTrue(all(e['source_id'] in {n['target_id'] for n in b['nodes']} for e in b['evidence'].values()))

    def test_remote_counter_sees_only_huy_selected_nodes(self):
        """Bộ đếm từ xa không thấy nút bị thuật toán Huy loại trước đó."""
        seen = []

        def count(text, *, remaining_s=None):
            """Lưu chính dữ liệu sẽ gửi tới API đếm token."""
            seen.append(text)
            return len(text.encode('utf-8'))

        snapshot = deepcopy(self.snapshot)
        snapshot['nodes'].append({'target_id': 'hidden-text', 'tag': 'span', 'role': 'text',
                                  'name': 'DO_NOT_SEND_TO_COUNT_API', 'scope': '', 'actions': [], 'value': None})
        result = self.pruner_type(mode='task_only', token_budget=2000, counter=count).prune(snapshot, self.step)
        self.assertNotIn('hidden-text', [node['target_id'] for node in result['nodes']])
        self.assertTrue(seen)
        self.assertTrue(all('DO_NOT_SEND_TO_COUNT_API' not in text for text in seen))

    def test_condition_priority_differs_under_shared_budget(self):
        """Với cùng trần nhỏ B ưu tiên nút bằng chứng, A chỉ dựa tác vụ."""
        a_pruner = self.pruner_type(mode='task_only', token_budget=300)
        b_pruner = self.pruner_type(mode='task_condition', token_budget=300)
        a = a_pruner.prune(self.snapshot, self.step)
        b = b_pruner.prune(self.snapshot, self.step)
        self.assertNotIn('iphone_quantity', a['evidence'])
        self.assertEqual(b['evidence']['iphone_quantity']['value'], '1')
        self.assertEqual(b_pruner.last_pruning['reasons']['n-2'], 'condition_evidence')
        self.assertLessEqual(a_pruner.last_pruning['dom_bytes'], 300)
        self.assertLessEqual(b_pruner.last_pruning['dom_bytes'], 300)

    def test_remote_counter_only_receives_locally_retained_nodes(self):
        """Không gửi DOM vượt trần ra API đếm token trước khi chọn nút."""
        seen = []

        def count(text, *, remaining_s=None):
            """Theo dõi đúng chuỗi được gửi cho bộ đếm từ xa."""
            seen.append(text)
            return len(text.encode('utf-8'))

        snapshot = deepcopy(self.snapshot)
        snapshot['nodes'].append({'target_id': 'huge', 'role': 'text', 'name': 'DROPPED_SENTINEL' * 1000,
                                  'actions': [], 'scope': '', 'value': None})
        obs = self.pruner_type(token_budget=1000, counter=count).prune(snapshot, self.step)
        self.assertNotIn('huge', [n['target_id'] for n in obs['nodes']])
        self.assertTrue(seen)
        self.assertTrue(all('DROPPED_SENTINEL' not in text for text in seen))

    def test_dropped_node_cannot_supply_evidence(self):
        """Bằng chứng không có nguồn ở tập giữ lại không thể đưa vào Oracle."""
        snap = deepcopy(self.snapshot)
        snap['evidence'] = {'hidden': {'present': True, 'value': 'secret'}}
        obs = self.pruner_type(token_budget=2).prune(snap, self.step)
        self.assertEqual(obs['evidence'], {})
        result = self.evaluate(self.step, {'before': {}, 'after': obs['evidence']},
                               {'action_ok': True, 'stable': True, 'milestone_reached': True})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_fail_requires_stable_milestone_and_verified_action(self):
        """Sai giá trị chỉ thành ONR khi đủ điều kiện về thao tác và ổn định."""
        evidence = {'before': {}, 'after': {'iphone_quantity': {'present': True, 'value': '2'}}}
        for execution in ({'action_ok': False, 'stable': True, 'milestone_reached': True},
                          {'action_ok': True, 'stable': False, 'milestone_reached': True},
                          {'action_ok': True, 'stable': True, 'milestone_reached': False}):
            self.assertEqual(self.evaluate(self.step, evidence, execution)['verdict'], 'INCONCLUSIVE')
        good = {'action_ok': True, 'stable': True, 'milestone_reached': True}
        self.assertEqual(self.evaluate(self.step, evidence, good)['verdict'], 'ONR')

    def test_page_error_is_not_crash(self):
        """Pageerror đơn lẻ không thể biến thành kết luận CRASH."""
        execution = {'action_ok': True, 'stable': True, 'milestone_reached': True,
                     'signals': {'pageerror': True}}
        evidence = {'before': {}, 'after': {'iphone_quantity': {'present': True, 'value': '1'}}}
        self.assertEqual(self.evaluate(self.step, evidence, execution)['verdict'], 'PASS')
        execution['signals']['crash'] = True
        self.assertEqual(self.evaluate(self.step, evidence, execution)['verdict'], 'CRASH')

    def test_wrong_stable_route_is_nle(self):
        """So sánh đường dẫn chính xác, không nhầm chuỗi chứa account."""
        step = {'conditions': [{'condition_id': 'url', 'target_object': 'page_path',
                               'comparison_operator': 'text_equals', 'expected_value': '/vi/account'}]}
        evidence = {'after': {'page_path': {'present': True, 'value': '/vi/account-other'}}}
        result = self.evaluate(step, evidence,
                               {'action_ok': True, 'stable': True, 'milestone_reached': True})
        self.assertEqual(result['verdict'], 'NLE')

    def test_missing_later_evidence_never_becomes_earlier_onr(self):
        """Phải kiểm đủ bằng chứng mọi điều kiện trước khi phân loại thất bại."""
        step = {'conditions': [self.condition, {**self.condition, 'condition_id': 'other', 'target_object': 'missing'}]}
        result = self.evaluate(step, {'after': {'iphone_quantity': {'present': True, 'value': '2'}}},
                               {'action_ok': True, 'stable': True, 'milestone_reached': True})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_gh02_requires_both_baseline_quantities_one(self):
        """Thiếu iPhone trước hoặc fixture sai không được chấm PASS."""
        import json
        step = json.loads((ROOT / 'datasets/cases/gh-02-auramart.json').read_text('utf-8'))['steps'][0]
        s = 'cart_item_quantity_samsung_s24_ultra'
        i = 'cart_item_quantity_iphone_16'
        execution = {'action_ok': True, 'stable': True, 'milestone_reached': True}
        for before, after in [({s: {'present': True, 'value': '1'}},
                                {s: {'present': True, 'value': '2'}, i: {'present': True, 'value': '1'}}),
                               ({s: {'present': True, 'value': '4'}, i: {'present': True, 'value': '7'}},
                                {s: {'present': True, 'value': '5'}, i: {'present': True, 'value': '1'}})]:
            with self.subTest(before=before):
                self.assertEqual(self.evaluate(step, {'before': before, 'after': after}, execution)['verdict'], 'INCONCLUSIVE')

    def test_tt03_wrong_route_uses_declared_condition(self):
        """Biến thể chuyển về giỏ phải phân loại NLE dù thiếu tổng tiền."""
        import json
        step = json.loads((ROOT / 'datasets/cases/tt-03-auramart.json').read_text('utf-8'))['steps'][0]
        result = self.evaluate(step, {'after': {'page_path': {'present': True, 'value': '/vi/cart'}}},
                               {'action_ok': True, 'stable': True, 'milestone_reached': True})
        self.assertEqual(result['verdict'], 'NLE')


if __name__ == '__main__':
    unittest.main()
