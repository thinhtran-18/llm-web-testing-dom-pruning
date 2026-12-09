# Bước 9 — đối soát nhãn và tính chỉ số

Phân tích hồi cứu step9-v1. Giữ nguyên dữ liệu và verdict gốc. Nhãn AUTO_OBSERVED/AUTO_REFERENCE do công cụ xác minh; chưa có xác nhận độc lập của thành viên.

Có 15 attempt, 5 cặp A/B cùng cấu hình đã ghi; 0 cặp đủ điều kiện so sánh nhãn. Cặp online chưa xác minh phiên bản deployment không thuộc tập so sánh. Không coi số attempt là số ca độc lập.

Nhãn sạch tham chiếu chỉ được cấp khi có nguồn độc lập và fixture đã chuẩn bị. Vì vậy API lỗi sau chuẩn bị vẫn có thể là U_clean, không làm mất mẫu số bản chuẩn. Nhãn lỗi tham chiếu cần thêm xác nhận lỗi đã được kích hoạt. Bất đồng về lỗi thật giữ riêng; không suy nhãn từ verdict.

## Bảng chỉ số theo tập dữ liệu và nhóm chạy

| Nhóm | Lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Có kết luận |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| online_crosscheck_gh02_none/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_gh02_none/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_gh02_none/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_gh06_delete_no_effect/scripted/task_condition | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_crosscheck_gh06_delete_no_effect/scripted/task_only | 1 | 1 | 0 | 0 | 1 | 0 | 0/1 = 0.0% | N/A (0/0) | 0/1 = 0.0% |
| online_crosscheck_gh06_delete_no_effect/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_crosscheck_gh06_none/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_gh06_none/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_crosscheck_gh06_none/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_tk03_none/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_tk03_none/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_crosscheck_tk03_none/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_tt03_none/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_crosscheck_tt03_none/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_crosscheck_tt03_none/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |

## Độ phủ bằng chứng

Đơn vị là một điều kiện–thời điểm. Danh sách là một bundle chỉ hợp lệ khi đủ tất cả giá trị/ID/proof; không đếm dòng đầu thành đủ cả danh sách. Giá trị sai kỳ vọng vẫn có thể là bằng chứng hợp lệ. Ca nhiều bước hoặc log cũ không đủ nguồn có N/A.

| Nhóm | Đơn vị hợp lệ/cần | Có dữ liệu coverage | Không thiếu trong lượt đã xác nhận đánh giá | UNKNOWN | NOT_REACHED |
|---|---|---:|---|---:|---:|
| online_crosscheck_gh02_none/scripted/task_condition | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh02_none/scripted/task_only | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh02_none/verification/integration | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh06_delete_no_effect/scripted/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh06_delete_no_effect/scripted/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_crosscheck_gh06_delete_no_effect/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh06_none/scripted/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_gh06_none/scripted/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_crosscheck_gh06_none/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_tk03_none/scripted/task_condition | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_tk03_none/scripted/task_only | 0/1 = 0.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_crosscheck_tk03_none/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_tt03_none/scripted/task_condition | 7/7 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_crosscheck_tt03_none/scripted/task_only | 0/7 = 0.0% | 1 | N/A (0/0) | 1 | 0 |
| online_crosscheck_tt03_none/verification/integration | 7/7 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |

## Tài nguyên: DOM và usage riêng

| Nhóm | Token DOM qua các quan sát | Byte DOM | Token DOM lớn nhất | Usage Gemini biết được | Lần gọi thiếu usage | Giây runner | Giây gồm setup/hậu kiểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| online_crosscheck_gh02_none/scripted/task_condition | N/A | 41560 | N/A | N/A | N/A | 2.1209 | 3.735 |
| online_crosscheck_gh02_none/scripted/task_only | N/A | 41560 | N/A | N/A | N/A | 1.9015 | 3.4044 |
| online_crosscheck_gh02_none/verification/integration | N/A | 67303 | N/A | N/A | N/A | 1.7812 | 3.4866 |
| online_crosscheck_gh06_delete_no_effect/scripted/task_condition | N/A | 20446 | N/A | N/A | N/A | 10.0801 | 12.1046 |
| online_crosscheck_gh06_delete_no_effect/scripted/task_only | N/A | 19954 | N/A | N/A | N/A | 10.0677 | 12.05 |
| online_crosscheck_gh06_delete_no_effect/verification/integration | N/A | 47896 | N/A | N/A | N/A | 10.0961 | 11.6801 |
| online_crosscheck_gh06_none/scripted/task_condition | N/A | 19021 | N/A | N/A | N/A | 0.622 | 2.1959 |
| online_crosscheck_gh06_none/scripted/task_only | N/A | 18529 | N/A | N/A | N/A | 10.0652 | 13.2064 |
| online_crosscheck_gh06_none/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.6526 | 5.8575 |
| online_crosscheck_tk03_none/scripted/task_condition | N/A | 69005 | N/A | N/A | N/A | 1.1936 | 2.5507 |
| online_crosscheck_tk03_none/scripted/task_only | N/A | 54684 | N/A | N/A | N/A | 20.7134 | 21.8118 |
| online_crosscheck_tk03_none/verification/integration | N/A | 110715 | N/A | N/A | N/A | 1.4517 | 2.8626 |
| online_crosscheck_tt03_none/scripted/task_condition | N/A | 16966 | N/A | N/A | N/A | 0.4756 | 2.9154 |
| online_crosscheck_tt03_none/scripted/task_only | N/A | 14834 | N/A | N/A | N/A | 0.5732 | 2.5879 |
| online_crosscheck_tt03_none/verification/integration | N/A | 28776 | N/A | N/A | N/A | 0.6049 | 2.8091 |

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
