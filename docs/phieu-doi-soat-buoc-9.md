# Phiếu đối soát bước 9 — nhãn, bằng chứng và chỉ số

Ngày lập: **04/12/2026**. Phiên bản quy tắc cần xem: **step9-v1**, tại [quy tắc đánh giá](quy-tac-danh-gia.md).

Phiếu này để các thành viên kiểm lại kết quả kỹ thuật. Các ô xác nhận đang để trống; tài liệu không chứng minh thành viên đã tự xem hoặc đồng ý.

## Công việc kỹ thuật và xác nhận con người là hai phần riêng

Codex đã đọc đúng bản Markdown báo cáo Vân trong Downloads, xác định bảng ánh xạ ở dòng 234–242 và tạo bản chú giải thay thế cho cách tính MissingEvidence/FP. Bản gốc Downloads được giữ nguyên. Các bộ tính, bảng nhãn và báo cáo tự động của bước 9 cần được đối chiếu bằng nguồn kết quả tương ứng; ghi mã phân tích ở phần dưới khi đã có.

Không dùng câu “Trang đã xác minh” hoặc “Vân đã chốt” chỉ vì công cụ đã tính hoặc quan sát được kết quả. Nếu có xác nhận sau này, điền người, ngày, phiên bản tài liệu và bằng chứng đã xem.

## Danh mục cần từng thành viên xem

| Thành viên và vai trò | Nội dung cần xem | Việc cần làm | Xác nhận/ngày |
|---|---|---|---|
| Huy — thu và lọc DOM | Witness, nguồn snapshot, phạm vi, danh sách đủ/thiếu, token | Đối chiếu một lượt A và B cùng ca; kiểm bằng chứng bị lọc không bị tự hiểu là vắng mặt | ____________________ |
| Mai — Oracle | Verdict gốc, điều kiện, thứ tự crash/NLE và lý do chưa kết luận | Kiểm các trường hợp có đủ bằng chứng nhưng giá trị sai, mất bằng chứng và crash; không thay verdict theo hậu kiểm | ____________________ |
| Trang — ca và nhãn | Nhãn ứng dụng, nhãn dự kiến, đã tiêm lỗi, ảnh/log | Xác minh bản đúng/bản lỗi; ghi rõ đồng ý, bất đồng hoặc chưa đủ bằng chứng; tách nhãn tự động khỏi xác nhận của mình | Trang, 10/12/2026, phân tích 20261204T031719432362Z (130 lượt, step9-v1): đồng ý giữ chưa có nhãn cho 19 lượt review-needed (lỗi chưa kích hoạt hoặc chưa xác nhận fixture); kiểm 5/31 lượt AUTO_REFERENCE qua ảnh cuối, 5/5 khớp (2 lượt NLE ảnh còn "Đang tải…" nhưng thấy rõ trang Giỏ hàng); đồng ý cách xếp 8 tình huống tối thiểu; không có nhãn bất đồng. Kết luận: đồng ý với phần đã xem |
| Vân — thực nghiệm và chỉ số | Bảng TP/FP/FN/TN, hai FPR, recall, F1, coverage, mẫu số | Kiểm MissingEvidence trên bản chuẩn không thành FP; tính lại ví dụ nhỏ; kiểm lượt chạy lại và mẫu số | Nguyễn Thị Cẩm Vân — 10/12/2026: Đã xem và đối chiếu bảng chỉ số trong báo cáo Step 9; chưa xác nhận độc lập toàn bộ nhãn và từng tình huống kiểm thử. |
| Thịnh — tích hợp | Manifest, hash, mã lượt, cấu hình, cặp A/B và bản xuất báo cáo | Kiểm dữ liệu truy được về nguồn; nhóm chạy không bị gộp sai; mọi lượt bị loại có lý do và lịch sử | ____________________ |

## Mã phân tích và phạm vi xem

- Mã phân tích bước 9: ____________________
- Đường dẫn manifest: ____________________
- Phiên bản mã/quy tắc: ____________________
- Tập đã xem: ☐ ma trận gốc bước 7 ☐ ma trận gốc bước 8 ☐ các lượt bổ sung ☐ nhóm verification ☐ nhóm scripted ☐ nhóm LLM
- Số ca riêng biệt đã xem: ____ ; số attempt đã xem: ____

## Các tình huống tối thiểu cần đối chiếu

| Tình huống | Kỳ vọng theo quy tắc | Mã lượt/bằng chứng đã xem | Kết quả xác nhận |
|---|---|---|---|
| Bản chuẩn bị trả INCONCLUSIVE do mất bằng chứng | U_clean, không phải FP | ____________________ | ____________________ |
| Bản chuẩn bị báo ONR/NLE/CRASH | FP nếu nhãn bản chuẩn đã xác minh | ____________________ | ____________________ |
| Có lỗi thật nhưng trả PASS/chưa kết luận | Bỏ sót trong recall đầu-cuối tương ứng | ____________________ | ____________________ |
| Lỗi ONR bị gọi NLE hoặc CRASH | TP về phát hiện có lỗi, sai loại trong ma trận | ____________________ | ____________________ |
| Chưa tới điểm tiêm lỗi | Chưa gán nhãn lỗi thật; giữ trong tỷ lệ thực hiện kịch bản | ____________________ | ____________________ |
| API lỗi trước khi tới Oracle | NOT_REACHED/nhãn chưa biết khi chưa đủ căn cứ; không ghi “đủ bằng chứng” | ____________________ | ____________________ |
| API lỗi sau khi lỗi thật đã được xác minh | Giữ lỗi thật không phát hiện trong mẫu số đầu-cuối; ghi nguyên nhân riêng | ____________________ | ____________________ |
| Giữ 3/4 đơn vị bằng chứng | Coverage 75%; lượt vẫn có thể chưa kết luận | ____________________ | ____________________ |
| Danh sách chỉ giữ một phần hoặc ID trùng | Không được ghi gói bằng chứng đầy đủ | ____________________ | ____________________ |
| Log cũ không đủ để tính coverage | N/A có lý do, không bịa mẫu số | ____________________ | ____________________ |

## Bất đồng và cách giải quyết

| Mã lượt/nhãn | Điểm bất đồng | Bằng chứng bổ sung cần có | Người xử lý | Kết quả/ngày |
|---|---|---|---|---|
| ____________________ | ____________________ | ____________________ | ____________________ | ____________________ |
| ____________________ | ____________________ | ____________________ | ____________________ | ____________________ |

Nhãn còn bất đồng giữ `DISPUTED` và không dùng như nhãn chuẩn đã xác minh. Không sửa dữ liệu gốc để làm các bên cùng kết quả; sửa bảng nhãn bằng phiên bản mới có lý do và liên kết nguồn.

## Kết luận của người xem

- ☐ Đồng ý với phần đã xem.
- ☐ Cần điều chỉnh theo bảng bất đồng.
- ☐ Chưa đủ bằng chứng để xác nhận.

Họ tên: ____________________ ; ngày: ____________________ ; phạm vi xác nhận: ____________________

Việc hoàn thành các tệp và phép tính kỹ thuật không tự điền hoặc thay thế phần xác nhận này.
