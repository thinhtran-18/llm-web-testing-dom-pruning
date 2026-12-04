# Kế hoạch bước 7: Đo và kiểm soát token

Mục tiêu: đo đúng lượng token DOM gửi cho Gemini, áp dụng ngân sách công bằng cho A/B và ghi kết quả đủ rõ để kiểm tra lại. Đã thực hiện phần kỹ thuật và ma trận đo; kết quả ở `docs/bao-cao-do-token-dom.md`. Các dấu hoàn thành bên dưới chỉ phần kiểm tra thực tế do Codex thực hiện, không phải xác nhận của thành viên hay kết luận khoa học.

## 7.1. Kiểm tra đường đi dữ liệu
- [x] Đối chiếu bộ lọc Huy, `SnapshotPruner`, runner, Oracle và lời gọi Gemini; xác định chính xác dữ liệu trước/sau nào được gửi cho Agent và dữ liệu nào chỉ dùng cho Oracle.
- [x] Ghi rõ chuỗi DOM cuối cùng sau khi lọc, che dữ liệu và chuyển thành JSON; tránh đếm trên chuỗi khác chuỗi sử dụng thực tế.

## 7.2. Xác minh bộ đếm
- [x] Kiểm tra `count_tokens` của SDK với đúng mô hình và chuỗi DOM cuối cùng, thử tiếng Việt, ký tự đặc biệt, DOM rỗng và DOM dài.
- [x] So sánh bộ đếm regex của Huy, số byte UTF-8 và kết quả Gemini; ghi rõ regex chỉ là ước lượng, byte không phải token. Thử số 90 chỉ là kiểm tra cơ chế.
- [x] Nếu API đếm lỗi hoặc quá hạn, ghi nguyên nhân và không báo số ước lượng là số Gemini.

## 7.3. Chọn và áp dụng trần
- [x] Đo kích thước DOM thực tế của ba ca; chọn và công bố trần token DOM chung cho A/B, dựa vào dữ liệu và khả năng mô hình. Đặt giới hạn byte riêng làm hàng rào an toàn, ghi rõ đơn vị.
- [x] Áp dụng và kiểm tra trần cho mỗi snapshot trước và sau cần lọc; đo lại chuỗi cuối sau khi cắt, không dùng số token tính bằng cách cộng từng nút.
- [x] Khi cụm hành động hoặc bằng chứng tối thiểu vượt trần, dừng an toàn, ghi lý do vượt ngân sách; thiếu bằng chứng phải là INCONCLUSIVE, không tự suy đoán PASS/FAIL.

## 7.4. Ghi số liệu có thể đối chiếu
- [x] Mỗi lượt lưu mã ca, biến thể, A/B, thời điểm trước/sau, mã quan sát, phiên bản mô hình/prompt/mã, số nút, số byte, token DOM, trần và phương pháp đếm.
- [x] Ghi riêng usage do Gemini trả về cho toàn bộ yêu cầu và phản hồi, số lần gọi generate và count, cùng trạng thái lỗi; không cộng lẫn token DOM với tổng prompt. Dữ liệu không có thì ghi không có.
- [x] Không ghi API key, mật khẩu hoặc DOM chưa che vào log; phân quyền và vị trí lưu kết quả theo quy định dự án.

## 7.5. Kiểm thử và chạy đối chiếu
- [x] Kiểm thử ranh giới bằng trần, dưới/vượt trần, bằng chứng tối thiểu quá lớn, API lỗi, timeout, trùng nút và dữ liệu nhạy cảm; xác nhận trước/sau dùng cùng quy ước.
- [x] Chạy DN-01, GH-02, TT-03 và các biến thể với cấu hình được ghi cố định; cùng ca, trạng thái ban đầu, mô hình, prompt, trần, thời gian và ngân sách gọi cho A/B. Ghi riêng lượt thất bại hoặc thiếu bằng chứng, không loại âm thầm.
- [x] Tính và trình bày so sánh token DOM theo từng ca và tổng hợp, số lượt hợp lệ, chi phí gọi và tỉ lệ thiếu bằng chứng; chỉ kết luận trong phạm vi dữ liệu thu được.

## 7.6. Đối chiếu và nghiệm thu
- [x] Kiểm tra tích hợp với bộ lọc của Huy và Oracle của Mai, ghi người thực hiện đối chiếu thực tế; không ghi thành viên đã xác nhận nếu họ chưa tự xem.
- [x] Xác minh nhãn độc lập theo kế hoạch thực nghiệm; ghi rõ người xác minh và bất đồng. Chạy lại kiểm thử toàn bộ và lưu báo cáo dễ hiểu, cấu hình, kết quả và phần còn hạn chế.
- [x] Nghiệm thu khi số token đối chiếu được, cả trước/sau tuân trần đã công bố, lỗi vượt trần và thiếu bằng chứng được xử lý an toàn, log không lộ bí mật, kiểm thử đạt và báo cáo phản ánh đủ các lượt chạy.

## Các tệp dự kiến liên quan
- `src/webtest/pruning/adapter.py`: lọc và chuyển DOM thành chuỗi; hiện cắt theo byte trước khi đếm token.
- `src/webtest/pruning/pruner.py`, `tokenizer.py`: bộ lọc Huy và bộ đếm regex ước lượng.
- `src/webtest/agent/llm.py`: gọi Gemini, đếm token và nhận usage.
- `src/webtest/runner/loop.py`, `oracle_adapter.py`, `logging.py`: điều phối, Oracle, log.
- `run_agent.py`: cấu hình chạy; `tests/test_step6_pruning_oracle.py`, `tests/test_step6_llm.py` và các kiểm thử liên quan: kiểm chứng.
- `docs/thinh_gd_1+2.md`: cập nhật giải thích và kết quả sau khi thực hiện.

Lưu ý: bước 6 vẫn có các lượt chưa kết luận; số liệu bước 7 không tự biến những lượt đó thành kết quả hợp lệ cho thực nghiệm.

## Kết quả đối chiếu sau thực hiện

141 kiểm thử đạt; 9/9 ca/biến thể xác minh tự động; 36 phép đo cùng snapshot; 36 lượt Gemini A/B có lặp. Nhãn được kiểm qua trạng thái trực tiếp ngoài DOM lọc và đã ghi rõ nguồn xác minh bổ sung. Chưa có xác nhận độc lập của chính thành viên; hai lần lặp và các lượt API lỗi chưa đủ cho kết luận nghiên cứu chính. Chi tiết cùng tệp bằng chứng ở `bao-cao-do-token-dom.md`.
