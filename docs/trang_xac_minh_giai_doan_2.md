# Phiếu xác minh độc lập giai đoạn 2 của Trang

**Người xác minh:** Trang    **Ngày:** 06/12/2026 (xem ảnh và nhật ký lượt 28/11, chưa tự chạy lại)

Các kết quả tự động và nhãn dưới đây là dữ liệu nhóm chuẩn bị để đối chiếu. Trang cần tự quan sát, thực hiện lại khi có thể và ghi kết luận của mình. Các ô dưới đây đang chờ Trang xác minh.

Môi trường thử là AuraMart cục bộ, cơ sở dữ liệu thử và tài khoản thử. Các lỗi được mô phỏng trong phiên Playwright bằng can thiệp request, giao diện, điều hướng hoặc crash. Nhãn dự kiến cần xác minh độc lập, chưa khóa nhãn. Các kết quả này chưa phải phép đo Agent A/B.

Với mỗi mã, kiểm tra bản đúng trước, bản lỗi và bản đúng sau. Trong các ảnh, 1 là bản đúng trước, 2 là lỗi, 3 là bản đúng sau. Đối chiếu bản ghi JSON cùng hình và ghi kết luận riêng. Với L-15 tab đã sập nên không có ảnh DOM tại lúc crash, sử dụng nhật ký sự kiện và chạy lại.

