# Hướng dẫn chạy thử AuraMart online

Trên `https://aura-mart-seven.vercel.app`, `run_step8.py` hỗ trợ GH-02, GH-06, TK-03 và TT-03 với phiên đăng nhập riêng. DN-01 có mã kiểm form email/mật khẩu nhưng chưa được kiểm chứng trên web vì tài khoản đang dùng chỉ hỗ trợ Google. Không cần dựng AuraMart hoặc PostgreSQL trên máy.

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

Đăng nhập Google có thể bị chặn trong Chromium tự động. Nếu gặp trường hợp này, mở Chrome thông thường và đăng nhập AuraMart, sau đó dùng browser-use để lấy phiên của đúng website:

```powershell
python -m venv .browser-venv
.\.browser-venv\Scripts\python.exe -m pip install browser-use==1.0.9
$env:PATH = (Resolve-Path .\.browser-venv\Scripts).Path + ';' + $env:PATH
.\.venv\Scripts\python.exe -X utf8 setup_auramart_session.py --from-chrome
```

Browser-use được cài ở môi trường riêng vì bản 1.0.9 yêu cầu phiên bản google-genai khác với Agent; không cài nó vào `.venv` của Agent. Dòng PATH chỉ áp dụng cho cửa sổ PowerShell hiện tại; nếu mở cửa sổ mới, chạy lại dòng này trước lệnh `--from-chrome`. Nếu Chrome hỏi cho phép remote debugging, chọn cho phép. Lệnh kiểm API giỏ trước khi lưu phiên, chỉ xuất cookie/localStorage của AuraMart và không chép phiên Google hay website khác. Tệp được lưu cục bộ và phải được bảo vệ như mật khẩu. Đường này đã được kiểm tra bằng Chrome trên máy Thịnh; Mai vẫn cần tự chạy trên máy mình.

## 3. Chạy Oracle trên web online

```powershell
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-06:none
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-06:DELETE_NO_EFFECT
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-02:none
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario TK-03:none
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario TT-03:none
```

Mỗi lệnh mở Chromium và sau khi chạy giữ trang báo cáo mở; terminal in `REPORT=` kèm thư mục trong `runs/step8/`. Bản chuẩn mong đợi `PASS` ở nhóm verification. Với biến thể xóa không có hiệu ứng, nhóm verification mong đợi `ONR`; lỗi được mô phỏng trong phiên trình duyệt, không phải lỗi tự phát của website. Các chế độ A/B có thể trả `INCONCLUSIVE` nếu không giữ đủ bằng chứng; đọc `reason` và `audit_verified`.

Ngày 05/12/2026, GH-02, TK-03 và TT-03 bản chuẩn đều có verification PASS. TK-03 A thiếu bằng chứng; TT-03 A bị chặn bởi Agent; B của cả hai PASS. TK-03 `LAST_ROW_WRONG` và `EMPTY_RESULTS` cho verification ONR khi hook mô phỏng kích hoạt. TT-03 chỉ kiểm tra màn xem lại đơn và chặn thao tác ghi đơn/thanh toán; không tạo đơn.

DN-01 yêu cầu `AURAMART_TEST_EMAIL` và `AURAMART_TEST_PASSWORD` trong môi trường tiến trình; không truyền mật khẩu trên dòng lệnh. Chỉ chạy `--scenario DN-01:none` sau khi có tài khoản email/mật khẩu đã xác minh; phiên Google không chứng minh luồng này. `--application-revision` chỉ ghi giá trị do người chạy khai báo, không tự xác minh deployment.

Trước khi công bố kết quả, kiểm `configuration.json` có `target_environment: online`, `base_url` là URL HTTPS; đối chiếu `results.json`, `events.jsonl` và ảnh đã che. Nếu phiên hết hạn hoặc SKU không có, không gán đó là lỗi ứng dụng. Phiên bản deployment chưa xác minh được tự động, vì vậy không dùng hash app rỗng để tuyên bố hai lượt cùng phiên bản.

