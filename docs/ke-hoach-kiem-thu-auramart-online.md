# Kế hoạch cải tiến kiểm thử AuraMart online

Ngày lập: **05/12/2026**. Trạng thái: **đang triển khai; chưa hoàn thành toàn bộ**.

**Kiểm chứng tiếp theo:** GH-02, TK-03 và TT-03 bản chuẩn đã có verification PASS trên online; hai biến thể lọc TK-03 đã có verification ONR khi hook hoạt động. TT-03 chỉ xem lại đơn, có chặn ghi đơn/thanh toán. Step 7 đã kiểm GH-02, GH-06, TK-03, TT-03 bản chuẩn PASS và GH-02 L-01 ONR; `run_agent.py` đã kiểm GH-06 và TT-03 PASS khi dùng 100.000 byte, còn lượt GH-06 6.000 byte INCONCLUSIVE. Tài khoản đang dùng chỉ đăng nhập Google nên DN-01 email/mật khẩu chưa được chạy. Mai chưa xác nhận từ máy riêng; deployment quan sát được tại thời điểm kiểm tra nhưng chưa xác minh xuyên suốt từng lượt; nghiệm thu chung chưa kết thúc. Giỏ được trả về rỗng sau thử.

**Phân tích nguồn:** `run_step9.py` nhận `--sources` để phân tích riêng; danh mục hiện có 14 thư mục online, 42 lượt và 14 cặp nhận diện. Các cặp chưa đủ điều kiện so sánh do phiên bản deployment chưa được xác minh. Tập lịch sử vẫn có 130 lượt, 58 cặp và năm tệp chỉ số/nhãn/cặp đối chiếu khớp.

**Kết quả GH-06 trước đó:** bản chuẩn verification PASS; scripted A chưa kết luận do thiếu bằng chứng, B PASS. Biến thể DELETE_NO_EFFECT verification ONR, scripted A chưa kết luận, B ONR. Cặp Gemini trên model cũ cũng có cùng kết quả. Model `gemini-flash-latest` dùng API `v1beta`: lượt A chưa kết luận vì thiếu bằng chứng, B PASS; một lượt A trước bị `api_error` vẫn giữ riêng. Xem [hướng dẫn online](huong-dan-kiem-thu-auramart-online.md).

**Mục tiêu:** Mai và các thành viên pull mã, cài Python/Playwright, đăng nhập tài khoản thử của mình và chạy bộ Agent/Oracle trên `https://aura-mart-seven.vercel.app`; không cần dựng AuraMart, Node.js, PostgreSQL hoặc thư mục `auramart-step6`.

**Kiến trúc:** giữ Agent, bộ lọc, Oracle và định dạng ca; bổ sung cấu hình đích và phiên dùng chung. Fixture thao tác bằng API/UI của đúng tài khoản thử trên origin đã chọn. Bộ điều khiển mô phỏng lỗi chỉ tác động request/trang của phiên Playwright, ghi rõ nguồn mô phỏng. Giữ đường chạy localhost để kiểm hồi quy và đọc dữ liệu lịch sử.

**Công nghệ:** Python, argparse/dataclasses/thư viện chuẩn, Playwright, JSON Schema, google-genai hiện có; không thêm dịch vụ hoặc framework mới.

**Đặc tả nguồn:** yêu cầu của Thịnh chuyển kiểm thử sang AuraMart đã deploy; [đặc tả giai đoạn 1](giai-doan-1.md), [quy tắc đánh giá](quy-tac-danh-gia.md). Dùng quy trình thực thi kế hoạch để triển khai từng việc, viết kiểm thử hồi quy trước khi sửa mã.

## Hành vi mong muốn

