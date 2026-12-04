# Báo cáo bước 8 — kiểm tra và hoàn thiện Oracle

Ngày làm việc: **04/12/2026**, múi giờ Việt Nam. Tên thư mục kết quả dùng giờ UTC để không trùng mã lượt.

**Trạng thái ngày 04/12/2026: ĐÃ HOÀN THÀNH phần kỹ thuật, kiểm tra Oracle, chạy đối chiếu và báo cáo bước 8 trong phạm vi kế hoạch.** Điều này không có nghĩa mọi lượt Gemini đều thành công hoặc đã có kết luận nghiên cứu tổng quát.

## Kết quả nghiệm thu

- Bộ kiểm thử cuối: **198/198 đạt**; xem `.local/step8-tests-final.log`.
- Đã có **94 dòng kết quả**: 14 lượt kiểm riêng Oracle, 24 lượt thao tác viết sẵn qua A/B và 56 lượt Gemini A/B. Con số này gồm ma trận gốc 84 lượt và 10 lượt bổ sung, không phải 94 ca khác nhau.
- **14/14 lượt kiểm riêng Oracle khớp đáp án**, gồm bản đúng, xóa không hiệu ứng, mất witness, màn hình nghiêm trọng, pageerror đơn lẻ, crash, sai dòng cuối và rỗng không hợp lệ. Các tình huống ẩn/xuất hiện/tải dở và rỗng hợp lệ được kiểm thêm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.
- Trong nhóm scripted của ma trận gốc, B khớp đáp án **12/12**, A **3/12**. Các lượt A còn lại chưa kết luận vì thiếu thông tin hoặc mốc; không phải các kết luận dứt khoát sai. Không dùng tỷ lệ này để khẳng định mọi website đều như vậy.
- Ma trận gốc đã lưu đủ 84 dòng trước khi phiên bị gián đoạn, nhưng bốn lượt cuối TK-03 có `TargetClosedError`. Đã chạy bổ sung riêng LAST_ROW_WRONG và EMPTY_RESULTS, mỗi biến thể có một lượt kiểm Oracle và bốn lượt Gemini (A/B, hai lần lặp). Các lượt bổ sung không còn lỗi đóng trang; lỗi API/timeout của Gemini vẫn giữ nguyên.
- Đã kiểm khớp mã thu/lọc/Oracle, ca, fixture, ứng dụng, mô hình, prompt và ngân sách giữa ba đợt. Mỗi đợt có `source.zip` khớp hash cấu hình. Chỉ sửa phần trình bày báo cáo để usage của scripted là không áp dụng; không thay dữ liệu hay verdict gốc.
- Đã rà **294 tệp văn bản** kết quả và các bản ZIP nguồn, không thấy các giá trị khóa, email hoặc mật khẩu thử đã biết. Đây là kiểm tra theo các bí mật đã biết, không phải cam kết phát hiện mọi loại dữ liệu riêng.

### Nơi xem kết quả

| Đợt | Nội dung | Báo cáo |
|---|---|---|
| Ma trận gốc | 84 lượt, đủ ba nhóm; giữ cả bốn lỗi đóng trang | [Báo cáo](../runs/step8/20261203T171610367744Z/report.md) · [HTML](../runs/step8/20261203T171610367744Z/summary.html) |
| Bổ sung sai dòng cuối | 1 lượt kiểm Oracle + 4 lượt Gemini | [Báo cáo](../runs/step8/20261204T014722943112Z/report.md) · [HTML](../runs/step8/20261204T014722943112Z/summary.html) |
| Bổ sung danh sách rỗng | 1 lượt kiểm Oracle + 4 lượt Gemini | [Báo cáo](../runs/step8/20261204T014940087172Z/report.md) · [HTML](../runs/step8/20261204T014940087172Z/summary.html) |

[Tệp kiểm tra hoàn thành và tính khớp cấu hình](../runs/step8/completion-20261204.json). Mỗi đợt có `results.json` gốc, CSV, ảnh đã che và log theo từng ca. Không ghi đè bốn lượt bị gián đoạn bằng kết quả chạy lại.

## Mục tiêu

Oracle là bộ đối chiếu kết quả với điều kiện ca. Bước này kiểm ba tình huống dễ nhầm: phần tử biến mất; trang sập khi chưa có DOM; danh sách chưa đủ nhưng đã bị chấm đúng. Mục tiêu là kết luận có căn cứ, không phải ép mọi lượt thành PASS.

