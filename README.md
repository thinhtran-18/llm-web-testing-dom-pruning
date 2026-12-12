# Kiểm thử chức năng web bằng AI Agent và cắt tỉa DOM

Hệ thống nghiên cứu và thực nghiệm kiểm thử chức năng web tự động đầu-cuối (End-to-End) bằng AI Agent dựa trên LLM kết hợp **cắt tỉa DOM theo tác vụ và điều kiện kiểm tra (`task_condition`)**, thu DOM hai tầng an toàn và **Test Oracle dựa trên bằng chứng** có cơ chế dừng an toàn `INCONCLUSIVE`.

## Câu hỏi nghiên cứu

Với cùng trần ngân sách token DOM (`dom_token_budget`), việc lựa chọn phần tử theo **tác vụ và điều kiện kiểm tra** có giúp AI Agent và Test Oracle phát hiện lỗi chức năng chính xác hơn so với chỉ chọn **theo tác vụ** hay không?

- **Nhánh A — `task_only`:** chọn DOM theo tác vụ; chỉ giữ đích thao tác, nhãn trực tiếp và phần tử tương tác phụ.
- **Nhánh B — `task_condition`:** chọn DOM theo tác vụ kết hợp điều kiện kiểm tra đã đặc tả trước; khóa cứng **Cụm Bằng chứng Tối thiểu** (`action_target ∪ condition_evidence`) và cắt nửa đuôi nhóm phụ khi vượt trần.
- **Chế độ tham chiếu:** `full` (toàn bộ snapshot công khai) và `tag_filter` (lọc theo thẻ tương tác và văn bản ngắn).
- **Nguyên tắc đối chứng:** giữ cố định mô hình (`gemini-3.5-flash-lite`), prompt (`step8-v1`), trần token đếm trực tiếp bằng `gemini_count_tokens` (`3,000` token ở đợt khóa GĐ 4), Oracle (`step8-proof-v1`), quy tắc hậu kiểm (`step9-v1`) và đảo thứ tự AB/BA. Nhãn chuẩn (`labels.json`) luôn được cách ly hoàn toàn khỏi đầu vào của Agent, bộ lọc và Oracle.

Luồng thực thi chính: **Ca kiểm thử JSON → Runner (`loop.py`) → Playwright & Thu DOM hai tầng (`snapshot.py`) → Cắt tỉa DOM (`DOMPruner`) → AI Agent (`LLMAgent`) → Kiểm lệnh & Thực thi (`executor.py`) → Chờ ổn định → Test Oracle (`oracle_adapter.py`) → Nhật ký gốc (`result.json`) → Hậu kiểm & Phân tích (`run_step9.py`)**.

## Tình trạng hoàn thành dự án

Dự án đã **hoàn tất toàn bộ 4 giai đoạn (GĐ 1–4)** với đầy đủ mã nguồn tích hợp, bộ kiểm thử hồi quy, hai tập thực nghiệm khóa trên hai hệ thống độc lập và xác nhận độc lập của đủ 5 thành viên:

- **Kiểm thử tự động:** **295/295 kiểm thử đạt (`OK`)** bao gồm kiểm thử hợp đồng JSON Schema, thu/lọc DOM, Playwright headless, Oracle, khóa GĐ 3 và bộ holdout SauceDemo.
- **Tập kiểm soát AuraMart (`3,000` token × `2` lần lặp, ngày 09/12/2026):**
  - **AuraMart cục bộ** — 89 lượt, gồm 84 lượt chính và 5 lượt bổ sung. Trong 48 lượt LLM chính, A phát hiện 2/10 và B phát hiện 5/10 lượt được giao lỗi. Recall trên lượt đã xác minh lần lượt là 2/10 và 5/5. Độ phủ đo được trên 21/24 lượt của A và 8/24 lượt của B. Trong 7 cặp cùng đo được, A giữ 16/32 đơn vị và B giữ 30/32.
  - **AuraMart online đối chiếu** (`docs/final-online-sources-gd4.json`): **15 lượt, 5 cặp** (`GH-06:none`, `GH-06:DELETE_NO_EFFECT`, `GH-02:none`, `TK-03:none`, `TT-03:none`) với cơ chế tự làm mới phiên `check_online_session` (`0` lỗi `401`).
