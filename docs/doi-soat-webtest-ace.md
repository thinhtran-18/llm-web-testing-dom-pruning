# WebTest-ACE — Đối soát sau khi khóa dữ liệu

A chọn theo tác vụ. B giữ thêm bằng chứng theo điều kiện. Mỗi dòng là một nhóm LLM chính.
Tỷ lệ đầu cuối dùng toàn bộ lượt được giao biến thể lỗi. Recall chỉ xét những lượt có lỗi đã xác minh.
Trên AuraMart, cần xác nhận tiêm lỗi. Trên SauceDemo, cần khớp thao tác chính với đích trong bản chụp, có sự kiện thực thi và hậu kiểm khớp nhãn đã khóa. Giữ nguyên mọi kết luận của Oracle.

| Ứng dụng | Nhánh | Đầu cuối | Recall | FPR toàn bộ | FPR có kết luận | Có kết luận | Độ phủ | Lượt đo phủ | Thiếu usage |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AuraMart | A | 2/10 | 2/10 | 0/14 | 0/1 | 3/24 | 26/78 | 21/24 | 1 |
| AuraMart | B | 5/10 | 5/5 | 0/14 | 0/6 | 11/24 | 34/36 | 8/24 | 6 |
| SauceDemo | A | 2/18 | 2/15 | 0/28 | 0/1 | 3/46 | 74/162 | 43/46 | 6 |
| SauceDemo | B | 15/18 | 15/16 | 0/28 | 0/25 | 40/46 | 165/170 | 44/46 | 5 |

## Cặp được giao biến thể lỗi

| Ứng dụng | Cả hai | Chỉ A | Chỉ B | Cả hai bỏ sót | Cặp xác minh cả hai | A phát hiện trong cặp xác minh | B phát hiện trong cặp xác minh |
|---|---:|---:|---:|---:|---:|---:|---:|
| AuraMart | 2 | 0 | 3 | 5 | 5 | 2 | 5 |
| SauceDemo | 2 | 0 | 13 | 3 | 15 | 2 | 14 |

Ghép theo đợt, cấu hình, kịch bản và lần lặp. Hai lần lặp của một biến thể không phải hai lỗi độc lập.

## Độ phủ và lý do thiếu dữ liệu

- AuraMart A — crash_without_final_dom (2), missing_final_after_snapshot (1)
- AuraMart B — missing_final_after_snapshot (12), fatal_preempts_dom_conditions (2), crash_without_final_dom (2)
- AuraMart có 7 cặp cùng đo được với số đơn vị bằng nhau. A giữ 16/32 và B giữ 30/32.
- SauceDemo A — missing_final_after_snapshot (3)
- SauceDemo B — missing_final_after_snapshot (2)
- SauceDemo có 41 cặp cùng đo được với số đơn vị bằng nhau. A giữ 72/156 và B giữ 151/156.

## Tài nguyên từng nhóm LLM

| Nhóm | Token DOM | Token API ghi nhận | Tổng (s) | Trung vị (s) | Q1–Q3 (s) |
|---|---:|---:|---:|---:|---:|
| AuraMart A | 118200 | 102267 | 335.09 | 11.48 | 9.99–23.53 |
| AuraMart B | 78017 | 61024 | 76.56 | 1.83 | 1.47–3.52 |
| SauceDemo A | 118102 | 117940 | 610.07 | 11.50 | 11.32–16.47 |
| SauceDemo B | 137949 | 127271 | 290.14 | 4.63 | 1.86–11.40 |

Thời gian gồm cả chờ và dừng sớm. Các lần thiếu usage không được ước lượng.

## Phân loại đúng trên TP của SauceDemo

| Nhóm | Nhãn khóa | Nhãn v2 |
|---|---:|---:|
| verification/integration | 5/8 | 7/8 |
| scripted/task_only | 1/1 | 1/1 |
| scripted/task_condition | 6/8 | 8/8 |
| llm/task_only | 2/2 | 2/2 |
| llm/task_condition | 11/15 | 13/15 |

Hai bộ nhãn dùng chung kết luận gốc và điều kiện đưa vào phân tích. Nhãn v2 chỉ dùng để khảo sát độ nhạy.

## Nguyên nhân chưa có kết luận

- AuraMart A — missing_evidence (8), milestone_not_stable (2), missing_before (8), initial_scope_mismatch (2), api_error (1)
- AuraMart B — api_error (6), out_of_task_cart_mutation (1), out_of_task_filter_mutation (5), initial_scope_mismatch (1)
- SauceDemo A — missing_evidence (13), missing_before (23), api_error (5), observation_timeout (1), rate_limited (1)
- SauceDemo B — api_error (4), observation_timeout (1), rate_limited (1)

## Lượt được giao biến thể lỗi nằm ngoài Recall

- 20261209T110145559377Z/llm/TK-03/LAST_ROW_WRONG/task_condition/1 — fault_not_triggered (out_of_task_filter_mutation)
- 20261209T110145559377Z/llm/TK-03/EMPTY_RESULTS/task_condition/1 — fault_not_triggered (out_of_task_filter_mutation)
- 20261209T110145559377Z/llm/GH-06/DELETE_NO_EFFECT/task_condition/2 — fault_not_triggered (api_error)
- 20261209T110145559377Z/llm/TK-03/LAST_ROW_WRONG/task_condition/2 — fault_not_triggered (api_error)
- 20261209T110145559377Z/llm/TK-03/EMPTY_RESULTS/task_condition/2 — fault_not_triggered (out_of_task_filter_mutation)
- llm/SD-02/error/task_only/1 — primary_not_confirmed (api_error)
- llm/SD-08/problem/task_only/1 — primary_not_confirmed (api_error)
- llm/SD-08/problem/task_condition/1 — primary_not_confirmed (api_error)
- llm/SD-08/problem/task_condition/2 — primary_not_confirmed (rate_limited)
- llm/SD-08/problem/task_only/2 — primary_not_confirmed (rate_limited)

## Tái lập

Chạy `python replay_paper.py --output runs/paper/review` tại gốc dự án.
Thư mục đầu ra phải mới. Tệp audit.json lưu kết quả từng nhóm, các cặp, độ nhạy theo nhãn và mã băm nguồn.
Tệp attempts.csv cho phép truy ngược từng lượt. Phân tích chính tách riêng đợt bổ sung TT-03 và không gộp AuraMart trực tuyến.