## Quy trình đã thực hiện

### 8.1. Thống nhất cách chấm

Oracle chính nằm ở `src/webtest/runner/oracle_adapter.py`. Hàm nhận bằng chứng đã lọc, điều kiện ca, trạng thái thao tác và thời hạn; không gọi lại trang hoặc API để cứu kết luận.

Thứ tự chấm: crash được xác nhận → màn hình lỗi nghiêm trọng có chứng cứ và dấu hiệu khai báo → sai đích đã ổn định → các điều kiện thông thường. Thiếu bằng chứng cần thiết không được thành PASS. Lỗi API và lỗi Agent có lý do riêng.

Hàm `TestOracle.evaluate_conditions` cũ đã ủy quyền cùng bộ chấm để hai đường gọi không có hai quy tắc khác nhau. Hàm demo URL cũng đã bỏ cách suy HTTP 500 đơn lẻ là crash.

### 8.2. Biểu diễn đúng sự vắng mặt

Bằng chứng phân biệt `present` (có trong DOM) và `visible` (đang hiển thị). `is_absent` kiểm đã biến mất; `is_hidden` kiểm không hiển thị theo cách dùng trước đây, nên cần chọn đúng toán tử cho mục tiêu ca.

Ví dụ sau khi xóa Samsung:

```json
{
  "present": false,
  "visible": false,
  "source_id": "n-20",
  "source_observation_id": "obs-1",
  "proof": {
    "kind": "presence",
    "scope": "current_page:cart",
    "complete": true,
    "observation_id": "obs-1"
  }
}
```

`proof` là thông tin chứng minh đã quan sát đủ phạm vi, ở đúng snapshot. Không có bản ghi sau lọc không đồng nghĩa `present=false`. Nếu proof sai phạm vi hoặc cũ, Oracle trả chưa kết luận. `initial_present=true` cho GH-06 yêu cầu trạng thái đầu thực sự có Samsung; ca kỳ vọng phần tử xuất hiện không bị bắt phải có sẵn phần tử trước thao tác.

Bộ thu tạo witness theo quy tắc chung cho A/B, không nhận điều kiện riêng để hỏi thêm cho một nhánh. Bản ghi mới đi qua bộ lọc, che bí mật, đếm token và kiểm hash như các nút khác. B lọc theo điều kiện có thể giữ dấu hiệu lỗi nghiêm trọng đã khai báo; A vẫn chỉ lọc theo tác vụ.

### 8.3. Phân biệt crash và lỗi JavaScript

Theo dõi riêng `page.crash`, `pageerror`, lỗi console và HTTP. Mỗi ca có context/tab mới, tránh dùng tín hiệu của ca trước. Crash được ưu tiên kể cả không có DOM sau thao tác hoặc xảy ra trong lần chờ cuối.

Màn hình lỗi nghiêm trọng dùng witness `application_fatal` và marker đã khai báo trong ca. Không chỉ tìm từ “lỗi” bất kỳ trong body. Biến thể PAGEERROR_ONLY gây lỗi JavaScript nhưng thao tác xóa vẫn bình thường để kiểm Oracle không chấm CRASH sai.

### 8.4. Kiểm toàn bộ danh sách trong phạm vi đã chọn

Ca TK-03 lọc Thiết bị di động và kiểm mọi dòng của **trang kết quả hiện tại**. Đây chưa phải kiểm tất cả các trang của danh mục hoặc danh sách cuộn ảo.

Witness danh sách gồm giá trị từng dòng, `total`, `ids` duy nhất, phạm vi và dấu hiệu đã tải đủ. Oracle kiểm các số khớp nhau trước khi PASS. Thiếu dòng, tải dở hoặc ID trùng thì chưa kết luận.

Ca khai báo `min_count=1`: danh sách rỗng đã tải xong là sai. Ca cho phép rỗng phải ghi `min_count=0`. Kiểm thử cũng phân biệt khớp chính xác và chỉ chứa chuỗi. Biến thể LAST_ROW_WRONG đổi duy nhất tên danh mục hiển thị ở dòng cuối; không tuyên bố backend đã đổi phân loại sản phẩm.

### 8.5. Chờ trong cùng thời hạn

Runner giữ hạn 10 giây cho thao tác trên trang, 20 giây cho điều hướng phù hợp; quan sát, lọc và đếm dùng thời gian còn lại. Nếu hiệu ứng chưa tới nhưng còn hạn, runner quan sát tiếp, không gọi Agent bấm lại thao tác thay đổi dữ liệu.

