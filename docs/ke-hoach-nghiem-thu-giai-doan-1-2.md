# Kế hoạch bước 10 — nghiệm thu và bàn giao giai đoạn 1–2

**Ngày lập:** 04/12/2026. **Trạng thái:** đã lập kế hoạch, chưa thực hiện nghiệm thu.

**Mục tiêu:** Thịnh có đủ mã nguồn, đầu vào cố định, hướng dẫn chạy, kết quả tái lập và xác nhận của người phụ trách để ký nhận giai đoạn 1–2, quyết định đầu vào chuyển sang giai đoạn 3.

**Cách thực hiện:** tận dụng mô-đun và báo cáo bước 7–9; bổ sung hồ sơ bàn giao và kiểm tra khả năng chạy lại. Tách việc tính lại từ log đã lưu, chạy mô-đun không LLM và chạy kiểm tra LLM thật; mỗi loại có tiêu chí đạt riêng.

**Công nghệ:** Python, unittest, JSON Schema, Playwright/Chromium, Gemini; AuraMart cục bộ với dữ liệu thử. Dùng mã sẵn có, chỉ sửa khi một kiểm tra nghiệm thu chỉ ra thiếu sót cụ thể.

**Nguồn đối chiếu:** ảnh bước 10 người dùng cung cấp; mục “Bước 10 — Tổ chức buổi nghiệm thu mô-đun” trong `D:/Bao_112026/Ke hoach giai doan 1 va 2 - Tran Van Thinh.docx`; mẫu quy trình của Vân trong Downloads; [đặc tả giai đoạn 1](giai-doan-1.md), [báo cáo bước 9](bao-cao-doi-soat-va-chi-so.md) và [quy tắc step9-v1](quy-tac-danh-gia.md). Nội dung tài liệu được dùng làm yêu cầu đối chiếu; các ô ký và phân công trong tài liệu không phải xác nhận đã xảy ra.

## 1. Hiện trạng và giới hạn phạm vi

| Đã có, kiểm tra khi lập kế hoạch | Còn phải hoàn thành để ký nhận |
|---|---|
| Bước 7–9 có mã, dữ liệu và báo cáo riêng | Khóa đúng toàn bộ mã đang dùng, gồm tệp chưa commit |
| Log cuối bước 9 ghi 239 kiểm thử đạt | Chạy kiểm thử lại trên chính bản bàn giao; số 239 là mốc cũ |
| Phân tích `runs/evaluation/20261204T024537025007Z`: 130 bản ghi, manifest COMPLETE, 147 tệp đầu vào | Tái lập bảng chỉ số từ gói bàn giao tại thư mục sạch |
| Báo cáo bước 9 ghi 58 cặp A/B, 42 cặp cùng nhãn đủ đối chiếu | Kiểm lại tập cặp, mẫu số và lý do các cặp còn lại chưa đủ điều kiện |
| Phiếu Trang và phiếu đối soát bước 9 đã có | Các phiếu vẫn chờ xác nhận thật của thành viên |
| `review-needed.json` có 19 mục; có nhãn tự động quan sát/tham chiếu | Trang xác minh nhãn trong phạm vi bàn giao; nhãn tự động không tự thành nhãn thủ công |
| Có runtime AuraMart tại `.local/auramart-step6/app` | Đóng gói đúng bản runtime, cách dựng dữ liệu và tạo phiên mới |

Cập nhật sau lập kế hoạch: bộ `runs/` đã được theo dõi trên GitHub qua PR #9; các lượt mới vẫn bị bỏ qua cho đến khi chủ động bổ sung. `.local/` vẫn được giữ riêng. Manifest lịch sử ghi thêm một tài liệu ở Downloads; cần phân biệt việc tái lập các bảng từ nguồn đã bàn giao với việc kiểm đủ mọi tài liệu gốc trong manifest.

Nghiệm thu ở đây chốt đặc tả, mô-đun chạy riêng, demo reset được, bộ ca có nhãn và hướng dẫn bàn giao. Kết quả LLM có thể biến động; nghiệm thu không yêu cầu mọi lượt A/B đều PASS, cũng không đòi chứng minh B thắng A trước khi sang giai đoạn 3.

## 2. Ràng buộc xuyên suốt

