# Kế hoạch bước 8 — kiểm tra và hoàn thiện Oracle

**Trạng thái ngày 04/12/2026: hoàn thành phần kỹ thuật và kiểm tra theo phạm vi kế hoạch. Kết quả ở [báo cáo bước 8](bao-cao-kiem-tra-oracle.md).**

Mục tiêu: Oracle kết luận đúng từ bằng chứng được cấp, đặc biệt khi phần tử xuất hiện/biến mất, trang sập hoặc kết quả là danh sách. Giữ nguyên thiết kế A/B: Oracle không đọc trực tiếp DOM đầy đủ hoặc API để cứu kết luận chính; dữ liệu đó chỉ dùng hậu kiểm riêng.

Oracle là bộ đối chiếu kết quả thực tế với điều kiện của ca. Ví dụ: sau khi xóa Samsung, kiểm tra dòng Samsung đã thực sự biến mất chưa. PASS = đúng; ONR = thao tác đúng nhưng hiệu ứng kỳ vọng không đạt; NLE = đi sai đích ổn định; CRASH = sập trang hoặc màn hình lỗi nghiêm trọng đã định nghĩa; INCONCLUSIVE = chưa đủ căn cứ.

## 8.1. Chốt bảng quy tắc và đầu vào Oracle

- [x] Rà `test_oracle.py`, `oracle_adapter.py`, runner và các schema; phân biệt hàm demo đọc trang trực tiếp với đường chấm chính đọc bằng chứng đã lọc.
- [x] Viết bảng đầu vào–kết luận chuẩn. Thứ tự: crash được xác nhận của ca đang chạy; màn hình lỗi nghiêm trọng có đủ dấu hiệu đã định nghĩa; điều hướng sai đã ổn định sau đúng thao tác; chấm điều kiện còn lại theo bằng chứng và thời hạn. Thiếu bằng chứng không được thành PASS.
- [x] Giữ chính sách hiện tại cho nhiều điều kiện: ngoài các kết luận ưu tiên đã định nghĩa, thiếu bằng chứng cần thiết thì chưa kết luận; không âm thầm thay đổi quy tắc khi có một điều kiện sai và điều kiện khác chưa quan sát được. Lưu kết quả từng điều kiện để giải thích.
- [x] Phân biệt lỗi ứng dụng, Agent sai thao tác, API Gemini lỗi và lỗi hạ tầng. Oracle chỉ đưa ra kết luận ứng dụng khi đủ căn cứ; lỗi hạ tầng có lý do riêng.

Đầu ra: bảng quy tắc làm đáp án chuẩn cho các kiểm thử ở phần sau.

## 8.2. Phân biệt vắng thật, bị ẩn và chưa được quan sát

- [x] Thiết kế hợp đồng có ba trạng thái quan sát: có phần tử; xác nhận không có trong phạm vi đã quan sát đủ; chưa đủ bằng chứng. Trạng thái hiển thị là trường riêng: phần tử bị ẩn khác với phần tử bị xóa khỏi DOM.
- [x] Bổ sung thông tin phạm vi quan sát, định danh nghiệp vụ, snapshot và tình trạng thu đủ dữ liệu để hỗ trợ bằng chứng vắng mặt. Không tạo `present=false` chỉ vì tìm không thấy trong DOM lọc.
- [x] Bộ thu snapshot tạo thông tin bằng chứng theo quy tắc chung cho A/B, không bổ sung truy vấn bí mật theo điều kiện cho riêng B. Bộ lọc quyết định giữ bản ghi bằng chứng nào; tất cả bản ghi được cấp cho Oracle/Agent đều phải tính vào ngân sách DOM bước 7. A không được nhận điều kiện qua cửa sau trong bộ lọc.
- [x] Nếu bản ghi chứng minh vắng mặt bị loại hoặc không đủ tin cậy, Oracle trả chưa kết luận. Không cho Oracle tự hỏi trang thật.
- [x] Cập nhật schema, che dữ liệu, cách serialize, đếm token và kiểm hash để cùng hỗ trợ thông tin mới; có quy tắc tương thích dữ liệu cũ.

Ví dụ GH-06: xóa Samsung, iPhone còn nguyên. Nếu vùng giỏ đã quan sát đủ và chứng minh đúng Samsung không còn thì PASS. Samsung vẫn có nhưng bị lọc bỏ thì chưa kết luận. Samsung còn thật ở mốc hết hạn thì ONR. Tương tự, phần tử kỳ vọng xuất hiện có thể chưa có trước thao tác; không bắt nó phải tồn tại sẵn ở snapshot trước.

## 8.3. Xử lý crash và màn hình lỗi nghiêm trọng đúng ưu tiên