Một trạng thái mới phải được quan sát lại với cùng nội dung sau khoảng ổn định. Thời gian API đếm token chạy chậm không được dùng thay bằng chứng quan sát lần hai. ONR vì hiệu ứng không xảy ra chỉ chốt khi hết hạn và còn đủ căn cứ.

Khi chỉ chờ kết quả, `observe_evidence` thu cùng nội dung DOM bằng JSON, không dựng lại bản đồ ElementHandle (tham chiếu thao tác riêng của Playwright). Cách này giảm các lượt trao đổi không cần thiết và tránh việc thu nhiều handle làm vượt hạn cuối. Kiểm thử xác nhận nội dung và proof trùng với cách thu thông thường; trước thao tác mới vẫn cần snapshot có map thao tác.

### 8.6. Kiểm thử trước khi sửa

Đã thêm kiểm thử gây thất bại trước sửa cho các lỗi chính: mất proof khi serialize, vắng không nguồn, sai phạm vi trước/sau, thiếu dòng cuối, danh sách rỗng, crash ưu tiên, HTTP 500, hiệu ứng đến trễ, crash cuối hạn, API đếm làm giả thời gian ổn định và lỗi hậu kiểm.

Kiểm thử trình duyệt ngoại tuyến dùng Chromium thật, HTML được phục vụ bằng route cục bộ. Tải dở, phần tử ẩn/xuất hiện và danh sách không đầy đủ được kiểm tại đây; không cần tiêu tốn Gemini để kiểm các quy tắc xác định. Kiểm thời hạn dùng đồng hồ mô phỏng nên không phải ngủ thật hàng phút.

### 8.7. Chạy AuraMart và hậu kiểm

Giữ ba ca DN-01, GH-02, TT-03 làm hồi quy. Bổ sung GH-06 xóa Samsung, giữ iPhone; TK-03 lọc danh mục và kiểm cả danh sách.

Ma trận có 12 ca–biến thể: năm bản đúng; xóa không có hiệu ứng; bỏ witness; màn lỗi nghiêm trọng; JavaScript lỗi đơn lẻ; crash thật; sai danh mục dòng cuối; kết quả rỗng. Chia ba nhóm riêng:

1. `verification`: thao tác viết sẵn, Oracle nhận DOM thu đầy đủ trong giới hạn byte, không dùng LLM. Đây là kiểm riêng logic và căn cứ Oracle.
2. `scripted`: cùng thao tác qua bộ lọc A/B. Kết quả cho biết thiếu thông tin do lọc ảnh hưởng thế nào.
3. `llm`: Gemini A/B, hai lần lặp với thứ tự đảo. Đây là kết quả cả hệ thống, có thể gặp API lỗi hoặc Agent chưa tới được mốc.

Sau khi ghi verdict gốc mới dùng API giỏ, DOM trực tiếp, ảnh và sự kiện để hậu kiểm. Lỗi hậu kiểm không thay đổi verdict đã lưu; nó chỉ làm trạng thái nhãn chưa xác minh. Người thực hiện là Codex, không ghi Huy/Mai/Trang đã xác nhận khi họ chưa xác nhận.

`FILTERED` cố ý bỏ witness trước khi đếm/gửi: ứng dụng vẫn đúng nhưng đáp án Oracle phải là INCONCLUSIVE. Đây là thử thiếu bằng chứng, không phải tiêm lỗi vào ứng dụng.

### 8.8. Ghi báo cáo và bảo toàn kết quả

Mỗi lượt lưu cấu hình, hash phiên bản, verdict gốc, nguồn hậu kiểm, trạng thái tiêm lỗi, log, ảnh đã che và số liệu tài nguyên. `source.zip` giữ mã đúng thời điểm chạy để việc sửa tệp sau này không làm mất phiên bản dùng trong lượt đó.

Các lượt khởi động lỗi, chạy riêng và dừng để sửa được giữ thư mục riêng. Không trộn chúng vào ma trận cố định cuối, không xóa hoặc đổi thành PASS. Prompt mới là `step8-v1`, hợp đồng proof là `step8-proof-v1`; kết quả bước 7 vẫn thuộc phiên bản trước.

## Công nghệ