- **SauceDemo** — 11 ca, 23 biến thể gồm 14 chuẩn hoặc đối chứng và 9 có lỗi. Dùng chung bộ lọc và lời nhắc, cấu hình riêng trạng thái đầu, thu thập dữ liệu và nhận diện thao tác theo ứng dụng.
  - **161 lượt** gồm 23 lượt xác minh, 46 lượt định sẵn và 92 lượt LLM. Sau khi đối soát thao tác, A phát hiện 2/18 và B phát hiện 15/18 lượt được giao lỗi. Recall đã xác minh lần lượt là 2/15 và 15/16. Báo cáo trong runs là bản khóa trước đối soát. Xem [kết quả và nguyên nhân loại từng lượt](docs/doi-soat-webtest-ace.md).
- **Đối chứng 4 chế độ DOM đa ngưỡng (`1k / 3k / 6k` token):** 94/96 lượt đo có số token Gemini hợp lệ. Hai snapshot TK-03 trước và sau thao tác ở trần 1.000 token vượt ngân sách cụm bắt buộc. Trên 94 lượt hợp lệ, tỷ số trung bình giữa số đếm regex và số đếm Gemini là `1.622×`. [Bảng đo gốc](runs/dom_modes/20261207T152756312817Z/results.csv).

> **Lưu ý phạm vi:** AuraMart là ứng dụng web thử nghiệm riêng, không nằm trong repository này. Các log sạch phục vụ tái lập đã được lưu sẵn trong `runs/`; file mới phát sinh trong `runs/`, `.local/`, khóa API, cookie và tệp Word bị `.gitignore` bỏ qua để tránh lộ bí mật.

## Cấu trúc thư mục và vai trò từng tệp

