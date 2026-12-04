# Bước 7 — đo token và đánh giá A/B

**Trạng thái ngày 03/12/2026: ĐÃ HOÀN THÀNH phần triển khai kỹ thuật, chạy đo và báo cáo bước 7 theo kế hoạch.**

Đã kiểm thử 141/141 bài đạt, xác minh tự động 9/9 ca–biến thể, đo 36 tổ hợp trên cùng snapshot và chạy 36 lượt Gemini A/B có lặp. Các lượt lỗi API hoặc chưa kết luận được giữ nguyên trong báo cáo. Hoàn thành bước đo không có nghĩa mọi ca đều PASS hoặc đã chứng minh giả thuyết nghiên cứu; xác nhận độc lập của thành viên và thực nghiệm mở rộng vẫn cần trước kết luận nghiên cứu chính.

## Mục đích

Đo đúng lượng thông tin Agent nhận và kiểm tra hai cách lọc DOM có giúp phát hiện lỗi hay không. A chọn theo tác vụ; B chọn theo tác vụ và điều kiện kiểm tra. Cả hai dùng cùng mô hình, prompt, mức trần và quy tắc chạy.

## Quy trình đã xây dựng

1. Playwright lấy snapshot. Dữ liệu xác thực được che trước khi chọn nút, đếm token hoặc gửi ra dịch vụ. Chỉ các trường công khai đi tiếp.
2. Bộ lọc Huy chọn nút theo A/B. Adapter tạo JSON gồm `nodes` và `evidence`. Byte dùng để chặn dữ liệu quá lớn; token Gemini dùng làm ngân sách nghiên cứu.
3. Đếm chính chuỗi JSON DOM cuối cùng. Nếu vượt trần token, bỏ nửa đuôi nút phụ rồi đếm lại để giảm số lần gọi API. Không bỏ nút được chọn là đích thao tác hoặc bằng chứng điều kiện. Nếu nhóm bắt buộc vẫn quá lớn thì dừng với lý do ngân sách. Cách bỏ đuôi này bảo đảm không vượt trần, chưa bảo đảm tận dụng tối đa từng token còn trống.
4. Tính SHA-256, tức mã kiểm tra nội dung, của chuỗi DOM. Ngay trước khi gửi Gemini, tạo lại chuỗi từ phần DOM của prompt và so mã; khác nhau thì từ chối gửi. Token DOM là phép đo riêng của khối JSON, không phải phép phân rã cộng được của toàn prompt.
5. Chạy thao tác viết sẵn trên ba ca chuẩn và sáu biến thể, reset dữ liệu từng ca. Dùng trạng thái trực tiếp/API cục bộ để kiểm nhãn ngoài DOM đã lọc. Sau đó cho A/B lọc cùng snapshot đầu/cuối của ba ca chuẩn ở 1.000, 3.000 và 6.000 token.
6. Chạy Gemini hai lần cho từng ca/biến thể và từng cách. Đảo thứ tự A/B giữa hai lần lặp; ghi cả các lượt lỗi API, không tới được điểm tiêm lỗi và chưa kết luận.
7. Tổng hợp phát hiện lỗi, cảnh báo sai, tỷ lệ có kết luận, byte, token DOM, usage Gemini, số lần gọi và thời gian. Không sửa verdict gốc khi hậu kiểm.

## Công nghệ dùng

- Python và `unittest`: điều phối, kiểm thử ranh giới và tổng hợp kết quả.
- Playwright + Chromium: thao tác trình duyệt thật, kiểm trạng thái, lấy ảnh đã che. Tab ca đã lưu xong được đóng.
- Google GenAI SDK: `count_tokens` và `generate_content`. Dữ liệu usage do dịch vụ trả về được giữ riêng; phần không có số liệu vẫn để chưa biết.
- Bộ lọc DOM của Huy và Oracle của Mai: chọn thông tin và chấm bằng chứng trước–sau. Bộ đếm regex cũ chỉ phục vụ ước lượng và kiểm thử cục bộ.
- JSON/JSONL: cấu hình và log; CSV/Markdown/HTML: bảng kết quả cho nhóm xem lại.
- Windows DPAPI hiện có: đọc khóa mã hóa cục bộ, không đưa khóa vào dòng lệnh hoặc repo. Bước 7 dùng ảnh đã che và log; không ghi thêm trace đăng nhập.

## Cấu trúc các tệp liên quan

