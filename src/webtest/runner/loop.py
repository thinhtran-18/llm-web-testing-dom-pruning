"""Vòng lặp một quyết định mỗi lượt với ngân sách và bằng chứng cố định.

Bằng chứng trước thao tác, hạn của lệnh và hạn của ca có vòng đời riêng.
"""

from copy import deepcopy
import time
from playwright.sync_api import TimeoutError as ObservationTimeout
from urllib.parse import urlsplit

from .validation import CommandError, validate_action, validate_decision
from ..agent.llm import AgentError
from ..browser.session import _fingerprint


def is_business_action(case_id: str, action: dict, node: dict, observation: dict) -> bool:
    """Nhận biết thao tác nghiệp vụ từ đích đã xác minh, không từ lời Agent."""
    if case_id == 'SD-07':
        return action['action'] == 'select' and node.get('role') == 'combobox' and urlsplit(observation['url']).path.rstrip('/') == '/inventory.html'
    if action['action'] != 'click':
        return False
    name = node.get('name', '').lower()
    scope = node.get('scope', '').lower()
    path = urlsplit(observation['url']).path
    if case_id == 'GH-02':
        return (node.get('role') == 'button' and 'thêm vào giỏ' in name
                and path.rstrip('/') == '/vi/products/demo-galaxy-s24-ultra')
    if case_id == 'DN-01':
        return name == 'đăng nhập' and node['role'] == 'button' and '/sign-in' in path
    if case_id == 'TT-03':
        return ('xem lại' in name or 'kiểm tra đơn' in name) and node['role'] == 'button'
    if case_id == 'GH-06':
        return (path.rstrip('/') == '/vi/cart' and node.get('role') == 'button'
                and name in {'xóa', 'remove'} and 'samsung galaxy s24 ultra' in scope)
    if case_id == 'TK-03':
        return path.rstrip('/') == '/vi/products' and node.get('role') == 'button' and name in {'áp dụng', 'apply'}
    if case_id == 'SD-01':
        return path.rstrip('/') in {'', '/'} and node.get('role') == 'button' and name == 'login'
    if case_id == 'SD-02':
        return path.rstrip('/') == '/inventory.html' and node.get('role') == 'button' and name == 'add to cart' and 'bolt t-shirt' in scope
    if case_id == 'SD-03':
        return path.rstrip('/') == '/inventory.html' and node.get('role') == 'button' and name == 'add to cart' and 'onesie' in scope
    if case_id == 'SD-04':
        return path.rstrip('/') == '/inventory.html' and node.get('role') == 'button' and name == 'remove' and 'onesie' in scope
    if case_id == 'SD-05':
        return path.rstrip('/') == '/cart.html' and node.get('role') == 'button' and name == 'remove' and 'onesie' in scope
    if case_id == 'SD-06':
        return path.rstrip('/') == '/inventory.html' and node.get('role') in {'link', 'button'} and 'backpack' in name
    if case_id in {'SD-08', 'SD-11'}:
        return path.rstrip('/') == '/checkout-step-one.html' and node.get('role') == 'button' and name == 'continue'
    if case_id == 'SD-09':
        return path.rstrip('/') == '/checkout-step-two.html' and node.get('role') == 'button' and name == 'finish'
    if case_id == 'SD-10':
        return path.rstrip('/') == '/cart.html' and node.get('role') == 'button' and name == 'continue shopping'
    return True


def milestone_reached(case_id: str, observation: dict, primary_done: bool) -> bool:
    """Xác định điểm được chấm chỉ từ thông tin đã lọc được cấp."""
    if not primary_done:
        return False
    path = urlsplit(observation['url']).path
    if case_id == 'GH-02':
        return path.rstrip('/') == '/vi/cart'
    if case_id == 'DN-01':
        return '/sign-in' not in path
    if case_id == 'TT-03':
        review = any('kiểm tra đơn hàng' in n.get('name', '').lower()
                     for n in observation['nodes'] if n.get('role') == 'heading')
        return review or path.rstrip('/') != '/vi/checkout'
    if case_id == 'GH-06':
        return path.rstrip('/') == '/vi/cart'
    if case_id == 'TK-03':
        return path.rstrip('/') == '/vi/products'
    if case_id in {'SD-01', 'SD-02', 'SD-03', 'SD-04', 'SD-07', 'SD-10'}:
        return path.rstrip('/') == '/inventory.html'
    if case_id == 'SD-05':
        return path.rstrip('/') == '/cart.html'
    if case_id in {'SD-06', 'SD-08', 'SD-09', 'SD-11'}:
        return True
    return True


