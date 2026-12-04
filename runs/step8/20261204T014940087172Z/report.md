# Kết quả bước 8 — kiểm tra Oracle

Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.

Mô hình `gemini-3.5-flash-lite`, prompt `step8-v1`. DOM có trần 6000 token và hàng rào 100000 byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.

| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |
|---|---:|---:|---:|---:|
| llm:task_condition | 2 | 1 | 1 | 0 |
| llm:task_only | 2 | 2 | 0 | 0 |
| verification:integration | 1 | 1 | 1 | 0 |

Nhóm verification dùng thao tác viết sẵn và DOM đầy đủ có giới hạn để kiểm riêng logic Oracle. Nhóm scripted dùng cùng thao tác nhưng qua bộ lọc A/B. Nhóm llm đánh giá cả hệ thống, có thể thất bại vì API hoặc Agent. Không gộp ba nhóm để báo độ đúng của Oracle.

FILTERED là biến thể làm mất bằng chứng: ứng dụng vẫn đúng nhưng Oracle cần trả INCONCLUSIVE. LAST_ROW_WRONG chỉ sửa tên danh mục hiển thị của dòng cuối; không tuyên bố dữ liệu danh mục trên máy chủ bị thay đổi. EMPTY_RESULTS là phản hồi rỗng đã tải xong, còn tải dở/ẩn/xuất hiện được kiểm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.

Usage thiếu được giữ chưa biết. Token tổng có số liệu không phản ánh đầy đủ các lần gọi lỗi; chưa quy đổi thành tiền. Các lượt bất đồng/chưa xác minh vẫn có trong bảng.

## Từng lượt

| Nhóm | Ca | Biến thể | Cách | Lặp | Đáp án | Kết luận | Audit | Lý do |
|---|---|---|---|---:|---|---|---|---|
| verification | TK-03 | EMPTY_RESULTS | integration | 1 | ONR | ONR | True | conditions_mismatch |
| llm | TK-03 | EMPTY_RESULTS | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 1 | ONR | ONR | True | conditions_mismatch |
| llm | TK-03 | EMPTY_RESULTS | task_condition | 2 | ONR | INCONCLUSIVE | False | api_error |
| llm | TK-03 | EMPTY_RESULTS | task_only | 2 | ONR | INCONCLUSIVE | True | missing_evidence |

## Tài nguyên và nguyên nhân

```json
{
  "llm:task_condition": {
    "assigned": 2,
    "verified_scenarios": 1,
    "expected_matches": 1,
    "incorrect_decisive": 0,
    "verdicts": {
      "ONR": 1,
      "INCONCLUSIVE": 1
    },
    "inconclusive_reasons": {
      "api_error": 1
    },
    "resources": {
      "observed_input_tokens": 10421,
      "observed_output_tokens": 235,
      "observed_total_tokens": 10656,
      "calls_missing_usage": 1,
      "generate_calls": 3,
      "count_calls": 7,
      "elapsed_s": 30.2083,
      "total_with_setup_s": 33.552531499999986,
      "median_runner_s": 15.10415
    }
  },
  "llm:task_only": {
    "assigned": 2,
    "verified_scenarios": 2,
    "expected_matches": 0,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 2
    },
    "inconclusive_reasons": {
      "missing_evidence": 2
    },
    "resources": {
      "observed_input_tokens": 25782,
      "observed_output_tokens": 471,
      "observed_total_tokens": 26253,
      "calls_missing_usage": 0,
      "generate_calls": 4,
      "count_calls": 6,
      "elapsed_s": 58.7074,
      "total_with_setup_s": 62.09841099999994,
      "median_runner_s": 29.3537
    }
  },
  "verification:integration": {
    "assigned": 1,
    "verified_scenarios": 1,
    "expected_matches": 1,
    "incorrect_decisive": 0,
    "verdicts": {
      "ONR": 1
    },
    "inconclusive_reasons": {},
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 20.7863,
      "total_with_setup_s": 22.54194789999997,
      "median_runner_s": 20.7863
    }
  }
}
```