```text
llm-web-testing-dom-pruning/
├── contracts/                         Hợp đồng JSON Schema chuẩn hóa dữ liệu giữa 5 tầng
│   ├── test-case.schema.json          Lược đồ đặc tả ca kiểm thử (tác vụ, bước, điều kiện)
│   ├── agent-observation.schema.json  Lược đồ quan sát DOM công khai gửi vào Agent
│   ├── agent-decision.schema.json     Lược đồ quyết định trả về của Agent (act/observe/finish/blocked)
│   ├── agent-action.schema.json       Lược đồ hành động tương tác sau khi kiểm tra hợp lệ
│   └── evaluation-record.schema.json  Lược đồ bản ghi đánh giá và tính chỉ số Step 9
│
├── datasets/                          Dữ liệu ca kiểm thử và nhãn chuẩn (tách rời đầu vào Agent)
│   ├── cases/                         5 ca pilot AuraMart (DN-01, GH-02, GH-06, TK-03, TT-03) & ca mẫu
│   ├── labels/pilot.json              Nhãn chuẩn đối chiếu cho bộ ca pilot AuraMart
│   └── holdout/saucedemo/             Bộ holdout độc lập trên SauceDemo (Trang thiết kế & xác minh)
│       ├── cases/sd-01.json..sd-11.json 11 ca kiểm thử độc lập (không chứa nhãn hay tên tài khoản lỗi)
│       ├── fixtures.json              Cấu hình trạng thái đầu và ánh xạ tài khoản cookie
│       ├── labels.json                Đáp án chuẩn 23 biến thể lỗi thật (chỉ đọc ở hậu kiểm)
│       └── check_holdout.py           Kiểm tra tự động 11/11 ca hợp lệ schema và 0 lộ nhãn
│
├── src/webtest/                       Mã nguồn lõi của hệ thống (chia theo 5 tầng mô-đun)
│   ├── browser/                       Tầng Trình duyệt & Thu DOM hai tầng (Huy + Thịnh)
│   │   ├── session.py                 Khởi tạo phiên Playwright Chromium, chờ tải & theo dõi tín hiệu
│   │   ├── browser_controller.py      Bộ điều khiển tương tác trình duyệt cấp thấp
│   │   ├── snapshot.py                Thu DOM hai tầng (che [REDACTED]), gắn scope & sinh witness/proof
│   │   ├── dom_extractor.py           Trích xuất và chuẩn hóa thuộc tính phần tử DOM
│   │   ├── target_mapper.py           Ánh xạ target_id công khai ↔ ElementHandle riêng tư
│   │   ├── executor.py                Thực thi lệnh click/fill/select kèm tiền kiểm _PREFLIGHT
│   │   └── models.py                  Mô hình dữ liệu phần tử, snapshot và tín hiệu trình duyệt
│   ├── pruning/                       Tầng Cắt tỉa DOM & Kiểm soát ngân sách token (Huy)
│   │   ├── pruner.py                  Thuật toán 4 chế độ (full, tag_filter, task_only, task_condition)
│   │   ├── adapter.py                 Bộ nối SnapshotPruner gắn với vòng lặp chạy ca
│   │   ├── tokenizer.py               Bộ đếm regex cục bộ và gọi tokenizer chính thức gemini_count_tokens
│   │   └── models.py                  Cấu trúc kết quả cắt tỉa và siêu dữ liệu ngân sách
│   ├── agent/                         Tầng AI Agent (Thịnh)
│   │   ├── llm.py                     LLMAgent gọi Gemini (prompt step8-v1, khóa finish sớm)
│   │   ├── scripted.py                Agent viết sẵn (scripted) dùng làm đối chứng không gọi LLM
│   │   └── policy.py                  Chính sách điều khiển và giới hạn hành động của Agent
│   ├── oracle/                        Tầng Test Oracle (Mai)
│   │   └── __init__.py                Khởi tạo và xuất lõi Test Oracle dùng chung
│   ├── runner/                        Tầng Điều phối, An toàn & Ghi nhật ký (Thịnh + Mai)
│   │   ├── loop.py                    Vòng lặp chạy ca (max_calls=8, max_decisions=15, timeout=100s)
│   │   ├── oracle_adapter.py          Chấm PASS/ONR/NLE/CRASH/INCONCLUSIVE thuần trên cặp (before, after)
│   │   ├── validation.py              Kiểm tra hợp lệ lệnh và chặn thao tác ngoài phạm vi (action_policy)
│   │   ├── security.py                Che bí mật (email, password, username, địa chỉ) và quản lý bí danh
│   │   ├── logging.py                 RunLogger ghi result.json gốc, events.jsonl, signals.json trước phục hồi
│   │   ├── measurement.py             Đo tổng token DOM, API usage, thời gian thực thi và ghép cặp AB/BA
│   │   ├── cases.py                   Nạp và kiểm tra tệp ca JSON theo contracts/test-case.schema.json
│   │   ├── environment.py             Ghi nhận phiên bản Python/Playwright/Chromium và hash mã nguồn
│   │   └── private_trace.py           Lưu trữ dấu vết cục bộ tách biệt khỏi dữ liệu chia sẻ
│   └── evaluation/                    Tầng Phân tích & Tính chỉ số Step 9 (Vân + Thịnh)
│       ├── evidence.py                Đo độ phủ đơn vị bằng chứng (evidence_unit_coverage)
│       ├── records.py                 Đọc nhật ký gốc, ghép cặp A/B (pairs.json) và kiểm nguồn bất biến
│       └── metrics.py                 Tính ma trận nhầm lẫn, Precision, Recall, F1, FPR_all, FPR_decided
│
├── demo/                              Môi trường demo HTML và bộ chuẩn bị fixture/biến thể lỗi AuraMart
│   ├── store.html                     Trang cửa hàng HTML ngoại tuyến phục vụ kiểm thử nhanh
│   ├── step8_auramart.py              Chuẩn bị fixture và tiêm biến thể lỗi có kiểm soát cho AuraMart
│   ├── agent_auramart.py              Cầu nối chạy Agent trên AuraMart cục bộ/online
│   ├── auramart_fixtures.py           Chuẩn bị trạng thái đầu cho 25 ca AuraMart
│   ├── auramart_gh02.py               Kịch bản kiểm chứng riêng cho ca GH-02
│   ├── auramart_cart_faults.py        Biến thể lỗi nhóm giỏ hàng (L-01..L-05)
│   ├── auramart_faults_remaining.py   Các biến thể lỗi còn lại (L-06..L-15)
│   ├── auramart_slow_cases.py         3 ca phản hồi chậm có kiểm soát (CH-01..CH-03)
│   └── setup_research_account.py      Khởi tạo tài khoản thử nghiệm cục bộ
│
├── tests/                             Bộ kiểm thử hồi quy tự động (295 kiểm thử đạt)
│   ├── test_gd3_freeze.py             Kiểm thử khóa GĐ 3 (--dom-token-budget, check_online_session)
│   ├── test_saucedemo_holdout.py      Kiểm thử tích hợp bộ holdout SauceDemo và chống lộ nhãn
│   └── test_*.py                      Các kiểm thử hợp đồng, thu/lọc DOM, Oracle, Runner và Step 7–9
│
├── docs/                              Đặc tả, cấu hình khóa, manifest tái lập, báo cáo và biên bản nghiệm thu
│   ├── giai-doan-1.md                 Đặc tả phạm vi nghiên cứu và 5 nhãn kết luận Oracle
│   ├── quy-tac-danh-gia.md            Quy tắc tính chỉ số chuẩn step9-v1 (tách U_clean khỏi FP)
│   ├── cau-hinh-khoa-gd3.md           Cấu hình khóa bất biến GĐ 3–4 (3,000 token × 2 lặp)
│   ├── final-sources-gd4.json         Manifest nguồn khóa AuraMart cục bộ (89 lượt, 38 cặp)
│   ├── final-online-sources-gd4.json  Manifest nguồn đối chiếu AuraMart online (15 lượt, 5 cặp)
│   ├── online-sources-20261205.json   Manifest nguồn online lịch sử ngày 05/12
│   ├── online-sources-20261207-huy.json Manifest nguồn online đối chứng của Huy ngày 07/12
│   ├── huong-dan-kiem-thu-auramart-online.md Hướng dẫn trích xuất phiên Chrome và chạy AuraMart online
│   ├── bien-ban-nghiem-thu-giai-doan-1-2.md Biên bản nghiệm thu tổng hợp (đủ xác nhận 5 thành viên)
│   ├── phieu-doi-soat-buoc-9.md       Phiếu đối soát bước 9 (có xác nhận của Trang và Vân)
│   ├── trang_xac_minh_giai_doan_2.md  Phiếu xác minh độc lập 15 lỗi AuraMart + 3 ca chậm của Trang
│   ├── ghi-nhan-doi-soat-trang-20261207.md Ghi nhận rà soát chéo Mục 1–2 của Trang
│   ├── bao-cao-xac-nhan-dom-huy.md    Báo cáo xác nhận DOM, 4 chế độ & token thực của Huy
│   ├── phieu-doi-soat-dom-huy.md      Phiếu đối soát bằng chứng DOM của Huy
│   ├── bang-anh-xa-nghiem-thu.csv     Bảng ánh xạ kiểm chứng phần tử DOM
│   ├── bao-cao-giai-doan-*-huy.md     Báo cáo GĐ 1, GĐ 2 và GĐ 3–4 của Huy
│   ├── generate_huy_stage34_report.py Script tổng hợp báo cáo GĐ 3–4 (được kiểm trong unittest)
│   ├── bao-cao-xac-nhan-oracle-mai.md Báo cáo xác nhận độc lập Test Oracle trên AuraMart online (Mai)
│   ├── phieu-doi-soat-oracle-mai.md   Phiếu đối soát Oracle và kiểm toán trace 4 nguyên nhân (Mai)
│   ├── bao-cao-do-token-dom.md        Báo cáo đo token DOM (Step 7)
│   ├── bao-cao-kiem-tra-oracle.md     Báo cáo kiểm tra Oracle (Step 8)
│   ├── bao-cao-doi-soat-va-chi-so.md  Báo cáo đối soát và chỉ số tổng hợp (Step 9)
│   ├── thinh_gd_1+2.md, thinh-gd3-gd4.md Tổng hợp công việc và kết quả GĐ 1–4 của Thịnh
│   └── ke-hoach-*.md, *.csv           Kế hoạch nghiệm thu, danh mục bàn giao và mẫu bảng kết quả
│
├── runs/                              Nhật ký sạch đã khóa phục vụ tái lập không cần gọi lại API
│   ├── evaluation/                    Báo cáo Step 9 (lịch sử 04/12, khóa 09/12 và bản Vân tái lập 10/12)
│   ├── holdout/20261209T111738032267Z/ Kết quả khóa SauceDemo holdout (161 lượt / 23 biến thể)
│   ├── step8/                         Nhật ký chạy Oracle & A/B (lịch sử 6k, khóa local 3k, online đối chiếu)
│   ├── step7/, dom_modes/             Nhật ký đo token Step 7 và đối chứng 4 chế độ DOM của Huy
│   └── fixtures/, faults/, cart/, gh02/, slow/ Ảnh & log xác minh 15 lỗi AuraMart và 3 ca chậm
│
├── run_agent.py                       Chạy Agent trên từng ca AuraMart cục bộ hoặc online
├── run_step7.py, report_step7.py      Đo token DOM và xuất báo cáo Step 7
├── run_step8.py, report_step8.py      Chạy ma trận Oracle/A/B (--dom-token-budget, tự làm mới phiên)
├── run_step9.py, report_step9.py      Phân tích lại log gốc (không gọi API) và xuất chỉ số Step 9
├── run_holdout_saucedemo.py           Chạy thực nghiệm A/B độc lập trên SauceDemo holdout
├── verify_dom_modes.py                Đối chứng 4 chế độ DOM trên snapshot hoặc AuraMart online
├── run_demo.py                        Demo độc lập kiểm tra Test Oracle trên TodoMVC công khai
├── test_oracle.py                     Lõi Test Oracle và bộ kiểm chứng điều kiện
├── setup_gemini_key.py                Lưu khóa Gemini mã hóa DPAPI cho tài khoản Windows hiện tại
├── setup_auramart_session.py          Trích xuất phiên đăng nhập Chrome để chạy AuraMart online
├── requirements-dev.txt               Thư viện phát triển & kiểm thử (Playwright, jsonschema, python-docx)
└── requirements-agent.txt             Gồm requirements-dev.txt + Google GenAI SDK (google-genai)
```