```text
llm-web-testing-dom-pruning/
├── run_step7.py                         # Xác minh, đo cùng snapshot, chạy A/B có lặp
├── report_step7.py                      # Đọc log, xuất CSV và báo cáo tài nguyên/kết quả
├── run_agent.py                         # Lệnh chạy một ca hoặc nhóm ca; cấu hình ngân sách
├── contracts/
│   └── agent-observation.schema.json    # Token có thể chưa biết; mã kiểm tra DOM
├── src/webtest/
│   ├── pruning/adapter.py               # Che/lọc JSON DOM, giới hạn byte và token riêng
│   ├── agent/llm.py                     # Kiểm DOM khớp, gọi Gemini, ghi usage
│   └── runner/
│       ├── loop.py                     # Áp dụng trước/sau, lưu phase và lý do dừng
│       └── measurement.py              # Chỉ số phát hiện, cảnh báo sai, độ phủ và yield
├── tests/
│   ├── test_step7_tokens.py             # Dữ liệu đếm/gửi, trần, bằng chứng, lỗi API
│   ├── test_step7_report.py             # Nhãn tiền/số lượng và mẫu số thống kê
│   └── test_step7_usage.py              # Usage thiếu và phản hồi bị từ chối
└── runs/step7/<mã-lượt>/
    ├── configuration.json              # Cấu hình và mã kiểm tra phiên bản nguồn
    ├── frozen-configuration.json       # Cấu hình trước khi bắt đầu A/B
    ├── verification.json               # Nhãn quan sát trực tiếp và trạng thái tiêm lỗi
    ├── verification/                   # Snapshot đã che và ảnh đối chiếu
    ├── replay.json                     # A/B trên cùng snapshot, ba mức ngân sách
    ├── live/                           # Log, ảnh và kết luận gốc từng ca
    ├── results.json                    # Toàn bộ lượt, kể cả chưa kết luận
    ├── results.csv                     # Bảng phân tích, không sửa dữ liệu gốc
    ├── analysis.json                   # Chỉ số và tài nguyên tổng hợp
    ├── report.md                       # Báo cáo tự sinh từ kết quả
    └── analysis.html                   # Bản xem trên trình duyệt
```

## Cách đọc chỉ số

Một lượt có lỗi thật và đã được tiêm, nhưng Agent chưa kết luận, vẫn là bỏ sót khi tính recall trên lỗi xuất hiện. Nếu Agent chưa tới điểm tiêm lỗi, chưa thể khẳng định trang đã có lỗi; vẫn tính thất bại ở tỷ lệ phát hiện trên mọi kịch bản lỗi được giao. Hai mẫu số được báo riêng.

Ví dụ: giao 10 kịch bản lỗi, chỉ tiêm được 8, phát hiện 6. Recall trên lỗi xuất hiện là 6/8; tỷ lệ phát hiện trên toàn kịch bản được giao là 6/10. Không báo mỗi 6/8 rồi gọi đó là hiệu quả đầu-cuối.

Token DOM không cộng vào token đầu vào Gemini vì đã nằm trong yêu cầu. Tổng token trên log chỉ là phần usage dịch vụ có trả; lỗi API có thể không cung cấp usage, vì thế không thể khẳng định đây là chi phí tính tiền đầy đủ. Hai lần lặp cung cấp số liệu kỹ thuật, chưa đủ để khẳng định B tốt hơn A trên mọi website.

## Theo dõi thực hiện

- Đã lưu cả lượt lỗi khởi tạo và lượt dừng trước khi chạy đủ ma trận; không dùng chúng như một ma trận hoàn chỉnh và không xóa kết quả.
- Một lượt đầu tạo mới phiên đăng nhập quá nhiều, gây lỗi chuẩn bị; đã sửa tái sử dụng phiên còn hợp lệ và vẫn reset giỏ độc lập.
- Nhãn TT-03 được siết kiểm đúng tên đầy đủ `Điện thoại ...`, số lượng, tạm tính, phí và tổng; xác minh bổ sung được lưu riêng để truy lại nguồn nhãn, giữ kết luận gốc.
- Đã chạy xong ma trận và xác minh bổ sung; kết quả cụ thể nằm bên dưới.

## Kết quả hoàn thành

Đã hoàn thành phần kỹ thuật bước 7: sửa cách đo/ngân sách, kiểm nhãn tự động, đo cùng snapshot, chạy A/B có lặp và xuất báo cáo. Không hiểu việc hoàn thành bước đo là mọi ca đều PASS hoặc giả thuyết nghiên cứu đã được chứng minh.

