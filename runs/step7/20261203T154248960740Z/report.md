# Báo cáo bước 7

Đã chạy trên AuraMart cục bộ. Các số liệu dưới đây là kết quả của ma trận này; hai lần lặp chưa đủ để kết luận tổng quát cho mọi website.

Xác minh tự động trạng thái và biến thể: 9/9. Người thực hiện: Codex; chưa có xác nhận độc lập từ Huy, Mai hoặc Trang.

Nhãn trong bảng phân tích lấy từ đợt xác minh bổ sung: `D:\Bao_112026\llm-web-testing-dom-pruning\runs\step7\20261203T154940843772Z`. Đã so khớp phiên bản ứng dụng, fixture và ca. `results.json` giữ nguyên; `results.csv` có `original_label` để đối chiếu. Verdict gốc không đổi.

| Cách | Lượt | Có nhãn xác minh | Phát hiện trên lỗi xuất hiện | Phát hiện trên mọi kịch bản lỗi được giao | Cảnh báo sai trên bản đúng | Có kết luận |
|---|---:|---:|---:|---:|---:|---:|
| task_only | 18 | 12 | 50.0% | 25.0% | 0.0% | 22.2% |
| task_condition | 18 | 13 | 85.7% | 50.0% | 0.0% | 61.1% |

Recall tính trên lỗi thực sự xuất hiện và được xác minh; lượt lỗi đã xuất hiện nhưng chưa kết luận vẫn tính bỏ sót. Tỷ lệ phát hiện trên mọi kịch bản lỗi được giao còn tính cả lượt Agent không tới điểm tiêm lỗi. Lượt chưa tiêm được lỗi giữ nhãn chưa biết, vẫn có trong kết quả, tỷ lệ đầu-cuối và tỷ lệ có kết luận.

Token DOM được đo trên JSON nodes + evidence sau che. Đây là số đo riêng của khối DOM; không cộng nó vào usage Gemini. Usage bị thiếu giữ là chưa biết; không gán bằng 0. Chi phí tiền chưa quy đổi vì chưa xác minh bảng giá và loại quota của tài khoản.

Ngân sách chạy thật: 6.000 token DOM và hàng rào 100.000 byte; tối đa 8 lần gọi tạo nội dung, 15 quyết định, 100 giây mỗi ca. Đo lại trên cùng snapshot ở 1.000, 3.000 và 6.000 token để kiểm tra độ nhạy. 6.000 được đặt trước khi so kết quả A/B, chưa khẳng định là trần tối ưu.

## Tài nguyên và nguyên nhân chưa kết luận

```json
{
  "task_only": {
    "runs": 18,
    "scored_runs": 12,
    "verified_fault_runs": 6,
    "verified_clean_runs": 6,
    "assigned_fault_scenarios": 12,
    "fault_scenario_yield": 0.25,
    "fault_injection_rate": 0.5,
    "fault_recall": 0.5,
    "false_alarm_rate": 0.0,
    "fault_type_accuracy": 0.5,
    "conclusion_rate": 0.2222222222222222,
    "verdicts": {
      "INCONCLUSIVE": 14,
      "PASS": 1,
      "CRASH": 1,
      "ONR": 2
    },
    "inconclusive_reasons": {
      "api_error": 9,
      "milestone_not_stable": 2,
      "timeout": 2,
      "rate_limited": 1
    },
    "resources": {
      "observed_input_tokens": 93643,
      "observed_output_tokens": 2937,
      "observed_thought_tokens": null,
      "observed_total_tokens": 96580,
      "calls_missing_usage": 12,
      "dom_tokens_sum": 100104,
      "dom_bytes_sum": 305478,
      "generate_calls": 39,
      "count_calls": 37,
      "elapsed_s": 175.555,
      "median_elapsed_s": 9.374749999999999
    }
  },
  "task_condition": {
    "runs": 18,
    "scored_runs": 13,
    "verified_fault_runs": 7,
    "verified_clean_runs": 6,
    "assigned_fault_scenarios": 12,
    "fault_scenario_yield": 0.5,
    "fault_injection_rate": 0.5833333333333334,
    "fault_recall": 0.8571428571428571,
    "false_alarm_rate": 0.0,
    "fault_type_accuracy": 0.8571428571428571,
    "conclusion_rate": 0.6111111111111112,
    "verdicts": {
      "PASS": 5,
      "INCONCLUSIVE": 7,
      "ONR": 2,
      "NLE": 3,
      "CRASH": 1
    },
    "inconclusive_reasons": {
      "repeated_business_action": 1,
      "api_error": 5,
      "rate_limited": 1
    },
    "resources": {
      "observed_input_tokens": 97718,
      "observed_output_tokens": 3878,
      "observed_thought_tokens": null,
      "observed_total_tokens": 101596,
      "calls_missing_usage": 6,
      "dom_tokens_sum": 110950,
      "dom_bytes_sum": 338292,
      "generate_calls": 39,
      "count_calls": 46,
      "elapsed_s": 132.31,
      "median_elapsed_s": 4.9483
    }
  }
}
```