## Cài đặt và kiểm chứng nhanh (Windows PowerShell)

```powershell
# 1. Lấy mã nguồn mới nhất từ nhánh main
git clone https://github.com/thinhtran-18/llm-web-testing-dom-pruning.git
cd llm-web-testing-dom-pruning

# 2. Tạo môi trường ảo và cài thư viện + Chromium
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-agent.txt
.\.venv\Scripts\playwright.exe install chromium

# 3. Chạy toàn bộ 295 kiểm thử tự động (không cần API key hay AuraMart)
.\.venv\Scripts\python.exe -m unittest discover -s tests -q

# 4. Kiểm tra schema và chống lộ nhãn bộ holdout SauceDemo (11/11 ĐẠT, 0 lộ nhãn)
.\.venv\Scripts\python.exe -X utf8 -I datasets/holdout/saucedemo/check_holdout.py . datasets/holdout/saucedemo
```

## Tái lập phân tích và chạy thực nghiệm

### 1. Tái lập bảng số liệu khóa từ nhật ký gốc (không gọi Gemini, không mở trình duyệt)

Chạy `python replay_paper.py --output runs/paper/review` trong môi trường đã cài requirements-dev.txt. Chọn thư mục đầu ra mới cho mỗi lần tính. Chương trình đọc 89 bản ghi AuraMart và 161 bản ghi SauceDemo, kiểm mã băm đầu vào trước khi xuất report.md, attempts.csv và audit.json. Chỉ 48 và 92 lượt LLM chính được dùng trong so sánh A/B. Các lệnh bên dưới tái lập riêng từng đợt lịch sử.