| Mã | Ca | Nhãn dự kiến | Bằng chứng cục bộ | Bản đúng và lỗi do Trang xác minh | Nhãn Trang và ghi chú |
| --- | --- | --- | --- | --- | --- |
| L-01 | GH-02 | ONR | [Nhật ký](../runs/gh02/20261128T225030471159Z.json) · [Đầu](../runs/gh02/20261128T225030471159Z/1-before.png) · [Đúng](../runs/gh02/20261128T225030471159Z/1-after.png) · [Lỗi](../runs/gh02/20261128T225030471159Z/2-after.png) · [Đúng lại](../runs/gh02/20261128T225030471159Z/3-after.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-02 | GH-02 | ONR | [Nhật ký](../runs/gh02/20261128T225048656079Z.json) · [Đầu](../runs/gh02/20261128T225048656079Z/1-before.png) · [Đúng](../runs/gh02/20261128T225048656079Z/1-after.png) · [Lỗi](../runs/gh02/20261128T225048656079Z/2-after.png) · [Đúng lại](../runs/gh02/20261128T225048656079Z/3-after.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-03 | GH-04 | ONR | [Nhật ký](../runs/cart/20261128T225104259637Z.json) · [Đầu](../runs/cart/20261128T225104259637Z/1-before.png) · [Đúng](../runs/cart/20261128T225104259637Z/1-after.png) · [Lỗi](../runs/cart/20261128T225104259637Z/2-after.png) · [Đúng lại](../runs/cart/20261128T225104259637Z/3-after.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-04 | GH-05 | ONR | [Nhật ký](../runs/cart/20261128T225115087442Z.json) · [Đầu](../runs/cart/20261128T225115087442Z/1-before.png) · [Đúng](../runs/cart/20261128T225115087442Z/1-after.png) · [Lỗi](../runs/cart/20261128T225115087442Z/2-after.png) · [Đúng lại](../runs/cart/20261128T225115087442Z/3-after.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-05 | GH-06 | ONR | [Nhật ký](../runs/cart/20261128T225126213822Z.json) · [Đầu](../runs/cart/20261128T225126213822Z/1-before.png) · [Đúng](../runs/cart/20261128T225126213822Z/1-after.png) · [Lỗi](../runs/cart/20261128T225126213822Z/2-after.png) · [Đúng lại](../runs/cart/20261128T225126213822Z/3-after.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-06 | GH-07 | ONR | [Nhật ký](../runs/faults/L-06-20261128T225136189827Z.json) · [Đúng](../runs/faults/L-06-20261128T225136189827Z/1.png) · [Lỗi](../runs/faults/L-06-20261128T225136189827Z/2.png) · [Đúng lại](../runs/faults/L-06-20261128T225136189827Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR. Ghi chú: ảnh có thêm iPhone trong giỏ, khác trạng thái đầu GH-07 (Samsung ×1) |
| L-07 | TT-03 | ONR | [Nhật ký](../runs/faults/L-07-20261128T225141186111Z.json) · [Đúng](../runs/faults/L-07-20261128T225141186111Z/1.png) · [Lỗi](../runs/faults/L-07-20261128T225141186111Z/2.png) · [Đúng lại](../runs/faults/L-07-20261128T225141186111Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-08 | TK-03 | ONR | [Nhật ký](../runs/faults/L-08-20261128T225147789093Z.json) · [Đúng](../runs/faults/L-08-20261128T225147789093Z/1.png) · [Lỗi](../runs/faults/L-08-20261128T225147789093Z/2.png) · [Đúng lại](../runs/faults/L-08-20261128T225147789093Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý ONR |
| L-09 | DN-01 | NLE | [Nhật ký](../runs/faults/L-09-20261128T225154484115Z.json) · [Đúng](../runs/faults/L-09-20261128T225154484115Z/1.png) · [Lỗi](../runs/faults/L-09-20261128T225154484115Z/2.png) · [Đúng lại](../runs/faults/L-09-20261128T225154484115Z/3.png) | Đúng và lỗi khớp; ảnh Đúng lại chỉ hiện màn hình đang tải "AuraMart…", không thấy trang Tài khoản | Đồng ý NLE cho bản lỗi. Cần chụp lại ảnh Đúng lại khi trang đã ổn định |
| L-10 | SP-01 | NLE | [Nhật ký](../runs/faults/L-10-20261128T225202607871Z.json) · [Đúng](../runs/faults/L-10-20261128T225202607871Z/1.png) · [Lỗi](../runs/faults/L-10-20261128T225202607871Z/2.png) · [Đúng lại](../runs/faults/L-10-20261128T225202607871Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý NLE |
| L-11 | TT-01 | NLE | [Nhật ký](../runs/faults/L-11-20261128T225208438510Z.json) · [Đúng](../runs/faults/L-11-20261128T225208438510Z/1.png) · [Lỗi](../runs/faults/L-11-20261128T225208438510Z/2.png) · [Đúng lại](../runs/faults/L-11-20261128T225208438510Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý NLE |
| L-12 | TT-04 | NLE | [Nhật ký](../runs/faults/L-12-20261128T225213906479Z.json) · [Đúng](../runs/faults/L-12-20261128T225213906479Z/1.png) · [Lỗi](../runs/faults/L-12-20261128T225213906479Z/2.png) · [Đúng lại](../runs/faults/L-12-20261128T225213906479Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý NLE |
| L-13 | TT-04 | CRASH | [Nhật ký](../runs/faults/L-13-20261128T225226788773Z.json) · [Đúng](../runs/faults/L-13-20261128T225226788773Z/1.png) · [Lỗi](../runs/faults/L-13-20261128T225226788773Z/2.png) · [Đúng lại](../runs/faults/L-13-20261128T225226788773Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý CRASH |
| L-14 | GH-03 | CRASH | [Nhật ký](../runs/faults/L-14-20261128T225232307857Z.json) · [Đúng](../runs/faults/L-14-20261128T225232307857Z/1.png) · [Lỗi](../runs/faults/L-14-20261128T225232307857Z/2.png) · [Đúng lại](../runs/faults/L-14-20261128T225232307857Z/3.png) | Đã xem ảnh và nhật ký lượt 28/11: đúng → lỗi → đúng lại khớp | Đồng ý CRASH |
| L-15 | TK-01 | CRASH | [Nhật ký](../runs/faults/L-15-20261128T225237929448Z.json) · [Đúng](../runs/faults/L-15-20261128T225237929448Z/1.png) · [Đúng lại](../runs/faults/L-15-20261128T225237929448Z/3.png) | Đúng và đúng lại khớp; bản lỗi không có ảnh, nhật ký ghi page.crash | Khớp nhật ký. Ghi chú: crash do công cụ chủ động gây (harness_triggered), đề nghị không tính là lỗi ứng dụng trong thực nghiệm |

## Các ca phản hồi chậm

Thử với độ trễ 4 giây được chèn tại phản hồi mạng. CH-03 có màn hình chờ do trình thử tạo. CH-02 dùng từ khóa Samsung phù hợp danh mục AuraMart. Thời hạn cho CH-01 là 10 giây, CH-02 và CH-03 là 20 giây vì có điều hướng. Kiểm tra lại định nghĩa ca và xác nhận nhãn độc lập.

| Mã | Thời gian ghi nhận | Bằng chứng | Trang xác minh |
| --- | --- | --- | --- |
| CH-01 | 5.478 giây trên 10 giây | [Ảnh](../runs/slow/20261128T225619718385Z/CH-01.png) · [Nhật ký](../runs/slow/20261128T225619718385Z/results.json) | Khớp: biểu tượng giỏ hiện 1, PASS trong hạn |
| CH-02 | 5.028 giây trên 20 giây | [Ảnh](../runs/slow/20261128T225619718385Z/CH-02.png) · [Nhật ký](../runs/slow/20261128T225619718385Z/results.json) | Khớp: kết quả đầu là Samsung Galaxy S23 Ultra, PASS trong hạn |
| CH-03 | 4.351 giây trên 20 giây | [Ảnh](../runs/slow/20261128T225619718385Z/CH-03.png) · [Nhật ký](../runs/slow/20261128T225619718385Z/results.json) | Khớp: ảnh trong lúc chờ có "Đang xử lý đơn hàng…", ảnh cuối là trang Đơn hàng, PASS trong hạn |

Màn hình chờ CH-03: [Ảnh trong lúc chờ](../runs/slow/20261128T225619718385Z/CH-03-wait.png).

## Trạng thái đầu 25 ca

[Bảng chuẩn bị 25 ca](../runs/fixtures/20261128T224855796849Z/results.json) ghi URL, loại phiên và giỏ hàng. Ảnh từng trạng thái đầu nằm cùng thư mục và đặt tên theo mã ca. Trạng thái prepared thể hiện việc chuẩn bị tự động đã qua các kiểm tra trong script. Kết quả này cần Trang đối chiếu với mô tả ca và xác minh thao tác bản đúng, bản lỗi.

Những điểm cần Trang và Thịnh chốt trước khi khóa ca:

- GH-01 và SP-02: khi giỏ trống, ảnh giao diện hiện không có số 0 trên biểu tượng giỏ. Cần thống nhất bằng chứng quan sát số lượng 0 hoặc điều chỉnh giao diện.
- TT-05: trang giỏ trống hiện thông báo giỏ trống và không có nút thanh toán như mô tả ca gốc. Cần chốt thao tác và kỳ vọng phù hợp.
- TK-01, TK-03 và CH-02: điều chỉnh từ dữ liệu quần áo trong bản gốc sang sản phẩm điện tử và từ khóa/danh mục thực tế của AuraMart.
- DN-01 và TT-03: dùng đích đăng nhập và bước xem lại thực tế của AuraMart như đã ghi ở nhật ký của Thịnh.
- L-07 và L-15 được chương trình thử can thiệp trực tiếp sau thao tác. L-15 là crash do công cụ chủ động kích hoạt, cần đánh giá tính phù hợp trước khi đưa vào thực nghiệm.

## Kết luận của Trang

- Số biến thể đã kiểm tra độc lập: 15 / 15 (trên ảnh và nhật ký lượt 28/11, chưa tự chạy lại). 14/15 khớp đủ; L-09 thiếu ảnh Đúng lại.
- Số ca phản hồi chậm đã xác minh: 3 / 3.
- Ca hoặc bằng chứng cần sửa: chụp lại ảnh Đúng lại của L-09; làm rõ trạng thái đầu L-06; L-15 là crash do công cụ gây, đề nghị không tính là lỗi ứng dụng.
- Họ tên và ngày xác minh: Trang, 06/12/2026.
