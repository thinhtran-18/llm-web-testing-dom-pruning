# Bước 9 — đối soát nhãn và tính chỉ số

Phân tích hồi cứu step9-v1. Giữ nguyên dữ liệu và verdict gốc. Nhãn AUTO_OBSERVED/AUTO_REFERENCE do công cụ xác minh; chưa có xác nhận độc lập của thành viên.

Có 42 attempt, 14 cặp A/B cùng cấu hình đã ghi; 0 cặp đủ điều kiện so sánh nhãn. Cặp online chưa xác minh phiên bản deployment không thuộc tập so sánh. Không coi số attempt là số ca độc lập.

Nhãn sạch tham chiếu chỉ được cấp khi có nguồn độc lập và fixture đã chuẩn bị. Vì vậy API lỗi sau chuẩn bị vẫn có thể là U_clean, không làm mất mẫu số bản chuẩn. Nhãn lỗi tham chiếu cần thêm xác nhận lỗi đã được kích hoạt. Bất đồng về lỗi thật giữ riêng; không suy nhãn từ verdict.

## Bảng chỉ số theo tập dữ liệu và nhóm chạy

| Nhóm | Lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Có kết luận |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| online_20261205T095708629845Z/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T095708629845Z/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T095708629845Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T095746392640Z/scripted/task_condition | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T095746392640Z/scripted/task_only | 1 | 1 | 0 | 0 | 1 | 0 | 0/1 = 0.0% | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T095746392640Z/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T095937289638Z/llm/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T095937289638Z/llm/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T095937289638Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T100113095463Z/llm/task_condition | 1 | 0 | 0 | 0 | 0 | 0 | N/A (0/0) | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T100113095463Z/llm/task_only | 1 | 0 | 0 | 0 | 0 | 0 | N/A (0/0) | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T100113095463Z/verification/integration | 1 | 0 | 0 | 0 | 0 | 0 | N/A (0/0) | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T100241364809Z/llm/task_condition | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T100241364809Z/llm/task_only | 1 | 1 | 0 | 0 | 1 | 0 | 0/1 = 0.0% | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T100241364809Z/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T100347874371Z/llm/task_condition | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T100347874371Z/llm/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T100347874371Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T100422277971Z/llm/task_condition | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T100422277971Z/llm/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T100422277971Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T101029994002Z/llm/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T101029994002Z/llm/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T101029994002Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T101329166646Z/llm/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T101329166646Z/llm/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T101329166646Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143309659891Z/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143309659891Z/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143309659891Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143332463482Z/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143332463482Z/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T143332463482Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143408272936Z/scripted/task_condition | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143408272936Z/scripted/task_only | 1 | 1 | 0 | 0 | 0 | 1 | N/A (0/0) | 0/1 = 0.0% | 0/1 = 0.0% |
| online_20261205T143408272936Z/verification/integration | 1 | 1 | 0 | 0 | 0 | 0 | N/A (0/0) | 0/1 = 0.0% | 1/1 = 100.0% |
| online_20261205T143422227849Z/scripted/task_condition | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T143422227849Z/scripted/task_only | 1 | 1 | 0 | 0 | 1 | 0 | 0/1 = 0.0% | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T143422227849Z/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T143546869057Z/scripted/task_condition | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |
| online_20261205T143546869057Z/scripted/task_only | 1 | 1 | 0 | 0 | 1 | 0 | 0/1 = 0.0% | N/A (0/0) | 0/1 = 0.0% |
| online_20261205T143546869057Z/verification/integration | 1 | 1 | 1 | 0 | 0 | 0 | 1/1 = 100.0% | N/A (0/0) | 1/1 = 100.0% |

## Độ phủ bằng chứng

Đơn vị là một điều kiện–thời điểm. Danh sách là một bundle chỉ hợp lệ khi đủ tất cả giá trị/ID/proof; không đếm dòng đầu thành đủ cả danh sách. Giá trị sai kỳ vọng vẫn có thể là bằng chứng hợp lệ. Ca nhiều bước hoặc log cũ không đủ nguồn có N/A.