Bản tối ưu của bộ phân tích đã được kiểm tra trên 234 lượt đã lưu (89 cục bộ, 15 đối chiếu online, 130 lịch sử). Các bảng chỉ số, bản ghi và cặp A/B xuất ra giống bản trước. Manifest ghi lại thời điểm chạy, hash nguồn và phiên bản mã phân tích mới.

Với AuraMart cục bộ, recall 2/10 (A) và 5/5 (B) dùng tập lỗi đã xác minh riêng của từng nhánh. Trong 24 cặp LLM của đợt chính, có 5 cặp cùng nhãn lỗi đã xác minh. Trên 5 cặp này, A phát hiện 2 và B phát hiện 5.

Báo cáo SauceDemo giữ nhãn lúc khóa. [Nhãn v2](datasets/holdout/saucedemo/labels.json) đổi SD-08/problem và SD-09/error từ ONR sang NLE sau đối soát. Khi chấm lại cùng lượt, precision và recall phát hiện lỗi giữ nguyên. Tỷ lệ đúng loại trên số TP của LLM B chuyển từ 11/15 lên 13/15. Cột ExactType trong báo cáo khóa dùng mẫu số là toàn bộ lượt lỗi có nhãn, nên khác tỷ lệ đúng loại trên TP.

```powershell
# Tập chính AuraMart cục bộ khóa ở trần 3,000 token (89 lượt, 38 cặp A/B)
.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-sources-gd4.json

# Tập đối chiếu AuraMart online (15 lượt, 5 cặp)
.\.venv\Scripts\python.exe -X utf8 run_step9.py --sources docs/final-online-sources-gd4.json

# Tập lịch sử trần 6,000 token (130 lượt, 58 cặp)
.\.venv\Scripts\python.exe -X utf8 run_step9.py

# Kiểm tra lại độ phủ và giới hạn byte trên snapshot đã lưu (không đo lại token Gemini)
.\.venv\Scripts\python.exe -X utf8 verify_dom_modes.py --snapshot-dir runs/dom_modes/20261207T152756312817Z/snapshots
```