- Giữ nguyên log, verdict và lịch chạy cũ. Mỗi lần chạy lại có mã mới và liên kết lượt gốc khi có; không chọn lượt đẹp để thay.
- A/B dùng cùng ca, fixture, phiên bản mã/app/model/prompt, cách tuần tự hóa, bộ đếm, trần DOM và chính sách chạy; chỉ khác cách chọn DOM. Nhãn chuẩn và mã biến thể nằm ngoài đầu vào Agent/Oracle.
- Dùng tên cột **“Kết quả hệ thống / Oracle”**. Tách nhãn ứng dụng, đáp án Oracle, nhãn dự kiến và nguồn xác minh.
- `INCONCLUSIVE` trên bản chuẩn là `U_clean`, không tự là FP/TN. Lỗi thật đã xác minh nhưng không phát hiện vẫn nằm trong phần bỏ sót đầu-cuối. Phát hiện có lỗi và gọi đúng loại là hai phép đo.
- Mọi tỷ lệ có tử/mẫu; mẫu số không có là N/A. Token DOM, byte DOM và usage API là các trường riêng.
- Ba lần chạy mỗi ca trong mẫu Vân là **đề xuất thử ban đầu**. Dữ liệu cũ bước 7–8 giữ số lần lặp thật; số lần lặp cho thực nghiệm chính được chốt riêng trước đợt mới.
- Giữ nhãn **dữ liệu giả lập** trên các bảng minh họa của Vân; ghi rõ các lỗi ứng dụng được harness chủ động mô phỏng.
- Bản bàn giao dùng dữ liệu thử; không chứa key, mật khẩu, cookie/session, thư mục môi trường ảo hoặc khóa giải mã trace. Trace riêng tư chỉ bàn giao theo cách truy cập đã thống nhất, có ghi giới hạn đoạn bị bỏ.
- Chạy trình diễn bằng giao diện Chromium, giữ trang kết quả liên quan mở. Ghi rõ kiểm tra nào chạy dòng lệnh, kiểm tra nào quan sát trực tiếp. Không tự commit/push hoặc gửi tài liệu cho thành viên.

## 3. Danh mục đầu ra cần tạo khi thực hiện

| Tệp/thư mục dự kiến | Trách nhiệm |
|---|---|
| `docs/huong-dan-chay-lai-gd1-gd2.md` | Cài đặt, dựng AuraMart thử, tạo tài khoản/phiên mới, reset, lệnh chạy và cách đọc đầu ra |
| `docs/danh-muc-ban-giao-gd1-gd2.csv` | Hạng mục, người phụ trách, đường dẫn, phiên bản/hash, đầu vào, lệnh, bằng chứng và trạng thái |
| `docs/bang-anh-xa-nghiem-thu.csv` | Ca–bước–target logic–selector/resolver–scope–trường bằng chứng–fixture–biến thể–phiên bản app |
| `docs/mau-ket-qua-nghiem-thu.csv` | Mẫu bảng đã hiệu đính cho Vân; tên cột thống nhất với dữ liệu bước 9 |
| `docs/bien-ban-nghiem-thu-gd1-gd2.md` | Kết quả thực tế, người chạy lại, người xác nhận, tồn đọng và quyết định ký nhận |
| `docs/bao-cao-buoc-10.md` | Tóm tắt phần hoàn thành, kiểm tra đã chạy, giới hạn và đường dẫn bộ bàn giao cuối |
| `.local/handover-gd1-gd2/<ma-ban>/` | Gói cục bộ: mã hai dự án, dependency lock, ca, fixture, cấu hình, dữ liệu tham chiếu, SHA256 và hướng dẫn |
| `runs/acceptance/<ma-dot>/` | Cấu hình, danh sách lịch chạy, mã lượt, log, ảnh, bảng tái lập và kết quả nghiệm thu mới |

Các đường dẫn trên là **đầu ra dự kiến**, chưa được tạo bởi việc lập kế hoạch. Sửa README và cập nhật `docs/thinh_gd_1+2.md` theo kết quả thực tế. Tái dùng phiếu Trang và phiếu đối soát bước 9, tránh tạo thêm bộ phiếu trùng nội dung.

## 10.1. Khóa phạm vi, mã và cấu hình bàn giao

