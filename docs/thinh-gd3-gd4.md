# Báo cáo Giai đoạn 3 & Giai đoạn 4 — Trần Văn Thịnh

**Đề tài:** Nâng cao hiệu quả kiểm thử chức năng web bằng AI Agent dựa trên LLM và cắt tỉa DOM theo điều kiện kiểm tra  
**Người thực hiện:** Trần Văn Thịnh — Nhóm trưởng · Kiến trúc, AI Agent, Trình điều phối (Runner) & Tích hợp  
**Ngày hoàn thành:** 09/12/2026 (UTC+7)  
**Kho mã nguồn:** `thinhtran-18/llm-web-testing-dom-pruning` (nền `main` @ `7a8dc82` + tích hợp khóa GĐ 3)  
**Tài liệu liên kết:** [cau-hinh-khoa-gd3.md](cau-hinh-khoa-gd3.md) · [final-sources-gd4.json](final-sources-gd4.json) · [final-online-sources-gd4.json](final-online-sources-gd4.json)

---

## PHẦN I. KẾT QUẢ GIAI ĐOẠN 3 — TÍCH HỢP, CHẠY THỬ VÀ KHÓA BỘ ĐÁNH GIÁ

### 1. Hoàn thiện tích hợp & sửa lỗi vận hành trước khi khóa

1. **Khóa tham số đo thực nghiệm trong `run_step8.py`:**
   - Bổ sung tham số dòng lệnh `--dom-token-budget` (mặc định `6000` giữ tương thích ngược, dùng `3000` cho đợt đo khóa GĐ 4) ghi trực tiếp vào `configuration.json` và truyền xuống `EvidencePruner` / `SnapshotPruner`.
2. **Tự động làm mới phiên AuraMart online (`check_online_session` trong `run_step8.py` và `run_agent.py`):**
   - Khắc phục triệt để lỗi `online_session_check_http_401` do cookie `__Host-auramart_access` hết hạn sau 15 phút: khi `GET /api/cart?locale=vi` trả `401` (với các ca đã đăng nhập), runner tự gọi `GET /api/auth/get-session` một lần để gia hạn bằng phiên gốc 7 ngày rồi kiểm tra lại trước khi kết luận lỗi phiên.
3. **Tích hợp đầy đủ bộ Holdout độc lập SauceDemo (Phương án A — đóng góp của Trang):**
   - Tiếp nhận và kiểm tra `datasets/holdout/saucedemo/` (`11` ca `SD-01`..`SD-11`, `23` biến thể lỗi thật theo tài khoản, `fixtures.json`, `labels.json`, `check_holdout.py`). Chạy `check_holdout.py` xác nhận **11/11 ca hợp lệ schema, 0 ca lộ nhãn**.
   - Mở rộng tầng thu DOM (`src/webtest/browser/snapshot.py`), thực thi (`executor.py`, `session.py`) và điều phối (`loop.py`) hỗ trợ chuẩn `SauceDemo`: phân biệt vùng chứa theo `.inventory_item`/`.cart_item`, nhận diện `role in {'link', 'button'}` ở `SD-06`, hỗ trợ thao tác `select` nghiệp vụ ở `SD-07`, cơ chế bí danh `{{secret:username}}` ở `SD-01`, và phát hiện chứng cứ vắng mặt `cart_badge_count` / `cart_item_presence_*` kèm `proof`.
   - Xây dựng trình chạy [run_holdout_saucedemo.py](../run_holdout_saucedemo.py) tách tuyệt đối `labels.json` khỏi đầu vào Agent/Oracle, nạp tài khoản bằng cookie `session-username` để không lộ tên tài khoản lỗi (`problem_user`, `error_user`, `performance_glitch_user`), hậu kiểm trạng thái DOM trực tiếp sau khi đã lưu `result.json` gốc, và tính chỉ số đúng chuẩn `step9-metrics-v1`.
4. **Kiểm thử tự động hồi quy:**
   - Bổ sung `tests/test_gd3_freeze.py` (3 test) và `tests/test_saucedemo_holdout.py` (3 test).
   - Chạy toàn bộ bộ kiểm thử `python -m unittest discover -s tests -q`: **292/292 kiểm thử đạt (`OK`, 37.09s)**.

