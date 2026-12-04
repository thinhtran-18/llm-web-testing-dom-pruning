"""Bảng xuất giữ hai mẫu số bằng chứng riêng và không sửa bản ghi nguồn."""

import unittest
from report_step9 import evidence_summary


class EvidenceSummaryTests(unittest.TestCase):
    """Không coi lượt API chưa tới Oracle là đủ bằng chứng."""

    def test_unit_coverage_is_not_no_missing_rate(self):
        """3/4 đơn vị giữ được vẫn là lượt có MissingEvidence."""
        rows = [{'coverage': {'coverage': {'numerator': 3, 'denominator': 4, 'value': .75},
                              'missing_evidence_status': 'MISSING', 'availability_reason': None}},
                {'coverage': {'coverage': {'numerator': None, 'denominator': None, 'value': None},
                              'missing_evidence_status': 'NOT_REACHED', 'availability_reason': 'missing_logs'}}]
        result = evidence_summary(rows)
        self.assertEqual(result['required_evidence_coverage']['value'], .75)
        self.assertEqual(result['no_missing_among_confirmed_assessed']['value'], 0)
        self.assertEqual(result['no_missing_among_confirmed_assessed']['denominator'], 1)
        self.assertEqual(result['coverage_unavailable_attempts'], 1)