**Phụ trách:** Thịnh; Huy/Mai/Vân đối chiếu phần mình.

- [ ] Kiểm kê trạng thái Git và lập danh sách tệp thực sự dùng. Ghi commit nền cùng SHA256 của mọi tệp thay đổi/chưa được Git theo dõi; một commit nền không đại diện cho toàn bộ checkout hiện tại.
- [ ] Chọn bản mã nghiệm thu có mã phiên bản riêng. Tách bản chạy dữ liệu lịch sử khỏi bản nghiệm thu mới; không gọi checkout hiện tại là đúng phiên bản cũ nếu chưa khớp hash.
- [ ] Khóa bản AuraMart thực chạy từ `.local/auramart-step6/app`; đối chiếu `app_source_sha256` của dữ liệu tham chiếu. Không tự thay bằng bản `web_demo` đang tiếp tục phát triển.
- [ ] Ghi phiên bản Python, Playwright, Chromium, google-genai, Node, package lock và cách dựng DB thử; lưu danh sách dependency thực tế để không chỉ dựa khoảng phiên bản trong requirements.
- [ ] Ghi cấu hình chung A/B. Mốc cấu hình bước 8 hiện có: `gemini-3.5-flash-lite`, DOM 6000 token, 100000 byte, tối đa 8 lần sinh lệnh/ca, 15 quyết định/ca, 100 giây/ca. Kiểm lại từ configuration nguồn trước khi sử dụng; ghi `prompt_version` thực tế, không đoán.
- [ ] Đánh dấu đầy đủ/đang thiếu cho các bàn giao giai đoạn 1: đặc tả v0, hợp đồng, ba ca minh họa, thử nút trùng nhãn, quy tắc chờ, tài liệu đối chứng/chỉ số và danh mục ca của Trang.

**Đạt khi:** từ một dòng danh mục có thể xác định đúng mã, app, ca, fixture, cấu hình và người phụ trách. Mục thiếu phải được ghi ra trước buổi chạy.

## 10.2. Đóng gói đầu vào và viết hướng dẫn từ môi trường sạch

**Phụ trách:** Thịnh + Huy.

- [ ] Đóng gói mã nghiên cứu, mã AuraMart thử, schema, ca JSON, fixture/hook, bộ ánh xạ và dependency lock. Chỉ lấy tệp cho phép; không sao chép nguyên `.local/`.
- [ ] Bảng ánh xạ phải bao phủ cả đích thao tác và bằng chứng cần đọc. Tách bảng demo `store.html` trong `target_mapper.py` khỏi resolver AuraMart trong `browser/snapshot.py` và fixture; thử đúng vùng và đúng sản phẩm trên phiên bản app đã khóa.
- [ ] Gói đủ dữ liệu cho `run_step9.SOURCES`: bước 7 `20261203T154248960740Z`, tham chiếu `20261203T154940843772Z`, bước 8 `20261203T171610367744Z` và hai đợt bổ sung `20261204T014722943112Z`, `20261204T014940087172Z`. Lấy các tệp thật sự được đọc cùng snapshot/ảnh cần đối soát, không chỉ lấy HTML tổng hợp.
- [ ] Với tài liệu Vân trong Downloads: lưu bản nguồn có hash trong phần tài liệu bàn giao cục bộ và chỉ rõ quan hệ với `step9-v1`. Bỏ phụ thuộc đường dẫn cá nhân trong hướng dẫn/mã phân tích bàn giao nếu cần; giữ manifest lịch sử nguyên trạng.
- [ ] Viết quy trình tạo DB/tài khoản/phiên mới bằng dữ liệu thử, đặt vào đúng runtime mà runner dùng. Script `setup_research_account.py` đang xuất ra TEMP trong khi runner bước 7–8 đọc `.local/auramart-step6`; hướng dẫn phải nối đúng hai chỗ này, không bàn giao session cũ.
- [ ] Kiểm tra các đường dẫn/port đang cố định trong runner. Bản tái lập phải dựng đúng cấu trúc tương đối và origin đã cấu hình; nếu sửa để nhận tham số thì ghi phiên bản mới và kiểm hồi quy trước khi khóa.
- [ ] Tạo danh mục SHA256 của gói; kiểm tra lại sau giải nén. Ghi rõ tệp bằng chứng riêng tư không kèm và lý do. Bản dữ liệu đã che có nội dung thay đổi phải có manifest mới liên kết nguồn cũ.

