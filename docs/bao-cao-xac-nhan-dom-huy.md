# Báo cáo kiểm tra, xác nhận mô-đun DOM, ánh xạ và cắt tỉa (Nghiệm thu Giai đoạn 1–2)

- **Người thực hiện & xác nhận:** Nguyễn Quang Huy
- **Vai trò phụ trách:** Playwright, trích xuất DOM, ánh xạ phần tử (`target_object` / `target_id`), 4 chế độ cắt tỉa DOM, kiểm soát ngân sách token và phân tích mức giữ bằng chứng
- **Ngày thực hiện:** 07/12/2026
- **Nhánh & phiên bản nền:** Nhánh `huy-hoan-thien-gd3-gd4` tách từ `main` (`2be98af`)
- **Ứng dụng kiểm thử thật:** AuraMart online (`https://aura-mart-seven.vercel.app/vi`) và demo cục bộ (`demo/store.html`)

---

## 1. Phạm vi kiểm tra độc lập đã thực hiện

1. **Dựng môi trường sạch và chạy bộ kiểm thử tự động (`unittest`):**
   - Tạo môi trường ảo `.venv` (`Python 3.12.4`, `playwright 1.65.3`, `google-genai 3.6.1`, `jsonschema 4.26.0`) và `.browser-venv` riêng (`browser-use 1.0.9`) theo đúng hướng dẫn nhóm.
   - **Mốc nền `main` (`2be98af`):** Chạy `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` đạt **270/270 kiểm thử PASS (`OK`, mã thoát `0`, 20.21s)**.
   - **Sau khi bổ sung kiểm thử GĐ3 của Huy:** Mở rộng `SnapshotPruner` hỗ trợ đầy đủ 2 chế độ tham chiếu `full` (ghi nhận tường minh trạng thái vượt trần, không âm thầm cắt nút) và `tag_filter` song song với `integration`/`task_only`/`task_condition`, bổ sung `tests/test_huy_stage3_dom_pruning.py` (8 test) và `tests/test_verify_dom_modes.py` (8 test). Tổng bộ kiểm thử đạt **286/286 PASS (`OK`, mã thoát `0`)**.

2. **Xác nhận bảng ánh xạ 2 tầng (`docs/bang-anh-xa-nghiem-thu.csv` — Mục 10.2):**
   - Tách rõ **tầng Demo GĐ1–2** (`src/webtest/browser/target_mapper.py` trên `demo/store.html`, 23 đối tượng logic) khỏi **tầng AuraMart tích hợp** (`src/webtest/browser/snapshot.py` cho 5 ca `DN-01`, `GH-02`, `GH-06`, `TK-03`, `TT-03`, bao phủ cả đích thao tác `ElementHandle` lẫn 15 đối tượng bằng chứng/witness).
   - Xác minh cơ chế **Scope Disambiguation** (định vị hai nút cùng nhãn `"Thêm vào giỏ"` trên `demo/store.html` và hai nút cùng nhãn `"Xóa"` trong 2 vùng sản phẩm khác nhau `Điện thoại Samsung Galaxy S24 Ultra` vs `Điện thoại Apple iPhone 16` trên AuraMart) và cơ chế từ chối `stale_observation` / `target_detached` khi DOM thay thế phần tử (`tests/test_browser.py`, `tests/test_regressions_huy.py`, `tests/test_huy_stage3_dom_pruning.py`).

3. **Kiểm chứng 4 chế độ cắt tỉa DOM và ranh giới đếm token (Mục 10.4):**
   - Triển khai [verify_dom_modes.py](../verify_dom_modes.py) đo đủ **4 chế độ (`full`, `tag_filter`, `task_only`, `task_condition`)** trên cùng 8 snapshot `before`/`after` thật vừa chụp ngày 07/12/2026 từ `https://aura-mart-seven.vercel.app` (`GH-02`, `GH-06`, `TK-03`, `TT-03`) qua đúng pipeline tuần tự hóa JSON, che bí mật và `gemini_count_tokens` (`gemini-3.5-flash-lite`) ở 3 trần `1.000`, `3.000`, `6.000` token (kèm hàng rào `100.000` byte).
   - **Bằng chứng đầy đủ (96 dòng đánh giá):** [runs/dom_modes/20261207T152756312817Z/report.md](../runs/dom_modes/20261207T152756312817Z/report.md).
   - **Phân biệt 3 đại lượng đo tài nguyên:** `dom_bytes` (byte UTF-8 của JSON DOM), `regex_tokens` (`DOMTokenizer` trên chuỗi JSON DOM — trung bình cao hơn `gemini_count_tokens` **1.622×**, dao động `1.354×–1.776×` trên 94 dòng đo được), `legacy_line_regex_tokens` (định dạng dòng văn bản cũ GĐ2 không gồm khối `evidence`/`proof`), và `dom_tokens` (`gemini_count_tokens` thật).
   - **Xử lý chế độ `full` vượt trần:** Không âm thầm cắt nút khi vượt trần; trên `TK-03 after` (168 nút nguồn), `full` tiêu thụ **11.022 token Gemini** (vượt cả 3 trần `1.000/3.000/6.000`, gắn cờ `full_budget_exceeded=True, budget_overflow_kind="token"`).