- [x] Tách sự kiện `page.crash`, `pageerror`, lỗi mạng và lỗi console; gắn chúng với đúng trang, ca và thời điểm thao tác, tránh dùng lại tín hiệu cũ.
- [x] Crash xác nhận của ca không cần đợi có DOM sau; không để lỗi chụp snapshot, URL hoặc thiếu phần tử che mất kết luận này.
- [x] Màn hình lỗi nghiêm trọng phải có dấu hiệu cụ thể được khai báo trước và bằng chứng được cấp theo hợp đồng. Trang trắng thoáng qua, HTTP 500 đơn lẻ hoặc `pageerror` đơn lẻ không mặc định là CRASH.
- [x] Kiểm tra lớp runner/browser exception để bảo toàn crash khi trang không thể đọc DOM, đồng thời phân biệt đóng tab hoặc mất kết nối công cụ.

Đầu ra: ca crash được nhận đúng, ca chỉ có lỗi JavaScript không bị chấm sập trang.

## 8.4. Kiểm tra danh sách đầy đủ, danh sách rỗng và tải dở

- [x] Chốt phạm vi của “toàn bộ kết quả”: trong bước này là danh sách đã tải đầy đủ trên trang hiện tại. Nếu có phân trang hoặc cuộn ảo, chưa được suy rộng ra toàn bộ hệ thống; cần thiết kế thu thập riêng nếu muốn mở rộng phạm vi.
- [x] Ghi trạng thái đang tải/đã tải xong, định danh từng dòng, tổng số dòng trong phạm vi và số dòng được giữ sau lọc. Không dùng “dòng đầu xuất hiện” làm tín hiệu duy nhất rằng cả danh sách đã xong.
- [x] Với kiểm tra tất cả dòng: chỉ PASS khi có bằng chứng bao phủ đủ phạm vi. Một dòng cuối sai nhưng dòng đầu đúng phải được phát hiện nếu dòng sai được cấp và đủ điều kiện chấm. Có dòng bị lọc mất thì không được kết luận toàn bộ đều đúng.
- [x] Quy định danh sách rỗng trong từng ca: cho phép rỗng hoặc yêu cầu ít nhất một kết quả. Chỉ chấm rỗng sau khi đã xác nhận tải xong; không để vòng lặp qua 0 dòng tự động thành PASS.
- [x] Kiểm tra so khớp chính xác/chứa chuỗi, số lượng, dòng trùng và định danh mơ hồ. Xác định rõ điều kiện nào cần thứ tự, điều kiện nào không.

Ví dụ tìm “Samsung”: dòng đầu Samsung nhưng dòng cuối iPhone phải bị phát hiện, không thể chỉ kiểm dòng đầu. Nếu chưa tải xong hoặc thiếu dòng cuối do lọc thì giữ trạng thái chưa kết luận.

## 8.5. Thống nhất thời gian chờ và thời điểm chấm

- [x] Giữ thời hạn chung đã chọn: 10 giây cho thao tác trên trang, 20 giây cho điều hướng phù hợp; quan sát, thu/lọc và đếm token dùng phần thời gian còn lại, không cấp lại cho từng điều kiện.
- [x] Chấm PASS sớm chỉ khi đủ bằng chứng và đạt mốc ổn định. Hiệu ứng chưa xảy ra nhưng vẫn còn thời gian thì tiếp tục quan sát theo chính sách; ONR về hiệu ứng không xảy ra cần chờ tới hạn và có bằng chứng đủ.
- [x] Trang vẫn đang tải hoặc chưa có bằng chứng khi hết hạn thì chưa kết luận. Sai đích ổn định có thể là NLE theo quy tắc; crash xác nhận được xử lý ngay.
- [x] Bổ sung nhánh runner cho ca mới thay vì áp các mốc DN-01/GH-02/TT-03 vào GH-06 hoặc tìm kiếm một cách mặc định.

Đầu ra: không có ONR quá sớm hoặc lỗi phát sinh do chờ nối tiếp vượt hạn chung.

## 8.6. Viết bộ kiểm thử Oracle theo bảng đáp án

- [x] Viết kiểm thử gây thất bại trước khi sửa từng lỗi; dùng đồng hồ mô phỏng để kiểm thời hạn chính xác, tránh ngủ chờ dài.
- [x] Bao phủ vắng thật/bị lọc/bị ẩn, xuất hiện sau thao tác, crash không có DOM, pageerror đơn lẻ, màn hình lỗi nghiêm trọng, danh sách sai dòng cuối, rỗng hợp lệ/rỗng không hợp lệ, tải dở, thiếu dòng, nhiều điều kiện và sự kiện cũ.
- [x] Kiểm nguồn bằng chứng: snapshot cũ, định danh mơ hồ hoặc dòng khác không được dùng làm bằng chứng của đối tượng đang xét. Kiểm thông tin mới không làm lộ dữ liệu hoặc vượt trần token.
- [x] Chạy hồi quy các ca bước 6–7 để phát hiện thay đổi ngoài ý muốn. 141 kiểm thử là mốc trước bước 8; số lượng mới phụ thuộc các tình huống thực tế cần thêm.

## 8.7. Chạy trên AuraMart và đối chiếu độc lập

