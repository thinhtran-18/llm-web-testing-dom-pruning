"""Kiểm thử giao diện tác nhân và giới hạn ngân sách bằng bộ mô hình giả, không gọi dịch vụ Gemini."""

import json
import unittest
from types import SimpleNamespace


class FakeModels:
    """Ghi đối số SDK và trả dữ liệu giả từ dịch vụ."""

    def __init__(self, response):
        """Lưu phản hồi hoặc lỗi sẽ phát sinh khi gọi."""
        self.response = response
        self.generations = []
        self.counts = []

    def generate_content(self, *, model, contents, config):
        """Mô phỏng phản hồi sinh quyết định."""
        self.generations.append((model, contents, config))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response

    def count_tokens(self, *, model, contents, config):
        """Mô phỏng số token do nhà cung cấp đếm."""
        self.counts.append((model, contents, config))
        return SimpleNamespace(total_tokens=17)


class FakeAPIError(Exception):
    """Lỗi giả có mã HTTP và thông báo riêng từ dịch vụ."""

    def __init__(self, code):
        """Tạo lỗi với nội dung kiểm tra rò rỉ."""
        super().__init__("private-sdk-detail")
        self.code = code


class AgentTests(unittest.TestCase):
    def make_agent(self, response, **options):
        """Tạo Agent với dịch vụ thử nghiệm tại ranh giới SDK."""
        from src.webtest.agent.llm import LLMAgent

        models = FakeModels(response)
        return LLMAgent(SimpleNamespace(models=models), **options), models

    def test_script_uses_current_ids_and_stops_when_exhausted(self):
        """Quyết định động lấy id từ quan sát vừa được cấp."""
        from src.webtest.agent.scripted import ScriptedAgent

        def click_current(observation, context):
            """Lấy nút hiện tại từ ảnh chụp và mục tiêu trong ngữ cảnh."""
            return {
                "kind": "act",
                "action": {
                    "schema_version": "0.1", "observation_id": observation["observation_id"],
                    "target_id": observation["nodes"][0]["target_id"], "action": context["task"],
                },
            }

        agent = ScriptedAgent([{"kind": "observe"}, click_current])
        self.assertEqual(agent.decide({}, {}), {"kind": "observe"})
        current = {"observation_id": "obs-2", "nodes": [{"target_id": "n-8"}]}
        self.assertEqual(agent.decide(current, {"task": "click"})["action"], {
            "schema_version": "0.1", "observation_id": "obs-2", "target_id": "n-8", "action": "click",
        })
        self.assertEqual(agent.decide(current, {})["kind"], "blocked")

    def test_sdk_receives_only_public_context_and_observation_fields(self):
        """Chỉ dữ liệu đã cấp và tham chiếu bí mật đi vào prompt."""
        response = SimpleNamespace(text='{"kind":"observe"}', model_version="flash-resolved")
        agent, models = self.make_agent(response, secrets=("synthetic-password", "n-1", "email"))
        observation = {
            "observation_id": "obs-1", "url": "http://localhost:3000/login?key=credential-query",
            "nodes": [{"target_id": "n-1", "role": "textbox", "name": "Email", "actions": ["fill"],
                       "raw_html": "private-html", "selector": "private-selector",
                       "options": [{"label": "Cửa hàng", "value": "store", "selector": "private-option"}]}],
            "evidence": {"cart": {"present": True, "value": ["Samsung", 1], "source_id": "n-1", "fault": "private-evidence"}},
            "signals": {"crash": False, "pageerror": False, "raw_stack": "private-stack"},
            "target_map": {"n-1": "private-target-map"}, "tokenizer": "google-genai", "token_count": 5,
        }
        context = {
            "task": "Thử đăng nhập", "goal": "Đăng nhập synthetic-password hay pilot@example.test",
            "conditions": [{"target_object": "cart", "expected_value": 1, "label": "private-condition-label"}],
            "history": [{"kind": "observe", "reason": "past-decision"}]
                       + [{"kind": "observe"}] * 3
                       + [{"kind": "act", "action": {"value": "{{secret:email}}", "private": "private-action"},
                           "target_map": "private-history"}],
            "budget": {"remaining_s": 3.5, "remaining_calls": 2, "mode": "private-mode"},
            "repair_error": "invalid_response", "fault_id": "private-fault-id", "labels": "private-labels",
            "mode": "private-ab-mode", "logs": "private-audit",
        }

        self.assertEqual(agent.decide(observation, context), {"kind": "observe"})
        model, contents, config = models.generations[0]
        public = json.loads(contents)
        self.assertEqual(model, "gemini-3.5-flash-lite")
        self.assertIn("{{secret:email}}", contents)
        for excluded in ("private-", "credential-query", "synthetic-password", "pilot@example.test", "past-decision"):
            self.assertNotIn(excluded, contents)
        self.assertEqual(public["observation"]["nodes"][0], {
            "target_id": "n-1", "role": "textbox", "name": "Email", "actions": ["fill"],
            "options": [{"label": "Cửa hàng", "value": "store"}],
        })
        self.assertEqual(public["observation"]["evidence"]["cart"], {"present": True, "value": ["Samsung", 1], "source_id": "n-1"})
        self.assertEqual(public["context"]["conditions"], [{"target_object": "cart", "expected_value": 1}])
        self.assertEqual(config["http_options"]["timeout"], 3500)
        self.assertEqual(config["response_mime_type"], "application/json")
        self.assertEqual(config["response_json_schema"]["properties"]["kind"]["enum"], ["act", "observe", "blocked"])

    def test_finish_is_available_only_after_primary_action(self):
        """Không cho chọn finish trước thao tác chính, vẫn cho blocked."""
        agent, models = self.make_agent(SimpleNamespace(text='{"kind":"blocked"}'))
        agent.decide({}, {"primary_done": False})
        agent.decide({}, {"primary_done": True})
        first = models.generations[0][2]["response_json_schema"]["properties"]["kind"]["enum"]
        second = models.generations[1][2]["response_json_schema"]["properties"]["kind"]["enum"]
        self.assertEqual(first, ["act", "observe", "blocked"])
        self.assertEqual(second, ["act", "observe", "finish", "blocked"])

    def test_provider_usage_and_latency_report_observed_values(self):
        """Giữ số token gốc và thời gian đã đo của lần gọi."""
        metadata = SimpleNamespace(prompt_token_count=36, candidates_token_count=15, total_token_count=81, thoughts_token_count=30)
        response = SimpleNamespace(text='{"kind":"finish"}', usage_metadata=metadata, model_version="gemini-flash-resolved")
        times = iter([20.0, 20.25])
        agent, _ = self.make_agent(response, clock=lambda: next(times))
        self.assertEqual(agent.decide({}, {}), {"kind": "finish"})
        self.assertEqual(agent.last_usage, {
            "prompt_token_count": 36, "candidates_token_count": 15, "total_token_count": 81, "thoughts_token_count": 30,
        })
        self.assertEqual(agent.last_latency_s, 0.25)
        self.assertEqual(agent.calls, 1)
        self.assertEqual(agent.last_model_version, "gemini-flash-resolved")

    def test_missing_usage_stays_unknown(self):
        """Khi SDK thiếu số liệu, lần gọi giữ trạng thái chưa có số token."""
        agent, _ = self.make_agent(SimpleNamespace(text='{"kind":"finish"}', usage_metadata=None))
        agent.decide({}, {})
        self.assertIsNone(agent.last_usage)

    def test_provider_errors_expose_only_stable_codes(self):
        """Phân loại lỗi API và timeout mà không xuất dữ liệu bên trong lỗi."""
        from src.webtest.agent.llm import AgentError

        for source, code in (
            (FakeAPIError(401), "auth_error"), (FakeAPIError(403), "auth_error"),
            (FakeAPIError(429), "rate_limited"), (TimeoutError("private-sdk-detail"), "timeout"),
            (FakeAPIError(500), "api_error"),
        ):
            with self.subTest(code=code):
                agent, models = self.make_agent(source)
                with self.assertRaises(AgentError) as caught:
                    agent.decide({}, {})
                self.assertEqual(caught.exception.code, code)
                self.assertNotIn("private-sdk-detail", str(caught.exception))
                self.assertEqual(len(models.generations), 1)
                self.assertEqual(agent.calls, 1)
                self.assertIsNone(agent.last_usage)

    def test_malformed_or_refused_decisions_report_a_repairable_code(self):
        """Phản hồi rỗng hoặc sai JSON trả lỗi cố định để runner xử lý."""
        from src.webtest.agent.llm import AgentError

        for reply in (None, "private-raw-reply", "[]", '{"kind":"unknown"}'):
            with self.subTest(reply=reply):
                agent, _ = self.make_agent(SimpleNamespace(text=reply))
                with self.assertRaisesRegex(AgentError, "^invalid_response$"):
                    agent.decide({}, {})

    def test_generation_budget_and_token_count_use_separate_counters(self):
        """Đếm token vẫn có số lần gọi riêng và timeout dương."""
        from src.webtest.agent.llm import AgentError

        agent, models = self.make_agent(SimpleNamespace(text='{"kind":"finish"}'), max_calls=1, secrets=("n-1",))
        agent.decide({}, {})
        with self.assertRaisesRegex(AgentError, "^call_budget$"):
            agent.decide({}, {})
        serialized = '{"nodes":[{"target_id":"n-1"}]}'
        self.assertEqual(agent.count_tokens(serialized, remaining_s=0.0001), 17)
        self.assertEqual(models.counts[0][1], serialized)
        self.assertEqual(models.counts[0][2]["http_options"]["timeout"], 1)
        self.assertEqual(len(models.generations), 1)
        self.assertEqual(agent.calls, 1)
        self.assertEqual(agent.count_calls, 1)

    def test_elapsed_budget_rejects_request_before_counting_any_attempt(self):
        """Hết thời gian thì không tạo yêu cầu SDK."""
        from src.webtest.agent.llm import AgentError

        agent, models = self.make_agent(SimpleNamespace(text='{"kind":"finish"}'))
        with self.assertRaisesRegex(AgentError, "^time_budget$"):
            agent.decide({}, {"budget": {"remaining_s": 0}})
        self.assertEqual(agent.calls, 0)
        self.assertEqual(models.generations, [])
