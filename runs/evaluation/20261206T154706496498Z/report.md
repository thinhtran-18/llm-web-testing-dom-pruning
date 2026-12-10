# Bước 9 — đối soát nhãn và tính chỉ số

Phân tích hồi cứu step9-v1. Giữ nguyên dữ liệu và verdict gốc. Nhãn AUTO_OBSERVED/AUTO_REFERENCE do công cụ xác minh; chưa có xác nhận độc lập của thành viên.

Có 130 attempt, 58 cặp A/B cùng cấu hình đã ghi; 42 cặp đủ điều kiện so sánh nhãn. Cặp online chưa xác minh phiên bản deployment không thuộc tập so sánh. Không coi số attempt là số ca độc lập.

Nhãn sạch tham chiếu chỉ được cấp khi có nguồn độc lập và fixture đã chuẩn bị. Vì vậy API lỗi sau chuẩn bị vẫn có thể là U_clean, không làm mất mẫu số bản chuẩn. Nhãn lỗi tham chiếu cần thêm xác nhận lỗi đã được kích hoạt. Bất đồng về lỗi thật giữ riêng; không suy nhãn từ verdict.

## Bảng chỉ số theo tập dữ liệu và nhóm chạy

| Nhóm | Lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Có kết luận |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| step7_main/llm/task_condition | 18 | 13 | 6 | 0 | 1 | 1 | 6/7 = 85.7% | 0/6 = 0.0% | 11/18 = 61.1% |
| step7_main/llm/task_only | 18 | 12 | 3 | 0 | 3 | 5 | 3/6 = 50.0% | 0/6 = 0.0% | 4/18 = 22.2% |
| step8_main/llm/task_condition | 24 | 22 | 7 | 0 | 1 | 5 | 7/8 = 87.5% | 0/14 = 0.0% | 16/24 = 66.7% |
| step8_main/llm/task_only | 24 | 21 | 2 | 0 | 5 | 12 | 2/7 = 28.6% | 0/14 = 0.0% | 4/24 = 16.7% |
| step8_main/scripted/task_condition | 12 | 12 | 5 | 0 | 0 | 1 | 5/5 = 100.0% | 0/7 = 0.0% | 11/12 = 91.7% |
| step8_main/scripted/task_only | 12 | 12 | 1 | 0 | 4 | 6 | 1/5 = 20.0% | 0/7 = 0.0% | 2/12 = 16.7% |
| step8_main/verification/integration | 12 | 12 | 5 | 0 | 0 | 1 | 5/5 = 100.0% | 0/7 = 0.0% | 11/12 = 91.7% |
| step8_supp_empty/llm/task_condition | 2 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/2 = 50.0% |
| step8_supp_empty/llm/task_only | 2 | 2 | 0 | 0 | 2 | 0 | 0/2 = 0.0% | N/A (0/0) | 0/2 = 0.0% |
| step8_supp_empty/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| step8_supp_last_row/llm/task_condition | 2 | 0 | 0 | 0 | 0 | 0 | N/A (0/0) | N/A (0/0) | 0/2 = 0.0% |
| step8_supp_last_row/llm/task_only | 2 | 2 | 0 | 0 | 2 | 0 | 0/2 = 0.0% | N/A (0/0) | 0/2 = 0.0% |
| step8_supp_last_row/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |

## Độ phủ bằng chứng

Đơn vị là một điều kiện–thời điểm. Danh sách là một bundle chỉ hợp lệ khi đủ tất cả giá trị/ID/proof; không đếm dòng đầu thành đủ cả danh sách. Giá trị sai kỳ vọng vẫn có thể là bằng chứng hợp lệ. Ca nhiều bước hoặc log cũ không đủ nguồn có N/A.

| Nhóm | Đơn vị hợp lệ/cần | Có dữ liệu coverage | Không thiếu trong lượt đã xác nhận đánh giá | UNKNOWN | NOT_REACHED |
|---|---|---:|---|---:|---:|
| step7_main/llm/task_condition | 42/64 = 65.6% | 15 | 7/10 = 70.0% | 6 | 2 |
| step7_main/llm/task_only | 18/49 = 36.7% | 11 | 3/5 = 60.0% | 7 | 6 |
| step8_main/llm/task_condition | 57/62 = 91.9% | 17 | 13/15 = 86.7% | 5 | 4 |
| step8_main/llm/task_only | 32/70 = 45.7% | 18 | 2/17 = 11.8% | 3 | 4 |
| step8_main/scripted/task_condition | 34/36 = 94.4% | 10 | 9/10 = 90.0% | 2 | 0 |
| step8_main/scripted/task_only | 20/41 = 48.8% | 11 | 1/10 = 10.0% | 2 | 0 |
| step8_main/verification/integration | 34/36 = 94.4% | 10 | 9/10 = 90.0% | 2 | 0 |
| step8_supp_empty/llm/task_condition | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 1 |
| step8_supp_empty/llm/task_only | 0/2 = 0.0% | 2 | 0/2 = 0.0% | 0 | 0 |
| step8_supp_empty/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| step8_supp_last_row/llm/task_condition | N/A (0/0) | 0 | N/A (0/0) | 0 | 2 |
| step8_supp_last_row/llm/task_only | 0/2 = 0.0% | 2 | 0/2 = 0.0% | 0 | 0 |
| step8_supp_last_row/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |

