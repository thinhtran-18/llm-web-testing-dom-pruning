# Công việc của Thịnh — giai đoạn 1 và 2

Cập nhật 04/12/2026. Mục tiêu của tài liệu này là giúp nhóm đọc được cấu trúc, quy trình và trạng thái bàn giao. Phần kỹ thuật đã được kiểm tra; nghiệm thu chung còn chờ thành viên xác minh, người khác chạy lại từ gói và ký biên bản.

## Cấu trúc thư mục và tài liệu chính

```text
llm-web-testing-dom-pruning/
├── contracts/                  # Schema ca, lệnh, quan sát và kết quả đánh giá
├── datasets/cases/             # JSON ca mẫu và ca AuraMart
├── datasets/labels/            # Nhãn mẫu, không thay xác minh thủ công
├── demo/                       # Demo, chuẩn bị fixture và mô phỏng lỗi AuraMart
├── src/webtest/
│   ├── browser/                # Playwright, snapshot và ánh xạ đối tượng
│   ├── pruning/                # Bốn cách chọn DOM và bộ nối A/B
│   ├── agent/                  # Agent có kịch bản và Agent Gemini
│   ├── runner/                 # Thực thi, chờ, Oracle, an toàn và log
│   └── evaluation/             # Ghép nhãn, bằng chứng và tính chỉ số
├── tests/                      # Kiểm thử các hợp đồng và mô-đun
├── run_agent.py                # Chạy Agent trên ca và biến thể
├── run_step7.py / report_step7.py # Đo token và báo cáo thử A/B
├── run_step8.py / report_step8.py # Kiểm Oracle và xuất báo cáo
├── run_step9.py / report_step9.py # Phân tích lại log, nhãn và chỉ số
├── docs/
│   ├── giai-doan-1.md          # Đặc tả, luồng dữ liệu và hợp đồng ban đầu
│   ├── bao-cao-do-token-dom.md # Kết quả và giới hạn đo DOM
│   ├── bao-cao-kiem-tra-oracle.md # Kết quả kiểm Oracle
│   ├── bao-cao-doi-soat-va-chi-so.md # Nguồn, phép ghép và chỉ số
│   ├── quy-tac-danh-gia.md     # Quy tắc step9-v1 và mẫu số
│   ├── trang_xac_minh_giai_doan_2.md # Phiếu Trang, chờ xác minh
│   ├── phieu-doi-soat-buoc-9.md # Phiếu thành viên, tên được mã phân tích sử dụng
│   ├── ke-hoach-nghiem-thu-giai-doan-1-2.md # Việc và điều kiện nghiệm thu
│   ├── bien-ban-nghiem-thu-giai-doan-1-2.md # Kết quả kiểm tra và ô xác nhận
│   ├── danh-muc-ban-giao-giai-doan-1-2.csv # Danh mục đầu ra và người phụ trách
│   └── mau-ket-qua-nghiem-thu.csv # Các cột cần ghi cho từng lượt
└── runs/                       # Log, ảnh và báo cáo cục bộ theo mã đợt
```

Bộ dữ liệu `runs/` đã được bàn giao trên GitHub qua PR #9; các lượt chạy mới vẫn bị bỏ qua cho đến khi được chọn bổ sung. `.local/` không nằm trong Git. Nhật ký dài trước khi rút gọn được lưu tại `.local/archive-documentation-20261204/thinh_gd_1+2.md`. Các tên `run_step...` và phiếu đối soát là đường dẫn kỹ thuật đang được mã, kiểm thử hoặc manifest lịch sử sử dụng; cần lập kế hoạch tương thích trước khi đổi.

## Quy trình tổng quát

Thịnh cùng nhóm xác định phép so sánh → thống nhất hợp đồng và ca → chuẩn bị ứng dụng và dữ liệu reset → xây Agent/runner → nối DOM và Oracle → đo token → kiểm verdict → đối soát nhãn, chỉ số → chuẩn bị nghiệm thu, chạy lại và ký bàn giao. Với mỗi lượt, Runner lấy ca và trạng thái đã reset, cấp DOM đã chọn cho Agent, kiểm lệnh rồi thực thi; Oracle kết luận từ bằng chứng được cấp. DOM đầy đủ và quan sát độc lập dùng cho hậu kiểm, không sửa verdict ban đầu.

## Các phần việc đã thực hiện

### 1. Phép so sánh
Chọn A là lọc theo tác vụ, B là lọc theo tác vụ và điều kiện; giữ chung ca, fixture, model, prompt và trần token. **Vân** cần xác nhận cấu hình và cách so sánh trước thực nghiệm chính; **Huy** đối chiếu bộ lọc với định nghĩa A/B.