**Đạt khi:** một thư mục giải nén mới có đủ đầu vào và hướng dẫn dựng môi trường, không phải mò lại Downloads, TEMP, checkout hay tài khoản của người tạo.

## 10.3. Hoàn tất nhãn độc lập và mẫu bảng kết quả

**Phụ trách:** Trang xác minh; Mai đối chiếu Oracle; Vân chốt bảng; Thịnh điều phối.

- [ ] Lập inventory có mã ca duy nhất. Tài liệu/fixture hiện nhắc 25 ca, file Word GD2 của Trang mang tên 22 ca; đếm nội dung thực tế, chỉ rõ ca thêm/bớt/đổi mã. Thống nhất bộ bàn giao thay vì gọi số attempt là số ca.
- [ ] Trang kiểm chuỗi chuẩn → lỗi → chuẩn sau reset cho từng biến thể thuộc bộ bàn giao, gồm danh mục khoảng 15 biến thể và các ca chậm. Ghi phiên bản, điều kiện kích hoạt, trạng thái đầu, thao tác, quan sát, ảnh/log, nhãn, ngày và người xác minh.
- [ ] Rà 19 mục cần xem lại của bước 9 và các nhãn AUTO_REFERENCE. Xác nhận lịch sử chỉ khi bằng chứng đúng lượt/phiên bản đủ; chạy mới chỉ xác minh lượt mới, không tự hồi tố nhãn cũ.
- [ ] Giữ UNVERIFIED/DISPUTED khi chưa đủ nguồn. Nếu chỉ bàn giao một tập con đã xác minh, liệt kê tập con và để nghiệm thu bộ ca đầy đủ ở trạng thái chưa hoàn tất.
- [ ] Hiệu đính mẫu Vân: `run_id/attempt_id`, `case_id`, `variant`, `stage/cohort`, A/B, lần lặp, phiên bản cấu hình, nhãn thực tế + nguồn/trạng thái, **Kết quả hệ thống / Oracle**, nguyên nhân chưa kết luận/lỗi vận hành, phân loại, token DOM, usage API, thời gian, bằng chứng và `rerun_of`.
- [ ] Vân/Mai đối chiếu quy tắc step9-v1: U_clean, FN đầu-cuối, gọi sai loại, hai mẫu số FPR, coverage và N/A. Ví dụ tính tay và bảng giả lập giữ riêng khỏi bảng log thật.

**Đạt khi:** từng nhãn được dùng làm chuẩn truy về xác minh độc lập; mẫu bảng phản ánh đúng verdict, nguồn nhãn và lý do thiếu. Thành viên tự xác nhận phần đã xem; công cụ không điền chữ ký thay.

## 10.4. Chạy nghiệm thu từng mô-đun trên bản đã khóa

**Phụ trách:** mỗi người chạy phần mình; Thịnh ghi biên bản. Thời lượng dự kiến 90–120 phút sau chuẩn bị, không tính thời gian xử lý lỗi.

| Phần | Người trình diễn | Tình huống và tiêu chí đạt |
|---|---|---|
| Demo/reset | Thịnh + Trang | Chuẩn → lỗi → chuẩn; trạng thái đầu giống nhau, hook bật/tắt đúng; lưu dấu vết ba lượt |
| Thu DOM/ánh xạ | Huy | Hai nút cùng nhãn ở hai vùng; chọn đúng đích; observation cũ hoặc đích mơ hồ bị từ chối |
| Bộ lọc/token | Huy | Bốn chế độ `full`, `tag_filter`, `task_only`, `task_condition` trên cùng snapshot; chỉ ra nút giữ/lý do và witness; hai nhánh chính trong cùng trần |
| Agent/runner | Thịnh | JSON đúng, JSON sai, fill thiếu value, mã snapshot cũ, phản hồi sai liên tiếp; chỉ lệnh hợp lệ được thực thi và dừng đúng trần |
| Oracle | Mai | PASS, ONR, NLE, CRASH; mất witness → INCONCLUSIVE; điều hướng chưa ổn định, pageerror đơn lẻ, list thiếu/sai dòng cuối; có lý do và tham chiếu |
| Nhãn/fixture | Trang | Ca và biến thể khớp inventory; phân biệt nhãn dự kiến với lỗi thực sự kích hoạt |
| Phân tích | Vân | Tính lại chỉ số từ log thật và kiểm tay nhóm nhỏ; khớp số đếm, tử/mẫu, tập cặp và coverage |

