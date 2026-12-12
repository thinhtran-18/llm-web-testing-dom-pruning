"""Offline regression checks for the reviewed paper and local key handling."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from replay_paper import InputReader, load_sauce, paired, summarize
from src.webtest.evaluation.activation import assess_saucedemo
from src.webtest.runner.security import _dotenv_key, load_api_key, redact


class PaperAudit(unittest.TestCase):
    def test_env_file_is_literal_and_environment_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env'
            key = 'AQ.' + 'a' * 40
            path.write_text(f'OTHER=1\nGEMINI_API_KEY="{key}" # local\n', encoding='utf-8-sig')
            self.assertEqual(_dotenv_key(path), key)
            self.assertNotIn(key, redact('error ' + key))
            with patch.dict(os.environ, {'GEMINI_API_KEY': 'environment'}), patch(
                    'src.webtest.runner.security._dotenv_key', return_value='other') as read:
                self.assertEqual(load_api_key(), 'environment')
                read.assert_not_called()

    def test_audit_and_manual_match_cannot_replace_a_dispatched_action(self):
        row = dict(case_id='SD-02', expected_label='ONR', application_observed='ONR', audit_verified=True)
        observation = dict(observation_id='o1', url='https://www.saucedemo.com/inventory.html',
                           nodes=[dict(target_id='n', role='button', name='Add to cart', scope='Bolt T-Shirt')])
        events = [dict(event='configuration', fixture=dict(case_id='SD-02')),
                  dict(event='observation', observation=observation)]
        action = dict(action='click', target_id='n', observation_id='o1')
        for changes, dispatched in [({}, False), ({'target_id': 'wrong'}, True),
                                    ({'observation_id': 'stale'}, True), ({'action': 'fill'}, True)]:
            trace = events + [dict(event='execution', action={**action, **changes},
                                   execution=dict(dispatched=dispatched))]
            self.assertIsNone(assess_saucedemo(row, trace, True)['application_label'])
        events.append(dict(event='execution', action=action, execution=dict(dispatched=True)))
        self.assertEqual(assess_saucedemo(row, events, False)['application_label'], 'ONR')
        row.update(application_observed='PASS', audit_verified=False)
        self.assertEqual(assess_saucedemo(row, events, True)['label_status'], 'DISPUTED')
        self.assertIsNone(assess_saucedemo(row, [], True)['application_label'])

    def test_frozen_holdout_partition_and_pairing(self):
        reader = InputReader()
        rows = [r for r in load_sauce(reader) if r['stage'] == 'llm']
        self.assertTrue(reader.verify())
        self.assertEqual(len(rows), 92)
        for mode, n, detected, measured in [('task_only', 15, 2, 43), ('task_condition', 16, 15, 44)]:
            group = summarize([r for r in rows if r['mode'] == mode])
            counts = group['counts']
            self.assertEqual((counts['known_faults'], counts['TP'], counts['assigned_fault_scenarios']),
                             (n, detected, 18))
            self.assertEqual(group['coverage']['measured'], measured)
        summary = paired(rows)['totals']
        self.assertEqual([summary[k] for k in ('both', 'only_A', 'only_B', 'neither', 'verified_pairs')],
                         [2, 0, 13, 3, 15])
        with self.assertRaises(ValueError):
            paired(rows[:-1])
