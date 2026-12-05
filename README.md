# Kiểm thử chức năng web bằng AI Agent và cắt tỉa DOM

Đề tài nghiên cứu khả năng phát hiện lỗi chức năng web của AI Agent khi thông tin DOM đưa vào mô hình được lựa chọn theo hai phương pháp. Dự án gồm đặc tả ca, thu và lọc DOM, Agent, trình điều phối, Test Oracle và công cụ phân tích kết quả.

## Câu hỏi nghiên cứu

Với cùng trần token DOM, chọn phần tử theo **tác vụ và điều kiện kiểm tra** có giúp phát hiện lỗi tốt hơn so với chọn **theo tác vụ** hay không?

- **A — Task-only:** chọn DOM theo tác vụ; thông tin cần đối chiếu có thể vẫn được giữ nếu liên quan tới tác vụ.
- **B — Task + Condition:** chọn DOM theo tác vụ và điều kiện kỳ vọng đã viết trước.
- DOM đầy đủ và lọc theo thẻ là các cấu hình tham chiếu. Khi so sánh A/B, giữ cùng ca, ứng dụng, trạng thái đầu, phiên bản, mô hình, prompt, trần token, Oracle và chính sách chạy.
- Kết luận Oracle dựa trên bằng chứng được cấp; DOM đầy đủ và dữ liệu quan sát độc lập phục vụ hậu kiểm. Nhãn thực tế và mã biến thể lỗi được giữ ngoài đầu vào của Agent.

Luồng chính: **ca JSON → Runner → Playwright → snapshot DOM → bộ lọc → Agent → lệnh đã kiểm tra → Playwright → Oracle → log**.

## Tình trạng và phạm vi

Mã nguồn đã có các mô-đun tích hợp, ca mẫu và kiểm thử tự động. Đợt kiểm tra cục bộ ngày 04/12/2026 ghi nhận **239 kiểm thử đạt**; con số này gắn với phiên bản và môi trường của đợt kiểm tra, không phải số cố định cho mọi phiên bản.

Các kết quả pilot và nhãn tự động **chưa thay thế xác minh độc lập** của Trang, Huy, Mai và Vân; nhóm chưa hoàn tất nghiệm thu giai đoạn 1–2. Không dùng các lượt thử để khẳng định phương pháp B luôn tốt hơn A. Tình trạng và phần việc còn lại nằm trong [tổng hợp công việc](docs/thinh_gd_1+2.md) và [biên bản nghiệm thu](docs/bien-ban-nghiem-thu-giai-doan-1-2.md).

AuraMart là ứng dụng thử **riêng**, không nằm trong repository này. Các kết quả thực nghiệm đã bàn giao nằm trong `runs/` để thành viên đối chiếu; file mới tự sinh trong `runs/` vẫn bị Git bỏ qua cho đến khi được chọn bổ sung. `.local/`, file Word, dữ liệu phiên và khóa không được Git chia sẻ. Clone/pull repo chưa có ứng dụng AuraMart, cơ sở dữ liệu hay tài khoản thử.

## Cấu trúc chính

```text
contracts/                 JSON Schema cho ca, Agent và bản ghi đánh giá
datasets/cases/            Ca mẫu và các ca AuraMart
datasets/labels/           Nhãn mẫu phục vụ phát triển
demo/                      Demo HTML, chuẩn bị fixture và biến thể lỗi
docs/                      Đặc tả, báo cáo, quy tắc và phiếu bàn giao
src/webtest/browser/       Playwright, thu snapshot và ánh xạ phần tử
src/webtest/pruning/       Bộ lọc DOM và bộ nối A/B
src/webtest/agent/         Agent viết sẵn và Agent LLM
src/webtest/runner/        Thực thi, điều phối, Oracle và ghi log
src/webtest/evaluation/    Đối soát nhãn, bằng chứng và tính chỉ số
run_agent.py               Chạy Agent trên AuraMart cục bộ
run_step7.py, report_step7.py  Đo token và xuất báo cáo
run_step8.py, report_step8.py  Kiểm Oracle và xuất báo cáo
run_step9.py, report_step9.py  Phân tích log và xuất chỉ số
tests/                     Kiểm thử hợp đồng và các mô-đun
```

## Cài đặt và kiểm tra sau khi clone hoặc pull

Hướng dẫn dưới đây dùng **Windows PowerShell**, Python 3 và kết nối mạng để cài thư viện cùng Chromium. Với bản sao đã có, kiểm tra `git status` và bảo toàn thay đổi cá nhân trước khi chuyển nhánh hoặc pull.

