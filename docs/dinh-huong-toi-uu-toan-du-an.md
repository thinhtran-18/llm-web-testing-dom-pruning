# Định hướng tối ưu toàn dự án — 03/12/2026

Đây là lựa chọn kiến trúc đề xuất dựa trên mục tiêu trong README; chưa phải xác nhận đã triển khai đầy đủ.

## Mục tiêu cần tối ưu

Phát hiện lỗi đúng và giữ đủ bằng chứng trong giới hạn tài nguyên đã công bố. Đánh giá đồng thời độ đúng, số lượt có thể kết luận, token, thời gian và chi phí. Không chọn phương pháp chỉ vì ít token hoặc vì một lượt PASS.

## Cách làm được chọn

1. Giữ Python + Google GenAI SDK + Playwright, một Agent có vòng lặp quan sát, Oracle theo quy tắc và runner kiểm soát thao tác. Chưa thêm nhiều Agent hoặc ảnh vào đầu vào chính; ảnh và trace phục vụ hậu kiểm.
2. Dùng một cách biểu diễn DOM gọn cho cả A/B, chỉ giữ định danh, vai trò, tên, ngữ cảnh, giá trị và thuộc tính cần thao tác/đánh giá. Che bí mật trước cả đếm và gửi mô hình. Kiểm tra cách biểu diễn không bỏ nội dung cần thiết cho điều kiện.
3. Dùng token mô hình làm ngân sách nghiên cứu; byte là hàng rào kích thước riêng. Ghi token của khối DOM cuối cùng và usage toàn yêu cầu riêng. Không cộng token DOM vào usage đầu vào vì sẽ đếm trùng; token khối DOM đo riêng không nhất thiết cộng khớp từng phần của prompt do cách ghép và định dạng.
4. Chọn nút bằng thuật toán cục bộ, đếm chuỗi ứng viên đã che bằng bộ đếm phù hợp mô hình. Nếu quá trần, loại nhóm phụ theo thứ tự cố định rồi đếm lại, giới hạn số lần đếm. Có thể lưu lại kết quả đếm theo đúng model và chuỗi để tránh đếm lặp. Không giả định số token của cả chuỗi bằng tổng từng nút.
5. Giữ cùng trần token DOM cho A/B trên mỗi quan sát; thời gian, số lần gọi và đầu ra mô hình cũng có giới hạn chung theo ca. Tính cả thời gian đếm vào thời gian thực thi và ghi riêng chi phí đếm. Không ép hai lượt phải tiêu thụ số token thực tế bằng nhau.
6. Khi bằng chứng tối thiểu không vừa ngân sách, ghi chưa đủ bằng chứng hoặc vượt ngân sách; không tự tăng trần cho B hoặc đọc DOM đầy đủ để cứu kết luận gốc.
7. Đánh giá bộ lọc trên cùng snapshot đã lưu trước, rồi đánh giá Agent đầu-cuối trên ứng dụng được reset. Hai phép đo bổ sung nhau: snapshot giúp tách ảnh hưởng bộ lọc; chạy thật cho biết hệ thống thực tế có hoàn thành và phát hiện lỗi hay không.

## Thứ tự triển khai tiếp

- Sửa lẫn đơn vị byte/token, thống nhất chuỗi được che/đếm/gửi; kiểm tra phiên bản SDK và model đã chọn trước khi đổi tokenizer hay API.
- Xác minh fixture, biến thể lỗi và nhãn; tách lỗi API/hạ tầng, thao tác Agent, thiếu bằng chứng và lỗi ứng dụng. Báo tất cả lượt đã chạy, không âm thầm bỏ lượt chưa kết luận.
- Chọn vài mức trần từ phân bố kích thước/bằng chứng trên tập phát triển, rồi cố định trước tập đánh giá; không điều chỉnh theo kết quả A/B để làm một phương án đẹp hơn.
- Chạy đối chiếu có lặp với cùng cấu hình và trạng thái đầu, cân bằng thứ tự A/B; báo tỉ lệ phát hiện lỗi, cảnh báo sai, tỉ lệ có kết luận và chi phí/thời gian mỗi ca. Khi dữ liệu đủ mới xem xét mở rộng ca, nhiều Agent hoặc đầu vào ảnh.

Nguồn kỹ thuật về đếm token và usage: https://ai.google.dev/gemini-api/docs/tokens . Quy tắc nghiên cứu lấy từ README và tài liệu giai đoạn 1 trong repo.