- Thành viên chỉ cần repo nghiên cứu, Python, thư viện, Chromium và tài khoản thử đã xác minh; chỉ chạy Gemini mới cần `GEMINI_API_KEY`.
- Cùng cấu hình URL/phiên dùng được cho `run_agent.py`, `run_step7.py`, `run_step8.py` và các CLI fixture có liên quan. Trợ giúp lệnh không đọc tài khoản, mở trình duyệt hoặc gọi API.
- Không bắt buộc `.local/auramart-step6/app`, DB cục bộ, hộp thư cục bộ hoặc khóa DPAPI của Thịnh khi chọn online.
- URL đầu vào là origin `https://aura-mart-seven.vercel.app`, không có `/vi`, thông tin xác thực, query hoặc fragment. Ca thêm đường dẫn `/vi/...`. Vẫn cho phép HTTP loopback cho dữ liệu và kiểm thử cũ.
- Cho phép đúng origin được cấu hình; không bỏ toàn bộ kiểm tra URL. Điều hướng/form gửi bí mật sang origin khác hoặc hạ HTTPS xuống HTTP vẫn bị từ chối. Chuẩn hóa cổng mặc định trước so sánh.
- Fixture chỉ thay giỏ của tài khoản thử đã đăng nhập. Mỗi người dùng tài khoản riêng; không chạy đồng thời nhiều tiến trình trên cùng một giỏ. Không cần quyền ADMIN hoặc reset DB chung.
- Ca xem lại đơn không được tự trở thành tạo đơn/thanh toán. Các ca thật sự tạo/hủy đơn trong CLI cũ nằm ngoài bộ kiểm online ban đầu; báo chưa hỗ trợ và dừng trước thao tác thay vì âm thầm chạy.
- Không nới quy tắc Oracle để làm lượt online đạt. Lỗi đăng nhập, timeout, thiếu SKU, thiếu bằng chứng và lỗi Gemini được báo riêng, không chuyển thành lỗi ứng dụng đã xác minh.

## Vì sao mã hiện tại chưa đáp ứng

| Phụ thuộc đã xác định | Tệp chính | Hậu quả |
|---|---|---|
| URL bị ghi cứng | `run_step7.py`, `run_step8.py` | Không thể chọn website đã deploy |
| Chỉ nhận localhost | `run_agent.py`, `demo/agent_auramart.py`, các CLI `demo/auramart_*.py` | HTTPS online bị từ chối trước khi chạy |
| Chặn đích trong executor | `src/webtest/browser/executor.py` | Đổi runner xong vẫn có thể bị từ chối fill bí mật/click điều hướng |
| Đọc login/session ở runtime riêng | Runner và `demo/setup_research_account.py` | Máy Mai thiếu tệp; script tạo tài khoản còn phụ thuộc email cục bộ |
| Hash nguồn app từ máy Thịnh | `run_step7.py`, `run_step8.py` | Không xác định đúng phiên bản deployed; thư mục không tồn tại còn có thể tạo bộ hash rỗng |
| Phân tích chọn nguồn lịch sử cố định | `run_step9.py` | Lượt online mới không tự nằm trong bảng tính; cần danh sách nguồn được chọn rõ |

## Phạm vi kiểm chứng đầu tiên

Chạy trước ba nhóm: đăng nhập DN-01, thêm giỏ GH-02, xóa giỏ GH-06. Sau khi ổn định, kiểm TT-03 ở mức xem lại đơn và TK-03 lọc danh mục. Kiểm SKU, giá và DOM thực tế của online trước khi giữ các giả định fixture cũ. Thiếu dữ liệu là lỗi chuẩn bị, không phải ONR.

Biến thể kiểm theo thứ tự: bản chuẩn → không có hiệu ứng → mất witness → sai điều hướng → crash/pageerror → danh sách sai/rỗng. Mỗi biến thể chỉ được đánh dấu đã hỗ trợ khi quan sát được hook kích hoạt đúng thao tác, và bản chuẩn sau reset vẫn hoạt động. Không gọi các lỗi mô phỏng là lỗi tự phát của website online.

## 1. Cấu hình URL và thực thi xuyên suốt

**Tệp:** thêm `src/webtest/runner/environment.py`; sửa `run_agent.py`, `run_step7.py`, `run_step8.py`, `demo/agent_auramart.py`, `demo/step8_auramart.py`, `src/webtest/browser/executor.py`, `src/webtest/browser/session.py` và các CLI fixture gọi chung.

**Giao diện dự kiến:** `normalize_origin(value: str) -> str`; `origin_key(value: str) -> tuple[str, str, int]`; cấu hình bất biến `TargetEnvironment(origin, kind, session_dir)` với `kind` là `online` hoặc `local`. Hàm kiểm tra dùng chung thay các bộ kiểm localhost rải rác. Executor nhận origin được phép từ BrowserSession qua tham số keyword; giữ hành vi loopback cũ cho caller chưa nâng cấp, không suy rằng mọi HTTPS đều được phép.

