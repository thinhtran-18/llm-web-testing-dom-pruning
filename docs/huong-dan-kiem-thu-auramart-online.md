# Hướng dẫn chạy thử AuraMart online

Phạm vi hiện tại: `run_step8.py` hỗ trợ thử GH-02, GH-06 và TK-03 trên `https://aura-mart-seven.vercel.app` với phiên đăng nhập riêng. Chạy ca GH-06 trên website online đã được kiểm tra; các ca online khác cần xác minh trước khi coi là đạt. Không cần dựng AuraMart hoặc PostgreSQL trên máy.

## 1. Chuẩn bị

Mỗi người dùng tài khoản thử đã xác minh, không chia sẻ tài khoản hoặc chạy đồng thời trên cùng giỏ. Các ca giỏ sẽ đặt lại giỏ của tài khoản thử; lưu và khôi phục giỏ cần giữ trước khi chạy. Các ca tạo đơn/thanh toán chưa hỗ trợ trong chế độ online này.

Trong PowerShell, sau khi pull đúng phiên bản mã có hướng dẫn này:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-agent.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

## 2. Đăng nhập

```powershell
.\.venv\Scripts\python.exe -X utf8 setup_auramart_session.py
```

Đăng nhập tài khoản thử trong cửa sổ Chromium mở ra, rồi quay lại terminal nhấn Enter. Chương trình kiểm tra giỏ có xác thực và lưu phiên tại `.local/auramart-online/storage-state.json`. Nếu báo HTTP 401, đăng nhập lại và tạo phiên mới. Không gửi hoặc commit tệp phiên này.

## 3. Chạy Oracle trên web online

```powershell
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-06:none
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-06:DELETE_NO_EFFECT
```

Mỗi lệnh mở Chromium và sau khi chạy giữ trang báo cáo mở; terminal in `REPORT=` kèm thư mục trong `runs/step8/`. Bản chuẩn mong đợi `PASS` ở nhóm verification. Với biến thể xóa không có hiệu ứng, nhóm verification mong đợi `ONR`; lỗi được mô phỏng trong phiên trình duyệt, không phải lỗi tự phát của website. Các chế độ A/B có thể trả `INCONCLUSIVE` nếu không giữ đủ bằng chứng; đọc `reason` và `audit_verified`.

Trước khi công bố kết quả, kiểm `configuration.json` có `target_environment: online`, `base_url` là URL HTTPS; đối chiếu `results.json`, `events.jsonl` và ảnh đã che. Nếu phiên hết hạn hoặc SKU không có, không gán đó là lỗi ứng dụng. Phiên bản deployment chưa xác minh được tự động, vì vậy không dùng hash app rỗng để tuyên bố hai lượt cùng phiên bản.

## 4. Chạy Gemini (tùy chọn)

Chỉ khi có khóa Gemini hợp lệ được cấp riêng và ngân sách gọi được thống nhất, đặt biến môi trường `GEMINI_API_KEY` theo cách riêng tư của hệ thống rồi đổi `--agent scripted` thành `--agent llm --repetitions 1`. Không đưa khóa vào Git, file báo cáo hoặc nội dung chat. Lượt Gemini có thể chưa kết luận hoặc lỗi dịch vụ; giữ nguyên kết quả và lý do.

Để chỉ định model, thêm `--model gemini-flash-latest`. Ngày 05/12/2026, sau khi chuyển runner sang Gemini API `v1beta`, lượt thử GH-06 online dùng model này cho A `INCONCLUSIVE` vì thiếu bằng chứng và B `PASS`; một lượt A trước đó bị `api_error` vẫn được giữ trong log. Lượt dùng `gemini-3.5-flash-lite` trước đó đã có kết quả trên cả A và B.

`run_step7.py`, `run_agent.py`, DN-01 và TT-03 chưa được hoàn thiện cho online. `run_step9.py` hiện tính lại các nguồn lịch sử cố định, không tự đưa lượt online mới vào phép tính.