| Nhóm | Đơn vị hợp lệ/cần | Có dữ liệu coverage | Không thiếu trong lượt đã xác nhận đánh giá | UNKNOWN | NOT_REACHED |
|---|---|---:|---|---:|---:|
| online_20261205T095708629845Z/scripted/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T095708629845Z/scripted/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T095708629845Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T095746392640Z/scripted/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T095746392640Z/scripted/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T095746392640Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T095937289638Z/llm/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T095937289638Z/llm/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T095937289638Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T100113095463Z/llm/task_condition | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100113095463Z/llm/task_only | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100113095463Z/verification/integration | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100241364809Z/llm/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T100241364809Z/llm/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T100241364809Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T100347874371Z/llm/task_condition | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100347874371Z/llm/task_only | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100347874371Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T100422277971Z/llm/task_condition | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100422277971Z/llm/task_only | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T100422277971Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T101029994002Z/llm/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T101029994002Z/llm/task_only | N/A (0/0) | 0 | N/A (0/0) | 0 | 1 |
| online_20261205T101029994002Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T101329166646Z/llm/task_condition | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T101329166646Z/llm/task_only | 4/5 = 80.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T101329166646Z/verification/integration | 5/5 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143309659891Z/scripted/task_condition | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143309659891Z/scripted/task_only | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143309659891Z/verification/integration | 4/4 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143332463482Z/scripted/task_condition | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143332463482Z/scripted/task_only | 0/1 = 0.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T143332463482Z/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143408272936Z/scripted/task_condition | 7/7 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143408272936Z/scripted/task_only | 0/7 = 0.0% | 1 | N/A (0/0) | 1 | 0 |
| online_20261205T143408272936Z/verification/integration | 7/7 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143422227849Z/scripted/task_condition | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143422227849Z/scripted/task_only | 0/1 = 0.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T143422227849Z/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143546869057Z/scripted/task_condition | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |
| online_20261205T143546869057Z/scripted/task_only | 0/1 = 0.0% | 1 | 0/1 = 0.0% | 0 | 0 |
| online_20261205T143546869057Z/verification/integration | 1/1 = 100.0% | 1 | 1/1 = 100.0% | 0 | 0 |

## Tài nguyên: DOM và usage riêng