### 2. Luồng dữ liệu
Ghi luồng ca → runner → Playwright → snapshot → lọc → Agent → thực thi → Oracle → log. **Huy** xác nhận đầu ra snapshot/lọc; **Mai** xác nhận bằng chứng Oracle; **Trang** và **Vân** dùng nguồn độc lập khi hậu kiểm.

### 3. Hợp đồng ca và lệnh
Chuẩn hóa JSON Schema, mã snapshot và đích; runner kiểm lệnh trước khi thực thi. **Trang** cần đối chiếu ca thật với schema; **Huy** kiểm đích và phạm vi phần tử.

### 4. Ba ca mẫu và quy tắc chờ
Đặc tả giỏ hàng ONR, điều hướng NLE và lưu hồ sơ CRASH; thiếu bằng chứng ghi INCONCLUSIVE. **Mai** duyệt điều kiện và thời hạn; **Trang** duyệt trạng thái đúng/lỗi và bằng chứng.

### 5. Demo, fixture và biến thể
Chuẩn bị AuraMart cục bộ, reset trạng thái và các hook mô phỏng lỗi, lưu ảnh/log. **Trang** cần thực hiện và ghi xác minh độc lập chuỗi chuẩn → lỗi → chuẩn; lỗi mô phỏng không được mô tả là lỗi tự phát.

### 6. Agent và runner
Tích hợp Gemini và Agent viết sẵn, kiểm JSON, snapshot, đích, giới hạn gọi và thời gian; ghi kết quả và xử lý an toàn. **Huy/Mai** cần rà giao diện tích hợp; **Trang** kiểm nhãn; **Vân** dùng log để đối soát. API lỗi và thiếu bằng chứng vẫn được ghi riêng.

### 7. Đo token DOM
Đếm trên chuỗi DOM được cấp, ghi token DOM riêng với byte và usage API; dùng cùng trần A/B. Báo cáo đã lưu 36 lượt Gemini và 36 phép đo snapshot. **Huy** kiểm phần tử và lý do giữ; **Vân** kiểm cách đếm và cấu hình.

### 8. Kiểm Oracle
Kiểm PASS, lỗi, thiếu bằng chứng, crash, trang lỗi và danh sách; lưu 94 dòng gồm các lượt bổ sung. Kiểm riêng Oracle đạt 14/14 ở đợt trước. **Mai** cần tự rà verdict và điều kiện; **Trang** xác minh nhãn ứng dụng.

### 9. Đối soát nhãn và chỉ số
Chuẩn hóa 130 lượt, 58 cặp A/B, 42 cặp đủ nhãn theo báo cáo; giữ nhãn tự động, chưa xác minh và chạy lại riêng. Quy tắc tách U_clean khỏi FP, tách phát hiện lỗi khỏi đúng loại, có tử/mẫu và N/A. **Vân và Mai** cần chốt quy tắc; **Trang** xem các nhãn cần xác minh.

### 10. Chuẩn bị nghiệm thu
Ngày 04/12 chạy lại 239 kiểm thử qua dòng lệnh, tất cả đạt. Phân tích lại 130 lượt/58 cặp, năm bảng dữ liệu khớp bản cũ; đã lập danh mục, mẫu bảng và biên bản. Đây là kiểm tra trên máy hiện tại. Dữ liệu `runs/` đã được đưa lên GitHub và đã tái lập phân tích; dựng AuraMart sạch, trình diễn mới và chữ ký vẫn chưa xong. Mai đã xác nhận phần Oracle qua PR #8, đã hợp nhất; xem [biên bản](bien-ban-nghiem-thu-giai-doan-1-2.md) và [kế hoạch nghiệm thu](ke-hoach-nghiem-thu-giai-doan-1-2.md).

## Việc nhóm cần làm tiếp

- **Trang:** đối chiếu inventory 22/25 ca, xác minh từng biến thể và ghi nguồn bằng chứng.
- **Huy:** kiểm ánh xạ, bốn chế độ DOM và bằng chứng cùng snapshot.
- **Mai:** đã xác nhận kiểm thử và demo Oracle trong PR #8 đã hợp nhất; còn kiểm lại trên AuraMart khi môi trường sẵn sàng.
- **Vân:** rà mẫu bảng, xác nhận phép tính từ log thật, chốt số lần lặp; ba lần/ca mới là đề xuất thử ban đầu.
- **Thịnh:** đóng gói bản mã/ứng dụng/fixture đúng phiên bản và dữ liệu được phép chia sẻ, hướng dẫn dựng môi trường sạch, tổ chức người khác chạy lại và ghi quyết định nghiệm thu.

Các thông số và kết quả thử chỉ áp dụng cho phiên bản, tập ca và điều kiện đã lưu; chưa đủ căn cứ kết luận phương pháp B luôn tốt hơn A.