### 2. Chạy thực nghiệm trực tiếp với LLM / Trình duyệt

Đặt `GEMINI_API_KEY` trong tệp `.env` ở gốc dự án, mỗi dòng có dạng `TÊN=giá_trị`. Biến môi trường của tiến trình được ưu tiên, tiếp đến là `.env`, cuối cùng là khóa Windows DPAPI. Không đưa khóa vào Git, báo cáo hoặc gói tái lập. Để lưu bằng DPAPI, dùng lệnh sau.

```powershell
.\.venv\Scripts\python.exe -X utf8 setup_gemini_key.py
```

Chạy trên **SauceDemo Holdout** (cấu hình khóa `3,000` token × `2` lần lặp):

```powershell
.\.venv\Scripts\python.exe -X utf8 run_holdout_saucedemo.py --agent both --model gemini-3.5-flash-lite --dom-token-budget 3000 --repetitions 2 --headless
```

Chạy trên **AuraMart online** (xem [hướng dẫn đầy đủ](docs/huong-dan-kiem-thu-auramart-online.md)):

```powershell
# Trích xuất phiên từ Chrome đã đăng nhập vào .local/auramart-online/storage-state.json
.\.venv\Scripts\python.exe -X utf8 setup_auramart_session.py --from-chrome

# Chạy kiểm thử scripted (không tốn khóa Gemini)
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --storage-state .local/auramart-online/storage-state.json --agent scripted --scenario GH-06:none
```