| Nhóm | Token DOM qua các quan sát | Byte DOM | Token DOM lớn nhất | Usage Gemini biết được | Lần gọi thiếu usage | Giây runner | Giây gồm setup/hậu kiểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| online_20261205T095708629845Z/scripted/task_condition | N/A | 19021 | N/A | N/A | N/A | 0.7012 | 2.0665 |
| online_20261205T095708629845Z/scripted/task_only | N/A | 18529 | N/A | N/A | N/A | 10.0816 | 11.4761 |
| online_20261205T095708629845Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.708 | 2.1842 |
| online_20261205T095746392640Z/scripted/task_condition | N/A | 20446 | N/A | N/A | N/A | 10.0672 | 11.5406 |
| online_20261205T095746392640Z/scripted/task_only | N/A | 19954 | N/A | N/A | N/A | 10.0843 | 11.3964 |
| online_20261205T095746392640Z/verification/integration | N/A | 31940 | N/A | N/A | N/A | 10.1208 | 11.5622 |
| online_20261205T095937289638Z/llm/task_condition | 5917 | 19021 | 3187 | 3960 | 0 | 2.7765 | 4.0906 |
| online_20261205T095937289638Z/llm/task_only | 5779 | 18529 | 3104 | 3874 | 0 | 12.2588 | 13.5289 |
| online_20261205T095937289638Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.6499 | 2.5634 |
| online_20261205T100113095463Z/llm/task_condition | N/A | N/A | N/A | N/A | 0 | N/A | 0.186 |
| online_20261205T100113095463Z/llm/task_only | N/A | N/A | N/A | N/A | 0 | N/A | 0.178 |
| online_20261205T100113095463Z/verification/integration | N/A | N/A | N/A | N/A | N/A | N/A | 0.238 |
| online_20261205T100241364809Z/llm/task_condition | 6378 | 20446 | 3191 | 3961 | 0 | 12.476 | 14.459 |
| online_20261205T100241364809Z/llm/task_only | 6216 | 19954 | 3108 | 3880 | 0 | 13.4528 | 14.9044 |
| online_20261205T100241364809Z/verification/integration | N/A | 31940 | N/A | N/A | N/A | 10.1313 | 11.7526 |
| online_20261205T100347874371Z/llm/task_condition | N/A | N/A | N/A | N/A | 0 | 0.1662 | 1.8793 |
| online_20261205T100347874371Z/llm/task_only | N/A | N/A | N/A | N/A | 0 | 0.3163 | 2.0154 |
| online_20261205T100347874371Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.7613 | 2.7592 |
| online_20261205T100422277971Z/llm/task_condition | N/A | N/A | N/A | N/A | 0 | 0.1581 | 1.374 |
| online_20261205T100422277971Z/llm/task_only | N/A | N/A | N/A | N/A | 0 | 0.2936 | 2.1774 |
| online_20261205T100422277971Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.686 | 5.5508 |
| online_20261205T101029994002Z/llm/task_condition | 5925 | 19021 | 3179 | 4155 | 0 | 4.9063 | 9.9265 |
| online_20261205T101029994002Z/llm/task_only | 3124 | 9977 | 3124 | N/A | 1 | 5.7967 | 7.3952 |
| online_20261205T101029994002Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.6676 | 8.5923 |
| online_20261205T101329166646Z/llm/task_condition | 5929 | 19021 | 3191 | 4270 | 0 | 6.4332 | 7.7022 |
| online_20261205T101329166646Z/llm/task_only | 5779 | 18529 | 3120 | 4057 | 0 | 13.2847 | 15.0823 |
| online_20261205T101329166646Z/verification/integration | N/A | 30358 | N/A | N/A | N/A | 0.641 | 2.4854 |
| online_20261205T143309659891Z/scripted/task_condition | N/A | 41560 | N/A | N/A | N/A | 1.7064 | 3.0156 |
| online_20261205T143309659891Z/scripted/task_only | N/A | 41560 | N/A | N/A | N/A | 1.7495 | 3.5479 |
| online_20261205T143309659891Z/verification/integration | N/A | 67303 | N/A | N/A | N/A | 1.798 | 3.6864 |
| online_20261205T143332463482Z/scripted/task_condition | N/A | 69005 | N/A | N/A | N/A | 1.4688 | 2.4271 |
| online_20261205T143332463482Z/scripted/task_only | N/A | 54684 | N/A | N/A | N/A | 20.6727 | 21.5848 |
| online_20261205T143332463482Z/verification/integration | N/A | 110715 | N/A | N/A | N/A | 1.5703 | 2.6316 |
| online_20261205T143408272936Z/scripted/task_condition | N/A | 16966 | N/A | N/A | N/A | 0.5099 | 2.5089 |
| online_20261205T143408272936Z/scripted/task_only | N/A | 14834 | N/A | N/A | N/A | 0.5277 | 2.6508 |
| online_20261205T143408272936Z/verification/integration | N/A | 28776 | N/A | N/A | N/A | 0.6384 | 2.3622 |
| online_20261205T143422227849Z/scripted/task_condition | N/A | 68824 | N/A | N/A | N/A | 20.6121 | 21.6453 |
| online_20261205T143422227849Z/scripted/task_only | N/A | 54684 | N/A | N/A | N/A | 20.6759 | 21.8709 |
| online_20261205T143422227849Z/verification/integration | N/A | 110735 | N/A | N/A | N/A | 20.7919 | 21.9144 |
| online_20261205T143546869057Z/scripted/task_condition | N/A | 56606 | N/A | N/A | N/A | 20.6071 | 21.5263 |
| online_20261205T143546869057Z/scripted/task_only | N/A | 46436 | N/A | N/A | N/A | 20.6741 | 21.6003 |
| online_20261205T143546869057Z/verification/integration | N/A | 88434 | N/A | N/A | N/A | 20.8768 | 21.997 |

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