```powershell
# Nếu chưa có repo:
git clone https://github.com/thinhtran-18/llm-web-testing-dom-pruning.git
cd llm-web-testing-dom-pruning

# Nếu đã ở trong repo, lấy phiên bản main mới:
git switch main
git pull --ff-only origin main

# Tạo môi trường và cài các thư viện kiểm thử, Agent:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-agent.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`requirements-agent.txt` bao gồm `requirements-dev.txt` và thư viện Gemini. Nếu chỉ cần các thư viện cơ bản, có thể cài `requirements-dev.txt`; một số luồng Agent và lệnh đo cần thư viện bổ sung.

**Nhận biết thành công:** lệnh kiểm thử kết thúc với `Ran N tests in ...` và `OK`, mã thoát là 0. `N` phụ thuộc phiên bản đã pull. Nếu thấy `FAILED`, `ERROR`, lỗi thiếu thư viện hoặc Chromium, xem thông báo lỗi đầu tiên và kiểm tra lại môi trường. Kiểm thử trình duyệt chạy nền; kết quả này chưa chứng minh đã chạy được AuraMart hay Gemini đầu-cuối.

## Chạy demo và phân tích

**Kiểm Oracle trên AuraMart online:** xem [hướng dẫn chạy online](docs/huong-dan-kiem-thu-auramart-online.md). Đã kiểm verification online cho GH-02, GH-06, TK-03 và TT-03; DN-01 chờ tài khoản email/mật khẩu. Các runner chỉ hỗ trợ các ca và biến thể được nêu trong hướng dẫn; phân tích online chọn nguồn riêng và chưa xem deployment là đã được xác minh.

- `python run_demo.py` mở demo Oracle trên TodoMVC công khai; đây là demo độc lập, không phải lượt Agent A/B.
- `.\.venv\Scripts\python.exe -X utf8 run_agent.py --help` liệt kê tùy chọn chạy Agent; `-X utf8` giúp hiển thị tiếng Việt trên Windows. Để thực hiện ca AuraMart cần nhận và dựng đúng phiên bản ứng dụng, cơ sở dữ liệu, fixture và tài khoản thử từ nhóm. Chế độ LLM còn cần cấu hình khóa Gemini riêng và kết nối dịch vụ; không lưu khóa vào repo.
- `run_step7.py` và `run_step8.py` phục vụ đo token và kiểm Oracle trên AuraMart đã chuẩn bị. Xem [báo cáo đo token](docs/bao-cao-do-token-dom.md) và [báo cáo Oracle](docs/bao-cao-kiem-tra-oracle.md) để hiểu cấu hình, phạm vi và các lượt thử.
- `run_step9.py` phân tích lại log đã có, không gọi Gemini hay mở ứng dụng. Cần đúng các thư mục nguồn trong `SOURCES` và phiên bản tệp phù hợp; các thư mục nguồn đã được bàn giao trong `runs/`. Nếu thiếu nguồn hoặc phiên bản không khớp, lệnh sẽ dừng. Xem [báo cáo đối soát](docs/bao-cao-doi-soat-va-chi-so.md). Từ gốc repo, chạy `.\.venv\Scripts\python.exe -X utf8 run_step9.py`; khi thành công, chương trình in đường dẫn báo cáo, `records: 130`, `pairs: 58`, `unpaired: 0` và `source_inputs_unchanged: true`. Lượt phân tích mới được tạo riêng; dữ liệu cũ không bị ghi đè. Manifest lịch sử ghi 147 đầu vào, gồm một tài liệu Vân ngoài repo tại Downloads; nếu máy không có tài liệu này, manifest mới ghi 146 đầu vào. Đã kiểm tra năm bảng kết quả vẫn khớp; muốn đối chiếu đủ 147 nguồn cần nhận thêm đúng tài liệu gốc.

Gói dựng môi trường sạch và việc người khác tái lập toàn bộ pipeline vẫn đang chờ nghiệm thu. Không chia sẻ mật khẩu, API key, cookie, phiên đăng nhập hoặc trace riêng tư qua Git.

## Cách đọc kết quả

Oracle ghi `PASS`, `ONR`, `NLE`, `CRASH` hoặc `INCONCLUSIVE`; lỗi Agent/hạ tầng được ghi riêng. `INCONCLUSIVE` nghĩa là chưa đủ căn cứ, không tự tính thành PASS hay cảnh báo lỗi nhầm trên bản chuẩn. Phát hiện có lỗi và gọi đúng loại lỗi là hai phép đo khác nhau.

Token DOM, số byte DOM và usage API là các số liệu khác nhau. Bộ đếm regex mặc định chỉ là **ước lượng**, không phải tokenizer Gemini. Công thức, mẫu số, nguồn nhãn và cách xử lý lượt chạy lại được mô tả trong [quy tắc đánh giá](docs/quy-tac-danh-gia.md).

## Thành viên và bàn giao

| Thành viên | Phần phụ trách |
|---|---|
| Trần Văn Thịnh | Kiến trúc, Agent, runner và tích hợp |
| Nguyễn Quang Huy | Playwright, thu DOM, ánh xạ và cắt tỉa |
| Chu Bách Trúc Mai | Oracle, điều kiện và tín hiệu lỗi |
| Nguyễn Thị Cẩm Vân | Đối chứng, thực nghiệm và phân tích |
| Trang | Ca kiểm thử, biến thể lỗi và xác minh nhãn |

Xem [đặc tả giai đoạn 1](docs/giai-doan-1.md), [phiếu xác minh dành cho Trang](docs/trang_xac_minh_giai_doan_2.md) và [kế hoạch nghiệm thu](docs/ke-hoach-nghiem-thu-giai-doan-1-2.md). Các xác nhận được ghi theo phạm vi thực tế: Mai đã xác nhận kiểm thử và demo Oracle trong [PR #8](https://github.com/thinhtran-18/llm-web-testing-dom-pruning/pull/8), đã hợp nhất; các phần xác minh còn lại xem trong biên bản.

Tạo nhánh công việc từ `main`, mở pull request kèm kiểm tra đã chạy; trưởng nhóm rà soát trước khi merge.

## Giấy phép

Mã nguồn phân phối theo [MIT License](LICENSE). Khi dùng dữ liệu, hình ảnh hoặc dịch vụ bên ngoài, tuân thủ giấy phép và điều khoản tương ứng.