def action_policy(case_id: str, action: dict, node: dict, observation: dict, primary_done: bool) -> None:
    """Chặn gửi đơn ngoài tác vụ và lặp thao tác thay đổi dữ liệu."""
    name = node.get('name', '').lower()
    if action['action'] == 'click' and any(
            word in name for word in ('đặt hàng', 'đặt đơn', 'xác nhận thanh toán', 'place order', 'pay now', 'confirm payment')):
        raise CommandError('out_of_task_order')
    if case_id == 'SD-05' and action['action'] == 'click' and name == 'checkout':
        raise CommandError('out_of_task_order')
    if case_id in {'SD-08', 'SD-11'} and action['action'] == 'click' and name == 'cancel':
        raise CommandError('out_of_task_navigation')
    if case_id in {'SD-06', 'SD-07'} and action['action'] == 'click' and ('add to cart' in name or 'remove' in name):
        raise CommandError('out_of_task_cart_mutation')
    primary = is_business_action(case_id, action, node, observation)
    if primary and primary_done:
        raise CommandError('repeated_business_action')
    if case_id == 'GH-06' and not primary:
        raise CommandError('out_of_task_cart_mutation')
    if case_id in {'SD-02', 'SD-03', 'SD-04', 'SD-05'} and not primary:
        raise CommandError('out_of_task_cart_mutation')
    if case_id == 'TK-03' and not (primary or (action['action'] == 'select' and action.get('value') == 'mobile')):
        raise CommandError('out_of_task_filter_mutation')
    if case_id == 'GH-02' and action['action'] == 'click' and any(
            word in name for word in ('tăng số', 'giảm số', 'xóa', 'remove', 'increase', 'decrease')):
        raise CommandError('out_of_task_cart_mutation')
    if case_id == 'GH-02':
        path = urlsplit(observation['url']).path
        if action['action'] in {'fill', 'select', 'check', 'uncheck'}:
            if not (path.endswith('/demo-galaxy-s24-ultra') and node.get('role') in {'spinbutton', 'textbox'}
                    and action.get('value') == '1'):
                raise CommandError('out_of_task_cart_mutation')
        if action['action'] == 'click' and 'thêm vào giỏ' in name and not primary:
            raise CommandError('wrong_product_mutation')


def command_timeout_s(case_id: str, action: dict, node: dict, private_target: dict) -> float:
    """Phân loại hạn theo tác vụ đã chốt, không suy từ mọi nút submit."""
    if case_id == 'SD-10' and action['action'] == 'click':
        return 15
    if action['action'] != 'click':
        return 10
    name = node.get('name', '').lower()
    if case_id == 'TT-03' and ('kiểm tra đơn' in name or 'xem lại' in name):
        return 10
    if 'thêm vào giỏ' in name:
        return 10
    return 20 if private_target.get('navigation') else 10


