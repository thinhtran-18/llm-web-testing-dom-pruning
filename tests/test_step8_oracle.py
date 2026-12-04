"""Đáp án chuẩn cho vắng mặt, danh sách, crash và thời hạn Oracle."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from webtest.runner.oracle_adapter import evaluate_step


def condition(operator, expected=True, **options):
    """Tạo điều kiện nhỏ để chỉ thay đổi một quy tắc mỗi kiểm thử."""
    return {'condition_id': 'c1', 'target_object': 'object',
            'comparison_operator': operator, 'expected_value': expected, **options}


def witnessed(present=True, *, visible=None, value=None, kind='presence', complete=True, ids=None):
    """Tạo bằng chứng có nguồn snapshot và phạm vi quan sát rõ ràng."""
    proof = {'kind': kind, 'scope': 'current_page', 'complete': complete, 'observation_id': 'after-1'}
    if kind == 'collection':
        proof.update(total=len(ids or []), ids=ids or [])
    result = {'present': present, 'visible': present if visible is None else visible, 'source_id': 'n-1',
              'source_observation_id': 'after-1', 'proof': proof}
    if value is not None:
        result['value'] = value
    return result


class Step8OracleTests(unittest.TestCase):
    """Oracle không đọc trang hoặc dùng bằng chứng bị lọc mất."""

    def evaluate(self, cond, current=None, *, execution=None, before=None, **evidence_extra):
        """Nối dữ liệu thử vào đúng đầu vào Oracle chính."""
        status = {'action_ok': True, 'stable': True, 'milestone_reached': True,
                  'deadline_exhausted': True, **(execution or {})}
        evidence = {'after': {} if current is None else {'object': current},
                    'before': before or {}, 'after_observation_id': 'after-1', **evidence_extra}
        return evaluate_step({'conditions': [cond]}, evidence, status)

    def test_confirmed_absence_passes_but_unobserved_and_unproven_do_not(self):
        """Vắng có chứng cứ là đúng; mất dữ liệu không chứng minh đã xóa."""
        cond = condition('is_absent')
        self.assertEqual(self.evaluate(cond, witnessed(False, visible=False))['verdict'], 'PASS')
        self.assertEqual(self.evaluate(cond)['verdict'], 'INCONCLUSIVE')
        self.assertEqual(self.evaluate(cond, {'present': False})['verdict'], 'INCONCLUSIVE')

    def test_attached_hidden_is_not_absent(self):
        """Ẩn bằng CSS không phải xóa phần tử khỏi DOM."""
        current = witnessed(True, visible=False)
        self.assertEqual(self.evaluate(condition('is_hidden'), current)['verdict'], 'PASS')
        self.assertEqual(self.evaluate(condition('is_absent'), current)['verdict'], 'ONR')
        self.assertEqual(self.evaluate(condition('is_visible'), current)['verdict'], 'ONR')

    def test_newly_appearing_object_does_not_require_before(self):
        """Điều kiện xuất hiện không cần đối tượng tồn tại trước thao tác."""
        self.assertEqual(self.evaluate(condition('is_visible'), witnessed())['verdict'], 'PASS')

    def test_presence_respects_explicit_false_expectation(self):
        """presence=false phải chấm sự vắng mặt đã được xác nhận."""
        self.assertEqual(self.evaluate(condition('presence', False), witnessed(False))['verdict'], 'PASS')
        self.assertEqual(self.evaluate(condition('presence', False), witnessed(True))['verdict'], 'ONR')

    def test_stale_and_incomplete_absence_proof_is_not_accepted(self):
        """Không dùng bằng chứng không đủ phạm vi hoặc thuộc snapshot cũ."""
        current = witnessed(False, complete=False)
        self.assertEqual(self.evaluate(condition('is_absent'), current)['verdict'], 'INCONCLUSIVE')

    def test_stale_scalar_and_before_provenance_is_rejected(self):
        """Có giá trị vẫn chưa đủ nếu dữ liệu thuộc một lần quan sát cũ."""
        current = {'present': True, 'value': '1', 'source_observation_id': 'old'}
        self.assertEqual(self.evaluate(condition('text_equals', '1'), current)['verdict'], 'INCONCLUSIVE')
        previous = {'object': {'present': True, 'value': '1', 'source_observation_id': 'old'}}
        result = self.evaluate(condition('increase', 1), witnessed(value='2'), before=previous,
                               before_observation_id='before-1')
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')
        current = witnessed(False)
        current['proof']['observation_id'] = 'old'
        current['source_observation_id'] = 'old'
        self.assertEqual(self.evaluate(condition('is_absent'), current)['verdict'], 'INCONCLUSIVE')

    def test_last_wrong_row_is_detected(self):
        """Dòng cuối sai phải được phát hiện khi đủ danh sách."""
        current = witnessed(value=['Samsung A', 'iPhone'], kind='collection', ids=['a', 'b'])
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung'), current)['verdict'], 'ONR')

    def test_partial_and_duplicate_list_cannot_pass(self):
        """Một phần danh sách hoặc định danh trùng chưa chứng minh toàn bộ đúng."""
        current = witnessed(value=['Samsung A'], kind='collection', complete=False, ids=['a'])
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung'), current)['verdict'], 'INCONCLUSIVE')
        current = witnessed(value=['Samsung A', 'Samsung B'], kind='collection', ids=['a', 'a'])
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung'), current)['verdict'], 'INCONCLUSIVE')

    def test_empty_list_policy_is_explicit(self):
        """Danh sách đã tải xong chỉ được rỗng khi ca cho phép."""
        current = witnessed(value=[], kind='collection', ids=[])
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung', min_count=0), current)['verdict'], 'PASS')
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung'), current)['verdict'], 'ONR')

    def test_exact_matching_is_distinct_from_contains(self):
        """Ca yêu cầu khớp toàn bộ không được chấp nhận tên chỉ chứa từ khóa."""
        current = witnessed(value=['Samsung A'], kind='collection', ids=['a'])
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung', match_mode='exact'), current)['verdict'], 'ONR')
        self.assertEqual(self.evaluate(condition('text_match_all', 'Samsung'), current)['verdict'], 'PASS')

    def test_collection_scope_matches_declared_region(self):
        """Không dùng kết quả vùng khác để khẳng định danh sách catalog đúng."""
        current = witnessed(value=['Samsung'], kind='collection', ids=['a'])
        current['proof']['scope'] = 'current_page:catalog'
        cond = condition('text_match_all', 'Samsung', scope='current_page:catalog')
        self.assertEqual(self.evaluate(cond, current)['verdict'], 'PASS')
        current['proof']['scope'] = 'current_page:other'
        self.assertEqual(self.evaluate(cond, current)['verdict'], 'INCONCLUSIVE')

    def test_effect_mismatch_is_pending_until_deadline(self):
        """Không kết luận không có hiệu ứng khi thời hạn vẫn còn."""
        current = witnessed(False)
        result = self.evaluate(condition('is_visible'), current, execution={'deadline_exhausted': False})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')
        self.assertEqual(result['reason'], 'effect_pending')
        self.assertEqual(self.evaluate(condition('is_visible'), current)['verdict'], 'ONR')

    def test_crash_precedes_missing_dom_and_pageerror_alone_does_not(self):
        """Crash đã xác nhận không cần DOM; pageerror không tự thành crash."""
        result = self.evaluate(condition('is_visible'), execution={'signals': {'crash': True}, 'action_ok': False})
        self.assertEqual(result['verdict'], 'CRASH')
        result = self.evaluate(condition('is_visible'), witnessed(), execution={'signals': {'pageerror': True}})
        self.assertEqual(result['verdict'], 'PASS')

    def test_fatal_marker_has_priority_but_needs_scoped_evidence(self):
        """Màn lỗi được xác minh không bị thiếu DOM thường che; chữ trong body chưa đủ."""
        cond = condition('ui_available', 'Trang sẵn sàng', fatal_markers=['Lỗi nghiêm trọng'])
        fatal = witnessed(value='Lỗi nghiêm trọng')
        result = self.evaluate(cond, after={'application_fatal': fatal})
        self.assertEqual(result['verdict'], 'CRASH')
        self.assertNotEqual(self.evaluate(cond, after_text='Lỗi nghiêm trọng')['verdict'], 'CRASH')

    def test_missing_second_condition_does_not_become_first_mismatch(self):
        """Giữ chính sách cần đủ bằng chứng cho nhóm điều kiện thông thường."""
        step = {'conditions': [condition('text_equals', '2'),
                               {**condition('text_equals', '2'), 'condition_id': 'c2', 'target_object': 'missing'}]}
        result = evaluate_step(step, {'after': {'object': witnessed(value='1')}},
                               {'action_ok': True, 'stable': True, 'milestone_reached': True})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_wrong_stable_route_has_priority_over_missing_ordinary_evidence(self):
        """Sai đích đã được quan sát chắc chắn không bị mất giá trị khác che."""
        step = {'conditions': [{**condition('text_equals', '/vi/account'), 'target_object': 'page_path'},
                               condition('text_equals', '1')]}
        result = evaluate_step(step, {'after': {'page_path': {'present': True, 'value': '/vi/cart'}}},
                               {'action_ok': True, 'stable': True, 'milestone_reached': True,
                                'deadline_exhausted': False})
        self.assertEqual(result['verdict'], 'NLE')

    def test_unverified_action_cannot_make_absence_pass(self):
        """Trang đúng sẵn không chứng minh Agent đã thực hiện thao tác."""
        result = self.evaluate(condition('is_absent'), witnessed(False), execution={'action_ok': False})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_delete_can_require_before_presence_without_affecting_appearance(self):
        """Chỉ ca khai báo trạng thái đầu mới bắt buộc có phần tử trước thao tác."""
        cond = condition('is_absent', initial_present=True)
        self.assertEqual(self.evaluate(cond, witnessed(False))['reason'], 'missing_before')
        before = {'object': {'present': True}}
        self.assertEqual(self.evaluate(cond, witnessed(False), before=before)['verdict'], 'PASS')
        previous = witnessed(False)
        previous['proof']['observation_id'] = previous['source_observation_id'] = 'before-1'
        result = self.evaluate(cond, witnessed(False), before={'object': previous}, before_observation_id='before-1')
        self.assertEqual(result['reason'], 'invalid_initial_state')

    def test_declared_before_absence_needs_its_own_proof(self):
        """Không dùng bản ghi false không nguồn để xác nhận fixture đầu rỗng."""
        cond = condition('is_visible', initial_present=False)
        result = self.evaluate(cond, witnessed(), before={'object': {'present': False}})
        self.assertEqual(result['reason'], 'missing_before')
        previous = witnessed(False)
        previous['proof']['observation_id'] = previous['source_observation_id'] = 'before-1'
        result = self.evaluate(cond, witnessed(), before={'object': previous}, before_observation_id='before-1')
        self.assertEqual(result['verdict'], 'PASS')

    def test_ui_and_page_landmarks_cannot_pass_with_stale_target_evidence(self):
        """Các nhánh marker phải kiểm nguồn giống như điều kiện scalar."""
        current = witnessed(value='Trang sẵn sàng')
        current['proof']['observation_id'] = current['source_observation_id'] = 'old'
        for cond in (condition('ui_available', 'Trang sẵn sàng'),
                     condition('page_is', landmark='Trang sẵn sàng')):
            self.assertEqual(self.evaluate(cond, current, after_text='Trang sẵn sàng')['verdict'], 'INCONCLUSIVE')

    def test_absence_from_other_scope_cannot_prove_cart_removal(self):
        """Vắng ở catalog không chứng minh Samsung đã mất khỏi giỏ."""
        current = witnessed(False)
        current['proof']['scope'] = 'current_page:catalog'
        cond = condition('is_absent', scope='current_page:cart')
        self.assertEqual(self.evaluate(cond, current)['verdict'], 'INCONCLUSIVE')

    def test_initial_presence_must_use_same_declared_scope(self):
        """Không dùng sản phẩm ở catalog làm trạng thái đầu của thao tác xóa trong giỏ."""
        current = witnessed(False)
        current['proof']['scope'] = 'current_page:cart'
        previous = witnessed(True)
        previous['proof']['observation_id'] = previous['source_observation_id'] = 'before-1'
        previous['proof']['scope'] = 'current_page:catalog'
        cond = condition('is_absent', scope='current_page:cart', initial_present=True)
        result = self.evaluate(cond, current, before={'object': previous}, before_observation_id='before-1')
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')


if __name__ == '__main__':
    unittest.main()
