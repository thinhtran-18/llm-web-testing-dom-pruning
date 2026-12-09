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

Mã nguồn đã hoàn thiện các mô-đun tích hợp, bộ holdout độc lập, cấu hình khóa thực nghiệm và kiểm thử tự động. Sau khi tích hợp khóa Giai đoạn 3 và bộ holdout SauceDemo, đợt kiểm tra ngày 09/12/2026 ghi nhận **292 kiểm thử đạt** trên máy Thịnh (`286` kiểm thử sau hợp nhất DOM của Huy + `6` kiểm thử hồi quy khóa GĐ 3 và holdout); con số này gắn với phiên bản và môi trường của đợt kiểm tra, không phải số cố định cho mọi phiên bản.

Phần việc của Huy đã bổ sung hai chế độ tham chiếu `full` và `tag_filter` bên cạnh `task_only`, `task_condition`, cùng công cụ đối chứng bốn chế độ trên snapshot. Xem [báo cáo giai đoạn 3–4 của Huy](docs/bao-cao-giai-doan-3-4-huy.md), [bảng ánh xạ nghiệm thu](docs/bang-anh-xa-nghiem-thu.csv) và [phiếu đối soát DOM](docs/phieu-doi-soat-dom-huy.md).

Phần tích hợp khóa Giai đoạn 3–4 bổ sung:
- Tham số `--dom-token-budget` trong `run_step8.py` (mặc định `6000`, dùng `3000` cho đợt đo khóa) và cơ chế tự làm mới cookie phiên AuraMart online (`check_online_session` trong `run_step8.py` và `run_agent.py`) khi gặp HTTP 401.
- Bộ đánh giá holdout độc lập trên **SauceDemo** (`datasets/holdout/saucedemo/`, `11` ca `SD-01`..`SD-11`, `23` biến thể lỗi thật, `check_holdout.py` xác nhận `11/11` hợp lệ schema và `0` lộ nhãn) cùng trình chạy A/B [run_holdout_saucedemo.py](run_holdout_saucedemo.py).
- Đợt thực nghiệm khóa ngày 09/12/2026 (`gemini-3.5-flash-lite`, `step8-v1`, `dom_token_budget = 3,000`, `repetitions = 2`): AuraMart cục bộ (`89` lượt, `38` cặp A/B), đối chiếu AuraMart online (`15` lượt, `5` cặp) và SauceDemo holdout (`161` lượt trên `23` biến thể). Xem [cấu hình khóa GĐ 3](docs/cau-hinh-khoa-gd3.md), [tổng hợp GĐ 3–4 của Thịnh](docs/thinh-gd3-gd4.md), [tổng hợp GĐ 1–2](docs/thinh_gd_1+2.md) và [biên bản nghiệm thu](docs/bien-ban-nghiem-thu-giai-doan-1-2.md).

Các kết quả tự động **chưa thay thế ký xác minh độc lập** của toàn nhóm. Không diễn giải kết quả trên một cấu hình cố định như khẳng định phương pháp B luôn tốt hơn A trong mọi điều kiện.

AuraMart là ứng dụng thử **riêng**, không nằm trong repository này. Các kết quả thực nghiệm đã bàn giao nằm trong `runs/` để thành viên đối chiếu; file mới tự sinh trong `runs/` vẫn bị Git bỏ qua cho đến khi được chọn bổ sung. `.local/`, file Word, dữ liệu phiên và khóa không được Git chia sẻ. Clone/pull repo chưa có ứng dụng AuraMart, cơ sở dữ liệu hay tài khoản thử.

## Cấu trúc chính