- [ ] Viết các test `test_online_environment.py` và bổ sung `test_browser_step6.py`: chấp nhận origin HTTPS hợp lệ; từ chối URL chứa mật khẩu, query/path khác `/`, cổng sai, HTTP non-loopback; quy đồng `:443`; chặn form/redirect khác origin và URL giả mạo tên miền.
- [ ] Chạy test để quan sát lỗi trước khi sửa; triển khai helper và chuyển từng caller dùng cùng quy tắc.
- [ ] Thêm `--base-url` cho các runner còn thiếu; URL online không yêu cầu thư mục nguồn app. Không đổi ý nghĩa tham số byte/token cũ.
- [ ] Chạy test mới cùng test CLI, điều hướng và phiên cũ. Kết quả đạt: URL đi xuyên từ CLI đến fixture, executor và logger; kiểm tra đích xấu vẫn bị chặn.

## 2. Phiên và tài khoản thử của từng thành viên

**Tệp:** thêm `setup_auramart_session.py`; sửa `environment.py`, `run_agent.py`, `run_step7.py`, `run_step8.py`, `demo/agent_auramart.py`; tái dùng che bí mật trong `runner/security.py`.

**Giao diện dự kiến:** `--session-dir` mặc định `.local/auramart-online`; tệp `storage-state.json` và metadata không chứa mật khẩu. `AURAMART_TEST_EMAIL`, `AURAMART_TEST_PASSWORD` dùng cho ca đăng nhập DN-01 hoặc làm mới phiên bằng mật khẩu; không nhận mật khẩu qua tham số CLI. Bộ đọc trả cấu hình vào bộ nhớ và `known_secrets` cho log. Không dùng `auramart-research-login.json` cũ làm điều kiện bắt buộc cho online.

- [ ] Viết `test_online_session.py`: phiên hợp lệ, hết hạn, sai tài khoản, thiếu bí mật DN-01, state thuộc origin khác; kiểm log/ảnh không lộ mật khẩu, cookie và token.
- [ ] Tạo lệnh chuẩn bị phiên mở Chromium, cho người dùng đăng nhập/xác minh bằng UI rồi kiểm `/api/cart` có xác thực mới lưu state. Không cần đọc `.artifacts/mail` trên máy thành viên; không ép dùng Google OAuth nếu ca DN-01 yêu cầu form mật khẩu.
- [ ] Hết phiên: yêu cầu đăng nhập lại hoặc dùng thông tin môi trường của đúng tài khoản; không thử đăng nhập vô hạn, không in dữ liệu bí mật trong lỗi.
- [ ] Chạy test và thử bằng một tài khoản online riêng. Kết quả đạt: từ máy không có runtime của Thịnh vẫn tạo phiên và đọc được giỏ của chính mình. DN-01 phải kiểm riêng credential flow trong executor, không dùng phiên sẵn để giả lập đăng nhập thành công.

## 3. Fixture online và biến thể trong phiên

**Tệp:** sửa `demo/auramart_fixtures.py`, `demo/agent_auramart.py`, `demo/step8_auramart.py`; kiểm các helper được nhập từ `demo/auramart_faults_remaining.py`, `demo/auramart_gh02.py`; thêm `tests/test_online_fixtures.py`.

**Giao diện:** giữ `prepare(context, page, origin, case_id)` và định dạng metadata để không đổi runner/Oracle không cần thiết; bổ sung trạng thái chuẩn bị và nguyên nhân thiếu dữ liệu. Hook giữ `injected`, `primary_requested` và nguồn quan sát.

- [ ] Viết test cho 401, SKU thiếu, giá thay đổi, reset trả dữ liệu sai, response catalog khác cấu trúc; lỗi trước khi kích hoạt biến thể không có nhãn lỗi thật.
- [ ] Thực hiện preflight có xác thực: đúng origin, giỏ đọc được, SKU/danh mục cần thiết tồn tại. Dùng kỳ vọng của ca; không tự học đáp án từ verdict hoặc thay nhãn để khớp website.
- [ ] Reset giỏ đúng tài khoản, kiểm lại API và UI trước mỗi lượt. Cùng tài khoản A/B chạy tuần tự và reset độc lập; ghi giả định tài khoản không bị tiến trình khác thay đổi.
- [ ] Dùng route interception/DOM trong đúng context cho biến thể; kiểm không tác động cấu hình server. Chặn request tạo đơn/thanh toán ngoài phạm vi bộ kiểm online đầu tiên. Ca CLI cũ có tạo đơn phải dừng rõ khi online.
- [ ] Chạy test và bản chuẩn → lỗi → chuẩn trên website. Kết quả đạt: trạng thái ban đầu khớp, lỗi được kích hoạt có nguồn và không còn hook khi sang context tiếp theo.

