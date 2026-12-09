# Kết quả bước 8 — kiểm tra Oracle

Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.

Mô hình `gemini-3.5-flash-lite`, prompt `step8-v1`. DOM có trần 3000 token và hàng rào 100000 byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.

| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |
|---|---:|---:|---:|---:|
| llm:task_condition | 24 | 12 | 12 | 0 |
| llm:task_only | 24 | 23 | 5 | 0 |
| scripted:task_condition | 12 | 12 | 11 | 0 |
| scripted:task_only | 12 | 12 | 3 | 0 |
| verification:integration | 12 | 12 | 12 | 0 |

Nhóm verification dùng thao tác viết sẵn và DOM đầy đủ có giới hạn để kiểm riêng logic Oracle. Nhóm scripted dùng cùng thao tác nhưng qua bộ lọc A/B. Nhóm llm đánh giá cả hệ thống, có thể thất bại vì API hoặc Agent. Không gộp ba nhóm để báo độ đúng của Oracle.

FILTERED là biến thể làm mất bằng chứng: ứng dụng vẫn đúng nhưng Oracle cần trả INCONCLUSIVE. LAST_ROW_WRONG chỉ sửa tên danh mục hiển thị của dòng cuối; không tuyên bố dữ liệu danh mục trên máy chủ bị thay đổi. EMPTY_RESULTS là phản hồi rỗng đã tải xong, còn tải dở/ẩn/xuất hiện được kiểm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.

Usage thiếu được giữ chưa biết. Token tổng có số liệu không phản ánh đầy đủ các lần gọi lỗi; chưa quy đổi thành tiền. Các lượt bất đồng/chưa xác minh vẫn có trong bảng.

## Từng lượt

| Nhóm | Ca | Biến thể | Cách | Lặp | Đáp án | Kết luận | Audit | Lý do |
|---|---|---|---|---:|---|---|---|---|
| verification | DN-01 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | GH-02 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | TT-03 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | GH-06 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | TK-03 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | GH-06 | DELETE_NO_EFFECT | integration | 1 | ONR | ONR | True | conditions_mismatch |
| verification | GH-06 | FILTERED | integration | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| verification | GH-06 | FATAL_SCREEN | integration | 1 | CRASH | CRASH | True | defined_fatal_marker |
| verification | GH-06 | PAGEERROR_ONLY | integration | 1 | PASS | PASS | True | all_steps_passed |
| verification | GH-06 | CRASH | integration | 1 | CRASH | CRASH | True | page_crash |
| verification | TK-03 | LAST_ROW_WRONG | integration | 1 | ONR | ONR | True | conditions_mismatch |
| verification | TK-03 | EMPTY_RESULTS | integration | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | DN-01 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| scripted | DN-01 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-02 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-02 | none | task_only | 1 | PASS | PASS | True | all_steps_passed |
| scripted | TT-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | agent_blocked |
| scripted | TT-03 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-06 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-06 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| scripted | TK-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| scripted | TK-03 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-06 | DELETE_NO_EFFECT | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | GH-06 | DELETE_NO_EFFECT | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| scripted | GH-06 | FILTERED | task_only | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| scripted | GH-06 | FILTERED | task_condition | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| scripted | GH-06 | FATAL_SCREEN | task_condition | 1 | CRASH | CRASH | True | defined_fatal_marker |
| scripted | GH-06 | FATAL_SCREEN | task_only | 1 | CRASH | INCONCLUSIVE | True | missing_evidence |
| scripted | GH-06 | PAGEERROR_ONLY | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| scripted | GH-06 | PAGEERROR_ONLY | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| scripted | GH-06 | CRASH | task_condition | 1 | CRASH | CRASH | True | page_crash |
| scripted | GH-06 | CRASH | task_only | 1 | CRASH | CRASH | True | page_crash |
| scripted | TK-03 | LAST_ROW_WRONG | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| scripted | TK-03 | LAST_ROW_WRONG | task_condition | 1 | ONR | INCONCLUSIVE | True | observation_timeout |
| scripted | TK-03 | EMPTY_RESULTS | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | TK-03 | EMPTY_RESULTS | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | DN-01 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | DN-01 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-02 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | out_of_task_cart_mutation |
| llm | GH-02 | none | task_only | 1 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | milestone_not_stable |
| llm | TT-03 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-06 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_before |
| llm | TK-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | out_of_task_filter_mutation |
| llm | GH-06 | DELETE_NO_EFFECT | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| llm | GH-06 | DELETE_NO_EFFECT | task_only | 1 | ONR | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | FILTERED | task_only | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FILTERED | task_condition | 1 | INCONCLUSIVE | INCONCLUSIVE | False | api_error |
| llm | GH-06 | FATAL_SCREEN | task_condition | 1 | CRASH | CRASH | True | defined_fatal_marker |
| llm | GH-06 | FATAL_SCREEN | task_only | 1 | CRASH | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | PAGEERROR_ONLY | task_only | 1 | PASS | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | PAGEERROR_ONLY | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | CRASH | task_condition | 1 | CRASH | CRASH | True | page_crash |
| llm | GH-06 | CRASH | task_only | 1 | CRASH | CRASH | True | page_crash |
| llm | TK-03 | LAST_ROW_WRONG | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | LAST_ROW_WRONG | task_condition | 1 | ONR | INCONCLUSIVE | False | out_of_task_filter_mutation |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 1 | ONR | INCONCLUSIVE | False | out_of_task_filter_mutation |
| llm | TK-03 | EMPTY_RESULTS | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | DN-01 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | DN-01 | none | task_only | 2 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-02 | none | task_only | 2 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-02 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_condition | 2 | PASS | INCONCLUSIVE | False | api_error |
| llm | TT-03 | none | task_only | 2 | PASS | INCONCLUSIVE | True | milestone_not_stable |
| llm | GH-06 | none | task_only | 2 | PASS | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TK-03 | none | task_condition | 2 | PASS | INCONCLUSIVE | False | out_of_task_filter_mutation |
| llm | TK-03 | none | task_only | 2 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | DELETE_NO_EFFECT | task_only | 2 | ONR | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | DELETE_NO_EFFECT | task_condition | 2 | ONR | INCONCLUSIVE | False | api_error |
| llm | GH-06 | FILTERED | task_condition | 2 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FILTERED | task_only | 2 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FATAL_SCREEN | task_only | 2 | CRASH | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | FATAL_SCREEN | task_condition | 2 | CRASH | CRASH | True | defined_fatal_marker |
| llm | GH-06 | PAGEERROR_ONLY | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | PAGEERROR_ONLY | task_only | 2 | PASS | INCONCLUSIVE | True | missing_before |
| llm | GH-06 | CRASH | task_only | 2 | CRASH | CRASH | True | page_crash |
| llm | GH-06 | CRASH | task_condition | 2 | CRASH | CRASH | True | page_crash |
| llm | TK-03 | LAST_ROW_WRONG | task_condition | 2 | ONR | INCONCLUSIVE | False | api_error |
| llm | TK-03 | LAST_ROW_WRONG | task_only | 2 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | EMPTY_RESULTS | task_only | 2 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 2 | ONR | INCONCLUSIVE | False | out_of_task_filter_mutation |

