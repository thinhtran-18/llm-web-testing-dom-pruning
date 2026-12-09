# Bước 9 — đối soát nhãn và tính chỉ số

Phân tích hồi cứu step9-v1. Giữ nguyên dữ liệu và verdict gốc. Nhãn AUTO_OBSERVED/AUTO_REFERENCE do công cụ xác minh; chưa có xác nhận độc lập của thành viên.

Có 89 attempt, 38 cặp A/B cùng cấu hình đã ghi; 33 cặp đủ điều kiện so sánh nhãn. Cặp online chưa xác minh phiên bản deployment không thuộc tập so sánh. Không coi số attempt là số ca độc lập.

Nhãn sạch tham chiếu chỉ được cấp khi có nguồn độc lập và fixture đã chuẩn bị. Vì vậy API lỗi sau chuẩn bị vẫn có thể là U_clean, không làm mất mẫu số bản chuẩn. Nhãn lỗi tham chiếu cần thêm xác nhận lỗi đã được kích hoạt. Bất đồng về lỗi thật giữ riêng; không suy nhãn từ verdict.

## Bảng chỉ số theo tập dữ liệu và nhóm chạy

| Nhóm | Lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Có kết luận |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| auramart_local_3k_main/llm/task_condition | 24 | 19 | 5 | 0 | 0 | 8 | 5/5 = 100.0% | 0/14 = 0.0% | 11/24 = 45.8% |
| auramart_local_3k_main/llm/task_only | 24 | 24 | 2 | 0 | 8 | 13 | 2/10 = 20.0% | 0/14 = 0.0% | 3/24 = 12.5% |
| auramart_local_3k_main/scripted/task_condition | 12 | 12 | 4 | 0 | 1 | 1 | 4/5 = 80.0% | 0/7 = 0.0% | 10/12 = 83.3% |
| auramart_local_3k_main/scripted/task_only | 12 | 12 | 1 | 0 | 4 | 6 | 1/5 = 20.0% | 0/7 = 0.0% | 2/12 = 16.7% |
| auramart_local_3k_main/verification/integration | 12 | 12 | 5 | 0 | 0 | 1 | 5/5 = 100.0% | 0/7 = 0.0% | 11/12 = 91.7% |
| auramart_local_3k_supp_tt03/llm/task_condition | 2 | 2 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/2 = 0.0% | 2/2 = 100.0% |
| auramart_local_3k_supp_tt03/llm/task_only | 2 | 2 | 0 | 0 | 0 | 2 | N/A (0/0) | 0/2 = 0.0% | 0/2 = 0.0% |
| auramart_local_3k_supp_tt03/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |

## Độ phủ bằng chứng

Đơn vị là một điều kiện–thời điểm. Danh sách là một bundle chỉ hợp lệ khi đủ tất cả giá trị/ID/proof; không đếm dòng đầu thành đủ cả danh sách. Giá trị sai kỳ vọng vẫn có thể là bằng chứng hợp lệ. Ca nhiều bước hoặc log cũ không đủ nguồn có N/A.

| Nhóm | Đơn vị hợp lệ/cần | Có dữ liệu coverage | Không thiếu trong lượt đã xác nhận đánh giá | UNKNOWN | NOT_REACHED |
|---|---|---:|---|---:|---:|
| auramart_local_3k_main/llm/task_condition | 34/36 = 94.4% | 8 | 7/8 = 87.5% | 10 | 6 |
| auramart_local_3k_main/llm/task_only | 26/78 = 33.3% | 21 | 1/21 = 4.8% | 2 | 1 |
| auramart_local_3k_main/scripted/task_condition | 34/36 = 94.4% | 10 | 8/9 = 88.9% | 3 | 0 |
| auramart_local_3k_main/scripted/task_only | 20/41 = 48.8% | 11 | 1/10 = 10.0% | 2 | 0 |
| auramart_local_3k_main/verification/integration | 34/36 = 94.4% | 10 | 9/10 = 90.0% | 2 | 0 |
| auramart_local_3k_supp_tt03/llm/task_condition | 14/14 = 100.0% | 2 | 2/2 = 100.0% | 0 | 0 |
| auramart_local_3k_supp_tt03/llm/task_only | 0/14 = 0.0% | 2 | 0/2 = 0.0% | 0 | 0 |
| auramart_local_3k_supp_tt03/verification/integration | 7/7 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |

## Tài nguyên: DOM và usage riêng

| Nhóm | Token DOM qua các quan sát | Byte DOM | Token DOM lớn nhất | Usage Gemini biết được | Lần gọi thiếu usage | Giây runner | Giây gồm setup/hậu kiểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| auramart_local_3k_main/llm/task_condition | 78017 | 225941 | 2936 | 61024 | 6 | 76.5613 | 110.6195 |
| auramart_local_3k_main/llm/task_only | 118200 | 355544 | 2942 | 102267 | 1 | 335.087 | 371.0329 |
| auramart_local_3k_main/scripted/task_condition | N/A | 335957 | N/A | N/A | N/A | 76.0229 | 95.7076 |
| auramart_local_3k_main/scripted/task_only | N/A | 293475 | N/A | N/A | N/A | 140.8206 | 160.6734 |
| auramart_local_3k_main/verification/integration | N/A | 545044 | N/A | N/A | N/A | 87.9252 | 125.9423 |
| auramart_local_3k_supp_tt03/llm/task_condition | 10174 | 30480 | 2739 | 6651 | 0 | 4.3173 | 6.8834 |
| auramart_local_3k_supp_tt03/llm/task_only | 10945 | 32495 | 2276 | 15851 | 0 | 8.0939 | 10.7837 |
| auramart_local_3k_supp_tt03/verification/integration | N/A | 26250 | N/A | N/A | N/A | 0.5581 | 2.1608 |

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
