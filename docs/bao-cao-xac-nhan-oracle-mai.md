@'
# Báo cáo kiểm tra, đối soát quy tắc bước 9 và nghiệm thu phần Test Oracle

- **Người thực hiện:** Chu Bách Trúc Mai (`@trucmai1111`)
- **Vai trò phụ trách:** Test Oracle — đặc tả điều kiện, bằng chứng, tín hiệu lỗi và kết luận (`PASS`, `ONR`, `NLE`, `CRASH`, `INCONCLUSIVE`)
- **Ngày lập báo cáo:** 05/12/2026
- **Nhánh tham chiếu:** `codex/ra-soat-ban-giao` (commit `2c1a3b8`)
- **Phiên bản quy tắc đối chiếu:** `step9-v1` (ngày 04/12/2026)

---

## 1. Phạm vi công việc đã thực hiện

1. **Kiểm thử độc lập mô-đun Test Oracle và demo trên môi trường sạch (04/12/2026):**
   - Chạy toàn bộ bộ kiểm thử tự động (`unittest`): đạt **239/239** kiểm thử (`OK`, mã thoát `0`).
   - Chạy độc lập kịch bản mẫu `run_demo.py`: kết luận `PASS`, ghi nhận đầy đủ nhật ký sự kiện và bằng chứng.
   - Đã ghi nhận xác nhận kiểm thử và demo trong [PR #8](https://github.com/thinhtran-18/llm-web-testing-dom-pruning/pull/8) (đã hợp nhất).

2. **Đối chiếu logic mã nguồn Oracle với quy tắc đánh giá `step9-v1`:**
   - Rà soát trực tiếp `TestOracle` và `oracle_adapter` đối chiếu với `docs/quy-tac-danh-gia.md` và `docs/phieu-doi-soat-buoc-9.md`.
   - **Tách biệt sự kiện trang:** Ngoại lệ JavaScript đơn lẻ (`pageerror` -> `PageError`) được ghi nhận tách biệt hoàn toàn với sự kiện sập trình duyệt (`crash` -> `Crash`), không tự quy kết `PAGEERROR_ONLY` thành `CRASH`.
   - **Xử lý thiếu bằng chứng và chưa ổn định (`INCONCLUSIVE`):** Hết thời gian chờ điều hướng (`NavigationTimeout`) hoặc bộ lọc cắt mất bằng chứng (`MissingEvidence`) trả về `INCONCLUSIVE`. Trên bản chuẩn đã xác minh, các lượt này được xếp vào `U_clean` chứ không gán nhầm thành báo động giả (`FP`) hay đạt (`TN_PASS`).
   - **Kiểm tra phạm vi danh sách:** Hàm `oracle_text_match_all()` duyệt toàn bộ phần tử khớp bộ chọn và trả về `ONR` ngay khi phát hiện bất kỳ dòng nào sai kỳ vọng, tránh bỏ sót lỗi ở dòng cuối.

3. **Tái lập phân tích hồi cứu bước 9 từ dữ liệu bàn giao (`runs/`) (05/12/2026):**
   - Chạy lệnh `python run_step9.py` trên dữ liệu `runs/` từ nhánh `codex/ra-soat-ban-giao`.
   - **Kết quả thực thi:** Xuất báo cáo tái lập (`records: 130`, `pairs: 58`, `unpaired: 0`, `source_inputs_unchanged: true`).
   - Xác nhận dữ liệu log gốc được giữ nguyên vẹn; bảng chỉ số tái lập khớp hoàn toàn với kết quả bước 9 của nhóm.

---

## 2. Tổng hợp kết quả đối chiếu từ góc độ Test Oracle (theo `step9-v1`)

| Nhóm dữ liệu / Cấu hình | Tổng lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Tỷ lệ có kết luận | Độ phủ bằng chứng |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| `step7_main/llm/task_condition` | 18 | 13 | 6 | 0 | 1 | 1 | 6/7 (85.7%) | 0/6 (0.0%) | 11/18 (61.1%) | 42/64 (65.6%) |
| `step7_main/llm/task_only` | 18 | 12 | 3 | 0 | 3 | 5 | 3/6 (50.0%) | 0/6 (0.0%) | 4/18 (22.2%) | 18/49 (36.7%) |
| `step8_main/llm/task_condition` | 24 | 22 | 7 | 0 | 1 | 5 | 7/8 (87.5%) | 0/14 (0.0%) | 16/24 (66.7%) | 57/62 (91.9%) |
| `step8_main/llm/task_only` | 24 | 21 | 2 | 0 | 5 | 12 | 2/7 (28.6%) | 0/14 (0.0%) | 4/24 (16.7%) | 32/70 (45.7%) |
| `step8_main/scripted/task_condition` | 12 | 12 | 5 | 0 | 0 | 1 | 5/5 (100.0%) | 0/7 (0.0%) | 11/12 (91.7%) | 34/36 (94.4%) |
| `step8_main/scripted/task_only` | 12 | 12 | 1 | 0 | 4 | 6 | 1/5 (20.0%) | 0/7 (0.0%) | 2/12 (16.7%) | 20/41 (48.8%) |
| `step8_main/verification/integration` | 12 | 12 | 5 | 0 | 0 | 1 | 5/5 (100.0%) | 0/7 (0.0%) | 11/12 (91.7%) | 34/36 (94.4%) |
| `step8_supp_empty/llm/task_condition` | 2 | 1 | 1 | 0 | 0 | 0 | 1/1 (100.0%) | N/A (0/0) | 1/2 (50.0%) | 1/1 (100.0%) |
| `step8_supp_empty/llm/task_only` | 2 | 2 | 0 | 0 | 2 | 0 | 0/2 (0.0%) | N/A (0/0) | 0/2 (0.0%) | 0/2 (0.0%) |
| `step8_supp_empty/verification/integration` | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 (100.0%) | N/A (0/0) | 1/1 (100.0%) | 1/1 (100.0%) |
| `step8_supp_last_row/llm/task_condition` | 2 | 0 | 0 | 0 | 0 | 0 | N/A (0/0) | N/A (0/0) | 0/2 (0.0%) | N/A (0/0) |
| `step8_supp_last_row/llm/task_only` | 2 | 2 | 0 | 0 | 2 | 0 | 0/2 (0.0%) | N/A (0/0) | 0/2 (0.0%) | 0/2 (0.0%) |
| `step8_supp_last_row/verification/integration` | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 (100.0%) | N/A (0/0) | 1/1 (100.0%) | 1/1 (100.0%) |

**Nhận xét kỹ thuật từ số liệu:**
- **Không có báo động giả (`FP = 0`, `FPR = 0.0%`):** Toàn bộ các bản chuẩn trên mọi cấu hình không bị Oracle kết luận sai thành lỗi ứng dụng. Các lượt bản chuẩn thiếu bằng chứng được phân tách chính xác vào `U_clean`.
- **Vai trò của bằng chứng điều kiện đối với Oracle:** Ở bước 8 (`step8_main/llm`), khi giữ bằng chứng theo điều kiện (`task_condition`), độ phủ bằng chứng đạt **91.9% (57/62)**, giúp Recall của Oracle đạt **87.5% (7/8)** và tỷ lệ ra kết luận đạt **66.7% (16/24)**. Ngược lại, `task_only` chỉ giữ được **45.7% (32/70)** đơn vị bằng chứng, khiến Recall giảm xuống **28.6% (2/7)** và 12 lượt bản chuẩn rơi vào trạng thái chưa kết luận (`U_clean = 12`).
- **Ca bổ sung giỏ trống và dòng cuối (`step8_supp_empty`, `step8_supp_last_row`):** Khi có bằng chứng theo điều kiện (`task_condition` và `verification`), Oracle phát hiện đạt **100.0% (1/1)**, trong khi `task_only` bỏ sót toàn bộ (**0/2 = 0.0%**) do bị cắt mất phần tử đối chiếu.

---

## 3. Các hạng mục chưa thực hiện / đang chờ bàn giao (theo Kế hoạch bước 10)

- **Chạy nghiệm thu Oracle trên AuraMart cục bộ (`python run_step8.py --agent scripted` — Mục 10.4):** Chưa thực hiện được trên máy cá nhân do script yêu cầu runtime cục bộ tại `.local/auramart-step6/app` (thư mục nằm trong `.gitignore`, chưa có trong gói bàn giao).
- **Xác minh độc lập từng lượt và ký chốt bảng nhãn cuối cùng:** Các nhãn tự động (`AUTO_OBSERVED` / `AUTO_REFERENCE`) trong tập 130 attempt vẫn giữ nguyên trạng thái tham chiếu, không tự gán thay xác nhận thủ công của từng thành viên cho đến khi hoàn tất đối soát chung.

---

## 4. Kết luận xác nhận

- **Đồng ý và xác nhận:** Logic phân loại của `TestOracle`/`oracle_adapter`, quy tắc đánh giá `step9-v1`, và kết quả tái lập số liệu từ bộ dữ liệu `runs/` (`130` attempt, `58` cặp A/B, `source_inputs_unchanged: true`).
- **Chưa xác nhận:** Phần chạy thực nghiệm đầu-cuối `run_step8.py` trên AuraMart cục bộ (chờ nhận gói runtime `.local/auramart-step6`).
'@ | Set-Content -Path "docs/bao-cao-xac-nhan-oracle-mai.md" -Encoding UTF8

## Cập nhật xác nhận thực thi Test Oracle trên AuraMart online (06/12/2026)

- **Người thực hiện:** Chu Bách Trúc Mai (trên máy cá nhân Windows, môi trường độc lập).
- **Môi trường đích:** `https://aura-mart-seven.vercel.app` (`target_environment: online`).
- **Tài liệu hướng dẫn đối chiếu:** `docs/huong-dan-kiem-thu-auramart-online.md` (nhánh `thinh/hoan-thien-auramart-online`).
- **Phương thức phiên:** Trích xuất phiên đăng nhập Google cá nhân hợp lệ qua `--from-chrome` vào `.local/auramart-online/storage-state.json` (giữ cục bộ, không đưa lên Git). Ca `DN-01` chưa chạy online do hệ thống web hiện chỉ kích hoạt luồng đăng nhập Google.

### Kết quả chạy kiểm thử chế độ `scripted` (`run_step8.py`)

| Ca kiểm thử | Biến thể | Đáp án chuẩn | `verification` (`integration`) | `scripted` (`task_only` — A) | `scripted` (`task_condition` — B) | Trạng thái Audit |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **GH-06** | `none` | `PASS` | `INCONCLUSIVE` (`setup_or_audit_error`) | `INCONCLUSIVE` (`missing_evidence`) | **`PASS`** (`all_steps_passed`, `0.92s`) | B & A: `True`; verification: `False` (lỗi khởi tạo mạng nhất thời) |
| **GH-06** | `DELETE_NO_EFFECT` | `ONR` | **`ONR`** (`conditions_mismatch`, `10.17s`) | `INCONCLUSIVE` (`missing_evidence`) | **`ONR`** (`conditions_mismatch`, `10.12s`) | `True` (3/3) |
| **GH-02** | `none` | `PASS` | **`PASS`** (`all_steps_passed`, `3.04s`) | **`PASS`** (`all_steps_passed`, `2.67s`) | **`PASS`** (`all_steps_passed`, `2.62s`) | `True` (3/3) |
| **TK-03** | `none` | `PASS` | **`PASS`** (`all_steps_passed`, `2.06s`) | `INCONCLUSIVE` (`missing_evidence`) | **`PASS`** (`all_steps_passed`, `1.92s`) | `True` (3/3) |
| **TT-03** | `none` | `PASS` | **`PASS`** (`all_steps_passed`, `0.72s`) | `INCONCLUSIVE` (`agent_blocked`) | **`PASS`** (`all_steps_passed`, `0.71s`) | `True` (3/3) |

### Kết luận nghiệm thu phần Test Oracle (Mục 10.4)
- **Tái lập quy trình trên máy thành viên khác:** Đã tái lập thành công toàn bộ quy trình lấy phiên Chrome và chạy 5 kịch bản online trên máy cá nhân mà không cần dựng AuraMart/PostgreSQL cục bộ.
- **Độ chính xác của Test Oracle:**
  - Chế độ `scripted:task_condition` (B) đạt **5/5 khớp đáp án chuẩn (`expected_matches = 1` ở cả 5 kịch bản)**, `incorrect_decisive = 0`, giữ đầy đủ bằng chứng hậu điều kiện cho cả ca chuẩn (`PASS`) và ca tiêm lỗi (`ONR`).
  - Chế độ `scripted:task_only` (A) không phát sinh kết luận sai quyết định (`incorrect_decisive = 0`); các ca bị cắt mất phần tử kiểm tra đều được Oracle phân loại an toàn về `INCONCLUSIVE` (`missing_evidence` hoặc `agent_blocked`).
- **Trạng thái bàn giao của Mai:** Hoàn tất nghiệm thu thiết kế, mã nguồn và thực thi thực tế Test Oracle trên môi trường AuraMart online.