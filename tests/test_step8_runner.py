"""Runner dùng cùng hạn thao tác khi chờ hiệu ứng nghiệp vụ."""

from copy import deepcopy
import unittest
import json

from test_step6_loop import FakeBrowser, FakeClock, click, snap
from webtest.agent.scripted import ScriptedAgent
from webtest.pruning.adapter import SnapshotPruner
from webtest.runner.loop import run_case, action_policy, is_business_action
from webtest.runner.oracle_adapter import evaluate_step


class WaitingBrowser(FakeBrowser):
    """Môi trường có hiệu ứng đến trễ, dùng đồng hồ điều khiển được."""

    def __init__(self, clock, appears_at=None):
        """Giữ số lượng cũ cho tới thời điểm hiệu ứng được giả lập."""
        super().__init__([snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('after')], clock)
        self.appears_at = appears_at

    def wait(self, seconds):
        """Tiến đồng hồ thay vì ngủ thật."""
        self.clock.value += seconds

    def observe(self, *, deadline=None):
        """Cập nhật snapshot nghiệp vụ khi đã tới thời điểm được định."""
        result, targets = super().observe(deadline=deadline)
        if self.index and self.appears_at is not None and self.clock.value >= self.appears_at:
            result['nodes'][2]['value'] = '2'
        return result, targets


class DeadlineTests(unittest.TestCase):
    """Không gọi Agent để lặp thao tác trong khi chờ kết quả."""

    def run_scenario(self, appears_at):
        """Chạy một lần bấm thêm với cùng cửa sổ 10 giây."""
        clock = FakeClock()
        browser = WaitingBrowser(clock, appears_at)
        case = {'case_id': 'GH-02', 'steps': [{'step_id': 'add', 'task': 'Thêm',
                'conditions': [{'condition_id': 'q', 'target_object': 'samsung',
                                'comparison_operator': 'increase', 'expected_value': 1}]}]}
        result = run_case(case, ScriptedAgent([click('add')]), browser, SnapshotPruner(), evaluate_step,
                          {'clock': clock, 'max_calls': 1})
        return result, browser, clock

    def test_delayed_effect_can_pass_without_second_mutation(self):
        """Hiệu ứng tới sau2 giây vẫn PASS với đúng một lệnh."""
        result, browser, clock = self.run_scenario(102)
        self.assertEqual(result['verdict'], 'PASS')
        self.assertEqual(len(browser.deadlines), 1)
        self.assertGreaterEqual(clock.value, 102)

    def test_missing_effect_is_onr_only_at_original_deadline(self):
        """Không có hiệu ứng thì ONR đúng hạn ban đầu, không cấp lại hạn."""
        result, browser, clock = self.run_scenario(None)
        self.assertEqual(result['verdict'], 'ONR')
        self.assertAlmostEqual(clock.value, browser.deadlines[0], places=4)

    def test_delete_policy_allows_only_samsung_row(self):
        """GH-06 không được xóa nhầm iPhone hoặc tăng số lượng."""
        observation = snap('o')
        action = {'action': 'click'}
        samsung = {'role': 'button', 'name': 'Xóa', 'scope': 'Điện thoại Samsung Galaxy S24 Ultra'}
        iphone = {**samsung, 'scope': 'Điện thoại Apple iPhone 16'}
        self.assertTrue(is_business_action('GH-06', action, samsung, observation))
        with self.assertRaises(ValueError):
            action_policy('GH-06', action, iphone, observation, False)

    def test_observation_timeout_keeps_specific_reason(self):
        """Hết hạn quan sát không bị ghi thành lỗi hạ tầng chung."""
        from playwright.sync_api import TimeoutError
        clock = FakeClock()
        browser = WaitingBrowser(clock)
        def unavailable(**kwargs):
            """Mô phỏng hết thời hạn chụp snapshot."""
            raise TimeoutError('observation_timeout')
        browser.observe = unavailable
        case = {'case_id': 'GH-02', 'steps': [{'step_id': 's', 'conditions': []}]}
        result = run_case(case, ScriptedAgent([]), browser, SnapshotPruner(), evaluate_step, {'clock': clock})
        self.assertEqual(result['reason'], 'observation_timeout')

    def test_crash_in_last_wait_is_not_masked_by_previous_dom(self):
        """Sự kiện crash mới phải thắng snapshot bình thường ngay trước đó."""
        clock = FakeClock()
        browser = WaitingBrowser(clock)
        browser._signals = {'crash': False}
        original = browser.wait
        def crash_at_end(seconds):
            """Phát sinh crash đúng lần chờ cuối của cửa sổ lệnh."""
            original(seconds)
            if clock.value >= 110:
                browser._signals['crash'] = True
        browser.wait = crash_at_end
        case = {'case_id': 'GH-02', 'steps': [{'step_id': 's', 'task': 'Thêm',
                'conditions': [{'condition_id': 'q', 'target_object': 'samsung', 'comparison_operator': 'increase', 'expected_value': 1}]}]}
        result = run_case(case, ScriptedAgent([click('add')]), browser, SnapshotPruner(), evaluate_step, {'clock': clock})
        self.assertEqual(result['verdict'], 'CRASH')

    def test_token_count_latency_does_not_prove_transient_value_stable(self):
        """Phải quan sát lại cùng trạng thái; thời gian API không là bằng chứng ổn định."""
        clock = FakeClock()
        browser = WaitingBrowser(clock)
        original = browser.observe
        def transient(**kwargs):
            """Chỉ hiển thị giá trị đúng trong một khoảng rất ngắn."""
            frame, targets = original(**kwargs)
            if browser.index and 101 <= clock.value < 101.2:
                frame['nodes'][2]['value'] = '2'
            return frame, targets
        browser.observe = transient
        def count(text, **kwargs):
            """Giả lập API đếm chậm khi snapshot thoáng có giá trị đúng."""
            if json.loads(text)['evidence'].get('samsung', {}).get('value') == '2':
                clock.value += .5
            return 5
        case = {'case_id': 'GH-02', 'steps': [{'step_id': 's', 'task': 'Thêm', 'wait': {'settle_ms': 200},
                'conditions': [{'condition_id': 'q', 'target_object': 'samsung', 'comparison_operator': 'increase', 'expected_value': 1}]}]}
        result = run_case(case, ScriptedAgent([click('add')]), browser,
                          SnapshotPruner(counter=count, model_token_budget=100), evaluate_step, {'clock': clock})
        self.assertEqual(result['verdict'], 'ONR')