## 4. Phiên bản, log và phân tích online

**Tệp:** sửa cấu hình `run_agent.py`, `run_step7.py`, `run_step8.py`; sửa `run_step9.py`, `src/webtest/evaluation/records.py` và schema bản ghi nếu thêm trường; bổ sung `tests/test_online_sources.py`, mở rộng test ghép cặp hiện có.

**Giao diện dự kiến:** cấu hình có `target_environment`, `base_url`, `application_revision`, `revision_source`, thời gian bắt đầu/kết thúc và phiên bản harness/model/prompt/ca. Online không giả bộ có `app_source_sha256`; không dùng hash rỗng để xác nhận cùng app. `run_step9.py --sources <JSON>` đọc danh mục adapter/đường dẫn/lịch chạy giống cấu trúc `SOURCES` hiện có; không truyền thì tái lập tập localhost cũ.

- [ ] Viết test: khác origin, khác deployment, revision chưa biết, nguồn online trộn nguồn local, thiếu ô lịch, usage không có; không ghép thành cặp tương đương sai.
- [ ] Thu revision từ nguồn triển khai có kiểm chứng nếu có; giá trị do người chạy khai báo phải ghi rõ là khai báo. Không suy revision từ HTTP 200 hoặc Next build ID chưa xác minh. Chưa biết revision vẫn có thể demo nhưng không công nhận đã kiểm soát phiên bản cho kết luận A/B.
- [ ] Lưu snapshot đã che, cấu hình, verdict gốc, lỗi setup và báo cáo mới dưới mã lượt mới; tách cohort online/local. Lưu source archive của harness/ca đúng phiên bản cho lượt online để việc đổi mã sau này không làm mất nguồn.
- [ ] Thêm chọn nguồn phân tích cho các lượt online và giữ nguyên bộ lịch sử. Không tái sử dụng nhãn tham chiếu từ localhost cho online; không coi chính verdict là nhãn thật. Xuất đủ số lượt, mẫu số, chưa xác minh và chưa kết luận.
- [ ] Chạy test. Kết quả đạt: ma trận online phân tích được bằng danh mục nguồn riêng; năm bảng localhost cũ vẫn khớp dữ liệu đã bàn giao.

## 5. Kiểm chứng thật trên website đã deploy

**Đầu ra:** một đợt online có cấu hình và danh mục ca rõ ràng; báo cáo kỹ thuật phân biệt test mô-đun, scripted và Gemini. Chạy Chromium có giao diện và giữ trang tổng hợp mở để Thịnh xem.

- [ ] Cài môi trường Python mới từ repo, cài Chromium; không sao chép runtime, key, session hoặc DB của Thịnh vào môi trường kiểm.
- [ ] Tạo phiên bằng tài khoản thử; chạy scripted riêng GH-02, GH-06 và DN-01 trước. `--agent scripted` không yêu cầu khóa Gemini; không dùng mặc định `both` khi mục tiêu chỉ kiểm Oracle.
- [ ] Chạy TT-03/TK-03 khi fixture đã được xác nhận tương thích online. Kiểm mỗi đáp án Oracle với bằng chứng thực tế; lỗi vì hạ tầng/thiếu dữ liệu vẫn ghi đúng nguyên nhân.
- [ ] Chạy ít nhất một cặp Gemini A/B cho GH-02 chuẩn và một cặp cho biến thể đã kiểm chứng; giữ cấu hình chung và trần gọi. Lưu response đã che, usage và URL online. Kết quả có thể chưa kết luận, không ép thành PASS.
- [ ] Mô phỏng timeout/API lỗi/phiên hết hạn bằng test ngoại tuyến để kiểm dừng đúng hạn, không tự tăng timeout vì online. Nếu đổi thời hạn thực nghiệm phải đổi chung A/B và ghi phiên bản cấu hình.
- [ ] Chạy toàn bộ unittest; kiểm bảo mật theo các bí mật đã biết và xem ảnh dự định chia sẻ. Không gọi HTTP 200, mở trang chủ hoặc 239 unit test là bằng chứng đã kiểm thử online đầu-cuối.

