# Phiếu đối soát chi tiết Test Oracle (review-needed & per-case — step9-v1)

- **Người lập phiếu:** Chu Bách Trúc Mai (`@trucmai1111`) — Phụ trách Test Oracle
- **Trạng thái xác nhận:** Ý kiến đối soát độc lập của Mai (Test Oracle) — **chờ Nguyễn Thị Cẩm Vân và Trang rà soát, bổ sung ý kiến**
- **Ngày lập:** 05/12/2026
- **Nhánh dữ liệu nguồn:** `codex/ra-soat-ban-giao` (`runs/evaluation/`)
- **Quy tắc áp dụng:** `step9-v1` & Mục 10.3 Kế hoạch nghiệm thu giai đoạn 1–2

> **Phạm vi và giới hạn xác nhận:**
> - **Đã hoàn tất đối soát (ký nhận phần này):** Rà soát toàn bộ 19 bản ghi trong `review-needed.json` và đối chiếu số liệu chi tiết từng ca kiểm thử trong `per-case.json` từ bộ log lưu trữ bước 7–9.
> - **Chưa thực hiện:** Chưa chạy lại đầu-cuối trên AuraMart cục bộ (`python run_step8.py --agent scripted` — Mục 10.4) do đang chờ bàn giao gói runtime `.local/auramart-step6/app`.

---

## 1. Rà soát toàn bộ 19 mục trong `review-needed.json`

Tất cả **19/19 lượt chạy** nằm trong `review-needed.json` đều có kết luận Oracle là `INCONCLUSIVE`, nhãn hiện tại là `UNVERIFIED`, và thuộc nhóm nguyên nhân hạ tầng/thiết lập (`failure_category: "infrastructure"`). **Không có bất kỳ mục nào là lỗi phân loại của Test Oracle.**

| Nhóm nguyên nhân | Số lượt | Mã ca / Biến thể tiêu biểu | Trạng thái bằng chứng (`coverage`) | Đánh giá & Đề xuất xử lý (Mục 10.3) |
|---|---:|---|---|---|
| **1. Lỗi API / Rate limit / Timeout trước pha `after`** | **11** | `TT-03/L-07`, `DN-01/L-09`, `GH-02/CRASH`, `GH-06/DELETE_NO_EFFECT`, `GH-06/CRASH`, `TK-03/LAST_ROW_WRONG`, `TK-03/EMPTY_RESULTS` | `NOT_REACHED` (`missing_final_after_snapshot`, `oracle_reached: false`) | Lỗi hạ tầng xảy ra trước khi tới điểm kiểm tra hậu điều kiện; Oracle không bị gọi sai. Giữ `UNVERIFIED`, loại khỏi mẫu số đánh giá ứng dụng. |
| **2. Lỗi API / Timeout sau pha `before`, mất phần tử đích pha `after`** | **5** | `GH-02/L-02` (3 lượt), `GH-02/CRASH` (1 lượt), `DN-01/L-09` (1 lượt) | `UNKNOWN` (`missing_target` ở pha `after`) | Đọc được trạng thái `before`, mất phần tử `after` do ngắt giữa chừng. Oracle trả `INCONCLUSIVE` thay vì báo nhầm `ONR`. Giữ `UNVERIFIED`. |
| **3. Lỗi thiết lập fixture (`SETUP_FAILED`)** | **3** | `TK-03/LAST_ROW_WRONG` (1 lượt), `TK-03/EMPTY_RESULTS` (2 lượt) ở `step8_main` | `NOT_REACHED` (`missing_observation_logs`, `prepared: false`) | Chưa dựng được fixture ở đợt chính (đã được chạy bù bằng `step8_supp_last_row` và `step8_supp_empty`). Giữ `UNVERIFIED`. |

**Kết luận đối soát `review-needed.json`:** Đề nghị nhóm giữ nguyên `UNVERIFIED` cho cả 19 bản ghi này (không tự suy nhãn từ verdict hay intended_label).

---

## 2. Phân tích chi tiết từng ca kiểm thử từ `per-case.json` (Giai đoạn 2 — `step8_main`)

Bảng dưới đây đối chiếu trực tiếp kết quả vận hành của Test Oracle giữa hai chế độ cắt tỉa DOM trên từng ca kiểm thử (`GH-06`, `TK-03`, `TT-03`, `DN-01`, `GH-02`):