## Tài nguyên: DOM và usage riêng

| Nhóm | Token DOM qua các quan sát | Byte DOM | Token DOM lớn nhất | Usage Gemini biết được | Lần gọi thiếu usage | Giây runner | Giây gồm setup/hậu kiểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| step7_main/llm/task_condition | 110950 | 338292 | 3364 | 101596 | 6 | 132.31 | N/A |
| step7_main/llm/task_only | 100104 | 305478 | 3364 | 96580 | 12 | 175.555 | N/A |
| step8_main/llm/task_condition | 155265 | 452987 | 4587 | 117702 | 4 | 277.1266 | 317.6776 |
| step8_main/llm/task_only | 159711 | 475536 | 5817 | 140375 | 3 | 369.9954 | 411.4377 |
| step8_main/scripted/task_condition | N/A | 335957 | N/A | N/A | N/A | 71.3851 | 91.8754 |
| step8_main/scripted/task_only | N/A | 293475 | N/A | N/A | N/A | 137.5293 | 157.6399 |
| step8_main/verification/integration | N/A | 545044 | N/A | N/A | N/A | 71.7524 | 97.6326 |
| step8_supp_empty/llm/task_condition | 16946 | 48473 | 4583 | 10656 | 1 | 30.2083 | 33.5525 |
| step8_supp_empty/llm/task_only | 29152 | 86794 | 5817 | 26253 | 0 | 58.7074 | 62.0984 |
| step8_supp_empty/verification/integration | N/A | 83698 | N/A | N/A | N/A | 20.7863 | 22.5419 |
| step8_supp_last_row/llm/task_condition | 9166 | 25708 | 4583 | N/A | 2 | 19.4402 | 22.8936 |
| step8_supp_last_row/llm/task_only | 34370 | 102688 | 5817 | 26205 | 0 | 61.5621 | 65.3392 |
| step8_supp_last_row/verification/integration | N/A | 105383 | N/A | N/A | N/A | 20.9719 | 34.6087 |

Token DOM cộng trên các snapshot đã lọc, có cả snapshot chỉ phục vụ Oracle; không phải token đầu vào đã tính tiền. Không cộng nó vào usage. Thời gian setup/hậu kiểm chỉ có ở nguồn đã ghi; nguồn thiếu giữ N/A. Số dòng chưa có tổng usage có trong metrics.json.

## Cách đọc và giới hạn

- INCONCLUSIVE trên bản chuẩn là U_clean, không phải FP và không gọi là TN đã xác nhận.
- FPR_all_valid_normals dùng mọi bản chuẩn có nhãn hợp lệ; FPR_decided chỉ dùng FP + TN_PASS. Cả hai có tử/mẫu riêng trong metrics.json.
- Lỗi thật không được phát hiện vẫn là FN dù thiếu bằng chứng hoặc API lỗi sau khi lỗi xuất hiện. U_fault là phần con, không cộng lại vào FN.
- Gọi sai loại ONR/NLE/CRASH vẫn là TP về phát hiện lỗi; bảng phân loại và tỷ lệ đúng loại thể hiện phần sai riêng.
- Ma trận gốc, bổ sung, verification, scripted và llm có bảng riêng. Rerun_of chỉ liên kết nguồn, không thay thế lượt cũ.
- Lượt chưa tiêm được lỗi hoặc chưa xác minh nhãn vẫn có trong toàn attempt và tỷ lệ thực hiện kịch bản, không tự gán nhãn lỗi thật.
- Tỷ lệ không thiếu bằng chứng chỉ tính trong các lượt đã xác nhận đánh giá, biết trạng thái MISSING/SUFFICIENT. UNKNOWN/NOT_REACHED được công khai, không coi là đủ.
- Nhãn AUTO_REFERENCE yếu hơn hậu kiểm từng lượt, cần nhóm xem lại. Kết quả này không thay xác minh độc lập của Trang/Vân.
- Usage chỉ cộng phần có số liệu; thời gian/token thiếu không bù bằng 0. Không quy đổi tiền hoặc kết luận B tốt hơn mọi website từ hai lần lặp.

Tệp: manifest.json (hash nguồn), records.json/attempts.csv (từng lượt), labels.json, pairs.json, metrics.json, per-case.json, confusion-matrices.json, evidence-units.csv và review-needed.json.