## Từng lượt chạy

| Ca | Biến thể | Cách | Lặp | Nhãn | Kết luận | Lý do |
|---|---|---|---:|---|---|---|
| DN-01 | none | task_only | 1 | PASS | INCONCLUSIVE | api_error |
| DN-01 | none | task_condition | 1 | PASS | PASS | all_steps_passed |
| GH-02 | none | task_condition | 1 | PASS | INCONCLUSIVE | repeated_business_action |
| GH-02 | none | task_only | 1 | PASS | PASS | all_steps_passed |
| TT-03 | none | task_only | 1 | PASS | INCONCLUSIVE | api_error |
| TT-03 | none | task_condition | 1 | PASS | PASS | all_steps_passed |
| GH-02 | L-01 | task_condition | 1 | ONR | ONR | conditions_mismatch |
| GH-02 | L-01 | task_only | 1 | ONR | INCONCLUSIVE | api_error |
| GH-02 | L-02 | task_only | 1 | None | INCONCLUSIVE | api_error |
| GH-02 | L-02 | task_condition | 1 | ONR | INCONCLUSIVE | api_error |
| TT-03 | L-07 | task_condition | 1 | None | INCONCLUSIVE | api_error |
| TT-03 | L-07 | task_only | 1 | ONR | INCONCLUSIVE | milestone_not_stable |
| DN-01 | L-09 | task_only | 1 | None | INCONCLUSIVE | timeout |
| DN-01 | L-09 | task_condition | 1 | None | INCONCLUSIVE | api_error |
| TT-03 | L-11 | task_condition | 1 | NLE | NLE | wrong_stable_path |
| TT-03 | L-11 | task_only | 1 | None | INCONCLUSIVE | api_error |
| GH-02 | CRASH | task_only | 1 | CRASH | CRASH | page_crash |
| GH-02 | CRASH | task_condition | 1 | None | INCONCLUSIVE | api_error |
| DN-01 | none | task_condition | 2 | PASS | PASS | all_steps_passed |
| DN-01 | none | task_only | 2 | PASS | INCONCLUSIVE | api_error |
| GH-02 | none | task_only | 2 | PASS | INCONCLUSIVE | api_error |
| GH-02 | none | task_condition | 2 | PASS | PASS | all_steps_passed |
| TT-03 | none | task_condition | 2 | PASS | PASS | all_steps_passed |
| TT-03 | none | task_only | 2 | PASS | INCONCLUSIVE | milestone_not_stable |
| GH-02 | L-01 | task_only | 2 | ONR | ONR | conditions_mismatch |
| GH-02 | L-01 | task_condition | 2 | ONR | ONR | conditions_mismatch |
| GH-02 | L-02 | task_condition | 2 | None | INCONCLUSIVE | api_error |
| GH-02 | L-02 | task_only | 2 | ONR | ONR | conditions_mismatch |
| TT-03 | L-07 | task_only | 2 | None | INCONCLUSIVE | rate_limited |
| TT-03 | L-07 | task_condition | 2 | None | INCONCLUSIVE | rate_limited |
| DN-01 | L-09 | task_condition | 2 | NLE | NLE | wrong_stable_path |
| DN-01 | L-09 | task_only | 2 | None | INCONCLUSIVE | timeout |
| TT-03 | L-11 | task_only | 2 | NLE | INCONCLUSIVE | api_error |
| TT-03 | L-11 | task_condition | 2 | NLE | NLE | wrong_stable_path |
| GH-02 | CRASH | task_condition | 2 | CRASH | CRASH | page_crash |
| GH-02 | CRASH | task_only | 2 | None | INCONCLUSIVE | api_error |