- [ ] Chạy bộ kiểm thử bằng lệnh hiện có:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- [ ] Lưu log và mã thoát trên bản bàn giao. Nhóm test đã có: `test_target_mapper.py`, `test_pruner.py`, `test_step6_*.py`, `test_step7_*.py`, `test_step8_*.py`, `test_step9_*.py`. Các test trình duyệt chạy nền phải được ghi rõ; bổ sung trình diễn giao diện riêng cho các tình huống chính.
- [ ] Dùng `run_step8.py --agent scripted` để chạy nhóm kiểm Oracle/thao tác viết sẵn không LLM. Bổ sung NLE qua DN-01/L-09 của `run_agent.py`, vì danh sách scenario bước 8 không bao gồm lỗi NLE này. Ghi đúng tập được kiểm, không nhận nhóm scripted là LLM.
- [ ] Với bốn chế độ, phân biệt số token regex ước lượng của bộ lọc cũ và phép đếm Gemini trên chuỗi DOM cuối được cấp. Chế độ full vượt trần được ghi riêng, không âm thầm lọc lại rồi vẫn gọi full. `count_tokens` là lời gọi dịch vụ dù không sinh lệnh.
- [ ] Trình diễn LLM tối thiểu: GH-02 bản chuẩn và L-01, mỗi bản một cặp A/B với cùng cấu hình — bốn attempt mới. Lưu phản hồi API hợp lệ đã che, cấu hình và usage; kết quả không được dùng như nghiên cứu thống kê.
- [ ] Nếu API không sẵn sàng, giữ bằng chứng phản hồi thật lịch sử đúng phiên bản và ghi mục chạy mới chưa đạt/chưa kiểm; không đổi scripted thành bằng chứng LLM. Muốn ký đủ mục “chạy LLM mới” phải kiểm lại chính mục đó.

**Đạt khi:** từng phần có kết quả thực tế, mã phiên bản, mã lượt và bằng chứng. A/B có thể trả INCONCLUSIVE đúng quy tắc; trạng thái này không biến thành PASS của ứng dụng. Một mô-đun xử lý đúng ca thiếu bằng chứng vẫn có thể đạt bài kiểm Oracle.

## 10.5. Một người khác tái lập và đối chiếu chỉ số

**Phụ trách đề xuất:** Vân chạy phân tích; Huy hoặc Mai chạy mô-đun từ hướng dẫn Thịnh. Ghi người thực tế, không điền trước là đã thực hiện.

- [ ] Giải nén gói sang thư mục mới, dựng môi trường/phiên từ hướng dẫn; không dùng venv, session hay đường dẫn Downloads của người tạo.
- [ ] Chạy tính lại từ dữ liệu lịch sử bằng lệnh hiện có, thư mục đầu ra phải chưa tồn tại:

```powershell
.\.venv\Scripts\python.exe run_step9.py --output runs/acceptance/<ma-dot>/evaluation-replay
```

- [ ] Đối chiếu 130 attempt, 58 cặp và 42 cặp đủ nhãn, lịch chạy, nhãn, số đếm TP/FP/FN/TN/U, tử/mẫu các tỷ lệ và lý do N/A với mốc tham chiếu. So theo khóa và giá trị, không đòi tệp HTML/manifest giống từng byte vì thời điểm và đường dẫn có thể đổi.
- [ ] Kiểm hash nguồn gốc vẫn nguyên. Nếu đã sửa quy tắc hoặc bổ sung nhãn con người, xuất phân tích phiên bản mới và giải thích chênh lệch; vẫn tái lập được bảng step9-v1 cũ bằng mã/nhãn cũ.
- [ ] Vân tính tay một nhóm có nguồn dòng log thật; ví dụ giả lập chỉ kiểm công thức. Không trộn verification/scripted/LLM hoặc ma trận gốc/bổ sung khi so.
- [ ] Người nhận chạy reset và ít nhất một tình huống chuẩn/lỗi/thiếu bằng chứng từ gói. Nếu buộc phải hỏi người tạo một bước chưa ghi, bổ sung hướng dẫn và kiểm lại bước đó.