**Đạt khi:** log lượt mới ghi HTTPS AuraMart, fixture đạt, thao tác chính có dấu vết, Oracle có bằng chứng và nguồn nhãn; không truy cập runtime/app cục bộ. Chỉ những ca thực sự đã chạy và khớp điều kiện mới được công nhận hỗ trợ online.

## 6. Bàn giao cho Mai và cập nhật tài liệu

**Tệp:** README, `docs/huong-dan-kiem-thu-auramart-online.md`, `docs/thinh_gd_1+2.md`, báo cáo kiểm chứng mới; đồng bộ Word đang chia sẻ khi nội dung cuối đã được kiểm. Không đưa code chuyển Word, PDF hoặc ảnh kiểm bố cục vào repo.

- [ ] Viết đúng các bước: pull → cài thư viện/Chromium → đăng ký/xác minh tài khoản thử → tạo phiên → chạy scripted → xem bằng chứng → tùy chọn Gemini.
- [ ] Mô tả kết quả mong đợi, nơi lưu báo cáo, lỗi phiên/SKU/timeout thường gặp. Nêu rõ triển khai live nào đã kiểm, ca nào chưa hỗ trợ và giới hạn quyền tài khoản.
- [ ] Để Mai thực hiện trên máy của Mai, không có `.local/auramart-step6`; chỉ ghi Mai đã xác nhận sau khi nhận kết quả thực tế.
- [ ] Kiểm diff, hồi quy, bí mật và xung đột trước commit/push/PR. Chỉ đưa bộ bằng chứng đã kiểm và được chọn vào Git, giữ session/key ở máy.

## Lệnh mục tiêu cho Mai sau khi triển khai

Các tham số dưới đây **là giao diện sẽ xây dựng, chưa chạy được bằng mã hiện tại**. Trong PowerShell tại thư mục repo, sau khi cài thư viện và Chromium:

```powershell
.\.venv\Scripts\python.exe -X utf8 setup_auramart_session.py --base-url https://aura-mart-seven.vercel.app
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --agent scripted --scenario GH-06:none
.\.venv\Scripts\python.exe -X utf8 run_step8.py --base-url https://aura-mart-seven.vercel.app --agent scripted --scenario GH-06:DELETE_NO_EFFECT
```

Ca DN-01 và việc tự làm mới phiên bằng mật khẩu cần biến môi trường của tài khoản thử; không ghi mật khẩu vào hướng dẫn hoặc lịch sử lệnh mẫu. Gemini chỉ chạy khi đã cấu hình `GEMINI_API_KEY` và ngân sách được ghi rõ.

## Tiêu chí chốt và điểm cần rà soát

1. **Origin:** CLI chấp nhận online nhưng executor không được vô tình cho phép gửi thông tin đăng nhập ra ngoài origin đã chọn — kiểm ở việc 1–2.
2. **Phiên và dữ liệu:** hai người dùng chung tài khoản có thể làm sai fixture — dùng tài khoản riêng, reset và kiểm lại ở việc 2–3.
3. **Triển khai thay đổi:** dữ liệu online hoặc deployment thay giữa A/B không được ghép như cùng cấu hình — kiểm ở việc 3–4.
4. **Mô phỏng và lỗi thật:** hook chưa kích hoạt/ảnh thiếu không được thành nhãn lỗi thật — kiểm ở việc 3–5.
5. **Bàn giao:** một lệnh chạy được trên máy Thịnh chưa chứng minh máy Mai chạy được — kiểm môi trường mới và xác nhận Mai ở việc 5–6.

Kế hoạch hoàn tất khi Mai chạy được bộ scripted được công bố trên AuraMart online bằng tài khoản thử của mình, xem được log/báo cáo và không cần bản AuraMart cục bộ. Phần Gemini chỉ được công nhận đã hỗ trợ sau lượt API thật có bằng chứng; chưa suy thành kết luận nghiên cứu A/B.