### 2. Cấu hình khóa GĐ 3 & kiểm chứng tiền thực nghiệm

Chi tiết cấu hình bất biến được chốt trong [cau-hinh-khoa-gd3.md](cau-hinh-khoa-gd3.md):
- **Mô hình & Prompt:** `gemini-3.5-flash-lite` · Prompt `step8-v1` · `max_calls = 8` · `max_decisions = 15` · `case_timeout_s = 100s`.
- **Ngân sách:** `dom_token_budget = 3,000` token Gemini · `byte_limit = 100,000` byte UTF-8.
- **Đối chứng:** `task_only` (A) vs `task_condition` (B), `repetitions = 2` (xen kẽ AB/BA và đảo chiều ở lặp 2).
- **Xác minh tiền thực nghiệm trên AuraMart cục bộ & SauceDemo (`scripted` / `verification`):**
  - AuraMart cục bộ (`http://127.0.0.1:3338`): `verification` đạt **12/12 (100%)** khớp đáp án (`audit_verified = True`).
  - SauceDemo (`https://www.saucedemo.com`): sau khi sửa `SD-06` (`role="button"`), `verification` đạt **22/23** có kết luận phát hiện lỗi (`TP=8`, `TN_PASS=14`, `1` lượt `SD-07:problem` bị `agent_blocked` nhất thời ở vòng chạy chính; `scripted:task_condition` đạt **22/23** có kết luận, `Recall = 8/9 = 88.9%`, `Precision = 8/8 = 100%`, `FPR = 0%`).

---

## PHẦN II. KẾT QUẢ GIAI ĐOẠN 4 — THỰC NGHIỆM KHÓA & TỔNG HỢP SỐ LIỆU

### 1. Các đợt chạy thực nghiệm chính thức trên cấu hình khóa (`3,000` token × `2` lần lặp)

1. **Cohort chính có kiểm soát — AuraMart cục bộ (`http://127.0.0.1:3338`):**
   - Đợt chính (`runs/step8/20261209T110145559377Z`): **84 lượt** (`12` verification + `24` scripted + `48` LLM). Do `TT-03:none` gặp `api_error` tạm thời từ Google API ở cả 2 lần lặp nhánh `task_condition`, đã chạy thêm 1 đợt bổ sung riêng cho `TT-03:none` (`runs/step8/20261209T111707664731Z`, `5` lượt), giữ nguyên log gốc theo quy tắc `step9-v1`.
   - Tổng hợp qua `run_step9.py --sources docs/final-sources-gd4.json` ([report.md](../runs/evaluation/20261209T111820303537Z/report.md)): **89 bản ghi, 38 cặp A/B, `unpaired = 0`, `source_inputs_unchanged = true`**.
2. **Cohort đối chiếu — AuraMart online (`https://aura-mart-seven.vercel.app`):**
   - Chạy kiểm chứng 5 kịch bản đại diện (`GH-06:none`, `GH-06:DELETE_NO_EFFECT`, `GH-02:none`, `TK-03:none`, `TT-03:none`) với cơ chế tự làm mới cookie: **15 lượt** (`verification = 5/5`, `scripted:task_condition = 5/5`, `scripted:task_only = 1/5` và `4/5` dừng an toàn `INCONCLUSIVE`), `0` lỗi `401` ([report.md](../runs/evaluation/20261209T111820943996Z/report.md)).
3. **Cohort Holdout độc lập — SauceDemo (`https://www.saucedemo.com`):**
   - Đợt chạy khóa (`runs/holdout/20261209T111738032267Z/report.md`): **161 lượt** trên toàn bộ `11` ca / `23` biến thể (`23` verification + `46` scripted + `92` LLM).

### 2. Bảng tổng hợp kết quả LLM A/B trên hai hệ thống độc lập (`3,000` token × `2` lần lặp)

