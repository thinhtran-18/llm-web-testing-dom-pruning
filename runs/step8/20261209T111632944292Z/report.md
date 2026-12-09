# Kết quả bước 8 — kiểm tra Oracle

Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.

Mô hình `gemini-3.5-flash-lite`, prompt `step8-v1`. DOM có trần 3000 token và hàng rào 100000 byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.

| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |
|---|---:|---:|---:|---:|
| scripted:task_condition | 1 | 1 | 1 | 0 |
| scripted:task_only | 1 | 1 | 0 | 0 |
| verification:integration | 1 | 1 | 1 | 0 |

Nhóm verification dùng thao tác viết sẵn và DOM đầy đủ có giới hạn để kiểm riêng logic Oracle. Nhóm scripted dùng cùng thao tác nhưng qua bộ lọc A/B. Nhóm llm đánh giá cả hệ thống, có thể thất bại vì API hoặc Agent. Không gộp ba nhóm để báo độ đúng của Oracle.

FILTERED là biến thể làm mất bằng chứng: ứng dụng vẫn đúng nhưng Oracle cần trả INCONCLUSIVE. LAST_ROW_WRONG chỉ sửa tên danh mục hiển thị của dòng cuối; không tuyên bố dữ liệu danh mục trên máy chủ bị thay đổi. EMPTY_RESULTS là phản hồi rỗng đã tải xong, còn tải dở/ẩn/xuất hiện được kiểm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.

Usage thiếu được giữ chưa biết. Token tổng có số liệu không phản ánh đầy đủ các lần gọi lỗi; chưa quy đổi thành tiền. Các lượt bất đồng/chưa xác minh vẫn có trong bảng.

## Từng lượt

| Nhóm | Ca | Biến thể | Cách | Lặp | Đáp án | Kết luận | Audit | Lý do |
|---|---|---|---|---:|---|---|---|---|
| verification | GH-06 | DELETE_NO_EFFECT | integration | 1 | ONR | ONR | True | conditions_mismatch |
| scripted | GH-06 | DELETE_NO_EFFECT | task_only | 1 | ONR | INCONCLUSIVE | True | missing_evidence |
| scripted | GH-06 | DELETE_NO_EFFECT | task_condition | 1 | ONR | ONR | True | conditions_mismatch |

## Tài nguyên và nguyên nhân

```json
{
  "scripted:task_condition": {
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
      "elapsed_s": 10.0801,
      "total_with_setup_s": 12.104596000000129,
      "median_runner_s": 10.0801
    }
  },
  "scripted:task_only": {
    "assigned": 1,
    "verified_scenarios": 1,
    "expected_matches": 0,
    "incorrect_decisive": 0,
    "verdicts": {
      "INCONCLUSIVE": 1
    },
    "inconclusive_reasons": {
      "missing_evidence": 1
    },
    "resources": {
      "observed_input_tokens": null,
      "observed_output_tokens": null,
      "observed_total_tokens": null,
      "calls_missing_usage": null,
      "generate_calls": 0,
      "count_calls": 0,
      "elapsed_s": 10.0677,
      "total_with_setup_s": 12.049958399999923,
      "median_runner_s": 10.0677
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
      "elapsed_s": 10.0961,
      "total_with_setup_s": 11.680088300000534,
      "median_runner_s": 10.0961
    }
  }
}
```