4. **Tái lập phân tích hồi cứu Bước 9 (`run_step9.py`) trên máy Huy:**
   - **Tập lịch sử mặc định:** `records: 130`, `pairs: 58` (`42` cặp đủ nhãn so sánh), `unpaired: 0`, `source_inputs_unchanged: true`. Đối chiếu từng tệp với mốc tham chiếu `runs/evaluation/20261204T031719432362Z/`: 100% khớp nội dung cho `pairs.json`, `metrics.json`, `per-case.json` và `confusion-matrices.json` *(chỉ khác 2 trường siêu dữ liệu mới `revision_controlled` và `configuration_signature` trong `records.json` do PR #14 bổ sung theo dõi revision online)*.
   - **Tập online 05/12 (`docs/online-sources-20261205.json`):** `records: 42`, `pairs: 14`, `unpaired: 0`, `source_inputs_unchanged: true`.

5. **Chạy kiểm chứng thực tế trên AuraMart online (`https://aura-mart-seven.vercel.app`) bằng phiên đăng nhập riêng của Huy:**
   - Trích phiên riêng từ Microsoft Edge (`setup_auramart_session.py --from-chrome`, `.local/auramart-online/storage-state.json`, không commit vào Git).
   - **`run_step7.py --verification-only`:** đạt **5/5** (`GH-02:none` PASS, `GH-02:L-01` ONR, `GH-06:none` PASS, `TK-03:none` PASS, `TT-03:none` PASS; tất cả `verified=true`).
   - **`run_step8.py --agent scripted` (5 kịch bản):** `verification:integration` đạt **5/5** (`audit_verified=true`), `scripted:task_condition` đạt **5/5** (`4 PASS`, `1 ONR`, `audit_verified=true`), `scripted:task_only` đạt **1/5** (`GH-02:none`) và dừng an toàn `INCONCLUSIVE` trên **4/5** ca còn lại (`3 missing_evidence`, `1 agent_blocked`).
   - **`run_step8.py --agent llm --scenario GH-06:none --model gemini-3.5-flash-lite --repetitions 1`:** ghi nhận đủ cả 2 lượt chạy (lượt 1 gặp HTTP 503 `api_error` tạm thời từ Google; lượt 2 `runs/step8/20261207T152817966633Z` hoàn tất với `verification:integration` = `PASS`, `llm:task_only` = `INCONCLUSIVE (missing_evidence)`, `llm:task_condition` = `PASS`, `audit_verified=true`).

---

## 2. Tóm tắt kiểm chứng 4 chế độ DOM trên snapshot pha `after` thật của AuraMart online (07/12/2026)

| Ca (số nút nguồn) | Chế độ | Trần `1.000` token (Token / Bằng chứng) | Trần `3.000` token (Token / Bằng chứng) | Trần `6.000` token (Token / Bằng chứng) | Ghi chú kỹ thuật |
|---|---|---:|---:|---:|---|
| `GH-02` (80 nút) | `full` | 4.927 *(vượt trần)* · 2/2 | 4.927 *(vượt trần)* · 2/2 | 4.927 · 2/2 | Giữ toàn bộ 80 nút; vượt trần 1k & 3k |
| `GH-02` (80 nút) | `tag_filter` | 511 · 0/2 | 2.238 · 2/2 | 4.885 · 2/2 | Mất cả 2 ô số lượng ở trần 1.000 |
| `GH-02` (80 nút) | `task_only` | 654 · 0/2 | 2.815 · 2/2 | 2.815 · 2/2 | Ở 3k–6k giữ đủ do ô số lượng là thẻ tương tác |
| `GH-02` (80 nút) | `task_condition` | **846 · 2/2 (100%)** | **2.815 · 2/2 (100%)** | **2.815 · 2/2 (100%)** | Giữ trọn 2/2 ngay tại trần 1.000 (-82.8% vs `full`) |
| `GH-06` (72 nút) | `full` | 4.414 *(vượt trần)* · 3/3 | 4.414 *(vượt trần)* · 3/3 | 4.414 · 3/3 | Giữ toàn bộ 72 nút; vượt trần 1k & 3k |
| `GH-06` (72 nút) | `tag_filter` | 909 · 0/3 | 1.939 · 2/3 | 4.372 · 3/3 | Mất witness vắng mặt Samsung ở 1k & 3k |
| `GH-06` (72 nút) | `task_only` | 735 · 1/3 | 2.608 · 2/3 | 2.608 · 2/3 | Luôn mất `cart_heading` ở mọi trần |
| `GH-06` (72 nút) | `task_condition` | **957 · 3/3 (100%)** | **2.683 · 3/3 (100%)** | **2.683 · 3/3 (100%)** | Giữ trọn 3/3 (gồm witness vắng mặt + `cart_heading`, chỉ +75 token vs `task_only` ở 6k) |
| `TK-03` (168 nút) | `full` | 11.022 *(vượt trần)* · 1/1 | 11.022 *(vượt trần)* · 1/1 | 11.022 *(vượt trần)* · 1/1 | Vượt cả trần 6.000 token |
| `TK-03` (168 nút) | `tag_filter` | 575 · 0/1 | 2.311 · 0/1 | 4.690 · 0/1 | Cắt mất `search_results` ở mọi trần |
| `TK-03` (168 nút) | `task_only` | 512 · 0/1 | 2.633 · 0/1 | 5.397 · 0/1 | Cắt mất `search_results` ở mọi trần |
| `TK-03` (168 nút) | `task_condition` | `minimal_cluster_budget` (0/1) | **2.629 · 1/1 (100%)** | **4.204 · 1/1 (100%)** | Báo vượt trần cụm tối thiểu ở 1k; ở 6k tốn ít hơn `task_only` 1.193 token và giảm 61.9% vs `full` |
| `TT-03` (77 nút) | `full` | 4.283 *(vượt trần)* · 7/7 | 4.283 *(vượt trần)* · 7/7 | 4.283 · 7/7 | Vượt trần 1k & 3k |
| `TT-03` (77 nút) | `tag_filter` | 525 · 0/7 | 2.060 · 2/7 | 4.204 · 7/7 | Mất 5/7 trường đơn hàng ở 3k |
| `TT-03` (77 nút) | `task_only` | 462 · 0/7 | 2.095 · 0/7 | 2.095 · 0/7 | Mất sạch 7/7 bằng chứng xem lại ở mọi trần |
| `TT-03` (77 nút) | `task_condition` | **849 · 7/7 (100%)** | **2.703 · 7/7 (100%)** | **2.703 · 7/7 (100%)** | Giữ trọn 7/7 ngay tại trần 1.000 (-80.2% vs `full`) |

---

## 3. Phạm vi còn hạn chế & chưa xác nhận

- **AuraMart cục bộ (`.local/auramart-step6/app`) và `DN-01` online:** Chưa chạy trên bản cục bộ vì gói runtime `.local/auramart-step6` không nằm trong Git; `DN-01` online chưa chạy do tài khoản thử dùng Google OAuth.
- **Xác nhận chéo từ nhóm:** Toàn bộ lượt chạy online ngày 07/12/2026 và bảng 4 chế độ DOM là xác minh cá nhân của Huy (đã lưu log sạch tại nhánh PR và lập danh mục `docs/online-sources-20261207-huy.json`), đang chờ Thịnh, Mai, Vân và Trang rà soát chéo; không ký thay thành viên khác.

---

## 4. Kết luận xác nhận của Nguyễn Quang Huy

- **Mốc 07/12/2026:** Đã xác nhận phần phụ trách của Huy gồm Playwright/trích DOM, bảng ánh xạ 2 tầng ([bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv)), 4 chế độ cắt tỉa DOM (`full`, `tag_filter`, `task_only`, `task_condition`), phân tách đo token (`dom_bytes` / `regex_tokens` / `gemini_count_tokens`), kiểm thử tự động (**286/286 OK**), tái lập phân tích Bước 9 (`130` lượt lịch sử & `42` lượt online), và kiểm chứng trực tiếp trên AuraMart online (`GH-02`, `GH-06`, `TK-03`, `TT-03`).
- **Cập nhật xác nhận khóa GĐ3–GĐ4 (09/12/2026, nền `main` @ `b22e9dc`, nhánh `huy-xac-nhan-gd3-gd4-0912`):**
  - Chạy lại toàn bộ kiểm thử sau tích hợp khóa GĐ 3 & SauceDemo holdout: **292/292 tests OK**; `check_holdout.py` **ĐẠT 11/11 (0 lộ nhãn)**; `run_step9.py` tái lập khớp tuyệt đối các manifest `final-sources-gd4.json` (`89` lượt), `final-online-sources-gd4.json` (`15` lượt) và `online-sources-20261207-huy.json` (`21` lượt).
  - Bổ sung `36` dòng ánh xạ tầng `saucedemo_holdout` (`SD-01..SD-11`) vào [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv).
  - Kiểm toán phân tích cắt đuôi `TK-03` trần `3,000` token trong [thinh-gd3-gd4.md](thinh-gd3-gd4.md) và đối soát thuật toán `PruneAndEnforceBudget` cùng 5 cơ chế `ME-1..ME-5` trên dữ liệu khóa `09/12/2026` (`89` AuraMart cục bộ + `15` online + `161` SauceDemo holdout); chi tiết xem [phieu-doi-soat-dom-huy.md](phieu-doi-soat-dom-huy.md) và [bao-cao-giai-doan-3-4-huy.md](bao-cao-giai-doan-3-4-huy.md).
