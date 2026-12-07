# Phiếu đối soát kết quả Test Oracle & Trace — Giai đoạn 3 (Chu Bách Trúc Mai)

> **Cập nhật 07/12/2026:** Trang đã rà Mục 1 và 2, nêu các điểm cần điều chỉnh trong Mục 1; Mục 3 vẫn chờ log để xác minh độc lập. Xem [ghi nhận ý kiến của Trang](ghi-nhan-doi-soat-trang-20261207.md) và [comment gốc](https://github.com/thinhtran-18/llm-web-testing-dom-pruning/pull/15#issuecomment-7470154769). Nội dung của Mai bên dưới được giữ theo thời điểm lập phiếu.

> **Phạm vi và giới hạn xác nhận:**
> - **Đã hoàn tất đối soát cá nhân (ký nhận phần này):** Rà soát toàn bộ 19 bản ghi trong `review-needed.json` và đối chiếu số liệu chi tiết từng ca kiểm thử trong `per-case.json` từ bộ log lưu trữ bước 7–9 (`codex/ra-soat-ban-giao`), rà soát giao diện tích hợp và phân loại 4 nhóm nguyên nhân qua `trace`.
> - **Lượt chạy kiểm tra độc lập của Mai (06/12/2026):** Mai tự chạy độc lập `run_step8.py --agent scripted` cho 5 kịch bản (`GH-06:none`, `GH-02:none`, `TK-03:none`, `TT-03:none`, `GH-06:DELETE_NO_EFFECT`) và ghi nhận tách riêng ở Mục 3 bên dưới (không trộn lẫn mẫu số với tập lịch sử `step9-v1`).
> - **Chưa có xác nhận chéo / phạm vi còn chờ:** **Vân và Trang chưa xem xét** và chưa đối chiếu độc lập các lượt chạy mới này (nhãn hiện mới do công cụ và Mai tự kiểm tra); chưa dùng để thay thế xác minh độc lập của nhóm hoặc khẳng định kết luận A/B cuối cùng. Các bảng số liệu lịch sử ở Mục 1 và Mục 2 giữ nguyên theo bộ log đối soát `step9-v1` (`codex/ra-soat-ban-giao`).

---

## 1. Đối soát 19 bản ghi trong `review-needed.json` (`step9-v1`)

Toàn bộ **19/19** lượt chạy trong `review-needed.json` có kết luận Oracle là `INCONCLUSIVE`, nhãn hiện tại giữ `UNVERIFIED` và thuộc nhóm hạ tầng/thiết lập (`failure_category: "infrastructure"`), không có mục nào là lỗi phân loại của Test Oracle:

- **11 lượt lỗi API / Rate limit / Timeout trước pha `after`** (`NOT_REACHED`, `missing_final_after_snapshot`, `oracle_reached: false`): gồm `TT-03/L-07`, `DN-01/L-09`, `GH-02/CRASH`, `GH-06/DELETE_NO_EFFECT`, `GH-06/CRASH`, `TK-03/LAST_ROW_WRONG`, `TK-03/EMPTY_RESULTS`. Oracle không bị gọi sai trước mốc hậu điều kiện; giữ `UNVERIFIED` và tách khỏi mẫu số lỗi chức năng sản phẩm.
- **5 lượt lỗi API / Timeout sau pha `before`, mất phần tử đích pha `after`** (`UNKNOWN`, `missing_target` ở pha `after`): gồm `GH-02/L-02` (3 lượt), `GH-02/CRASH` (1 lượt), `DN-01/L-09` (1 lượt). Oracle trả `INCONCLUSIVE` thay vì suy đoán nhầm thành `ONR`; giữ `UNVERIFIED`.
- **3 lượt lỗi thiết lập fixture** (`SETUP_FAILED`, `NOT_REACHED`, `missing_observation_logs`, `prepared: false`): gồm `TK-03/LAST_ROW_WRONG` (1 lượt) và `TK-03/EMPTY_RESULTS` (2 lượt) ở `step8_main` (đã có chạy bù qua `step8_supp_last_row` và `step8_supp_empty`); giữ `UNVERIFIED`.

---

## 2. Đối soát chi tiết từng ca kiểm thử (`per-case.json` — `step8_main`)

| Ca kiểm thử | Chế độ | Độ phủ bằng chứng | TP / Lỗi xác minh | TN_PASS / Bản chuẩn | Chưa kết luận (`U_clean` / `U_fault`) | Ghi chú đối soát |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `GH-06` | `task_condition` | 31/35 (88.6%) | 5/5 (100.0%) | 3/6 | 3 `U_clean`, 0 `U_fault` | Phát hiện đủ 2/2 `ONR` và 3/3 `CRASH` khi đủ bằng chứng |
| `GH-06` | `task_only` | 24/40 (60.0%) | 2/5 (40.0%) | 0/6 | 6 `U_clean`, 3 `U_fault` | Thiếu bằng chứng (`missing_evidence`) ở 8 lượt, dừng an toàn |
| `TK-03` | `task_condition` | 5/5 (100.0%) | 2/3 (66.7%) | 2/2 | 0 `U_clean`, 1 `U_fault` | Đạt 100% độ phủ ở các lượt tới đích; 1 lượt `U_fault` do hạ tầng |
| `TK-03` | `task_only` | 0/4 (0.0%) | 0/2 (0.0%) | 0/2 | 2 `U_clean`, 2 `U_fault` | Bộ lọc cắt sạch phần tử danh sách kết quả, Oracle trả `INCONCLUSIVE` |
| `TT-03` | `task_condition` | 14/14 (100.0%) | — | 2/2 (100.0%) | 0 | Giữ trọn 14/14 đơn vị bằng chứng và xác nhận `PASS` cả 2 lượt |
| `TT-03` | `task_only` | 0/14 (0.0%) | — | 0/2 (0%) | 2 `U_clean` | Mất sạch 14 đơn vị bằng chứng và gặp `milestone_not_stable` |
| `DN-01` | `task_condition` | 3/4 (75.0%) | — | 1/2 | 1 `U_clean` (`api_error`) | Lượt hoàn tất đạt 100% bằng chứng và `TN_PASS`; 1 lượt dừng do `api_error` |
| `DN-01` | `task_only` | 0/4 (0.0%) | — | 0/2 | 2 `U_clean` | Mất hoàn toàn `page_path` và `account_logged_in` (`missing_evidence`) |
| `GH-02` | `task_condition` | 4/4 (100.0%) | — | 1/2 | 1 `U_clean` (`api_error`) | Lượt trọn vẹn đạt 100% bằng chứng và `TN_PASS`; 1 lượt dừng do `api_error` |
| `GH-02` | `task_only` | 8/8 (100.0%) | — | 2/2 (100.0%) | 0 | Đối tượng kiểm tra trùng thao tác chính nên giữ đủ bằng chứng |

---

## 3. Bổ sung lượt chạy kiểm tra độc lập của Mai (ngày 06/12/2026)

> **Lưu ý:** Kết quả dưới đây là lượt chạy kiểm tra độc lập của cá nhân Mai (lưu log tại `runs/step8/<timestamp>/`), tách riêng khỏi mẫu số lịch sử `step9-v1`. **Vân và Trang chưa xem xét** và chưa xác nhận độc lập các bản ghi này.

| Ca / Biến thể | Chế độ | Đáp án | Kết luận Oracle | Audit | Lý do | Ghi chú đối soát của Mai |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `GH-06:none` | `integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | Xác minh chuẩn luồng |
| `GH-06:none` | `task_only` | `PASS` | `INCONCLUSIVE` | `True` | `missing_evidence` | Dừng an toàn khi bộ lọc cắt thiếu bằng chứng giỏ hàng |
| `GH-06:none` | `task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | Giữ đủ bằng chứng điều kiện, kết luận khớp đáp án |
| `GH-02:none` | `integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | Xác minh chuẩn luồng (`elapsed_s: 2.12s`) |
| `GH-02:none` | `task_only` | `PASS` | `PASS` | `True` | `all_steps_passed` | Đối tượng trùng thao tác chính nên giữ đủ bằng chứng (`elapsed_s: 1.87s`) |
| `GH-02:none` | `task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | Giữ đủ bằng chứng điều kiện, kết luận khớp đáp án (`elapsed_s: 1.96s`) |
| `TK-03:none` | `integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | Xác minh chuẩn luồng (`elapsed_s: 1.74s`) |
| `TK-03:none` | `task_only` | `PASS` | `INCONCLUSIVE` | `True` | `missing_evidence` | Dừng an toàn khi bộ lọc cắt thiếu phần tử danh sách kết quả (`elapsed_s: 20.63s`) |
| `TK-03:none` | `task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | Giữ đủ bằng chứng điều kiện, kết luận khớp đáp án (`elapsed_s: 1.42s`) |
| `TT-03:none` | `integration` | `PASS` | `INCONCLUSIVE` | `False` | `setup_or_audit_error` | Sự cố thiết lập/kiểm toán (`Audit: False`), tách khỏi lỗi sản phẩm |
| `TT-03:none` | `task_only` | `PASS` | `INCONCLUSIVE` | `True` | `agent_blocked` | Thao tác bị chặn do thiếu phần tử sau cắt tỉa, dừng an toàn (`elapsed_s: 0.88s`) |
| `TT-03:none` | `task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | Giữ đủ bằng chứng điều kiện, kết luận khớp đáp án (`elapsed_s: 0.79s`) |
| `GH-06:DELETE_NO_EFFECT` | `integration` | `ONR` | `ONR` | `True` | `conditions_mismatch` | Xác minh chuẩn lỗi xóa không hiệu lực (`elapsed_s: 10.15s`) |
| `GH-06:DELETE_NO_EFFECT` | `task_only` | `ONR` | `INCONCLUSIVE` | `True` | `missing_evidence` | Dừng an toàn khi thiếu bằng chứng (`elapsed_s: 10.08s`) |
| `GH-06:DELETE_NO_EFFECT` | `task_condition` | `ONR` | `ONR` | `True` | `conditions_mismatch` | Bắt đúng lỗi `ONR` khớp đáp án chuẩn (`elapsed_s: 10.08s`) |

- **`task_condition`:** Khớp đáp án **5/5 ca** (4 `PASS`, 1 `ONR`), `Audit: True` toàn bộ, `incorrect_decisive = 0`.
- **`task_only`:** Khớp đáp án **1/5 ca** (`GH-02:none`); **4/5 ca** còn lại dừng an toàn ở `INCONCLUSIVE` (3 `missing_evidence`, 1 `agent_blocked`), `incorrect_decisive = 0`.
- **`verification:integration`:** **4/5 ca** khớp đáp án (`PASS`/`ONR`), **1/5 ca** (`TT-03:none`) dừng do `setup_or_audit_error` (`Audit: False`).
- **Lưu ý lệnh báo cáo:** `run_step8.py` tự sinh `report.md`, `results.csv` và `summary.html` trong từng thư mục con `runs/step8/<timestamp>/`; nếu gọi thủ công `report_step8.py` thì cần truyền tham số `directory`.