- [x] Giữ DN-01, GH-02, TT-03 làm bộ hồi quy. Bổ sung GH-06 xóa dòng hàng và một ca tìm kiếm/lọc có nhiều kết quả; xác nhận đúng mã ca trong bộ ca của Trang trước khi đặt tên tệp.
- [x] Chuẩn bị bản đúng và các biến thể tương ứng: xóa không có hiệu ứng, dòng còn nhưng bộ lọc bỏ mất, sai dòng cuối, danh sách rỗng/tải chậm và crash thật. Phân biệt biến thể ứng dụng với việc cố ý bỏ bằng chứng để thử Oracle.
- [x] Chạy bằng thao tác viết sẵn trước để tách lỗi Oracle khỏi lỗi Agent; sau đó chạy Gemini với cấu hình A/B cố định và thứ tự cân bằng. Ghi toàn bộ lượt, bao gồm API lỗi hoặc chưa tiêm được lỗi.
- [x] Dùng trạng thái trực tiếp/ảnh/API cục bộ trong một lượt hậu kiểm riêng để đối chiếu nhãn, không đưa chúng vào Oracle chính và không sửa verdict gốc. Ghi người/công cụ xác minh thực tế, không ghi Huy/Mai/Trang đã xác nhận khi chưa có xác nhận.
- [x] Lưu ảnh đã che, log, cấu hình và bảng kỳ vọng–thực tế. Tab ca lưu xong thì đóng, giữ trang tổng hợp cuối.

## 8.8. Báo cáo và nghiệm thu

- [x] Xuất bảng theo tình huống: đáp án chuẩn, kết luận Oracle, lý do, bằng chứng và thời điểm. Tổng hợp kết luận sai, chưa kết luận và nguyên nhân; ghi riêng kết quả kiểm Oracle bằng thao tác viết sẵn và kết quả hệ thống có Gemini.
- [x] Ghi thay đổi schema/prompt/mã so với bước 7. Nếu đổi thông tin đưa vào prompt, tạo phiên bản prompt và mã lượt mới; kết quả bước 7 vẫn thuộc phiên bản cũ, không trộn trực tiếp.
- [x] Cập nhật báo cáo bước 8 bằng tiếng Việt dễ hiểu, cây tệp, ví dụ ảnh và nhật ký tổng hợp; nêu phần đã làm, chưa làm và giới hạn.

Nghiệm thu phần kỹ thuật khi các tình huống có đáp án rõ đều cho kết luận đúng trong bộ kiểm thử và chạy trình duyệt viết sẵn; thiếu bằng chứng không thành PASS, vắng thật không mặc định thành thiếu bằng chứng, crash không bị che, danh sách không được PASS khi chỉ thấy một phần. Chạy Gemini và ghi đủ các lượt theo ma trận đã chốt; lỗi API được báo riêng, không đổi đáp án để đạt tỷ lệ đẹp.

## Tệp dự kiến liên quan

```text
contracts/
├── test-case.schema.json             # Quy tắc điều kiện, phạm vi danh sách và rỗng
└── agent-observation.schema.json     # Bằng chứng vắng mặt/hiển thị và độ đầy đủ
src/webtest/
├── browser/snapshot.py               # Thu trạng thái và nguồn bằng chứng công khai
├── browser/session.py                # Chờ mốc, ổn định, sự kiện và thời hạn
├── pruning/adapter.py                # Giữ bằng chứng mới trong trần token A/B
├── agent/llm.py                      # Chuỗi prompt/kiểm hash khi hợp đồng thay đổi
└── runner/
    ├── oracle_adapter.py            # Kiểm căn cứ và ưu tiên kết luận
    └── loop.py                      # Điều phối chờ/quan sát và ca bổ sung
test_oracle.py                        # Phép so sánh điều kiện; giữ riêng demo cũ
tests/test_step8_oracle.py            # Dự kiến: bảng đáp án và ranh giới thời gian
tests/test_step8_browser.py           # Dự kiến: bằng chứng trên trình duyệt thật
datasets/cases/                       # Ca xóa hàng và tìm kiếm/lọc được xác minh
docs/bao-cao-kiem-tra-oracle.md                # Dự kiến: kết quả, công nghệ, cây tệp và hạn chế
runs/step8/<mã-lượt>/                 # Dự kiến: cấu hình, log, ảnh và báo cáo
```

Không thêm LLM làm người chấm Oracle trong bước này; dùng quy tắc xác định để có đáp án kiểm chứng được. Giữ Python, Playwright, SDK Gemini và unittest; tận dụng cơ chế che, đếm token và ghi báo cáo đã có.

Nguồn kỹ thuật: [Playwright page events](https://playwright.dev/python/docs/api/class-page#page-event-crash), [pageerror](https://playwright.dev/python/docs/api/class-page#page-event-page-error), [danh sách động và locator.all](https://playwright.dev/python/docs/api/class-locator#locator-all).

## Đối chiếu hoàn thành

198 kiểm thử đạt; 14/14 lượt kiểm Oracle khớp đáp án; 94 dòng kết quả gồm ma trận gốc và bổ sung các lượt bị đóng trang. Giữ mọi lượt API lỗi/chưa kết luận. Các dấu hoàn thành chỉ công việc thực tế do Codex thực hiện; không thay xác nhận độc lập của chính thành viên hoặc chứng minh giả thuyết nghiên cứu.