## Tài nguyên và nguyên nhân

```json
{
  "llm:task_condition": {
    "assigned": 24,
    "verified_scenarios": 12,
    "expected_matches": 12,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 13,
      "PASS": 6,
      "ONR": 1,
      "CRASH": 4
    },
    "inconclusive_reasons": {
      "api_error": 6,
      "out_of_task_cart_mutation": 1,
      "out_of_task_filter_mutation": 5,
      "initial_scope_mismatch": 1
    },
    "resources": {
      "observed_input_tokens": 58423,
      "observed_output_tokens": 2601,
      "observed_total_tokens": 61024,
      "calls_missing_usage": 6,
      "generate_calls": 28,
      "count_calls": 63,
      "elapsed_s": 76.5613,
      "total_with_setup_s": 110.61949109999841,
      "median_runner_s": 1.82625
    }
  },
  "llm:task_only": {
    "assigned": 24,
    "verified_scenarios": 23,
    "expected_matches": 5,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 21,
      "PASS": 1,
      "CRASH": 2
    },
    "inconclusive_reasons": {
      "missing_evidence": 8,
      "milestone_not_stable": 2,
      "missing_before": 8,
      "initial_scope_mismatch": 2,
      "api_error": 1
    },
    "resources": {
      "observed_input_tokens": 98031,
      "observed_output_tokens": 4236,
      "observed_total_tokens": 102267,
      "calls_missing_usage": 1,
      "generate_calls": 38,
      "count_calls": 87,
      "elapsed_s": 335.087,
      "total_with_setup_s": 371.0329253000018,
      "median_runner_s": 11.4826
    }
  },
  "scripted:task_condition": {
    "assigned": 12,
    "verified_scenarios": 12,
    "expected_matches": 11,
    "incorrect_decisive": 0,
    "verdicts": {
      "PASS": 6,
      "ONR": 2,
      "INCONCLUSIVE": 2,
      "CRASH": 2
    },
    "inconclusive_reasons": {
      "initial_scope_mismatch": 1,
      "observation_timeout": 1
    },
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 76.02289999999999,
      "total_with_setup_s": 95.70764540000164,
      "median_runner_s": 2.2034
    }
  },
  "scripted:task_only": {
    "assigned": 12,
    "verified_scenarios": 12,
    "expected_matches": 3,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 10,
      "PASS": 1,
      "CRASH": 1
    },
    "inconclusive_reasons": {
      "missing_evidence": 8,
      "agent_blocked": 1,
      "initial_scope_mismatch": 1
    },
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 140.8206,
      "total_with_setup_s": 160.67336319999868,
      "median_runner_s": 10.1136
    }
  },
  "verification:integration": {
    "assigned": 12,
    "verified_scenarios": 12,
    "expected_matches": 12,
    "incorrect_decisive": 0,
    "verdicts": {
      "PASS": 6,
      "ONR": 3,
      "INCONCLUSIVE": 1,
      "CRASH": 2
    },
    "inconclusive_reasons": {
      "initial_scope_mismatch": 1
    },
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 87.9252,
      "total_with_setup_s": 125.94228099999691,
      "median_runner_s": 4.57355
    }
  }
}
```
