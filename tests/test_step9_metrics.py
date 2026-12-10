"""Đối chiếu công thức chỉ số với những bảng đếm được bằng tay."""

import unittest

from src.webtest.evaluation.metrics import summarize_records


def record(identity, label, verdict, **extra):
    """Tạo bản ghi nhỏ với nhãn đã xác minh hoặc nhãn chưa biết."""
    return {'attempt_id': identity, 'application_label': label, 'intended_label': label,
            'label_status': 'AUTO_OBSERVED' if label else 'UNVERIFIED',
            'verdict': verdict, 'reason': '', 'failure_category': 'none', **extra}


class MetricTests(unittest.TestCase):
    """Chưa kết luận không tự thành FP hoặc làm biến mất lỗi thật."""

    def test_clean_unknown_is_not_false_positive_or_confirmed_tn(self):
        """Sáu PASS, một cảnh báo, ba chưa kết luận cho FPR toàn bộ1/10."""
        rows = [record(str(i), 'PASS', 'PASS') for i in range(6)]
        rows += [record('alarm', 'PASS', 'ONR')]
        rows += [record('u' + str(i), 'PASS', 'INCONCLUSIVE') for i in range(3)]
        result = summarize_records(rows)
        self.assertEqual(result['counts']['FP'], 1)
        self.assertEqual(result['counts']['TN_PASS'], 6)
        self.assertEqual(result['counts']['U_clean'], 3)
        self.assertEqual(result['metrics']['FPR_all_valid_normals']['value'], .1)
        # FPR theo lượt có kết luận loại ba lượt INCONCLUSIVE khỏi mẫu số 10.
        self.assertEqual(result['metrics']['FPR_decided']['denominator'], 7)
        self.assertEqual(result['metrics']['conclusion_rate']['value'], .7)

    def test_unknown_and_pass_on_real_fault_are_missed_without_double_counting(self):
        """Ba lỗi thật gồm một phát hiện, một PASS và một chưa kết luận."""
        rows = [record('a', 'ONR', 'ONR'), record('b', 'NLE', 'PASS'),
                record('c', 'CRASH', 'INCONCLUSIVE', reason='missing_evidence')]
        result = summarize_records(rows)
        self.assertEqual(result['counts']['TP'], 1)
        self.assertEqual(result['counts']['FN_PASS'], 1)
        self.assertEqual(result['counts']['FN_UNCONCLUDED'], 1)
        self.assertEqual(result['counts']['U_fault'], 1)
        self.assertEqual(result['metrics']['recall_verified_faults']['denominator'], 3)
        self.assertEqual(result['metrics']['recall_verified_faults']['value'], 1 / 3)
        self.assertEqual(result['metrics']['f1_detection']['value'], .5)

    def test_wrong_fault_type_is_detection_but_not_correct_classification(self):
        """ONR bị gọi CRASH vẫn là TP nhị phân, nhưng sai loại."""
        result = summarize_records([record('a', 'ONR', 'Crash')])
        self.assertEqual(result['counts']['TP'], 1)
        self.assertEqual(result['confusion_matrix']['ONR']['CRASH'], 1)
        self.assertEqual(result['metrics']['fault_type_accuracy_all_known_faults']['value'], 0)
        self.assertEqual(result['metrics']['fault_type_accuracy_among_tp']['denominator'], 1)

    def test_untriggered_fault_stays_in_assigned_yield_not_verified_recall(self):
        """Không tự gán lỗi thật, nhưng giữ lần không kích hoạt được trong hiệu quả đầu-cuối."""
        rows = [record('a', 'ONR', 'ONR', fault_injected=True),
                record('b', None, 'INFRA_ERROR', intended_label='ONR', fault_injected=False)]
        result = summarize_records(rows)
        self.assertEqual(result['counts']['unverified'], 1)
        self.assertEqual(result['metrics']['recall_verified_faults']['value'], 1)
        self.assertEqual(result['metrics']['fault_scenario_yield']['value'], .5)
        self.assertEqual(result['metrics']['injection_rate']['value'], .5)

    def test_infra_after_verified_fault_is_kept_as_missed(self):
        """Lỗi API không loại một lỗi ứng dụng đã được xác minh khỏi recall."""
        result = summarize_records([record('a', 'ONR', 'INFRA_ERROR', reason='api_error', failure_category='infra')])
        self.assertEqual(result['counts']['FN_UNCONCLUDED'], 1)
        self.assertEqual(result['counts']['FN_ERROR'], 1)
        self.assertEqual(result['counts']['U_fault'], 0)
        self.assertEqual(result['metrics']['recall_verified_faults']['value'], 0)
        self.assertEqual(result['operational_reasons']['api_error'], 1)

    def test_zero_denominators_remain_unknown(self):
        """Không có mẫu thì giữ N/A, không gán0 hoặc100%."""
        result = summarize_records([])
        for value in result['metrics'].values():
            self.assertIsNone(value['value'])
            self.assertEqual(value['reason'], 'zero_denominator')

    def test_duplicate_ids_and_unverified_labels_are_rejected(self):
        """Dữ liệu trùng hoặc nhãn mâu thuẫn không được đi vào công thức."""
        item = record('a', 'PASS', 'PASS')
        with self.assertRaisesRegex(ValueError, 'duplicate_attempt_id'):
            summarize_records([item, item])
        for status in ('UNVERIFIED', 'DISPUTED'):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, 'unverified_nonnull_label'):
                summarize_records([record('b', 'PASS', 'PASS', label_status=status)])

    def test_known_resource_sum_does_not_fill_missing_values_with_zero(self):
        """Tổng phần có số liệu và số dòng thiếu được trình bày riêng."""
        rows = [record('a', 'PASS', 'PASS', observed_total_tokens=20, elapsed_s=2),
                record('b', None, 'INCONCLUSIVE', observed_total_tokens=None)]
        resources = summarize_records(rows)['resources']
        self.assertEqual(resources['observed_total_tokens'], 20)
        self.assertEqual(resources['rows_without_token_totals'], 1)
        self.assertEqual(resources['median_elapsed_s'], 2)
        self.assertIsNone(summarize_records([record('c', None, 'INCONCLUSIVE')])['resources']['observed_total_tokens'])

    def test_unknown_verdict_and_empty_id_are_rejected(self):
        """Không coi lỗi nhập nhãn là một kiểu kết luận hợp lệ."""
        with self.assertRaisesRegex(ValueError, 'invalid_verdict'):
            summarize_records([record('a', 'PASS', 'maybe')])
        with self.assertRaisesRegex(ValueError, 'invalid_attempt_id'):
            summarize_records([record('', 'PASS', 'PASS')])

    def test_all_clean_unknown_has_zero_alarm_but_no_decided_fpr(self):
        """Không cảnh báo không có nghĩa đã xác nhận các bản chuẩn đúng."""
        result = summarize_records([record('a', 'PASS', 'INCONCLUSIVE')])
        self.assertEqual(result['metrics']['FPR_all_valid_normals']['value'], 0)
        self.assertIsNone(result['metrics']['FPR_decided']['value'])
        self.assertEqual(result['metrics']['conclusion_rate']['value'], 0)
        self.assertEqual(result['counts']['TN_PASS'], 0)

    def test_f1_zero_has_real_denominator_when_errors_exist(self):
        """Không TP nhưng có FN và FP thì F1 bằng0, không phải mẫu rỗng."""
        result = summarize_records([record('missed', 'ONR', 'PASS'), record('alarm', 'PASS', 'ONR')])
        ratio = result['metrics']['f1_detection']
        self.assertEqual(ratio, {'numerator': 0, 'denominator': 2, 'value': 0, 'reason': None})

    def test_unexpected_fault_does_not_inflate_assigned_fault_yield(self):
        """TP trên bản dự kiến đúng không được cộng vào mẫu lỗi được giao."""
        rows = [record('unexpected', 'ONR', 'ONR', intended_label='PASS'),
                record('not-triggered', None, 'INCONCLUSIVE', intended_label='ONR', fault_injected=False)]
        result = summarize_records(rows)
        self.assertEqual(result['counts']['TP'], 1)
        self.assertEqual(result['metrics']['fault_scenario_yield']['value'], 0)

    def test_operational_category_is_diagnostic_without_changing_source_verdict(self):
        """API lỗi vẫn INCONCLUSIVE theo nguồn; thống kê vận hành không cộng kép."""
        rows = [record('fault', 'ONR', 'INCONCLUSIVE', failure_category='infrastructure', reason='api_error'),
                record('clean', 'PASS', 'INCONCLUSIVE', failure_category='agent', reason='agent_blocked')]
        result = summarize_records(rows)
        self.assertEqual(result['counts']['operational_on_fault'], 1)
        self.assertEqual(result['counts']['operational_on_clean'], 1)
        self.assertEqual(result['counts']['U_fault'], 1)
        self.assertEqual(result['counts']['U_clean'], 1)
        self.assertEqual(result['counts']['FN_TOTAL'], 1)
        self.assertEqual(result['confusion_matrix']['ONR']['INCONCLUSIVE'], 1)
        self.assertEqual(result['confusion_matrix']['ONR']['INFRA_ERROR'], 0)

    def test_dom_resources_stay_separate_from_provider_usage(self):
        """Cộng DOM riêng, lấy max đúng và không bù usage chưa biết bằng0."""
        rows = [record('a', 'PASS', 'PASS', dom_tokens_sum=10, dom_bytes_sum=30,
                       dom_token_max=8, observations=2, observed_total_tokens=100, total_with_setup_s=3),
                record('b', None, 'INCONCLUSIVE', dom_tokens_sum=20, dom_bytes_sum=50,
                       dom_token_max=12, observations=3, observed_total_tokens=None, total_with_setup_s=4)]
        resources = summarize_records(rows)['resources']
        self.assertEqual(resources['dom_tokens_sum'], 30)
        self.assertEqual(resources['dom_bytes_sum'], 80)
        self.assertEqual(resources['dom_token_max'], 12)
        self.assertEqual(resources['observations'], 5)
        self.assertEqual(resources['observed_total_tokens'], 100)
        self.assertEqual(resources['rows_without_token_totals'], 1)
        self.assertEqual(resources['total_with_setup_s'], 7)
        unknown = summarize_records([record('unknown', None, 'INCONCLUSIVE')])['resources']
        for field in ('dom_tokens_sum', 'dom_bytes_sum', 'dom_token_max', 'observations', 'total_with_setup_s'):
            self.assertIsNone(unknown[field])