- **Python + unittest:** điều phối, ca JSON, kiểm thử và tính báo cáo.
- **Playwright + Chromium:** thao tác, snapshot, sự kiện và ảnh đã che; ca lưu xong được đóng tab.
- **Google GenAI SDK:** Agent và bộ đếm Gemini cho lượt LLM; khóa tiếp tục đọc từ Windows DPAPI cục bộ.
- **JSON/JSONL, CSV, Markdown, HTML:** cấu hình, log và báo cáo.
- **SHA-256 và ZIP:** kiểm dữ liệu đếm/gửi, nhận diện và lưu phiên bản nguồn.

## Phần việc liên quan đến các thành viên

| Phần | Thành viên phụ trách trong dự án | Công việc đã thực hiện trong phiên này |
|---|---|---|
| Thu và lọc DOM | Huy | Witness vắng mặt/ẩn, danh sách đầy đủ, giữ proof trong ngân sách |
| Oracle | Mai | Quy tắc chấm, crash ưu tiên, nguồn bằng chứng, nhiều điều kiện |
| Runner và Agent | Thịnh | Chờ hiệu ứng, thời hạn, prompt mới, tích hợp và giữ verdict gốc |
| Ca và biến thể | Trang | GH-06/TK-03, tiêm lỗi có xác nhận, hậu kiểm trạng thái |
| Đối chiếu và báo cáo | Vân | Tách ba nhóm chạy, mẫu số, lỗi API và kết quả chưa kết luận |

Codex đã thực hiện các phần tích hợp/kiểm tra trên thay cho nhóm trong phiên này. Bảng không có nghĩa các thành viên đã tự rà hoặc ký xác nhận.

## Bảng quy tắc và đáp án đối chiếu

| Tình huống | Kết luận khi đủ căn cứ | Lý do |
|---|---|---|
| Bản đúng DN-01/GH-02/TT-03/GH-06/TK-03 | PASS | Đúng thao tác, đúng trạng thái và đủ bằng chứng |
| Xóa Samsung nhưng Samsung vẫn còn | ONR sau hạn | Hiệu ứng xóa không xảy ra trong cửa sổ đã cho |
| Samsung bị xóa thật, witness bị bộ lọc bỏ | INCONCLUSIVE | Không dùng trạng thái thật ngoài DOM lọc để cứu kết luận |
| Samsung bị ẩn bằng CSS nhưng ca yêu cầu xóa khỏi DOM | ONR sau hạn | Không hiển thị khác với đã biến mất |
| Phần tử kỳ vọng xuất hiện sau thao tác | PASS khi đủ chứng cứ | Không bắt nó phải tồn tại trước thao tác nếu ca không khai báo |
| Renderer sập, không lấy được DOM sau | CRASH | Có sự kiện trang sập của đúng ca |
| Màn hình nghiêm trọng đã khai báo | CRASH | Có witness và marker phù hợp, được ưu tiên trước thiếu DOM |
| pageerror hoặc HTTP500 đơn lẻ | Không tự thành CRASH | Ghi tín hiệu riêng; vẫn chấm bằng điều kiện ca |
| Dòng cuối danh sách sai | ONR sau hạn | Kiểm mọi dòng đã được quan sát đủ, không chỉ dòng đầu |
| Danh sách rỗng đã tải xong, min_count=1 | ONR sau hạn | Không đạt yêu cầu có ít nhất một kết quả |
| Danh sách rỗng đã tải xong, min_count=0 | PASS | Ca đã cho phép rỗng |
| Danh sách tải dở, bị lọc thiếu hoặc ID trùng | INCONCLUSIVE | Chưa chứng minh được toàn bộ phạm vi |
| Bằng chứng thuộc snapshot hoặc phạm vi khác | INCONCLUSIVE | Không đủ nguồn để gán cho điều kiện đang chấm |

Bảng này là quy tắc kiểm thử, không tự gán nhãn cho một lượt chưa xác minh được trạng thái thực tế.

## Cây tệp liên quan

