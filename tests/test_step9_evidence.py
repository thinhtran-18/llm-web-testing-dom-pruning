"""Độ phủ bằng chứng có nguồn, độc lập với việc giá trị có đúng kỳ vọng."""

from copy import deepcopy
import unittest

from src.webtest.evaluation.evidence import measure_evidence


def condition(target, operator='text_equals', **extra):
    """Tạo điều kiện nhỏ, không giấu yêu cầu chứng cứ trong test."""
    return {'condition_id': target, 'target_object': target, 'comparison_operator': operator,
            'expected_value': 'đúng', **extra}


def observation(identity, items):
    """Gắn mỗi bằng chứng vào đúng nút giữ lại để kiểm provenance."""
    nodes, evidence = [], {}
    for index, (target, fields) in enumerate(items.items()):
        source = f'n-{index}'
        evidence[target] = {'source_id': source, **deepcopy(fields)}
        nodes.append({'target_id': source, 'target_object': target, **deepcopy(fields)})
    return {'observation_id': identity, 'nodes': nodes, 'evidence': evidence}


def event(phase, value):
    """Sinh dòng log giống runner ở ranh giới quan sát."""
    return {'event': 'observation', 'phase': phase, 'step_id': 'step', 'observation': value}


def proof(identity='after', kind='presence', **extra):
    """Tạo chứng cứ đầy đủ có thể thay một thuộc tính để thử lỗi."""
    return {'kind': kind, 'scope': 'current_page', 'complete': True,
            'observation_id': identity, **extra}


