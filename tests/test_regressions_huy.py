"""Hồi quy an toàn snapshot, DOM và ngân sách."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from webtest.browser import BrowserController
from webtest.pruning import DOMPruner
from webtest.pruning.tokenizer import DOMTokenizer

class RegressionTests(unittest.TestCase):
    def setUp(self):
        """Khởi tạo trình duyệt dùng riêng cho từng ca hồi quy."""
        self.c = BrowserController(headless=True)
        self.p = self.c.start()
    def tearDown(self):
        """Đóng trình duyệt sau mỗi ca để giải phóng trạng thái cục bộ."""
        self.c.close()
    def test_password_email_hidden(self):
        """Xác nhận dữ liệu email và mật khẩu không lộ trong snapshot công khai."""
        self.p.set_content('<input type="password" value="secret-123"><input type="email" value="person@example.test"><input type="number" value="2">')
        snap = self.c.capture_snapshot('obs1')
        data = str([n.to_dict() for n in snap.nodes])
        self.assertNotIn('secret-123', data)
        self.assertNotIn('person@example.test', data)
        self.assertIn('2', data)
    def test_stale_command_rejected(self):
        """Xác nhận executor từ chối lệnh tham chiếu quan sát đã cũ."""
        self.p.set_content('<button onclick="this.textContent=\"clicked\"">click</button>')
        snap=self.c.capture_snapshot('obs-new')
        node=next(n for n in snap.nodes if n.role=='button')
        with self.assertRaises(ValueError):
            self.c.execute_action({'schema_version':'0.1','observation_id':'obs-old','target_id':node.node_id,'action':'click'})
    def test_replaced_element_rejected(self):
        """Xác nhận đích thay thế có cùng biểu diễn không kế thừa quyền thao tác."""
        self.p.set_content('<button id="same">Original</button>')
        snap = self.c.capture_snapshot('obs-replaced')
        node = next(n for n in snap.nodes if n.role == 'button')
        self.p.locator('#same').evaluate("el => el.outerHTML='<button id=same>Replacement</button>'")
        with self.assertRaises(ValueError):
            self.c.execute_action({'schema_version':'0.1','observation_id':snap.observation_id,'target_id':node.node_id,'action':'click'})

    def test_budget_is_exact_for_serialized_text(self):
        """Đối chiếu byte của đầu ra tuần tự hóa với trần cài đặt."""
        self.p.set_content('<button>Test</button><p>Some text</p>')
        snap=self.c.capture_snapshot('obs1')
        pruner=DOMPruner()
        result=pruner.prune(snap,mode='full',token_budget=100)
        self.assertEqual(result.token_count, DOMTokenizer.count_tokens(result.to_text()))
        self.assertLessEqual(result.token_count, 100)
    def test_model_counter_counts_whole_serialization(self):
        """Kiểm tra bộ đếm nhận toàn bộ biểu diễn DOM sau tuần tự hóa."""
        self.p.set_content('<button>Xin chào</button>')
        snap = self.c.capture_snapshot('obs1')
        calls = []
        def count(text):
            """Ghi đầu vào và dùng độ dài UTF-8 làm số token giả lập."""
            calls.append(text)
            return len(text.encode('utf-8'))
        result = DOMPruner(token_counter=count, tokenizer_name='test-bytes').prune(snap, mode='full', token_budget=1000)
        self.assertEqual(result.token_count, count(result.to_text()))
        self.assertEqual(result.tokenizer_name, 'test-bytes')
        self.assertIn(result.to_text(), calls)

    def test_too_small_budget_fails_closed(self):
        """Xác nhận chế độ full báo lỗi khi toàn bộ snapshot vượt ngân sách."""
        self.p.set_content('<button>Test</button>')
        with self.assertRaises(ValueError):
            DOMPruner().prune(self.c.capture_snapshot('obs1'),mode='full',token_budget=1)
