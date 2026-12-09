# Kết quả bước 8 — kiểm tra Oracle

Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.

Mô hình `gemini-3.5-flash-lite`, prompt `step8-v1`. DOM có trần 3000 token và hàng rào 100000 byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.

| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |
|---|---:|---:|---:|---:|
| llm:task_condition | 2 | 2 | 2 | 0 |
| llm:task_only | 2 | 2 | 0 | 0 |
| verification:integration | 1 | 1 | 1 | 0 |

Nhóm verification dùng thao tác viết sẵn và DOM đầy đủ có giới hạn để kiểm riêng logic Oracle. Nhóm scripted dùng cùng thao tác nhưng qua bộ lọc A/B. Nhóm llm đánh giá cả hệ thống, có thể thất bại vì API hoặc Agent. Không gộp ba nhóm để báo độ đúng của Oracle.

FILTERED là biến thể làm mất bằng chứng: ứng dụng vẫn đúng nhưng Oracle cần trả INCONCLUSIVE. LAST_ROW_WRONG chỉ sửa tên danh mục hiển thị của dòng cuối; không tuyên bố dữ liệu danh mục trên máy chủ bị thay đổi. EMPTY_RESULTS là phản hồi rỗng đã tải xong, còn tải dở/ẩn/xuất hiện được kiểm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.

Usage thiếu được giữ chưa biết. Token tổng có số liệu không phản ánh đầy đủ các lần gọi lỗi; chưa quy đổi thành tiền. Các lượt bất đồng/chưa xác minh vẫn có trong bảng.

## Từng lượt

| Nhóm | Ca | Biến thể | Cách | Lặp | Đáp án | Kết luận | Audit | Lý do |
|---|---|---|---|---:|---|---|---|---|
| verification | TT-03 | none | integration | 1 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_only | 1 | PASS | INCONCLUSIVE | True | milestone_not_stable |
| llm | TT-03 | none | task_condition | 1 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_condition | 2 | PASS | PASS | True | all_steps_passed |
| llm | TT-03 | none | task_only | 2 | PASS | INCONCLUSIVE | True | milestone_not_stable |

## Tài nguyên và nguyên nhân

```json
{
  "llm:task_condition": {
    "assigned": 2,
    "verified_scenarios": 2,
    "expected_matches": 2,
    "incorrect_decisive": 0,
    "verdicts": {
      "PASS": 2
    },
    "inconclusive_reasons": {},
    "resources": {
      "observed_input_tokens": 6402,
      "observed_output_tokens": 249,
      "observed_total_tokens": 6651,
      "calls_missing_usage": 0,
      "generate_calls": 2,
      "count_calls": 4,
      "elapsed_s": 4.3172999999999995,
      "total_with_setup_s": 6.8833781000003,
      "median_runner_s": 2.1586499999999997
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
      "milestone_not_stable": 2
    },
    "resources": {
      "observed_input_tokens": 15498,
      "observed_output_tokens": 353,
      "observed_total_tokens": 15851,
      "calls_missing_usage": 0,
      "generate_calls": 5,
      "count_calls": 4,
      "elapsed_s": 8.0939,
      "total_with_setup_s": 10.78370780000023,
      "median_runner_s": 4.04695
    }
  },
  "verification:integration": {
    "assigned": 1,
    "verified_scenarios": 1,
    "expected_matches": 1,
    "incorrect_decisive": 0,
    "verdicts": {
      "PASS": 1
    },
    "inconclusive_reasons": {},
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 0.5581,
      "total_with_setup_s": 2.1608335999999326,
      "median_runner_s": 0.5581
    }
  }
}
```