```text
llm-web-testing-dom-pruning/
├── run_step8.py                          # Ma trận ba nhóm và hậu kiểm giữ nguyên verdict
├── report_step8.py                       # Tổng hợp, CSV, Markdown và HTML
├── run_agent.py                          # Khai báo hai ca mới, thao tác viết sẵn
├── test_oracle.py                        # Đường gọi cũ dùng chung Oracle; sửa HTTP500/crash
├── contracts/
│   ├── agent-observation.schema.json     # List, visible và proof có nguồn
│   └── test-case.schema.json             # is_absent/is_present, initial_present, min_count, scope
├── datasets/cases/
│   ├── gh-06-auramart.json               # Xóa Samsung, giữ iPhone và kiểm UI
│   └── tk-03-auramart.json               # Lọc mobile, kiểm toàn bộ trang kết quả
├── demo/step8_auramart.py                 # Reset và tiêm lỗi cục bộ có xác nhận
├── src/webtest/
│   ├── browser/snapshot.py               # Thu witness và danh sách, cách thu JSON nhanh
│   ├── browser/session.py                # Ổn định, sự kiện và observe_evidence
│   ├── pruning/adapter.py                # Giữ proof/list trong trần và xử lý fatal marker
│   ├── agent/llm.py                      # Prompt step8-v1, trường công khai và hash
│   └── runner/
│       ├── loop.py                      # Chờ hiệu ứng không bấm lại, giữ hạn và crash ưu tiên
│       └── oracle_adapter.py            # Quy tắc chấm và lý do từng điều kiện
├── tests/
│   ├── test_step8_oracle.py              # Bảng đáp án Oracle và phạm vi bằng chứng
│   ├── test_step8_browser.py             # Thu chứng cứ với Chromium ngoại tuyến
│   ├── test_step8_contracts.py           # Lọc → đếm → prompt giữ nguyên proof/list
│   ├── test_step8_runner.py              # Hiệu ứng đến trễ, deadline, transient và crash
│   ├── test_step8_fast_snapshot.py       # JSON nhanh khớp cách thu có handle
│   ├── test_step8_fixtures.py            # Ranh giới yêu cầu và payload tiêm lỗi
│   ├── test_step8_report.py              # Hậu kiểm lỗi không thay verdict; mẫu số đúng
│   ├── test_oracle_snapshots.py          # Hồi quy đường gọi cũ cùng quy tắc
│   └── test_step6_loop.py                # Đồng hồ giả hỗ trợ chờ, giữ hồi quy cũ
└── runs/step8/<mã-lượt>/
    ├── configuration.json               # Cấu hình và hash nguồn/ứng dụng/phiên bản
    ├── source.zip                       # Nguồn của đúng lượt chạy
    ├── verification/                    # Kết quả Oracle qua thao tác viết sẵn
    ├── scripted/                        # Kết quả A/B không có Gemini chọn thao tác
    ├── llm/                             # Kết quả Gemini A/B có lặp
    ├── results.json                     # Mọi lượt, verdict và hậu kiểm riêng
    ├── results.csv                      # Bảng dễ phân tích
    ├── analysis.json                    # Chỉ số theo nhóm và tài nguyên
    ├── report.md                        # Báo cáo từng lượt tự sinh
    └── summary.html                     # Trang tổng hợp cuối
```

## Giới hạn cần hiểu

Các adapter thu giỏ/catalog hiện dành cho AuraMart và phạm vi trang hiện tại; không tự suy ra mọi sản phẩm hoặc mọi website. Nếu mốc mất trong khi đang thăm dò, hệ thống có thể dừng chưa kết luận hoặc từ chối lệnh thiếu handle; không tự coi thành PASS. Xác nhận độc lập của thành viên vẫn cần trước kết luận nghiên cứu chính. Usage thiếu khi API lỗi được giữ là chưa biết, chưa quy đổi thành tiền.

## Cách chạy lại

Cần AuraMart cục bộ đã sẵn sàng ở cổng 3338, fixture/tài khoản thử trong `.local/auramart-step6` và môi trường `.venv` đã cài các yêu cầu của dự án. Khóa Gemini đọc từ DPAPI hoặc biến môi trường có sẵn; không đặt khóa trực tiếp vào lệnh dưới đây.

```powershell
# Toàn bộ ba nhóm, mở trình duyệt; sau cùng giữ trang kết quả.
.\.venv\Scripts\python.exe run_step8.py

# Kiểm riêng xóa không có hiệu ứng, không gọi mô hình.
.\.venv\Scripts\python.exe run_step8.py --agent scripted --scenario GH-06:DELETE_NO_EFFECT --headless

# Chỉ tạo lại báo cáo từ log đã lưu, không gọi API.
.\.venv\Scripts\python.exe report_step8.py runs/step8/<ma-luot>
```

Mỗi lần chạy tạo thư mục mới, không ghi đè lượt trước. Cập nhật bàn giao: log/ảnh trong bộ `runs/` đã được đưa lên GitHub qua PR #9; `.local/`, tài khoản và phiên đăng nhập vẫn được giữ riêng.