Quan sát trực tiếp Vercel lúc 21:46 ngày 05/12/2026 (giờ Việt Nam): [deployment production hiện hành](https://vercel.com/thinhtran-aura-mart/aura-mart/BFEq2kgmXvVtzrnSuTP6ibt4Xj5T) hiển thị domain AuraMart, trạng thái Ready/Current và commit `6ffd3ea004453af9932f4b78d13c6597106735c8`. Đây là bằng chứng cho thời điểm kiểm tra, chưa chứng minh độc lập deployment không đổi ở mọi lượt đã chạy; các cặp online vẫn chưa được đánh dấu đủ điều kiện so sánh.

## 4. Chạy Gemini (tùy chọn)

Trưởng nhóm gửi khóa dùng chung cho từng thành viên qua kênh riêng. Sau khi cài môi trường Agent, mỗi người chạy lệnh sau trong PowerShell và dán khóa khi được hỏi; lúc nhập, ký tự sẽ không hiển thị:

```powershell
.\.venv\Scripts\python.exe -X utf8 setup_gemini_key.py
```

Lệnh lưu khóa mã hóa DPAPI tại `.local/gemini-key.dpapi`, chỉ tài khoản Windows tạo tệp mới giải mã được; không sao chép tệp này cho thành viên khác. Lệnh chưa xác minh khóa với Google. Nếu đã có `GEMINI_API_KEY` trong môi trường tiến trình, chương trình sẽ ưu tiên biến đó; bỏ biến cũ trong PowerShell bằng `Remove-Item Env:GEMINI_API_KEY` nếu muốn dùng khóa vừa lưu. Sau khi ngân sách gọi được thống nhất, đổi `--agent scripted` thành `--agent llm --repetitions 1`. Không đưa khóa vào Git, file báo cáo hoặc nội dung chat. Lượt Gemini có thể chưa kết luận hoặc lỗi dịch vụ; giữ nguyên kết quả và lý do.

`gemini-3.5-flash-lite` là model mặc định của `run_step8.py`. Kiểm tra ngày 06/12/2026 với khóa thử của Thịnh: model này trả HTTP 200 và sinh được phản hồi; `gemini-flash-latest` hết thời gian chờ, còn `gemini-2.5-flash` trả 404 vì không còn dành cho người dùng mới của dự án. Tình trạng và quyền sử dụng model có thể thay đổi theo thời điểm và tài khoản; không coi một lượt thử thành bảo đảm luôn hoạt động.

Ví dụ chạy một cặp Gemini cho GH-06 sau khi đã thiết lập phiên và khóa riêng:

```powershell
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent llm --scenario GH-06:none --model gemini-3.5-flash-lite --repetitions 1
```

Nếu gặp HTTP 503 hoặc timeout, giữ kết quả và lý do trong báo cáo; có thể thử lại sau theo ngân sách đã thống nhất. Một lượt A `INCONCLUSIVE` không có nghĩa là khóa sai. Khi làm nghiên cứu A/B, không tự đổi model hoặc trần tài nguyên giữa hai lượt so sánh.

## 5. Phân tích nguồn online riêng

Tạo một tệp JSON danh mục, ví dụ `.local/online-sources.json`, chỉ định đúng thư mục đã có `configuration.json` và `results.json`:

```json
[
  {
    "path": "runs/step8/THAY_BANG_MA_LUOT",
    "adapter": "step8",
    "cohort": "online_gh06_luot_1",
    "planned": {"verification": 1, "scripted": 2}
  }
]
```

`planned` là số lượt **đã lên lịch**, không phải số lượt thực tế; thay theo kế hoạch của lần chạy, ví dụ thêm `"llm": 2` nếu dự kiến một cặp Gemini. Dùng cohort riêng cho từng lần online nếu chưa xác định chắc deployment. Chạy:

```powershell
.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources .local/online-sources.json
```

Báo cáo ghi `REPORT` trong JSON đầu ra, kèm danh mục, hash nguồn và các ô lịch còn thiếu. Các cặp online vẫn được liệt kê, nhưng không vào tập so sánh đủ điều kiện khi phiên bản deployment chưa được xác minh độc lập. Không dùng nhãn của tập localhost cho online. Không truyền `--sources` để tính lại tập lịch sử như trước.

Danh mục [online-sources-20261205.json](online-sources-20261205.json) ghi 14 lần chạy GH-06/GH-02/TK-03/TT-03: 42 lượt và 14 cặp ghi nhận; không có cặp đủ điều kiện so sánh deployment. Ba ảnh TT-03 có thông tin liên hệ ở chân trang được giữ cục bộ và không đưa vào Git; JSON, sự kiện và source archive được giữ để đối soát.

`run_agent.py` nhận `--base-url`, `--storage-state` và các ca online GH-02, GH-06, TK-03, TT-03 với biến thể `none`; DN-01 dùng credential từ môi trường thay cho phiên có sẵn. GH-06 và TT-03 đã chạy thật với ngân sách 100.000 byte; mặc định 6.000 byte có thể không giữ đủ bằng chứng:

```powershell
.\.venv\Scripts\python.exe -X utf8 run_agent.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --cases GH-06 --agent scripted --dom-budget 100000
```

`run_step7.py` nhận phiên online cho `GH-02:none`, `GH-02:L-01`, `GH-06:none`, `TK-03:none`, `TT-03:none`; `--verification-only` không gọi Gemini. Đã kiểm chứng online các bản chuẩn PASS và GH-02 L-01 ONR. Các ca/biến thể bước 7 khác vẫn chỉ hỗ trợ localhost.

```powershell
.\.venv\Scripts\python.exe -X utf8 run_step7.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --scenario GH-02:none --verification-only
```