def run_case(case: dict, agent, browser, pruner, oracle, config: dict) -> dict:
    """Điều phối ca; chỉ kết luận từ Oracle và giữ mọi ngân sách xuyên bước."""
    clock = config.get('clock', time.monotonic)
    started = clock()
    case_deadline = started + config.get('case_timeout_s', 300)
    max_decisions = config.get('max_decisions', 15)
    max_calls = config.get('max_calls', 30)
    stop_requested = config.get('stop_requested', lambda: False)
    logger = config.get('logger')
    history = []
    decisions = 0
    calls = 0
    generate_started = getattr(agent, 'calls', 0)
    count_started = getattr(agent, 'count_calls', 0)
    steps = []
    before = {}
    before_observation_id = None
    after = {}
    terminal = {'verdict': 'INCONCLUSIVE', 'reason': 'not_started'}

    def write(event):
        """Ghi sự kiện nếu có logger, không lưu private handle map."""
        if logger:
            logger.write(event)

    def finish(result):
        """Lưu một kết luận gốc duy nhất và số liệu của ca."""
        payload = {**result, 'case_id': case['case_id'], 'decisions': decisions,
                   'decision_attempts': calls,
                   'generate_calls': getattr(agent, 'calls', 0) - generate_started,
                   'count_calls': getattr(agent, 'count_calls', 0) - count_started,
                   'elapsed_s': round(clock() - started, 4), 'before': before, 'after': after,
                   'steps': steps, 'mode': pruner.mode, 'candidate_pruner': True,
                   'model': getattr(agent, 'model', 'scripted'),
                   'resolved_model': getattr(agent, 'last_model_version', None)}
        if logger:
            logger.save_result(payload)
        return payload

    def prune(raw, step, deadline, phase):
        """Lọc trong phần thời gian còn lại và từ chối vượt trần."""
        if clock() >= deadline:
            raise AgentError('time_budget')
        observation = pruner.prune(raw, step, remaining_s=deadline - clock())
        if pruner.last_pruning['dom_bytes'] > pruner.byte_budget:
            raise AgentError('dom_budget')
        write({'event': 'observation', 'step_id': step['step_id'], 'phase': phase,
               'observation': observation, 'pruning': pruner.last_pruning})
        return observation

    try:
        if stop_requested():
            return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
        for step in case['steps']:
            primary_done = False
            raw, targets = browser.observe(deadline=case_deadline)
            if raw.get('signals', {}).get('crash'):
                return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
            observation = prune(raw, step, case_deadline, 'before')
            # Ghim mốc trước thao tác để các lần quan sát lại không đổi số gốc.
            before = deepcopy(observation['evidence'])
            before_observation_id = observation['observation_id']
            after = deepcopy(before)
            stable = True
            terminal = {'verdict': 'INCONCLUSIVE', 'reason': 'unverified_action'}
            while True:
                if stop_requested():
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
                if clock() >= case_deadline:
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'case_timeout'})
                if decisions >= max_decisions:
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'decision_budget'})
                if calls >= max_calls:
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'call_budget'})
                decisions += 1
                context = {'task': step['task'], 'goal': case.get('goal', ''),
                           'conditions': deepcopy(step['conditions']), 'history': history[-4:],
                           'primary_done': primary_done,
                           'budget': {'remaining_s': case_deadline - clock(),
                                      'remaining_decisions': max_decisions - decisions,
                                      'remaining_calls': max_calls - calls}}
                for repair in range(2):
                    try:
                        if stop_requested():
                            return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
                        if calls >= max_calls:
                            raise AgentError('call_budget')
                        calls += 1
                        context['budget']['remaining_calls'] = max_calls - calls + 1
                        context['budget']['remaining_s'] = case_deadline - clock()
                        decision = agent.decide(observation, context)
                        validate_decision(decision)
                        if decision['kind'] == 'finish' and not primary_done:
                            raise CommandError('premature_finish')
                        if decision['kind'] == 'act':
                            validate_action(decision['action'], observation)
                            chosen = next(n for n in observation['nodes'] if n['target_id'] == decision['action']['target_id'])
                            action_policy(case['case_id'], decision['action'], chosen, observation, primary_done)
                        write({'event': 'decision', 'index': decisions, 'repair': repair,
                               'decision': decision, 'usage': getattr(agent, 'last_usage', None),
                               'latency_s': getattr(agent, 'last_latency_s', None),
                               'resolved_model': getattr(agent, 'last_model_version', None),
                               'prompt': getattr(agent, 'last_prompt', None)})
                        break
                    except (CommandError, AgentError) as error:
                        code = error.code
                        write({'event': 'decision_rejected', 'reason': code, 'repair': repair,
                               'usage': getattr(agent, 'last_usage', None),
                               'latency_s': getattr(agent, 'last_latency_s', None),
                               'resolved_model': getattr(agent, 'last_model_version', None)})
                        if repair or code not in {'invalid_response', 'invalid_decision', 'invalid_action',
                                                   'stale_observation', 'ambiguous_or_missing_target', 'unsupported_action',
                                                   'repeated_business_action', 'premature_finish'}:
                            return finish({'verdict': 'INCONCLUSIVE', 'reason': code})
                        context['repair_error'] = code
                if clock() >= case_deadline:
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'case_timeout'})
                if stop_requested():
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
                kind = decision['kind']
                if kind in {'finish', 'blocked'}:
                    # Dùng kết luận gắn với quan sát đủ hạn của lệnh trước,
                    # không chấm lại snapshot observe chưa được kiểm tra ổn định.
                    if terminal['verdict'] == 'PASS':
                        steps.append({'step_id': step['step_id'], **terminal})
                        break
                    return finish({**terminal, 'reason': 'agent_blocked' if kind == 'blocked' else terminal['reason']})
                if kind == 'observe':
                    raw, targets = browser.observe(deadline=case_deadline)
                    if raw.get('signals', {}).get('crash'):
                        return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
                    observation = prune(raw, step, case_deadline, 'observe')
                    history.append({'kind': kind, 'status': 'observed'})
                    continue
                action = decision['action']
                primary = is_business_action(case['case_id'], action, chosen, observation)
                timeout_s = command_timeout_s(case['case_id'], action, chosen, targets.get(action['target_id'], {}))
                deadline = min(case_deadline, clock() + timeout_s)
                # Trình duyệt giữ bảng định vị riêng; chỉ bản quan sát công khai vào log.
                execution = browser.execute(action, targets, deadline)
                raw = execution.pop('post_snapshot', None)
                targets = execution.pop('post_targets', {})
                write({'event': 'execution', 'action': action, 'execution': execution,
                       'deadline': deadline, 'timeout_s': timeout_s})
                if execution.get('status') == 'crash':
                    return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
                if execution.get('status') != 'ok' or not execution.get('action_ok'):
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': execution.get('reason', 'execution_failed')})
                if not execution.get('stable'):
                    return finish({'verdict': 'INCONCLUSIVE', 'reason': execution.get('reason', 'observation_timeout')})
                primary_done = primary_done or primary
                if raw is None:
                    raw, targets = browser.observe(deadline=deadline)
                observation = prune(raw, step, deadline, 'after')
                after = deepcopy(observation['evidence'])
                stable = bool(execution.get('stable')) and clock() <= deadline
                history.append({'kind': kind, 'action': action, 'target_name': chosen.get('name', ''),
                                'target_scope': chosen.get('scope', ''), 'status': execution['status'],
                                'reason': 'business_action_completed' if primary else 'action_completed'})
                reached = milestone_reached(case['case_id'], observation, primary_done)
                def assess(expired=False):
                    """Chấm trong cửa sổ lệnh, giữ nguồn trước–sau và không kéo dài hạn."""
                    signals = dict(observation.get('signals', {}))
                    signals['crash'] = signals.get('crash', False) or getattr(browser, '_signals', {}).get('crash', False)
                    return oracle(step, {'before': before, 'after': after,
                                         'before_observation_id': before_observation_id,
                                         'after_observation_id': observation['observation_id'],
                                         'after_text': ' '.join(str(n.get('name', '')) for n in observation['nodes'])},
                                  {'action_ok': primary_done, 'stable': stable, 'milestone_reached': reached,
                                   'deadline_exhausted': expired, 'signals': signals})

                terminal = assess()
                # Sau thao tác chính, chờ hiệu ứng bằng quan sát; không gọi Agent bấm lại.
                last_fingerprint = _fingerprint(raw)
                settle_s = step.get('wait', {}).get('settle_ms', 200) / 1000
                since = clock() - settle_s
                wait = getattr(browser, 'wait', time.sleep)
                observe_evidence = getattr(browser, 'observe_evidence', browser.observe)
                while primary_done and reached and terminal['verdict'] == 'INCONCLUSIVE' and clock() < deadline:
                    if stop_requested():
                        return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
                    remaining = deadline - clock()
                    # Không khởi tạo lượt chụp mới khi chỉ còn dưới một chu kỳ thu DOM.
                    if remaining <= .1:
                        wait(remaining)
                        break
                    wait(.05)
                    if clock() >= deadline:
                        break
                    raw, targets = observe_evidence(deadline=deadline)
                    if raw.get('signals', {}).get('crash'):
                        return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
                    fingerprint = _fingerprint(raw)
                    if fingerprint != last_fingerprint:
                        last_fingerprint, since = fingerprint, clock()
                        observation = prune(raw, step, deadline, 'after')
                        after = deepcopy(observation['evidence'])
                        stable = False
                    else:
                        # API đếm chậm không thay thế lần quan sát thứ hai cùng trạng thái.
                        stable = clock() - since >= settle_s
                    reached = milestone_reached(case['case_id'], observation, primary_done)
                    terminal = assess()
                if primary_done and reached and terminal['verdict'] == 'INCONCLUSIVE' and clock() >= deadline:
                    terminal = assess(expired=True)
                    steps.append({'step_id': step['step_id'], **terminal})
                    return finish(terminal)
                if terminal['verdict'] == 'CRASH' or (reached and terminal['verdict'] != 'INCONCLUSIVE'):
                    steps.append({'step_id': step['step_id'], **terminal})
                    if terminal['verdict'] != 'PASS':
                        return finish(terminal)
                    break
        return finish({'verdict': 'PASS', 'reason': 'all_steps_passed'})
    except AgentError as error:
        if getattr(browser, '_signals', {}).get('crash'):
            return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
        write({'event': 'pruning_or_agent_error', 'reason': error.code})
        return finish({'verdict': 'INCONCLUSIVE', 'reason': error.code})
    except ObservationTimeout:
        if getattr(browser, '_signals', {}).get('crash'):
            return finish({'verdict': 'CRASH', 'reason': 'page_crash'})
        return finish({'verdict': 'INCONCLUSIVE', 'reason': 'observation_timeout'})
    except KeyboardInterrupt:
        return finish({'verdict': 'INCONCLUSIVE', 'reason': 'user_stop'})
    except Exception as error:
        write({'event': 'infrastructure_error', 'type': type(error).__name__})
        return finish({'verdict': 'INCONCLUSIVE', 'reason': 'infrastructure_error'})
