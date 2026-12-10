"""Kiểm thử hồi quy GĐ3 của Nguyễn Quang Huy: 4 chế độ cắt tỉa DOM, witness, token và ánh xạ đích."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from playwright.sync_api import sync_playwright

from webtest.agent.llm import AgentError
from webtest.browser.executor import execute_action
from webtest.browser.snapshot import capture_snapshot
from webtest.pruning.adapter import SnapshotPruner, serialize_dom
from webtest.pruning.tokenizer import DOMTokenizer


def _auramart_cart_snapshot(observation_id: str = "obs-gh06-after") -> dict:
    """Snapshot mẫu cấu trúc AuraMart GH-06 sau khi xóa Samsung, giữ iPhone và tiêu đề giỏ."""
    return {
        "observation_id": observation_id,
        "url": "https://aura-mart-seven.vercel.app/vi/cart",
        "signals": {"crash": False, "pageerror": False},
        "nodes": [
            {
                "target_id": "n-1",
                "tag": "a",
                "role": "link",
                "name": "AuraMart",
                "scope": "header",
                "value": None,
                "actions": ["click"],
                "href": "https://aura-mart-seven.vercel.app/vi",
            },
            {
                "target_id": "n-2",
                "tag": "h1",
                "role": "heading",
                "name": "Giỏ hàng",
                "scope": "Giỏ hàng",
                "value": "Giỏ hàng",
                "actions": [],
                "target_object": "cart_heading",
                "present": True,
            },
            {
                "target_id": "n-3",
                "tag": "p",
                "role": "text",
                "name": "Đoạn mô tả quảng cáo rất dài vượt quá một trăm ký tự nhằm kiểm tra rằng chế độ tag_filter sẽ loại bỏ văn bản dài không cần thiết khỏi snapshot rút gọn của trang thương mại điện tử AuraMart.",
                "scope": "Giỏ hàng",
                "value": "Đoạn mô tả dài",
                "actions": [],
            },
            {
                "target_id": "n-4",
                "tag": "button",
                "role": "button",
                "name": "Xóa",
                "scope": "Điện thoại Samsung Galaxy S24 Ultra",
                "value": None,
                "actions": ["click"],
            },
            {
                "target_id": "n-5",
                "tag": "button",
                "role": "button",
                "name": "Xóa",
                "scope": "Điện thoại Apple iPhone 16",
                "value": None,
                "actions": ["click"],
            },
            {
                "target_id": "n-6",
                "tag": "input",
                "role": "spinbutton",
                "name": "Số lượng",
                "scope": "Điện thoại Apple iPhone 16",
                "value": "1",
                "actions": ["click", "fill"],
                "target_object": "cart_item_quantity_iphone_16",
                "present": True,
            },
            {
                "target_id": "n-7",
                "tag": "meta",
                "role": "text",
                "name": "Samsung Galaxy S24 Ultra",
                "scope": "current_page:cart",
                "value": None,
                "actions": [],
                "target_object": "cart_item_presence_samsung_s24_ultra",
                "present": False,
                "visible": False,
                "source_observation_id": observation_id,
                "proof": {
                    "kind": "presence",
                    "scope": "current_page:cart",
                    "complete": True,
                    "observation_id": observation_id,
                },
            },
        ],
    }


def _gh06_step() -> dict:
    """Lấy bước GH-06 trong bộ ca để dùng cùng snapshot giỏ hàng giả."""
    case = json.loads((ROOT / "datasets/cases/gh-06-auramart.json").read_text("utf-8"))
    return case["steps"][0]


def _tk03_step() -> dict:
    """Lấy bước TK-03 trong bộ ca để kiểm tra bằng chứng danh sách."""
    case = json.loads((ROOT / "datasets/cases/tk-03-auramart.json").read_text("utf-8"))
    return case["steps"][0]


class HuyStage3DomPruningTests(unittest.TestCase):
    """Kiểm chứng 4 chế độ lọc DOM, giới hạn ngân sách, chứng cứ và định vị theo vùng."""

    def test_four_modes_on_auramart_cart_snapshot(self):
        """Đối chiếu các nút được giữ trong bốn chế độ trên cùng snapshot giỏ hàng."""
        snapshot = _auramart_cart_snapshot()
        step = _gh06_step()

        full_pruner = SnapshotPruner(mode="full", token_budget=100000)
        tag_pruner = SnapshotPruner(mode="tag_filter", token_budget=100000)
        a_pruner = SnapshotPruner(mode="task_only", token_budget=100000)
        b_pruner = SnapshotPruner(mode="task_condition", token_budget=100000)

        obs_full = full_pruner.prune(snapshot, step)
        obs_tag = tag_pruner.prune(snapshot, step)
        obs_a = a_pruner.prune(snapshot, step)
        obs_b = b_pruner.prune(snapshot, step)

        self.assertEqual(len(obs_full["nodes"]), len(snapshot["nodes"]))
        self.assertTrue(all(r == "full_snapshot" for r in full_pruner.last_pruning["reasons"].values()))
        self.assertFalse(full_pruner.last_pruning["full_budget_exceeded"])
        self.assertIsNone(full_pruner.last_pruning["budget_overflow_kind"])

        tag_ids = {n["target_id"] for n in obs_tag["nodes"]}
        self.assertNotIn("n-3", tag_ids)
        self.assertIn("n-2", tag_ids)
        self.assertIn("n-4", tag_ids)
        self.assertEqual(tag_pruner.last_pruning["reasons"]["n-4"], "tag_interactive")
        self.assertEqual(tag_pruner.last_pruning["reasons"]["n-2"], "tag_text")

        self.assertIn("n-4", a_pruner.last_pruning["reasons"])
        self.assertEqual(a_pruner.last_pruning["reasons"]["n-4"], "action_target")
        self.assertNotIn("cart_heading", obs_a["evidence"])

        self.assertEqual(b_pruner.last_pruning["reasons"]["n-4"], "action_target")
        for target_obj in (
            "cart_item_presence_samsung_s24_ultra",
            "cart_item_quantity_iphone_16",
            "cart_heading",
        ):
            self.assertIn(target_obj, obs_b["evidence"])

    def test_full_mode_byte_overflow_redacts_skips_counter_and_flags_overflow(self):
        """Xác nhận chế độ full che dữ liệu, báo vượt byte và không gọi bộ đếm token."""
        snapshot = _auramart_cart_snapshot()
        snapshot["nodes"][2]["name"] = "Bí mật super-secret-token-9999 " + ("x" * 600)
        calls = []

        def counter(text, *, remaining_s=None):
            """Đánh dấu lần gọi để phát hiện nếu chế độ full đếm token dù đã vượt byte."""
            calls.append(text)
            return 999

        pruner = SnapshotPruner(
            mode="full",
            token_budget=300,
            counter=counter,
            model_token_budget=1000,
            secrets=("super-secret-token-9999",),
        )
        obs = pruner.prune(snapshot, _gh06_step())

        self.assertEqual(calls, [])
        self.assertEqual(len(obs["nodes"]), len(snapshot["nodes"]))
        self.assertTrue(pruner.last_pruning["full_budget_exceeded"])
        self.assertEqual(pruner.last_pruning["budget_overflow_kind"], "byte")
        self.assertIsNone(obs["token_count"])
        self.assertEqual(obs["tokenizer"], "unavailable")
        self.assertNotIn("super-secret-token-9999", serialize_dom(obs))
        self.assertNotIn("super-secret-token-9999", json.dumps(pruner.last_pruning, ensure_ascii=False))

        strict_pruner = SnapshotPruner(
            mode="full",
            token_budget=300,
            counter=counter,
            model_token_budget=1000,
            secrets=("super-secret-token-9999",),
            strict_full_budget=True,
        )
        with self.assertRaises(AgentError) as ctx:
            strict_pruner.prune(snapshot, _gh06_step())
        self.assertEqual(ctx.exception.code, "full_budget_exceeded")
        self.assertEqual(calls, [])
        self.assertTrue(strict_pruner.last_pruning["full_budget_exceeded"])

    def test_full_mode_token_overflow_never_truncates_and_flags_overflow(self):
        """Xác nhận chế độ full báo vượt token và giữ nguyên toàn bộ snapshot."""
        snapshot = _auramart_cart_snapshot()
        calls = []

        def counter(text, *, remaining_s=None):
            """Trả số token vượt trần cố định để cô lập nhánh xử lý của chế độ full."""
            calls.append(text)
            return 1500

        pruner = SnapshotPruner(
            mode="full",
            token_budget=100000,
            counter=counter,
            model_token_budget=1000,
        )
        obs = pruner.prune(snapshot, _gh06_step())

        self.assertEqual(len(calls), 1)
        self.assertEqual(len(obs["nodes"]), len(snapshot["nodes"]))
        self.assertEqual(obs["token_count"], 1500)
        self.assertEqual(obs["tokenizer"], "gemini_count_tokens")
        self.assertTrue(pruner.last_pruning["full_budget_exceeded"])
        self.assertEqual(pruner.last_pruning["budget_overflow_kind"], "token")

        strict_pruner = SnapshotPruner(
            mode="full",
            token_budget=100000,
            counter=counter,
            model_token_budget=1000,
            strict_full_budget=True,
        )
        with self.assertRaises(AgentError) as ctx:
            strict_pruner.prune(snapshot, _gh06_step())
        self.assertEqual(ctx.exception.code, "full_budget_exceeded")
        self.assertTrue(strict_pruner.last_pruning["full_budget_exceeded"])
        self.assertEqual(strict_pruner.last_pruning["budget_overflow_kind"], "token")

    def test_tag_filter_trims_under_tight_budget_even_to_empty(self):
        """Xác nhận tag_filter có thể bỏ hết nút tùy chọn dưới ngân sách chặt."""
        snapshot = _auramart_cart_snapshot()

        byte_trimmed_pruner = SnapshotPruner(mode="tag_filter", token_budget=50)
        obs_byte = byte_trimmed_pruner.prune(snapshot, _gh06_step())
        self.assertEqual(obs_byte["nodes"], [])
        self.assertEqual(obs_byte["evidence"], {})
        self.assertTrue(byte_trimmed_pruner.last_pruning["budget_trimmed"])
        self.assertTrue(obs_byte["dom_sha256"])

        def counter(text, *, remaining_s=None):
            """Tính số token giả theo số nút để kiểm tra bộ lọc thu nhỏ đầu vào."""
            data = json.loads(text)
            return 5 if not data["nodes"] else 100 + len(data["nodes"]) * 50

        token_trimmed_pruner = SnapshotPruner(
            mode="tag_filter",
            token_budget=100000,
            counter=counter,
            model_token_budget=10,
        )
        obs_token = token_trimmed_pruner.prune(snapshot, _gh06_step())
        self.assertEqual(obs_token["nodes"], [])
        self.assertEqual(obs_token["evidence"], {})
        self.assertEqual(obs_token["token_count"], 5)
        self.assertTrue(token_trimmed_pruner.last_pruning["budget_trimmed"])

    def test_filtered_out_evidence_is_absent_from_evidence_not_present_false(self):
        """Phân biệt bằng chứng bị lọc khỏi kết luận đã xác nhận phần tử vắng mặt."""
        snapshot = _auramart_cart_snapshot()
        step = _gh06_step()

        obs_a = SnapshotPruner(mode="task_only", token_budget=100000).prune(snapshot, step)
        obs_a_tight = SnapshotPruner(mode="task_only", token_budget=260).prune(snapshot, step)
        obs_b = SnapshotPruner(mode="task_condition", token_budget=100000).prune(snapshot, step)

        # Phần tử bị lọc bỏ (cart_heading ở budget lớn, hoặc witness ở budget hẹp) KHÔNG bị biến thành present=False
        self.assertNotIn("cart_heading", obs_a["evidence"])
        self.assertIsNone(obs_a["evidence"].get("cart_heading"))
        self.assertNotIn("cart_item_presence_samsung_s24_ultra", obs_a_tight["evidence"])
        self.assertIsNone(obs_a_tight["evidence"].get("cart_item_presence_samsung_s24_ultra"))

        # Ngược lại, witness vắng mặt thật ở task_condition có present=False kèm proof hợp lệ
        absence = obs_b["evidence"]["cart_item_presence_samsung_s24_ultra"]
        self.assertFalse(absence["present"])
        self.assertFalse(absence["visible"])
        self.assertTrue(absence["proof"]["complete"])
        self.assertEqual(absence["proof"]["scope"], "current_page:cart")
        self.assertEqual(absence["source_observation_id"], snapshot["observation_id"])

    def test_collection_witness_preserved_in_task_condition_and_dropped_in_task_only(self):
        """Đối chiếu việc giữ bằng chứng danh sách của chế độ theo điều kiện và theo tác vụ."""
        obs_id = "obs-tk03-after"
        snapshot = {
            "observation_id": obs_id,
            "url": "https://aura-mart-seven.vercel.app/vi/products?category=mobile",
            "signals": {"crash": False, "pageerror": False},
            "nodes": [
                {
                    "target_id": "n-1",
                    "tag": "button",
                    "role": "button",
                    "name": "Áp dụng",
                    "scope": "Bộ lọc",
                    "value": None,
                    "actions": ["click"],
                },
                {
                    "target_id": "n-2",
                    "tag": "meta",
                    "role": "text",
                    "name": "Danh sách kết quả",
                    "scope": "current_page:catalog",
                    "value": [
                        "Thiết bị di động Samsung Galaxy S24 Ultra",
                        "Thiết bị di động Apple iPhone 16",
                    ],
                    "actions": [],
                    "target_object": "search_results",
                    "present": True,
                    "visible": True,
                    "source_observation_id": obs_id,
                    "proof": {
                        "kind": "collection",
                        "scope": "current_page:catalog",
                        "complete": True,
                        "total": 2,
                        "ids": [
                            "https://aura-mart-seven.vercel.app/vi/products/demo-galaxy-s24-ultra",
                            "https://aura-mart-seven.vercel.app/vi/products/demo-iphone-16",
                        ],
                        "observation_id": obs_id,
                    },
                },
            ],
        }
        step = _tk03_step()

        obs_a = SnapshotPruner(mode="task_only", token_budget=100000).prune(snapshot, step)
        obs_b = SnapshotPruner(mode="task_condition", token_budget=100000).prune(snapshot, step)

        self.assertNotIn("search_results", obs_a["evidence"])
        self.assertIn("search_results", obs_b["evidence"])
        col = obs_b["evidence"]["search_results"]
        self.assertEqual(col["proof"]["kind"], "collection")
        self.assertEqual(col["proof"]["total"], 2)
        self.assertEqual(len(col["proof"]["ids"]), 2)
        self.assertTrue(col["proof"]["complete"])

    def test_regex_estimate_bytes_and_gemini_tokens_are_distinct(self):
        """Kiểm tra ba đơn vị đo regex, byte và token mô hình được báo cáo riêng."""
        snapshot = _auramart_cart_snapshot()
        step = _gh06_step()
        pruner = SnapshotPruner(
            mode="task_condition",
            token_budget=100000,
            counter=lambda text, **kw: 412,
            model_token_budget=6000,
        )
        obs = pruner.prune(snapshot, step)
        serialized = serialize_dom(obs)
        dom_bytes = len(serialized.encode("utf-8"))
        regex_tokens = DOMTokenizer.count_tokens(serialized)

        self.assertEqual(pruner.last_pruning["dom_bytes"], dom_bytes)
        self.assertEqual(pruner.last_pruning["dom_tokens"], 412)
        self.assertEqual(obs["tokenizer"], "gemini_count_tokens")
        self.assertNotEqual(dom_bytes, 412)
        self.assertNotEqual(regex_tokens, dom_bytes)

    def test_scope_disambiguation_and_stale_or_replaced_target_rejection(self):
        """Xác nhận scope phân biệt đích trùng và mã cũ không trỏ vào đích thay thế."""
        html_doc = """
        <html><body>
          <main>
            <h1>Giỏ hàng</h1>
            <article class="cart-row" data-scope="Điện thoại Samsung Galaxy S24 Ultra">
              <h3>Điện thoại Samsung Galaxy S24 Ultra</h3>
              <button id="rm-samsung" type="button">Xóa</button>
            </article>
            <article class="cart-row" data-scope="Điện thoại Apple iPhone 16">
              <h3>Điện thoại Apple iPhone 16</h3>
              <button id="rm-iphone" type="button">Xóa</button>
            </article>
          </main>
        </body></html>
        """
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.route("http://127.0.0.1:3338/vi/cart", lambda route: route.fulfill(body=html_doc, content_type="text/html; charset=utf-8"))
                page.goto("http://127.0.0.1:3338/vi/cart", wait_until="domcontentloaded")

                snap1, targets1 = capture_snapshot(page)
                remove_buttons = [n for n in snap1["nodes"] if n["role"] == "button" and n["name"] == "Xóa"]
                self.assertEqual(len(remove_buttons), 2)
                scopes = {n["scope"]: n["target_id"] for n in remove_buttons}
                self.assertIn("Điện thoại Samsung Galaxy S24 Ultra", scopes)
                self.assertIn("Điện thoại Apple iPhone 16", scopes)
                samsung_id = scopes["Điện thoại Samsung Galaxy S24 Ultra"]

                # Từ chối observation_id cũ (stale_observation)
                stale_res = execute_action(
                    page,
                    {
                        "schema_version": "0.1",
                        "observation_id": "obs-stale-id",
                        "target_id": samsung_id,
                        "action": "click",
                    },
                    targets1,
                    time.monotonic() + 5,
                )
                self.assertEqual(stale_res["status"], "rejected")
                self.assertEqual(stale_res["reason"], "stale_observation")

                # Thay thế nút trong DOM -> phải bị từ chối target_detached
                page.locator("#rm-samsung").evaluate("el => { el.outerHTML = '<button id=\"rm-samsung\" type=\"button\">Xóa</button>'; }")
                replaced_res = execute_action(
                    page,
                    {
                        "schema_version": "0.1",
                        "observation_id": snap1["observation_id"],
                        "target_id": samsung_id,
                        "action": "click",
                    },
                    targets1,
                    time.monotonic() + 5,
                )
                self.assertEqual(replaced_res["status"], "rejected")
                self.assertEqual(replaced_res["reason"], "target_detached")
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
