"""Kiểm tra vòng lặp bằng trình duyệt và đồng hồ xác định trước."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


class FakeClock:
    """Đồng hồ cho phép kiểm tra deadline mà không chờ thật."""

    def __init__(self):
        """Bắt đầu ở mốc không ảnh hưởng đồng hồ hệ thống."""
        self.value = 100.0

    def __call__(self):
        """Trả thời gian hiện tại của phép thử."""
        return self.value


def snap(identity, samsung='1', iphone='1', path='/vi/cart'):
    """Tạo snapshot với hai số lượng và các đích đúng ngữ cảnh."""
    return {'observation_id': identity, 'url': 'http://127.0.0.1:3338' + path, 'signals': {}, 'nodes': [
        {'target_id': 'add', 'tag': 'button', 'role': 'button', 'name': 'Thêm vào giỏ',
         'scope': 'Samsung Galaxy S24 Ultra', 'actions': ['click'], 'value': None},
        {'target_id': 'cart', 'tag': 'a', 'role': 'link', 'name': 'Giỏ hàng', 'scope': '',
         'actions': ['click'], 'href': '/vi/cart', 'value': None},
        {'target_id': 's', 'tag': 'input', 'role': 'spinbutton', 'name': 'Samsung', 'scope': 'Samsung',
         'value': samsung, 'actions': [], 'target_object': 'samsung', 'present': True},
        {'target_id': 'i', 'tag': 'input', 'role': 'spinbutton', 'name': 'iPhone', 'scope': 'iPhone',
         'value': iphone, 'actions': [], 'target_object': 'iphone', 'present': True},
    ]}


class FakeBrowser:
    """Ghi deadline và giả lập chuỗi kết quả thao tác."""

    def __init__(self, frames, clock, statuses=None, duration=0.1):
        """Giữ các frame và lựa chọn mô phỏng kết quả dispatch."""
        self.frames = frames
        self.index = 0
        self.clock = clock
        self.statuses = statuses or []
        self.duration = duration
        self.deadlines = []

    def observe(self, *, deadline=None):
        """Trả bản sao để vòng lặp không thể thay đổi fixture thử."""
        return deepcopy(self.frames[self.index]), {'cart': {'navigation': True}, 'add': {'navigation': False}}

    def wait(self, seconds):
        """Mô phỏng thời gian chờ chung mà không ngủ thật trong kiểm thử."""
        self.clock.value += seconds

    def execute(self, action, target_map, deadline):
        """Tiến thời gian và snapshot sau một lần dispatch."""
        self.deadlines.append(deadline)
        self.clock.value += self.duration
        self.index = min(self.index + 1, len(self.frames) - 1)
        status = self.statuses.pop(0) if self.statuses else 'ok'
        raw, targets = self.observe()
        return {'status': status, 'dispatched': True, 'action_ok': status == 'ok',
                'stable': True, 'reason': 'completed', 'post_snapshot': raw, 'post_targets': targets}


def click(target):
    """Sinh quyết định theo mã snapshot thực sự được cấp ở lượt hiện tại."""
    def decide(observation, context):
        """Đọc snapshot hiện tại thay vì gắn mã cũ trong kịch bản."""
        return {'kind': 'act', 'action': {'schema_version': '0.1', 'observation_id': observation['observation_id'],
                                        'target_id': target, 'action': 'click'}}
    return decide


class LoopTests(unittest.TestCase):
    """Bảo vệ bằng chứng trước–sau và không tự phục hồi thao tác mơ hồ."""

    def setUp(self):
        """Chuẩn bị ca GH-02 nhỏ với hai điều kiện độc lập."""
        from webtest.runner.loop import run_case
        from webtest.agent.scripted import ScriptedAgent
        from webtest.pruning.adapter import SnapshotPruner
        from webtest.runner.oracle_adapter import evaluate_step
        self.run_case = run_case
        self.agent_type = ScriptedAgent
        self.pruner = SnapshotPruner(token_budget=6000)
        self.oracle = evaluate_step
        self.clock = FakeClock()
        self.case = {'case_id': 'GH-02', 'goal': 'Thêm Samsung', 'steps': [
            {'step_id': 'add', 'task': 'Thêm Samsung rồi mở giỏ', 'wait': {'settle_ms': 200, 'timeout_ms': 10000},
             'conditions': [
                 {'condition_id': 's', 'target_object': 'samsung', 'comparison_operator': 'increase',
                  'expected_value': 1, 'observation_milestone': 'cart_stable'},
                 {'condition_id': 'i', 'target_object': 'iphone', 'comparison_operator': 'text_equals',
                  'expected_value': '1', 'observation_milestone': 'cart_stable'}]}]}

    def run_loop(self, decisions, frames=None, **config):
        """Nối các thành phần thật quanh trình duyệt giả để thử runner."""
        browser = FakeBrowser(frames or [snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('after', '2')], self.clock)
        result = self.run_case(self.case, self.agent_type(decisions), browser, self.pruner, self.oracle,
                               {'clock': self.clock, **config})
        return result, browser

    def test_before_is_pinned_across_product_and_cart(self):
        """Không ghi đè giỏ trước khi qua trang sản phẩm và trở lại."""
        frames = [snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('product', '2', path='/vi/products/demo-galaxy-s24-ultra'),
                  snap('after', '2')]
        result, browser = self.run_loop([click('add'), click('cart')], frames)
        self.assertEqual(result['verdict'], 'PASS')
        self.assertEqual(result['before']['samsung']['value'], '1')
        self.assertEqual(result['after']['samsung']['value'], '2')
        self.assertEqual(browser.deadlines, [110.0, 120.1])

    def test_history_names_the_business_action_from_filtered_snapshot(self):
        """Lịch sử có tên nút và trạng thái để LLM không thêm hàng lặp."""
        captured = []
        def observe_history(observation, context):
            """Giữ lịch sử công khai ở lượt tiếp theo."""
            captured.extend(context['history'])
            return click('cart')(observation, context)
        frames = [snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('product', '2', path='/vi/products/demo-galaxy-s24-ultra'), snap('after', '2')]
        self.run_loop([click('add'), observe_history], frames)
        self.assertEqual(captured[-1]['target_name'], 'Thêm vào giỏ')
        self.assertEqual(captured[-1]['reason'], 'business_action_completed')

    def test_repeated_business_proposal_is_rejected_then_repaired(self):
        """Một lần yêu cầu sửa không thực thi lệnh thêm hàng trùng."""
        frames = [snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('product', '2', path='/vi/products/demo-galaxy-s24-ultra'), snap('after', '2')]
        result, browser = self.run_loop([click('add'), click('add'), click('cart')], frames)
        self.assertEqual(result['verdict'], 'PASS')
        self.assertEqual(len(browser.deadlines), 2)

    def test_finish_is_not_pass_without_action(self):
        """Agent tự báo hoàn tất không thể cấp PASS khi chưa thực hiện."""
        result, _ = self.run_loop([{'kind': 'finish'}])
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_premature_finish_can_be_corrected_without_dispatch(self):
        """Yêu cầu sửa finish sớm và không coi đó là PASS."""
        frames = [snap('before', path='/vi/products/demo-galaxy-s24-ultra'),
                  snap('product', '2', path='/vi/products/demo-galaxy-s24-ultra'), snap('after', '2')]
        result, browser = self.run_loop([{'kind': 'finish'}, click('add'), click('cart')], frames)
        self.assertEqual(result['verdict'], 'PASS')
        self.assertEqual(len(browser.deadlines), 2)

    def test_invalid_decision_repaired_once_without_execution(self):
        """Hai lần phản hồi sai kết thúc lượt và không dispatch."""
        result, browser = self.run_loop([{'kind': 'js'}, {'kind': 'js'}, click('add')])
        self.assertEqual(result['reason'], 'invalid_decision')
        self.assertEqual(browser.deadlines, [])

    def test_decision_budget_observe_and_stop(self):
        """Quan sát vẫn tiêu lượt; yêu cầu dừng được xử lý trước Agent."""
        result, browser = self.run_loop([{'kind': 'observe'}] * 3, max_decisions=2)
        self.assertEqual(result['reason'], 'decision_budget')
        self.assertEqual(browser.deadlines, [])
        result, _ = self.run_loop([click('add')], stop_requested=lambda: True)
        self.assertEqual(result['reason'], 'user_stop')

    def test_uncertain_dispatch_never_repeats_mutation(self):
        """Không thêm hàng lần hai khi timeout sau dispatch chưa rõ kết quả."""
        browser = FakeBrowser([snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('after')], self.clock, statuses=['uncertain'])
        result = self.run_case(self.case, self.agent_type([click('add'), click('add')]), browser,
                               self.pruner, self.oracle, {'clock': self.clock})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')
        self.assertEqual(len(browser.deadlines), 1)

    def test_case_deadline_not_extended_by_navigation(self):
        """Lệnh điều hướng phải dùng phần còn lại của hạn toàn ca."""
        result, browser = self.run_loop([click('cart')], case_timeout_s=5)
        self.assertEqual(browser.deadlines[0], 105.0)

    def test_unstable_action_reports_observation_timeout(self):
        """Hết thời hạn ổn định phải giữ nguyên nguyên nhân, không gọi bộ lọc tiếp."""
        browser = FakeBrowser([snap('before', path='/vi/products/demo-galaxy-s24-ultra'), snap('after')], self.clock)
        original = browser.execute
        def slow(action, target_map, deadline):
            """Giả lập thao tác đã dispatch nhưng không ổn định trong hạn."""
            result = original(action, target_map, deadline)
            self.clock.value = deadline
            result.update(stable=False, reason='observation_timeout')
            return result
        browser.execute = slow
        result = self.run_case(self.case, self.agent_type([click('add')]), browser,
                               self.pruner, self.oracle, {'clock': self.clock})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')
        self.assertEqual(result['reason'], 'observation_timeout')

    def test_token_budget_fails_closed(self):
        """Không đưa DOM vượt trần cho Agent hoặc thay bằng DOM đầy đủ."""
        from webtest.pruning.adapter import SnapshotPruner
        self.pruner = SnapshotPruner(token_budget=1)
        result, browser = self.run_loop([click('add')])
        self.assertEqual(result['reason'], 'dom_budget')
        self.assertEqual(browser.deadlines, [])

    def test_observe_cannot_promote_late_evidence_to_pass(self):
        """Quan sát mới ngoài cửa sổ lệnh không được kế thừa cờ ổn định cũ."""
        from webtest.runner.oracle_adapter import evaluate_step
        frame = snap('before', path='/vi/products/demo-galaxy-s24-ultra')
        missing = snap('missing', '2')
        missing['nodes'] = [n for n in missing['nodes'] if n['target_id'] != 'i']
        browser = FakeBrowser([frame, missing], self.clock)

        def late_observe(observation, context):
            """Mô phỏng Agent chờ quá hạn và trang mới có đủ bằng chứng."""
            self.clock.value += 25
            browser.frames[browser.index] = snap('late', '2')
            return {'kind': 'observe'}

        agent = self.agent_type([click('add'), late_observe, {'kind': 'finish'}])
        result = self.run_case(self.case, agent, browser, self.pruner, evaluate_step, {'clock': self.clock})
        self.assertEqual(result['verdict'], 'INCONCLUSIVE')

    def test_stop_during_decide_prevents_dispatch(self):
        """Kiểm tra dừng lại ngay sau API trước khi gửi thao tác."""
        stopped = [False]

        def decide(observation, context):
            """Bật yêu cầu dừng trong lúc mô hình đang quyết định."""
            stopped[0] = True
            return click('add')(observation, context)

        result, browser = self.run_loop([decide], stop_requested=lambda: stopped[0])
        self.assertEqual(result['reason'], 'user_stop')
        self.assertEqual(browser.deadlines, [])

    def test_checkout_review_uses_ten_second_deadline(self):
        """Submit cùng trang xem lại dùng hạn 10 giây dù HTML là form."""
        from webtest.runner.loop import command_timeout_s
        node = {'role': 'button', 'name': 'Kiểm tra đơn hàng'}
        self.assertEqual(command_timeout_s('TT-03', {'action': 'click'}, node, {'navigation': True}), 10)

    def test_order_and_cart_mutation_policy(self):
        """Chặn đặt đơn ngoài tác vụ ở cả hai ngôn ngữ và sửa số lượng tại giỏ."""
        from webtest.runner.loop import action_policy
        obs = snap('test')
        for case_id, op, name, role in [('GH-02', 'click', 'Đặt hàng', 'button'),
                                       ('TT-03', 'click', 'Place order', 'button'),
                                       ('GH-02', 'fill', 'Số lượng Samsung', 'spinbutton')]:
            with self.subTest(case=case_id, name=name), self.assertRaises(ValueError):
                action_policy(case_id, {'action': op, 'value': '2'},
                              {'name': name, 'role': role}, obs, False)

    def test_gh02_rejects_add_from_catalog(self):
        """Đúng sản phẩm nhưng sai màn hình không phải thao tác GH-02."""
        from webtest.runner.loop import is_business_action, action_policy
        obs = snap('obs', path='/vi/products')
        node = {'role': 'button', 'name': 'Thêm vào giỏ', 'scope': 'Samsung Galaxy S24 Ultra'}
        self.assertFalse(is_business_action('GH-02', {'action': 'click'}, node, obs))
        with self.assertRaises(ValueError):
            action_policy('GH-02', {'action': 'click'}, node, obs, False)


if __name__ == '__main__':
    unittest.main()