```text
contracts/                 JSON Schema cho ca, Agent và bản ghi đánh giá
datasets/cases/            Ca mẫu và các ca AuraMart
datasets/labels/           Nhãn mẫu phục vụ phát triển
datasets/holdout/saucedemo/ Bộ holdout độc lập SauceDemo (11 ca, 23 biến thể, 0 lộ nhãn)
demo/                      Demo HTML, chuẩn bị fixture và biến thể lỗi
docs/                      Đặc tả, cấu hình khóa, quy tắc và phiếu bàn giao
src/webtest/browser/       Playwright, thu snapshot và ánh xạ phần tử
src/webtest/pruning/       Bộ lọc DOM và bộ nối A/B
src/webtest/agent/         Agent viết sẵn và Agent LLM
src/webtest/runner/        Thực thi, điều phối, Oracle và ghi log
src/webtest/evaluation/    Đối soát nhãn, bằng chứng và tính chỉ số
run_agent.py               Chạy Agent trên AuraMart cục bộ hoặc online theo phạm vi hỗ trợ
run_step7.py, report_step7.py  Đo token và xuất báo cáo
run_step8.py, report_step8.py  Kiểm Oracle và xuất báo cáo (hỗ trợ --dom-token-budget)
run_step9.py, report_step9.py  Phân tích log và xuất chỉ số
run_holdout_saucedemo.py   Chạy thực nghiệm A/B độc lập trên SauceDemo holdout
verify_dom_modes.py        Đối chứng bốn chế độ DOM trên snapshot hoặc AuraMart online
setup_gemini_key.py        Lưu khóa Gemini mã hóa cho tài khoản Windows hiện tại
tests/                     Kiểm thử hợp đồng, hồi quy khóa GĐ 3 và các mô-đun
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

`requirements-agent.txt` bao gồm `requirements-dev.txt` và thư viện Gemini. Môi trường kiểm thử còn cài `python-docx` để kiểm tra báo cáo Word. Nếu chỉ cần các thư viện cơ bản, có thể cài `requirements-dev.txt`; một số luồng Agent và lệnh đo cần thư viện bổ sung.

**Nhận biết thành công:** lệnh kiểm thử kết thúc với `Ran N tests in ...` và `OK`, mã thoát là 0. `N` phụ thuộc phiên bản đã pull. Nếu thấy `FAILED`, `ERROR`, lỗi thiếu thư viện hoặc Chromium, xem thông báo lỗi đầu tiên và kiểm tra lại môi trường. Kiểm thử trình duyệt chạy nền; kết quả này chưa chứng minh đã chạy được AuraMart hay Gemini đầu-cuối.

## Chạy demo và phân tích

**Kiểm Oracle trên AuraMart online:** xem [hướng dẫn chạy online](docs/huong-dan-kiem-thu-auramart-online.md). Đã kiểm verification online cho GH-02, GH-06, TK-03 và TT-03; DN-01 chờ tài khoản email/mật khẩu. Các runner chỉ hỗ trợ các ca và biến thể được nêu trong hướng dẫn; phân tích online chọn nguồn riêng và chưa xem deployment là đã được xác minh.

Mỗi người dùng một tài khoản thử riêng. Các ca giỏ sẽ đặt lại giỏ, nên lưu và khôi phục dữ liệu cần giữ; không chạy đồng thời trên cùng tài khoản. TT-03 chỉ xem lại đơn, không đặt hàng. Sau khi cài theo hướng dẫn phía trên, mở Chrome thông thường và đăng nhập AuraMart, rồi trong PowerShell tại thư mục dự án chạy:

```powershell
# Cài browser-use vào môi trường riêng để tránh xung đột với Gemini của Agent.
python -m venv .browser-venv
.\.browser-venv\Scripts\python.exe -m pip install browser-use==1.0.9
$env:PATH = (Resolve-Path .\.browser-venv\Scripts).Path + ';' + $env:PATH
.\.venv\Scripts\python.exe -X utf8 setup_auramart_session.py --from-chrome