| Ca kiểm thử | Chế độ | Độ phủ bằng chứng | TP / Lỗi xác minh (Recall) | TN_PASS / Bản chuẩn | Chưa kết luận (`U_clean` / `U_fault`) | Nhận xét chuyên môn của Test Oracle |
|---|---|---:|---:|---:|---:|---|
| **GH-06** *(Giỏ hàng — xóa / crash)* | `task_condition` | **31/35 (88.6%)** | **5/5 (100.0%)** | 3/6 | 3 `U_clean`, **0 `U_fault`** | Phát hiện đủ 2/2 `ONR` và 3/3 `CRASH`; 0 bỏ sót lỗi. |
| **GH-06** | `task_only` | 24/40 (60.0%) | **2/5 (40.0%)** | 0/6 | **6 `U_clean`, 3 `U_fault`** | Mất bằng chứng ở 8 lượt (`missing_evidence`), làm Oracle không kết luận được 9/12 lượt. |
| **TK-03** *(Tìm kiếm — dòng cuối / rỗng)* | `task_condition` | **5/5 (100.0%)** | **2/3 (66.7%)** | 2/2 | 0 `U_clean`, 1 `U_fault` | Đạt 100% độ phủ ở các lượt chạy tới đích (1 lượt `U_fault` do lỗi hạ tầng). |
| **TK-03** | `task_only` | **0/4 (0.0%)** | **0/2 (0.0%)** | 0/2 | **2 `U_clean`, 2 `U_fault`** | Bộ lọc cắt sạch phần tử danh sách kết quả (`0%` bằng chứng), Oracle trả `INCONCLUSIVE` toàn bộ. |
| **TT-03** *(Thanh toán — bản chuẩn)* | `task_condition` | **14/14 (100.0%)** | — | **2/2 (100.0%)** | **0** | Giữ trọn 14/14 đơn vị bằng chứng, xác nhận `PASS` cả 2 lượt. |
| **TT-03** | `task_only` | **0/14 (0.0%)** | — | 0/2 (0%) | **2 `U_clean`** | Mất sạch 14 đơn vị bằng chứng và gặp `milestone_not_stable`. |
| **DN-01** *(Đăng nhập — bản chuẩn)* | `task_condition` | **3/4 (75.0%)** | — | 1/2 | 1 `U_clean` (do `api_error`) | Lượt chạy hoàn tất đạt 100% bằng chứng và `TN_PASS`. |
| **DN-01** | `task_only` | **0/4 (0.0%)** | — | 0/2 | **2 `U_clean`** | Mất hoàn toàn `page_path` và `account_logged_in` (`missing_evidence`). |
| **GH-02** *(Giỏ hàng — tăng/giảm SL)* | `task_condition` | **4/4 (100.0%)** | — | 1/2 | 1 `U_clean` (do `api_error`) | Lượt chạy trọn vẹn đạt 100% bằng chứng và `TN_PASS`. |
| **GH-02** | `task_only` | **8/8 (100.0%)** | — | **2/2 (100.0%)** | **0** | Nhiệm vụ tác vụ trùng với đối tượng kiểm tra nên giữ đủ bằng chứng. |

---

## 3. Các ghi nhận kỹ thuật phục vụ đánh giá và viết báo (Giai đoạn 4)

1. **Độ chính xác phân loại đúng loại lỗi (`fault_type_accuracy_among_tp`) đạt 100%:** Trên toàn bộ các ca ở cả bước 7 và bước 8, khi Oracle đã phát hiện lỗi (`TP`), tỷ lệ gọi đúng nhãn `ONR` / `NLE` / `CRASH` là **100%**, không xảy ra nhầm lẫn giữa các nhóm lỗi.
2. **Bảo toàn tuyệt đối tỷ lệ báo động giả (`FP = 0`, `FPR = 0.0%`):** Khi thiếu bằng chứng (kể cả trường hợp `initial_scope_mismatch` ở `GH-06`), Oracle tuân thủ trả về `INCONCLUSIVE` (`U_clean`), không suy diễn thành lỗi ứng dụng.
3. **Sự khác biệt rõ rệt theo đặc thù ca kiểm thử:** Với các ca mà đối tượng kiểm tra trùng với phần tử thao tác chính (`GH-02`), `task_only` vẫn giữ đủ bằng chứng; nhưng với các ca cần kiểm tra phần tử phụ trợ, trạng thái phiên hoặc danh sách tổng hợp (`TK-03`, `TT-03`, `DN-01`, `GH-06`), `task_only` làm sụt độ phủ bằng chứng về `0%–60%`, trong khi `task_condition` duy trì `75%–100%`.