class EvidenceCoverageTests(unittest.TestCase):
    """Không suy coverage hoặc đủ bằng chứng từ nhãn PASS/INCONCLUSIVE."""

    def measure(self, conditions, items, *, before_items=None, reason='conditions_mismatch', verdict='ONR'):
        """Tạo một bước đã được chấm với final evidence trùng dòng log."""
        before = observation('before', before_items or {})
        after = observation('after', items)
        result = {'verdict': verdict, 'reason': reason, 'before': before['evidence'], 'after': after['evidence'],
                  'steps': [{'step_id': 'step', 'verdict': verdict}]}
        return measure_evidence({'steps': [{'step_id': 'step', 'conditions': conditions}]},
                                [event('before', before), event('after', after)], result)

    def test_three_of_four_needed_units_is_not_complete(self):
        """Thiếu một điều kiện vẫn giữ đúng tử số 3/4 và trạng thái thiếu."""
        result = self.measure([condition(x) for x in 'abcd'], {x: {'present': True, 'value': 'sai'} for x in 'abc'})
        self.assertEqual(result['coverage']['numerator'], 3)
        self.assertEqual(result['coverage']['denominator'], 4)
        self.assertEqual(result['coverage']['value'], .75)
        self.assertEqual(result['missing_evidence_status'], 'MISSING')

    def test_confirmed_absence_counts_as_valid_evidence(self):
        """Vắng đã chứng minh là bằng chứng, không phải MissingEvidence."""
        result = self.measure([condition('a', 'is_absent')],
                              {'a': {'present': False, 'visible': False, 'source_observation_id': 'after', 'proof': proof()}})
        self.assertEqual(result['coverage']['value'], 1)

    def test_stale_or_wrong_scope_proof_is_not_valid(self):
        """Không tính chứng cứ cũ hoặc vùng khác vào tử số."""
        for change in ({'observation_id': 'old'}, {'scope': 'current_page:other'}):
            item = {'present': False, 'source_observation_id': 'after',
                    'proof': proof(scope='current_page:cart', **change) if 'scope' not in change else proof(**change)}
            result = self.measure([condition('a', 'is_absent', scope='current_page:cart')], {'a': item})
            self.assertEqual(result['coverage']['numerator'], 0)

    def test_partial_collection_invalid_but_complete_empty_collection_valid(self):
        """Đủ chứng cứ về rỗng vẫn tính coverage dù ca yêu cầu ít nhất một dòng."""
        cond = condition('list', 'text_match_all', min_count=1)
        for complete, expected in ((False, 0), (True, 1)):
            item = {'present': True, 'value': [], 'source_observation_id': 'after',
                    'proof': proof(kind='collection', total=0, ids=[], complete=complete)}
            result = self.measure([cond], {'list': item})
            self.assertEqual(result['coverage']['numerator'], expected)

    def test_wrong_last_row_is_still_retained_evidence(self):
        """Coverage đo giữ thông tin, không đo giá trị đúng điều kiện."""
        item = {'present': True, 'value': ['Samsung', 'iPhone'], 'source_observation_id': 'after',
                'proof': proof(kind='collection', total=2, ids=['a', 'b'])}
        result = self.measure([condition('list', 'text_match_all')], {'list': item})
        self.assertEqual(result['coverage']['value'], 1)

    def test_appearance_has_no_required_before_unit(self):
        """Chỉ thêm trạng thái trước khi ca khai báo nó hoặc cần tính chênh lệch."""
        result = self.measure([condition('a', 'is_visible')], {'a': {'present': True}})
        self.assertEqual(result['coverage']['denominator'], 1)
        result = self.measure([condition('a', 'increase')], {'a': {'present': True, 'value': '2'}},
                              before_items={'a': {'present': True, 'value': '1'}})
        self.assertEqual(result['coverage']['denominator'], 2)

    def test_api_before_oracle_is_not_a_successful_evidence_run(self):
        """Không có MissingEvidence khi chưa tới Oracle không được xem là đủ."""
        before = observation('before', {'a': {'present': True, 'value': '1'}})
        result = measure_evidence({'steps': [{'step_id': 'step', 'conditions': [condition('a')]}]},
                                  [event('before', before)], {'verdict': 'INCONCLUSIVE', 'reason': 'api_error',
                                  'before': before['evidence'], 'after': before['evidence'], 'steps': []})
        self.assertEqual(result['missing_evidence_status'], 'NOT_REACHED')
        self.assertIsNone(result['coverage']['value'])

    def test_crash_without_after_and_missing_logs_are_not_zero_coverage(self):
        """Không có dữ liệu thu không có nghĩa bộ lọc giữ được 0%."""
        case = {'steps': [{'conditions': [condition('a')]}]}
        for result in ({'verdict': 'CRASH', 'reason': 'page_crash'}, {'verdict': 'PASS'}):
            measured = measure_evidence(case, [], result)
            self.assertIsNone(measured['coverage']['value'])

    def test_late_observe_cannot_supply_final_missing_evidence(self):
        """Không lấy snapshot observe về sau thay cho after mà Oracle đã dùng."""
        before = observation('before', {})
        after = observation('after', {})
        late = observation('late', {'a': {'present': True, 'value': 'đúng'}})
        result = {'verdict': 'INCONCLUSIVE', 'reason': 'missing_evidence', 'steps': [], 'before': {}, 'after': {}}
        measured = measure_evidence({'steps': [{'step_id': 'step', 'conditions': [condition('a')]}]},
                                     [event('before', before), event('after', after), event('observe', late)], result)
        self.assertEqual(measured['coverage']['numerator'], 0)

    def test_source_id_must_reference_same_retained_node(self):
        """Một số value có mặt nhưng không có nguồn không được tính đủ."""
        before = observation('before', {})
        after = observation('after', {'a': {'present': True, 'value': 'đúng'}})
        after['nodes'][0]['target_object'] = 'other'
        measured = measure_evidence({'steps': [{'step_id': 'step', 'conditions': [condition('a')]}]},
                                     [event('before', before), event('after', after)],
                                     {'before': {}, 'after': after['evidence'], 'steps': [{'step_id': 'step'}]})
        self.assertEqual(measured['coverage']['numerator'], 0)

    def test_crash_does_not_reuse_earlier_after_as_final_dom(self):
        """Snapshot từ thao tác trước crash không đại diện được DOM lúc crash."""
        result = self.measure([condition('a')], {'a': {'present': True, 'value': 'đúng'}},
                              reason='page_crash', verdict='CRASH')
        self.assertIsNone(result['coverage']['value'])

    def test_list_with_non_text_member_is_not_a_complete_text_bundle(self):
        """Đủ số phần tử không làm dữ liệu sai kiểu trở thành bằng chứng văn bản."""
        item = {'present': True, 'value': ['Samsung', {'unexpected': 'object'}],
                'source_observation_id': 'after', 'proof': proof(kind='collection', total=2, ids=['a', 'b'])}
        result = self.measure([condition('list', 'text_match_all')], {'list': item})
        self.assertEqual(result['coverage']['numerator'], 0)

    def test_unknown_operator_cannot_have_claimed_coverage(self):
        """Không biết hợp đồng chứng cứ thì không thể dựng mẫu số đáng tin."""
        result = self.measure([condition('a', 'undefined_operator')], {'a': {'present': True, 'value': 'x'}})
        self.assertIsNone(result['coverage']['value'])

    def test_duplicate_condition_ids_cannot_double_the_denominator(self):
        """Ca hỏng định danh được báo N/A thay vì đếm trùng đơn vị."""
        result = self.measure([condition('a'), condition('a')], {'a': {'present': True, 'value': 'x'}})
        self.assertIsNone(result['coverage']['value'])
