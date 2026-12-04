# Kết quả bước 8 — kiểm tra Oracle

Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.

Mô hình `gemini-3.5-flash-lite`, prompt `step8-v1`. DOM có trần 6000 token và hàng rào 100000 byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.

| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |
|---|---:|---:|---:|---:|
| llm:task_condition | 24 | 18 | 18 | 0 |
| llm:task_only | 24 | 19 | 6 | 0 |
| scripted:task_condition | 12 | 12 | 12 | 0 |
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
| scripted | TK-03 | LAST_ROW_WRONG | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | TK-03 | EMPTY_RESULTS | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | TK-03 | EMPTY_RESULTS | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | DN-01 | none | task_only | 1 | PASS | INCONCLUSIVE | False | api_error |
| llm | DN-01 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-02 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-02 | none | task_only | 1 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | milestone_not_stable |
| llm | TT-03 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | none | task_condition | 1 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-06 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | DELETE_NO_EFFECT | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| llm | GH-06 | DELETE_NO_EFFECT | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | FILTERED | task_only | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FILTERED | task_condition | 1 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FATAL_SCREEN | task_condition | 1 | CRASH | CRASH | True | defined_fatal_marker |
| llm | GH-06 | FATAL_SCREEN | task_only | 1 | CRASH | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | PAGEERROR_ONLY | task_only | 1 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | PAGEERROR_ONLY | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | CRASH | task_condition | 1 | CRASH | CRASH | True | page_crash |
| llm | GH-06 | CRASH | task_only | 1 | CRASH | CRASH | True | page_crash |
| llm | TK-03 | LAST_ROW_WRONG | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | LAST_ROW_WRONG | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| llm | TK-03 | EMPTY_RESULTS | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | DN-01 | none | task_condition | 2 | PASS | INCONCLUSIVE | False | api_error |
| llm | DN-01 | none | task_only | 2 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-02 | none | task_only | 2 | PASS | PASS | True | all_steps_passed |
| llm | GH-02 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_only | 2 | PASS | INCONCLUSIVE | True | milestone_not_stable |
| llm | GH-06 | none | task_only | 2 | PASS | INCONCLUSIVE | False | api_error |
| llm | GH-06 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TK-03 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TK-03 | none | task_only | 2 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | DELETE_NO_EFFECT | task_only | 2 | ONR | INCONCLUSIVE | False | api_error |
| llm | GH-06 | DELETE_NO_EFFECT | task_condition | 2 | ONR | ONR | True | conditions_mismatch |
| llm | GH-06 | FILTERED | task_condition | 2 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FILTERED | task_only | 2 | INCONCLUSIVE | INCONCLUSIVE | True | initial_scope_mismatch |
| llm | GH-06 | FATAL_SCREEN | task_only | 2 | CRASH | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | FATAL_SCREEN | task_condition | 2 | CRASH | CRASH | True | defined_fatal_marker |
| llm | GH-06 | PAGEERROR_ONLY | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | GH-06 | PAGEERROR_ONLY | task_only | 2 | PASS | INCONCLUSIVE | True | missing_evidence |
| llm | GH-06 | CRASH | task_only | 2 | CRASH | CRASH | True | page_crash |
| llm | GH-06 | CRASH | task_condition | 2 | CRASH | INCONCLUSIVE | False | api_error |
| llm | TK-03 | LAST_ROW_WRONG | task_condition | 2 | ONR | INCONCLUSIVE | False | infrastructure_error |
| llm | TK-03 | LAST_ROW_WRONG | task_only | 2 | ONR | INCONCLUSIVE | False | setup_or_audit_error |
| llm | TK-03 | EMPTY_RESULTS | task_only | 2 | ONR | INCONCLUSIVE | False | setup_or_audit_error |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 2 | ONR | INCONCLUSIVE | False | setup_or_audit_error |

## Tài nguyên và nguyên nhân

```json
{
  "llm:task_condition": {
    "assigned": 24,
    "verified_scenarios": 18,
    "expected_matches": 18,
    "incorrect_decisive": 0,
    "verdicts": {
      "PASS": 9,
      "INCONCLUSIVE": 8,
      "ONR": 4,
      "CRASH": 3
    },
    "inconclusive_reasons": {
      "api_error": 4,
      "initial_scope_mismatch": 2,
      "infrastructure_error": 1,
      "setup_or_audit_error": 1
    },
    "resources": {
      "observed_input_tokens": 114133,
      "observed_output_tokens": 3569,
      "observed_total_tokens": 117702,
      "calls_missing_usage": 4,
      "generate_calls": 34,
      "count_calls": 66,
      "elapsed_s": 277.1266,
      "total_with_setup_s": 317.6776248000024,
      "median_runner_s": 11.1015
    }
  },
  "llm:task_only": {
    "assigned": 24,
    "verified_scenarios": 19,
    "expected_matches": 6,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 20,
      "PASS": 2,
      "CRASH": 2
    },
    "inconclusive_reasons": {
      "api_error": 3,
      "milestone_not_stable": 2,
      "missing_evidence": 11,
      "initial_scope_mismatch": 2,
      "setup_or_audit_error": 2
    },
    "resources": {
      "observed_input_tokens": 136590,
      "observed_output_tokens": 3785,
      "observed_total_tokens": 140375,
      "calls_missing_usage": 3,
      "generate_calls": 37,
      "count_calls": 50,
      "elapsed_s": 369.9954,
      "total_with_setup_s": 411.4376672000035,
      "median_runner_s": 12.31605
    }
  },
  "scripted:task_condition": {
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
      "elapsed_s": 71.3851,
      "total_with_setup_s": 91.87540540000191,
      "median_runner_s": 2.24995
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
      "elapsed_s": 137.5293,
      "total_with_setup_s": 157.63990580000245,
      "median_runner_s": 10.10295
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
      "elapsed_s": 71.7524,
      "total_with_setup_s": 97.63259009999456,
      "median_runner_s": 2.16465
    }
  }
}
```
