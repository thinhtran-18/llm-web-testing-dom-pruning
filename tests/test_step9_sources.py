"""Nguồn thay đổi hoặc cặp không tương thích không được trộn vào phân tích."""

from pathlib import Path
import tempfile
import unittest
from run_step9 import InputReader, contained, pair_records, compatible_reference, scheduled_inventory, finalize_manifest, read_sources, check_cohort


class SourceTests(unittest.TestCase):
    """Giữ nguồn nguyên vẹn và liên kết A/B đúng phiên bản."""

    def test_source_manifest_is_read_and_validated(self):
        """Đọc và ghi nhận manifest hợp lệ, từ chối mục có đường dẫn thoát khỏi phạm vi."""
        import json
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'sources.json'
            source = {'path': 'runs/step8/example', 'adapter': 'step8', 'cohort': 'online', 'planned': {'verification': 1}}
            path.write_text(json.dumps([source]), encoding='utf-8')
            reader = InputReader()
            self.assertEqual(read_sources(reader, path), [source])
            self.assertEqual(len(reader.files), 1)
            path.write_text(json.dumps([{**source, 'path': '../outside'}]), encoding='utf-8')
            with self.assertRaises(ValueError):
                read_sources(InputReader(), path)

    def test_online_unknown_revision_is_not_a_comparable_pair(self):
        """Xác nhận hai lượt online chưa xác minh phiên bản không tạo thành cặp có thể đối chiếu nhãn."""
        common = {'cohort': 'online', 'run_id': 'run', 'stage': 'llm', 'case_id': 'GH-06',
                  'variant': 'none', 'repeat': 1, 'application_label': 'PASS',
                  'configuration_signature': 'same', 'revision_controlled': False}
        a = {**common, 'mode': 'task_only', 'attempt_id': 'a'}
        b = {**common, 'mode': 'task_condition', 'attempt_id': 'b'}
        # Ngay cả hai dòng có cùng chữ ký cấu hình cũng cần xác minh phiên bản ngoài hệ thống.
        pairs, _ = pair_records([a, b])
        self.assertFalse(pairs[0]['label_comparable'])
        self.assertEqual(pairs[0]['reason'], 'deployment_revision_uncontrolled')

    def test_unverified_online_runs_cannot_share_aggregate_cohort(self):
        """Xác nhận hai lượt online thiếu phiên bản không được gộp chung vào một nhóm phân tích."""
        cohorts = {}
        online = {'target_environment': 'online', 'base_url': 'https://aura-mart-seven.vercel.app'}
        check_cohort(cohorts, 'shared', online, 'run1')
        with self.assertRaisesRegex(ValueError, 'cohort_environment_mismatch'):
            check_cohort(cohorts, 'shared', online, 'run2')

    def test_detects_input_change(self):
        """Hash đầu vào phải phát hiện sửa tệp sau khi đọc."""
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'results.json'
            path.write_text('[]', encoding='utf-8')
            reader = InputReader()
            reader.read(path)
            self.assertTrue(reader.verify())
            path.write_text('[1]', encoding='utf-8')
            self.assertFalse(reader.verify())

    def test_row_path_cannot_escape_run(self):
        """Không đọc tệp ngoài run theo đường dẫn do log cung cấp."""
        with tempfile.TemporaryDirectory() as name:
            with self.assertRaises(ValueError):
                contained(Path(name), '../outside/events.jsonl')

    def test_reference_checks_windows_paths_and_fixture_versions(self):
        """Dấu gạch Windows không được làm bỏ qua kiểm phiên bản fixture."""
        base = {'app_source_sha256': {'x': '1'}, 'files_sha256': {'demo\\fixture.py': 'old'}}
        ref = {'app_source_sha256': {'x': '1'}, 'files_sha256': {'demo/fixture.py': 'new'}}
        with self.assertRaisesRegex(ValueError, 'fixture_version'):
            compatible_reference(base, ref)

    def test_unknown_online_revision_cannot_validate_external_reference(self):
        """Xác nhận origin trùng nhau không đủ để kiểm chứng tham chiếu nếu chưa biết phiên bản triển khai."""
        config = {'target_environment': 'online', 'base_url': 'https://aura-mart-seven.vercel.app',
                  'app_source_sha256': None, 'files_sha256': {}}
        with self.assertRaisesRegex(ValueError, 'reference_app_version_unverified'):
            compatible_reference(config, dict(config))

    def test_pair_requires_same_configuration(self):
        """Không ghép A phiên bản cũ với B mới hoặc lấy lượt khác bù vào."""
        common = {'cohort': 'main', 'run_id': 'run', 'stage': 'llm', 'case_id': 'GH-06',
                  'variant': 'none', 'repeat': 1, 'application_label': 'PASS'}
        a = {**common, 'mode': 'task_only', 'configuration_signature': 'old', 'attempt_id': 'a'}
        b = {**common, 'mode': 'task_condition', 'configuration_signature': 'new', 'attempt_id': 'b'}
        pairs, rejected = pair_records([a, b])
        self.assertEqual(pairs, [])
        self.assertEqual(rejected[0]['reason'], 'configuration_mismatch')
        b['configuration_signature'] = 'old'
        pairs, rejected = pair_records([a, b])
        self.assertTrue(pairs[0]['label_comparable'])

    def test_schedule_detects_missing_slot_even_if_total_count_matches(self):
        """Thừa ca khác không được bù lượt A/B thực ra chưa có."""
        rows = [{'stage': 'llm', 'case_id': 'GH-06', 'variant': 'none', 'mode': 'task_only', 'repeat': 1},
                {'stage': 'llm', 'case_id': 'TK-03', 'variant': 'none', 'mode': 'task_condition', 'repeat': 1}]
        result = scheduled_inventory(rows, ['llm'], [('GH-06', 'none')], 1)
        self.assertEqual(len(result['missing_slots']), 1)
        self.assertEqual(len(result['unexpected_slots']), 1)
        self.assertFalse(result['fully_represented'])

    def test_failed_final_integrity_check_does_not_mark_complete(self):
        """Nguồn đổi trong lúc xuất thì manifest không được đóng dấu hoàn thành."""
        import json
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            manifest = {'source_inputs_unchanged': False, 'analysis_status': 'IN_PROGRESS'}
            (root / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'input_changed_after_export'):
                finalize_manifest(root, manifest, SimpleNamespace(verify=lambda: False))
            saved = json.loads((root / 'manifest.json').read_text('utf-8'))
            self.assertFalse(saved['source_inputs_unchanged'])
            self.assertEqual(saved['analysis_status'], 'IN_PROGRESS')