# Chạy thử GH-06; không cần khóa Gemini.
$base = 'https://aura-mart-seven.vercel.app'
$state = '.local/auramart-online/storage-state.json'
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url $base --storage-state $state --agent scripted --scenario GH-06:none
```

Nếu Chrome hỏi quyền remote debugging, chọn **Allow**. Lệnh giữ cửa sổ báo cáo mở sau khi chạy; đóng cửa sổ đó để tiếp tục nhập lệnh. Dòng `REPORT=` cho biết nơi lưu kết quả; bản chuẩn có verification `PASS` khi đã xác minh. Kết quả A/B vẫn có thể `INCONCLUSIVE` nếu thiếu bằng chứng. Nếu báo HTTP 401, đăng nhập lại và tạo lại phiên. Không chia sẻ tệp phiên. Để chạy GH-02, TK-03, TT-03 và xem giới hạn của DN-01, dùng [hướng dẫn đầy đủ](docs/huong-dan-kiem-thu-auramart-online.md).

Chế độ `--agent scripted` không cần khóa Gemini. Với `--agent llm`, trưởng nhóm chuyển khóa dùng chung cho từng thành viên qua kênh riêng; mỗi người lưu khóa trên máy Windows của mình bằng lệnh sau rồi dán khóa khi được hỏi (ký tự không hiện):

```powershell
.\.venv\Scripts\python.exe -X utf8 setup_gemini_key.py
```

Khóa được mã hóa bằng DPAPI, không nằm trong Git. Nếu biến `GEMINI_API_KEY` đã được đặt, chương trình ưu tiên biến đó hơn khóa vừa lưu. `gemini-3.5-flash-lite` là model mặc định và đã trả phản hồi trong lượt kiểm tra ngày 06/12/2026. Xem hướng dẫn đầy đủ để chạy LLM, xử lý timeout và giữ cấu hình A/B nhất quán.

- `python run_demo.py` mở demo Oracle trên TodoMVC công khai; đây là demo độc lập, không phải lượt Agent A/B.
- `.\.venv\Scripts\python.exe -X utf8 run_agent.py --help` liệt kê tùy chọn chạy Agent; `-X utf8` giúp hiển thị tiếng Việt trên Windows. Các ca online được hỗ trợ dùng phiên của tài khoản thử, không cần dựng ứng dụng hoặc cơ sở dữ liệu cục bộ. Chế độ LLM cần cấu hình khóa Gemini riêng và kết nối dịch vụ; không lưu khóa vào repo.
- `run_step7.py` và `run_step8.py` phục vụ đo token và kiểm Oracle trên AuraMart đã chuẩn bị. Xem [báo cáo đo token](docs/bao-cao-do-token-dom.md) và [báo cáo Oracle](docs/bao-cao-kiem-tra-oracle.md) để hiểu cấu hình, phạm vi và các lượt thử.
- Đối chứng bốn chế độ DOM từ snapshot đã bàn giao, không gọi Gemini hoặc website:

  ```powershell
  .\.venv\Scripts\python.exe -X utf8 verify_dom_modes.py --snapshot-dir runs/dom_modes/20261207T152756312817Z/snapshots
  ```

  Chương trình in `DOM_MODES_REPORT=` với đường dẫn báo cáo mới trong `runs/dom_modes/`. Mặc định chỉ có ước lượng regex, không phải token Gemini thực; `--use-gemini-counter` mới gọi API đếm token và cần khóa. Chế độ `--live` cần phiên online và chuẩn bị lại dữ liệu giỏ của tài khoản thử; xem `--help` trước khi chạy.
- `run_step9.py` phân tích lại log đã có, không gọi Gemini hay mở ứng dụng. Chạy `.\.venv\Scripts\python.exe -X utf8 run_step9.py` để tính lại tập lịch sử: 130 lượt, 58 cặp. Chạy thêm `.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/online-sources-20261205.json` để phân tích riêng 42 lượt online và 14 cặp được nhận diện. Các cặp online chưa đủ điều kiện so sánh có kiểm soát do chưa xác minh phiên bản deployment xuyên suốt; không trộn chúng vào tập lịch sử. Báo cáo mới lưu riêng, không sửa log gốc. Xem [báo cáo đối soát](docs/bao-cao-doi-soat-va-chi-so.md).
- Phân tích riêng nguồn online ngày 07/12 của Huy: `.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/online-sources-20261207-huy.json`. Lần kiểm tra sau hợp nhất ghi nhận **21 lượt, 7 cặp được nhận diện**; việc nhận diện cặp không tự chứng minh deployment đã được kiểm soát hoặc đủ căn cứ kết luận A/B.
- Tái lập phân tích đợt đo khóa GĐ 4 ngày 09/12/2026 (không gọi Gemini hay mở trình duyệt):

  ```powershell
  # 1. AuraMart cục bộ có kiểm soát (3,000 token × 2 lặp): 89 lượt, 38 cặp A/B
  .\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-sources-gd4.json

  # 2. AuraMart online đối chiếu (5 kịch bản đại diện, có tự làm mới phiên): 15 lượt, 5 cặp
  .\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-online-sources-gd4.json

  # 3. Kiểm tra schema và chống rò rỉ nhãn bộ holdout SauceDemo (11/11 ca, 0 lộ nhãn)
  .\.venv\Scripts\python.exe -X utf8 -I datasets/holdout/saucedemo/check_holdout.py . datasets/holdout/saucedemo
  ```

- Chạy lại thực nghiệm A/B trên bộ holdout độc lập **SauceDemo** (cấu hình khóa `3,000` token × `2` lặp, cần mạng và khóa Gemini nếu dùng `--agent both` hoặc `--agent llm`):

  ```powershell
  .\.venv\Scripts\python.exe -X utf8 run_holdout_saucedemo.py --agent both --model gemini-3.5-flash-lite --dom-token-budget 3000 --repetitions 2 --headless
  ```

  Kết quả đợt đo khóa đã lưu tại `runs/holdout/20261209T111738032267Z/report.md` (`161` lượt trên `23` biến thể). Chi tiết cấu hình khóa và số liệu tổng hợp xem tại [cấu hình khóa GĐ 3](docs/cau-hinh-khoa-gd3.md) và [tổng hợp GĐ 3–4](docs/thinh-gd3-gd4.md).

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

Xem [đặc tả giai đoạn 1](docs/giai-doan-1.md), [phiếu xác minh dành cho Trang](docs/trang_xac_minh_giai_doan_2.md) và [kế hoạch nghiệm thu](docs/ke-hoach-nghiem-thu-giai-doan-1-2.md). Mai đã xác nhận kiểm thử và demo Oracle trong [PR #8](https://github.com/thinhtran-18/llm-web-testing-dom-pruning/pull/8), sau đó bổ sung [phiếu đối soát Oracle](docs/phieu-doi-soat-oracle-mai.md). [Nhận xét của Trang](docs/ghi-nhan-doi-soat-trang-20261207.md) xác nhận đã rà Mục 1–2 và nêu các điểm cần điều chỉnh; các lượt Mai báo chạy ngày 06/12 vẫn chờ log để xác minh độc lập. Các phần xác minh còn lại xem trong biên bản.

Tạo nhánh công việc từ `main`, mở pull request kèm kiểm tra đã chạy; trưởng nhóm rà soát trước khi merge.

## Giấy phép

Mã nguồn phân phối theo [MIT License](LICENSE). Khi dùng dữ liệu, hình ảnh hoặc dịch vụ bên ngoài, tuân thủ giấy phép và điều khoản tương ứng.