## Cách đọc 5 kết luận Test Oracle

| Kết luận | Ý nghĩa |
|---|---|
| **`PASS`** | Thao tác đúng và thỏa mãn đầy đủ mọi điều kiện kiểm tra trước–sau. |
| **`ONR`** | *Operation No Response* — thao tác đúng, vùng kết quả quan sát được nhưng hiệu ứng bắt buộc không xảy ra sau thời hạn. |
| **`NLE`** | *Navigation Link Error* — thao tác đúng, trang đã dừng tải ổn định nhưng URL/đích đến sai so với kỳ vọng. |
| **`CRASH`** | Ghi nhận sự kiện sập trang (`page.crash`) hoặc màn hình lỗi nghiêm trọng làm gián đoạn chức năng. |
| **`INCONCLUSIVE`** | Chưa đủ căn cứ (thiếu bằng chứng do cắt DOM, hết giờ chờ khi trang chưa ổn định hoặc lỗi hạ tầng) — dừng an toàn để không đoán bừa `PASS` hay báo lỗi nhầm (`FP`). |

Chi tiết công thức `TP`, `FP`, `TN_PASS`, `U_clean`, `FN_TOTAL`, hai thước đo `FPR` và cách tách phát hiện lỗi khỏi phân loại đúng loại xem tại [quy tắc đánh giá](docs/quy-tac-danh-gia.md).

## Thành viên và trạng thái bàn giao

| Thành viên | Phụ trách chính | Xác nhận & Bàn giao |
|---|---|---|
| **Trần Văn Thịnh** | Kiến trúc, AI Agent, Runner, Tích hợp & Khóa cấu hình | Hoàn tất GĐ 1–4 ([cấu hình khóa](docs/cau-hinh-khoa-gd3.md), [tổng hợp GĐ 3–4](docs/thinh-gd3-gd4.md), 292/292 tests, PR #22). |
| **Nguyễn Quang Huy** | Playwright, Thu DOM hai tầng, Ánh xạ & Cắt tỉa 4 chế độ | Hoàn tất GĐ 1–4 ([báo cáo GĐ 3–4](docs/bao-cao-giai-doan-3-4-huy.md), [xác nhận DOM](docs/bao-cao-xac-nhan-dom-huy.md), [bảng ánh xạ](docs/bang-anh-xa-nghiem-thu.csv)). |
| **Chu Bách Trúc Mai** | Test Oracle, Điều kiện kiểm tra & Kiểm toán trace | Hoàn tất GĐ 1–4 ([xác nhận Oracle online](docs/bao-cao-xac-nhan-oracle-mai.md), [phiếu đối soát Oracle](docs/phieu-doi-soat-oracle-mai.md), PR #8 & #23). |
| **Nguyễn Thị Cẩm Vân** | Đối chứng A/B, Quy tắc `step9-v1` & Phân tích chỉ số | Hoàn tất tái lập Step 9 & đối soát bảng chỉ số ([biên bản](docs/bien-ban-nghiem-thu-giai-doan-1-2.md), [phiếu bước 9](docs/phieu-doi-soat-buoc-9.md), PR #27). |
| **Trang** | Ca kiểm thử, Biến thể lỗi & Holdout độc lập SauceDemo | Hoàn tất GĐ 1–4 ([phiếu xác minh 15 lỗi](docs/trang_xac_minh_giai_doan_2.md), [biên bản](docs/bien-ban-nghiem-thu-giai-doan-1-2.md), [phiếu bước 9](docs/phieu-doi-soat-buoc-9.md), PR #24–#26). |

## Giấy phép

Mã nguồn phân phối theo [MIT License](LICENSE). Khi sử dụng dữ liệu, hình ảnh hoặc dịch vụ bên ngoài, tuân thủ giấy phép và điều khoản tương ứng.