**Đạt khi:** người khác tạo lại được bảng chỉ số và chạy được mô-đun từ gói bàn giao. Số đếm phân tích là phần tái lập xác định; verdict LLM chạy mới được đánh giá theo quy tắc, không bắt giống từng lần lịch sử.

## 10.6. Lập biên bản và quyết định chuyển giai đoạn

**Phụ trách:** Thịnh tổng hợp; từng thành viên xác nhận phạm vi của mình.

- [ ] Mỗi dòng biên bản có: hạng mục, phiên bản/hash, đầu vào, lệnh, kỳ vọng, kết quả thực tế, mã lượt/nơi lưu bằng chứng, người chạy lại, người xác nhận, trạng thái và người xử lý tồn đọng.
- [ ] Dùng ba trạng thái: **Đạt / Chưa đạt / Chưa kiểm**. Mục chưa đạt có người phụ trách, việc sửa và tiêu chí kiểm lại; ghi hạn thực tế sau khi nhóm thống nhất.
- [ ] Chặn ký hoàn tất khi thiếu mã/đầu vào tái lập, gói không khớp hash, reset không ổn định, bảng chỉ số không tái lập, nhãn chuẩn thiếu xác minh hoặc một yêu cầu mô-đun bắt buộc còn chưa đạt.
- [ ] Có thể ký nhận riêng mục đạt. Nếu chấp nhận chuyển tiếp với tồn đọng không chặn, ghi rõ phạm vi và lý do; không ghi giai đoạn 1–2 hoàn tất đầy đủ khi thiếu bộ ca có nhãn hoặc xác nhận bắt buộc.
- [ ] Thịnh ký nhận sau khi có xác nhận thật; hoàn thiện báo cáo bước 10, cập nhật nhật ký chính và README, giữ báo cáo cục bộ đang mở để xem.

**Bộ đầu vào giai đoạn 3:** đặc tả/hợp đồng đã thống nhất; các mô-đun chạy riêng; demo/fixture reset được; bộ ca và biến thể có nhãn; cấu hình đo; log/bằng chứng; hướng dẫn chạy lại; biên bản có phiên bản và danh sách tồn đọng.

## 4. Thứ tự triển khai và điều kiện hoàn tất

1. **Buổi chuẩn bị:** làm 10.1–10.2, phát hiện thiếu đầu vào sớm; hoàn thiện 10.3 với người phụ trách. Phần xác minh thủ công có thể cần nhiều buổi theo số ca, không hứa hoàn tất trong thời lượng trình diễn.
2. **Buổi nghiệm thu:** làm 10.4–10.5 trên bản khóa; nếu phải sửa mã thì khóa bản mới, kiểm lại các mục bị ảnh hưởng và ghi lịch sử.
3. **Buổi chốt:** làm 10.6 sau khi các điều kiện chặn đã được xử lý; giữ nguyên bằng chứng và phiếu chưa xác nhận cho đến lúc có người thật xác nhận.

- [ ] Hồ sơ giai đoạn 1 đủ đặc tả, hợp đồng, ba ca mẫu và xác nhận bàn giao.
- [ ] Mô-đun giai đoạn 2 chạy lại đạt các tiêu chí đã định; reset và tách bằng chứng đúng.
- [ ] Bộ ca/biến thể bàn giao có nhãn độc lập theo inventory đã chốt.
- [ ] Vân tái lập bảng từ log thật; mẫu bảng và dữ liệu giả lập được ghi đúng.
- [ ] Một người khác tái lập thành công từ gói và hướng dẫn.
- [ ] Biên bản có phiên bản, kết quả, xác nhận thật và quyết định của Thịnh.

Chỉ sau các mục trên mới cập nhật trạng thái **“Hoàn tất nghiệm thu giai đoạn 1–2”**. Việc lập kế hoạch này chưa thực hiện các lệnh nghiệm thu, chưa chạy lại AuraMart/LLM và chưa thay thế chữ ký của nhóm.
