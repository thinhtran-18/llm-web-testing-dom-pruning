"""Xác minh thao tác trên SauceDemo từ nhật ký, độc lập với verdict của Oracle."""

from ..runner.loop import is_business_action
from .metrics import FAULTS


def primary_dispatched(case_id, events):
    """Only count a dispatched action tied to its preceding observation and target."""
    if case_id not in {f'SD-{i:02}' for i in range(1, 12)}:
        raise ValueError('unsupported_saucedemo_case')
    observation = {}
    filled = set()
    for event in events:
        if event.get('event') == 'observation':
            observation = event.get('observation') or {}
            continue
        if event.get('event') != 'execution' or event.get('execution', {}).get('dispatched') is not True:
            continue
        action = event.get('action') or {}
        if not (observation.get('url') and action.get('target_id') and action.get('observation_id')
                and action['observation_id'] == observation.get('observation_id') and action.get('action')):
            continue
        matches = [n for n in observation.get('nodes', []) if n.get('target_id') == action['target_id']]
        if len(matches) != 1:
            continue
        node = matches[0]
        if case_id == 'SD-08':
            if action['action'] == 'fill' and action.get('value'):
                filled.add(node.get('name', '').lower())
            if not {'first name', 'last name', 'zip/postal code'} <= filled:
                continue
        if case_id == 'SD-07' and action.get('value') != 'lohi':
            continue
        if is_business_action(case_id, action, node, observation):
            return True
    return False


def assess_saucedemo(row, events, manual_match):
    """A manual reference can validate a clean input, never substitute for a fault trigger."""
    cid = row['case_id']
    prepared = any(e.get('event') == 'configuration' and (e.get('fixture') or {}).get('case_id') == cid
                   for e in events)
    requested = prepared and primary_dispatched(cid, events)
    intended = row['expected_label']
    observed = row.get('application_observed')
    fault = intended in FAULTS
    status, label = 'UNVERIFIED', None
    if not prepared:
        reason = 'fixture_not_confirmed'
    elif fault and not requested:
        reason = 'primary_not_confirmed'
    elif row.get('audit_verified') is True and observed == intended:
        label, status, reason = intended, 'AUTO_OBSERVED', 'audit_match'
    elif intended == 'PASS' and manual_match:
        label, status, reason = intended, 'HUMAN_VERIFIED', 'manual_clean_reference'
    elif observed is not None:
        status, reason = 'DISPUTED', 'audit_conflict'
    else:
        reason = 'audit_unavailable'
    return dict(application_label=label, label_status=status, eligibility_reason=reason,
                prepared=prepared, primary_requested=requested, scenario_activated=requested,
                fault_point_reached=requested if fault else None, fault_injected=None)
