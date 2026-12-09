# Cấu hình khóa Giai đoạn 3 — Phiên bản thực nghiệm GĐ 4

Ngày khóa: **09/12/2026** (múi giờ Việt Nam, UTC+7).  
Mốc mã nền: `7a8dc82` (`main`) kèm phần tích hợp khóa GĐ 3 (`run_step8.py`, `run_agent.py`, bộ holdout `datasets/holdout/saucedemo/` và `run_holdout_saucedemo.py`).

## 1. Tham số đối chứng bất biến (Frozen A/B Config)

| Tham số | Giá trị khóa | Ghi chú |
|---|---|---|
| **Phương pháp so sánh chính** | `task_only` (A) vs `task_condition` (B) | Dùng chung `SnapshotPruner` và `DOMPruner`; `integration` làm mốc verification |
| **Mô hình LLM** | `gemini-3.5-flash-lite` | Khóa qua Google GenAI SDK (`google-genai 3.6.1`, `v1beta`) |
| **Phiên bản Prompt** | `step8-v1` | Khóa nguyên văn trong `src/webtest/agent/llm.py` (`LLMAgent.prompt_version`) |
| **Trần token DOM (`dom_token_budget`)** | **`3,000` token Gemini** | Đếm trực tiếp bằng `gemini_count_tokens` trên JSON DOM công khai đã che |
| **Hàng rào byte (`byte_limit`)** | `100,000` byte UTF-8 | Bảo vệ kích thước payload |
| **Ngân sách ca (`max_calls` / `max_decisions` / `case_timeout_s`)** | `8` lần gọi / `15` quyết định / `100` giây | Mỗi bước thực thi `timeout_s = 10–20s` theo `command_timeout_s` |
| **Số lần lặp (`repetitions`)** | **`2` lần lặp** | Thứ tự xen kẽ AB/BA và đảo chiều ở `repeat 2` |
| **Quy tắc Oracle & Bằng chứng** | `step8-proof-v1` (`oracle_adapter.py`) | Kết luận gốc lưu trước mọi hậu kiểm và phục hồi |
| **Quy tắc tính chỉ số** | `step9-v1` / `step9-metrics-v1` (`run_step9.py`) | Tách `U_clean` khỏi `FP`, tách phát hiện lỗi (`TP`) khỏi đúng loại lỗi |
| **Môi trường chạy** | Python `3.14.3` · Playwright `1.65.2` · Chromium `159.0.8154.6` | Lưu trữ toàn bộ mã tại thời điểm chạy vào `source.zip` và `configuration.json` |

## 2. Hai tập dữ liệu đánh giá khóa

1. **Tập chính có kiểm soát — AuraMart cục bộ (`http://127.0.0.1:3338`):**
   - **Quy mô:** **5 ca / 12 kịch bản** (`DN-01:none`, `GH-02:none`, `TT-03:none`, `GH-06:none`, `TK-03:none`, `GH-06:DELETE_NO_EFFECT`, `GH-06:FILTERED`, `GH-06:FATAL_SCREEN`, `GH-06:PAGEERROR_ONLY`, `GH-06:CRASH`, `TK-03:LAST_ROW_WRONG`, `TK-03:EMPTY_RESULTS`).
   - **Kiểm soát phiên bản:** Ghi đầy đủ `app_source_sha256` từ `.local/auramart-step6/app/src` và `files_sha256` từ `src/`, `contracts/`, `datasets/cases/`, `demo/`.
   - **Đối chiếu online (`https://aura-mart-seven.vercel.app`):** Chạy kiểm chứng 5 kịch bản đại diện (`GH-06:none`, `GH-06:DELETE_NO_EFFECT`, `GH-02:none`, `TK-03:none`, `TT-03:none`) ở cohort riêng (`docs/final-online-sources-gd4.json`), không trộn vào mẫu số so sánh có kiểm soát cục bộ.
2. **Tập Holdout độc lập — SauceDemo (`https://www.saucedemo.com`):**
   - **Quy mô:** **11 ca (`SD-01`..`SD-11`) / 23 biến thể** lỗi thật có sẵn theo tài khoản (`standard_user`, `problem_user`, `error_user`, `performance_glitch_user`), bao gồm 11 bản chuẩn, 3 đối chứng không lỗi (`SD-03`, `SD-05`, `SD-10`) và 9 biến thể lỗi thật (`8 ONR`, `1 NLE` theo nhãn nguồn).
   - **Cách ly nhãn tuyệt đối:** Tên tài khoản được nạp bằng cookie `session-username` trước khi tải trang; `datasets/holdout/saucedemo/labels.json` chỉ đọc ở khâu hậu kiểm; `check_holdout.py` xác nhận **11/11 ca hợp lệ schema, 0 ca lộ nhãn**.

## 3. Lệnh tái lập chuẩn

```powershell
# 1. Kiểm tra bộ test tự động (292 tests) và bộ holdout không lộ nhãn
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe -X utf8 -I datasets/holdout/saucedemo/check_holdout.py . datasets/holdout/saucedemo

# 2. Khởi động AuraMart cục bộ và chạy ma trận khóa 3,000 token × 2 lặp
.\.venv\Scripts\python.exe .local/auramart-step6/start.py
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url http://127.0.0.1:3338 --agent both --model gemini-3.5-flash-lite --dom-token-budget 3000 --repetitions 2 --headless

# 3. Chạy tập holdout độc lập SauceDemo theo cùng cấu hình khóa
.\.venv\Scripts\python.exe -X utf8 run_holdout_saucedemo.py --agent both --model gemini-3.5-flash-lite --dom-token-budget 3000 --repetitions 2 --headless

# 4. Chạy phân tích thống nhất Step 9 trên manifest khóa (không gọi Gemini/trình duyệt)
.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-sources-gd4.json
.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-online-sources-gd4.json
```

## 4. Chính sách xử lý sự cố hạ tầng (tuân thủ `step9-v1`)

- Không xóa, ghi đè hay chỉnh sửa `results.json` của đợt chạy gốc khi gặp lỗi tạm thời (`api_error` 503, `rate_limited` 429, `timeout`).
- Chỉ chạy bù có mục tiêu khi một kịch bản mất cả hai lần lặp ở cùng nhánh, lưu ở thư mục mới và gắn liên kết `"supplement_of"` trong manifest nguồn (`docs/final-sources-gd4.json`).