| Hệ thống & Đợt đo | Phương pháp | Số lượt | TP | FP | FN | TN_PASS | U_clean | Precision | Recall lỗi xác minh | F1 | FPR (toàn chuẩn) | Có kết luận | Độ phủ bằng chứng | Token DOM | API Usage | Thời gian (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **AuraMart local** *(đợt chính 12 kịch bản)* | **A (`task_only`)** | 24 | 2 | 0 | 8 | 1 | 13 | 100.0% | **2/10 (20.0%)** | 33.3% | 0/14 (0.0%) | 3/24 (12.5%) | 26/78 (33.3%) | 118,200 | 102,267 | 335.09 |
| **AuraMart local** *(đợt chính 12 kịch bản)* | **B (`task_condition`)** | 24 | 5 | 0 | 0 | 6 | 8 | 100.0% | **5/5 (100.0%)** | 100.0% | 0/14 (0.0%) | 11/24 (45.8%) | 34/36 (94.4%) | **78,017** | **61,024** | **76.56** |
| **AuraMart local** *(bổ sung `TT-03:none`)* | **A (`task_only`)** | 2 | 0 | 0 | 0 | 0 | 2 | N/A | N/A | N/A | 0/2 (0.0%) | 0/2 (0.0%) | 0/14 (0.0%) | 10,945 | 15,851 | 8.09 |
| **AuraMart local** *(bổ sung `TT-03:none`)* | **B (`task_condition`)** | 2 | 0 | 0 | 0 | 2 | 0 | N/A | N/A | N/A | 0/2 (0.0%) | 2/2 (100.0%) | **14/14 (100.0%)** | 10,174 | **6,651** | **4.32** |
| **SauceDemo holdout** *(23 biến thể lỗi thật)* | **A (`task_only`)** | 46 | 2 | 0 | 16 | 1 | 27 | 100.0% | **2/18 (11.1%)** | 20.0% | 0/28 (0.0%) | 3/46 (6.5%) | 74/162 (45.7%) | 118,102 | 117,940 | 610.07 |
| **SauceDemo holdout** *(23 biến thể lỗi thật)* | **B (`task_condition`)** | 46 | **15** | 0 | 3 | **25** | 3 | 100.0% | **15/18 (83.3%)** | **90.9%** | 0/28 (0.0%) | **40/46 (87.0%)** | **165/170 (97.1%)** | 137,949 | 127,271 | **290.14** |

### 3. Phát hiện kỹ thuật then chốt khi hạ trần xuống `3,000` token

1. **Tính tổng quát hóa mạnh trên web độc lập chưa tinh chỉnh (`SauceDemo`):** Phương pháp B (`task_condition`) nâng tỷ lệ có kết luận từ **6.5% → 87.0%** (+80.5 điểm phần trăm), nâng Recall phát hiện lỗi từ **11.1% → 83.3%**, giữ **Precision = 100% / FPR = 0%**, đồng thời **nhanh hơn 2.1×** (`290.14s` vs `610.07s`) với chi phí API usage chỉ chênh **+7.9%** (`127,271` vs `117,940`).
2. **Đánh đổi phát hiện được ở trần hẹp `3,000` token trên danh sách dài (`TK-03`):** Kiểm tra `events.jsonl` của `TK-03` (`164` nút nguồn) cho thấy gói bằng chứng `search_results` (`n-163`, 12 sản phẩm + 12 URL) chiếm gần trọn trần `3,000` token, khiến thuật toán cắt nửa đuôi loại bỏ nhóm `P4/P3 interactive_candidate` ở cuối — vô tình cắt mất `combobox Danh mục` (`n-28`, đứng sau 18 liên kết header), dẫn tới 5/6 lượt `TK-03` nhánh B dừng ở `out_of_task_filter_mutation` (trong khi ở trần `6,000` token lịch sử, `task_condition` hoàn thành bình thường). Phát hiện này định hướng cải tiến ưu tiên điều khiển biểu mẫu trước liên kết điều hướng.
3. **Kiểm tra an toàn trước khi bàn giao:** Đã quét rò rỉ bí mật toàn bộ log kết quả (`1,157` tệp văn bản, `0` rò rỉ) và giữ nguyên tệp gốc theo quy tắc `step9-v1`.