- Kiểm thử cuối: **141/141 đạt**, log `.local/step7-tests-final.log`.
- **9/9** ca chuẩn/biến thể được xác minh tự động qua trạng thái trực tiếp. Lượt xác minh bổ sung ở `runs/step7/20261203T154940843772Z`; đã kiểm khớp mã ứng dụng, fixture và ca trước khi dùng nhãn trong phân tích. Người thực hiện là Codex, chưa có xác nhận của chính Huy, Mai hoặc Trang.
- Đã đo **36 tổ hợp** trên sáu snapshot đầu/cuối của ba ca chuẩn, hai cách lọc và ba trần 1.000/3.000/6.000 token. Tất cả đếm được và đáp ứng trần sau xử lý. Trong các snapshot sau thao tác, B giữ đủ các đối tượng bằng chứng ở cả ba trần; A có lúc thiếu. Đây là số liệu trên tập snapshot cụ thể, không phải khẳng định chung cho mọi trang.
- Chạy **36 lượt Gemini**: 9 ca/biến thể × 2 cách × 2 lần lặp, thứ tự A/B được đảo. Cấu hình chạy thật dùng 6.000 token và hàng rào 100.000 byte; số token DOM lớn nhất quan sát trong các lượt này là **3.364**. Mức 6.000 được chọn trước lượt A/B dựa trên các lần đo phát triển trước; chưa coi là mức tối ưu toàn cục.

| Chỉ số | A — theo tác vụ | B — theo tác vụ + điều kiện |
|---|---:|---:|
| Số lượt | 18 | 18 |
| Có kết luận PASS/ONR/NLE/CRASH | 4/18 (22,2%) | 11/18 (61,1%) |
| Phát hiện lỗi trên mọi kịch bản lỗi được giao | 3/12 (25%) | 6/12 (50%) |
| Phát hiện trên lỗi thực sự xuất hiện, có nhãn | 3/6 (50%) | 6/7 (85,7%) |
| Cảnh báo sai trên 6 lượt bản đúng | 0/6 | 0/6 |
| Số lần gọi tạo nội dung | 39 | 39 |
| Số lần gọi đếm token trong chạy thật | 37 | 46 |
| Tổng token Gemini có trả usage | 96.580 | 101.596 |
| Số lần gọi tạo nội dung không có usage | 12 | 6 |
| Trung vị thời gian runner/ca | 9,37 giây | 4,95 giây |

Thời gian runner gồm quan sát, lọc, đếm, gọi Agent và thao tác; chưa gồm chuẩn bị/reset fixture. Tổng usage ở bảng là phần biết được; không dùng hai tổng này để khẳng định mức tiền hoặc phần trăm tiết kiệm vì còn lần gọi thiếu usage. Số lần gọi đếm ở bảng chưa gồm đợt replay riêng; từng dòng replay ghi số lần đếm và thời gian của nó. “0 cảnh báo sai” cũng không có nghĩa mọi bản đúng đều đã được kết luận PASS: A chỉ PASS 1/6, B PASS 5/6, các lượt còn lại chưa kết luận.

Các lượt A chưa kết luận: 9 lỗi API, 2 chưa xác nhận mốc ổn định, 2 timeout, 1 bị giới hạn API. B: 5 lỗi API, 1 bị giới hạn API, 1 thao tác nghiệp vụ lặp bị runner chặn. Giữ nguyên các kết quả này; không đổi thành PASS để làm đẹp báo cáo. Chưa đủ dữ liệu để suy ra B chắc chắn tốt hơn A trên tập lớn hoặc website khác.

## Nơi xem kết quả

- [Báo cáo từng lượt và tài nguyên](../runs/step7/20261203T154248960740Z/report.md)
- [Trang kết quả dễ xem](../runs/step7/20261203T154248960740Z/analysis.html)
- [Bảng CSV](../runs/step7/20261203T154248960740Z/results.csv)
- [Kết luận gốc không sửa](../runs/step7/20261203T154248960740Z/results.json)
- [Xác minh bổ sung 9/9](../runs/step7/20261203T154940843772Z/verification.json)
- [Ảnh TT-03: hai dòng đúng, tổng 58.000.000 đồng; thông tin giao hàng đã che](../runs/step7/20261203T154940843772Z/verification/TT-03-none/final.png)

Đã kiểm 140 tệp văn bản kết quả/bằng chứng của hai lượt chính, không thấy giá trị API key, email hoặc mật khẩu thử đã biết. Kiểm này không thay thế việc rà ảnh; đã xem ảnh TT-03 để kiểm bằng chứng và vùng che. Cập nhật bàn giao: ảnh/log của bộ `runs/` đã được đưa lên GitHub qua PR #9; khóa vẫn giữ ở máy.

## Công việc tiếp theo của toàn dự án

Điều tra lỗi API/giới hạn và hành vi Agent để tăng số lượt có kết luận; khi chạy lại phải tạo mã lượt mới. Mở rộng số ca và số lần lặp, bổ sung người xác minh nhãn độc lập trước khi dùng cho kết luận nghiên cứu chính. Không cần đổi sang nhiều Agent chỉ để xử lý bộ đếm. Hai lần lặp hiện đủ kiểm quy trình có tái chạy được, chưa đủ cho kết luận thống kê mạnh.
