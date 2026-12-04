# Kế hoạch bước 9 — đối soát nhãn và tính chỉ số

**Trạng thái ngày 04/12/2026: hoàn thành phần kỹ thuật và đối soát tự động. Xem [báo cáo bước 9](bao-cao-doi-soat-va-chi-so.md). Nhãn chưa được thành viên ký xác nhận vẫn giữ đúng trạng thái.**

Mục tiêu: mỗi con số A/B phải truy được về kết luận gốc, nhãn đã xác minh và đúng mẫu số. Không tính chưa kết luận thành báo lỗi nhầm; không gộp phát hiện lỗi với gọi đúng loại lỗi; không gộp tỷ lệ giữ bằng chứng với tỷ lệ lượt không thiếu bằng chứng.

Đã xem mã `measurement.py`, báo cáo bước 7–8 và phiếu xác minh của Trang. Mã bước 7 đã không tính INCONCLUSIVE trên bản đúng là cảnh báo sai. Bước 9 chuẩn hóa quy tắc trên tất cả nguồn dữ liệu. Bản báo cáo Vân nhắc trong ảnh chưa có bản văn tương ứng trong các tệp Markdown đã tìm trong repo; khi triển khai cần tìm đúng bản nguồn trước khi sửa, không sửa theo suy đoán.

## 9.1. Chọn bộ dữ liệu và giữ nguồn gốc

- [x] Lập danh mục các lượt bước 7–8: thư mục, mã lượt, ca, biến thể, A/B, lần lặp, nhóm verification/scripted/LLM, model/prompt/mã, cấu hình và đường dẫn verdict gốc.
- [x] Phân biệt lượt được lên lịch, lượt bắt đầu, lượt chưa chạy và lượt có kết quả. Không suy rằng một dòng lỗi setup tương đương một ca ứng dụng đã được kiểm.
- [x] Giữ ma trận gốc và bổ sung thành các tập riêng; không cộng 94 dòng thành 94 ca độc lập. Đánh dấu chạy lại liên kết tới lượt gốc bằng `rerun_of`; không chọn lượt thành công nhất để thay lượt cũ.
- [x] Tạo manifest chỉ đọc và hash dữ liệu đầu vào. Các quy tắc đang lập là quy tắc cho phân tích hồi cứu dữ liệu đã thu, không được mô tả như đã đăng ký trước khi chạy các lượt cũ.

Đầu ra: danh mục dữ liệu có thể kiểm lại, biết rõ bảng nào dùng lượt nào.

## 9.2. Chuẩn hóa nhãn ứng dụng và đáp án Oracle

- [x] Tạo bảng nhãn có `application_label` (bản đúng/ONR/NLE/CRASH), `expected_oracle`, trạng thái xác minh, người/công cụ xác minh, bằng chứng và phiên bản nhãn.
- [x] Giữ riêng nhãn dự kiến của biến thể với lỗi đã thực sự xuất hiện. Có cờ đã tới thao tác chính và đã tiêm lỗi; chưa tiêm được lỗi không tự có nhãn lỗi thật.
- [x] `FILTERED` của bước 8: ứng dụng vẫn đúng, đáp án Oracle là INCONCLUSIVE vì thiếu bằng chứng. `PAGEERROR_ONLY`: không tự là lỗi ứng dụng hoặc CRASH. Không phân loại hai trường hợp này chỉ dựa tên biến thể.
- [x] Đối chiếu ảnh/log/trạng thái trực tiếp; nhãn chưa chắc chắn hoặc bất đồng giữ UNVERIFIED/DISPUTED và thống kê số lượng. Không dùng verdict Agent/Oracle làm nhãn chuẩn cho chính lượt đó.
- [x] Phân biệt xác minh tự động với xác nhận của thành viên. Không ký thay Trang, Mai hoặc Vân. Cần xác nhận nhãn riêng trước thực nghiệm nghiên cứu chính.

Đầu ra: bảng nhãn có bằng chứng, tránh vòng lặp “hệ thống bảo đúng nên nhãn là đúng”.

## 9.3. Chốt quy tắc TP/FP/FN và chưa kết luận

Một cảnh báo lỗi ứng dụng là kết luận ONR, NLE hoặc CRASH. PASS là kết luận đạt. INCONCLUSIVE là chưa đủ căn cứ; AGENT_ERROR/INFRA_ERROR hoặc lý do tương ứng là nguyên nhân vận hành, không mặc định là cảnh báo ứng dụng.

| Thực tế đã xác minh | Hệ thống trả | Cách ghi |
|---|---|---|
| Bản đúng | PASS | TN — xác nhận đúng bản chuẩn |
| Bản đúng | ONR/NLE/CRASH | FP — báo lỗi nhầm |
| Bản đúng | INCONCLUSIVE | U_clean — chưa kết luận, không phải FP và không gọi là TN đã xác nhận |
| Có lỗi thật | ONR/NLE/CRASH | TP về phát hiện có lỗi; kiểm riêng gọi đúng loại hay không |
| Có lỗi thật | PASS | Bỏ sót — FN |
| Có lỗi thật | INCONCLUSIVE do thiếu bằng chứng | Bỏ sót trong recall đầu-cuối, đồng thời ghi U_fault và nguyên nhân |
| Chưa xác minh được nhãn/chưa tới điểm tiêm | Bất kỳ | Không gán TP/FP tùy tiện; giữ trong bảng toàn lượt và chỉ số thực hiện kịch bản |

- [x] Viết quy tắc thành mã dùng chung, có phiên bản; xử lý chuẩn hóa nhãn `Crash`/`CRASH` mà không đổi nghĩa.
- [x] Phân loại lỗi vận hành theo tiêu chí trước khi tính lại: lỗi trước khi có cơ hội đánh giá ứng dụng; lỗi sau khi lỗi thật đã xuất hiện; lỗi Agent và mất bằng chứng do lọc. Không loại mọi lượt API lỗi để làm recall tốt lên. Nếu lỗi thật đã được xác minh mà pipeline không phát hiện được, giữ là bỏ sót trong chỉ số đầu-cuối tương ứng.
- [x] Báo bảng mọi lượt cùng số được tính/không được tính và lý do; mọi chạy lại tạo attempt mới, không ghi đè.

## 9.4. Chốt công thức và mẫu số

- [x] Precision phát hiện lỗi = TP / (TP + FP).
- [x] Recall trên lỗi đã xác minh = TP / N_fault_verified, trong đó mẫu số gồm cả lỗi bị trả PASS và lỗi bị trả INCONCLUSIVE. Ghi rõ tập hợp hợp lệ, trạng thái hạ tầng và số liệu bị loại theo quy tắc ở 9.3.
- [x] F1 của phép phát hiện này = 2 × Precision × Recall / (Precision + Recall). Không tự thay số thiếu bằng 0; nếu mẫu số không xác định thì ghi N/A và lý do.
- [x] Tỷ lệ cảnh báo sai trên toàn bản chuẩn hợp lệ = FP / N_clean_valid. N_clean_valid gồm PASS, cảnh báo và chưa kết luận; INCONCLUSIVE không tăng tử số. Ghi tên rõ là `FPR_all_valid_normals` để tránh nhập nhằng với FPR chỉ trên các lượt có kết luận.
- [x] Nếu báo FPR trên các lượt có kết luận, dùng FP / (FP + TN_PASS) và tên `FPR_decided`; luôn trình bày cùng độ phủ kết luận. Không dùng công thức FP/(FP+TN_PASS) nhưng lại ghi mẫu số bao gồm U_clean.
- [x] Tỷ lệ có kết luận = số PASS/ONR/NLE/CRASH / toàn bộ attempt thuộc tập đang báo. Ghi riêng tỷ lệ chưa kết luận và nguyên nhân.
- [x] Tỷ lệ phát hiện trên kịch bản lỗi được giao = số kịch bản có lỗi thật được phát hiện / số kịch bản lỗi được giao. Số chưa kích hoạt được lỗi vẫn ở mẫu số này; không gọi đó là recall trên lỗi đã thực sự xuất hiện. Báo kèm tỷ lệ tới điểm kiểm/tiêm được lỗi.
- [x] Ma trận phân loại: hàng là nhãn ứng dụng, cột PASS/ONR/NLE/CRASH/INCONCLUSIVE, kèm lỗi vận hành riêng. “Lỗi ONR bị gọi CRASH” là phát hiện được lỗi nhưng phân loại sai, không phải gọi đúng CRASH.
- [x] Báo đúng loại trên toàn lỗi đã xác minh và đúng loại trong số TP thành hai tỷ lệ có tên/mẫu số riêng.

Ví dụ kiểm tay: 10 bản chuẩn gồm 6 PASS, 1 cảnh báo ONR và 3 INCONCLUSIVE. Cảnh báo sai toàn bộ bản chuẩn là 1/10 = 10%; tỷ lệ có kết luận là 7/10 = 70%; cảnh báo sai chỉ trên lượt có kết luận là 1/7. Ba INCONCLUSIVE không phải ba FP.

## 9.5. Định nghĩa độ phủ bằng chứng

- [x] Lập danh sách bằng chứng cần cho từng điều kiện và từng thời điểm. Không yêu cầu bằng chứng trước khi điều kiện chỉ cần phần tử xuất hiện sau; điều kiện tăng/giảm và `initial_present` có yêu cầu trước riêng.
- [x] Định nghĩa mỗi đơn vị bằng chứng bằng ca/bước/điều kiện/thời điểm/đối tượng/phạm vi. Bằng chứng hợp lệ phải có nguồn đúng và proof cần thiết; bản ghi cũ, mơ hồ hoặc sai phạm vi không tính là giữ đủ.
- [x] Độ phủ bằng chứng cần thiết = số đơn vị hợp lệ giữ được sau lọc / số đơn vị cần theo hợp đồng đã chốt. Báo từng ca và tổng hợp có trọng số rõ ràng; không đếm mọi node DOM thành bằng chứng cần thiết.
- [x] Với danh sách, cần tính cả chứng cứ phạm vi đầy đủ và các dòng trong phạm vi đã định. Không cho 1/1 PASS chỉ vì một dòng được giữ trong danh sách 12 dòng. Với vắng mặt, proof chứng minh vắng thật là một đơn vị hợp lệ.
- [x] Tách phép đo trên snapshot đủ điều kiện đánh giá khỏi ca crash/không thu được dữ liệu; các trường hợp đó có tỷ lệ thu thập và lý do riêng, không ngầm coi bằng chứng không cần thiết.
- [x] Tỷ lệ lượt không gặp thiếu bằng chứng là một phép đo khác. Lượt không có MissingEvidence nhưng bị lỗi API chưa chạm Oracle không được xem là đã chứng minh đủ bằng chứng; ghi NOT_REACHED và mẫu số rõ.
- [x] Nếu log cũ không đủ để xác định mẫu số/phạm vi hoặc phần bị lọc mất thì ghi N/A. Không suy độ phủ bằng chứng từ việc verdict khác INCONCLUSIVE. Chỉ thu bổ sung dữ liệu ở lượt mới khi thật sự cần.

Ví dụ: giữ đủ 3/4 đơn vị bằng chứng là 75%, nhưng vì thiếu một bằng chứng bắt buộc nên lượt vẫn chưa thể kết luận. Hai chỉ số không thay thế nhau.

## 9.6. Kiểm công thức bằng dữ liệu nhỏ

- [x] Viết bộ dữ liệu kiểm tay cho FP trên bản đúng, U_clean, FN do thiếu bằng chứng, gọi sai loại, lỗi chưa được tiêm, lỗi API trước/sau thao tác và nhãn chưa xác minh.
- [x] Kiểm mẫu số bằng 0, không có cảnh báo, toàn bộ chưa kết luận, nhãn hoa/thường, ID trùng, nhiều lần chạy lại và bằng chứng vắng/list.
- [x] Bảo đảm mỗi attempt có đúng một kết luận gốc; các nhóm đếm khớp tổng, không đếm U_fault hai lần trong tổng lỗi.
- [x] Chạy hồi quy kiểm thử bước 7–8; mốc hiện có là 198 bài, số mới phụ thuộc các tình huống thêm.

Đầu ra: công thức kiểm chứng được bằng bảng nhỏ trước khi áp dụng lên dữ liệu lớn.

## 9.7. Tính lại và đối chiếu A/B

- [x] Chuẩn hóa dữ liệu bước 7 và bước 8 bằng adapter riêng, giữ các tên trường gốc để truy nguồn. Không gộp verification, scripted và LLM thành một phép đo.
- [x] Giữ ma trận gốc và bổ sung riêng; ghép cặp A/B theo ca, biến thể, trạng thái đầu, phiên bản mã/model/prompt, trần, chính sách chờ và lần lặp. Cặp thiếu hoặc không tương thích phải có danh sách, không tự ghép với lượt thành công khác.
- [x] Xuất chỉ số mỗi ca, mỗi loại lỗi và từng cấu hình; nêu số attempt, số ca riêng biệt, số nhãn đã xác minh, số lỗi đã kích hoạt và số lượt chưa kết luận.
- [x] Đo token/thời gian cùng kết quả chức năng, không xếp hạng chỉ dựa token. Usage thiếu giữ là chưa biết. Không trộn kết quả các phiên bản step7-v1/step8-v1 rồi coi là cùng một cấu hình.
- [x] Ghi cả tỷ lệ trên toàn attempt và trên cặp đủ điều kiện, giải thích chênh lệch. Với số lần lặp hiện ít, ưu tiên mô tả và bảng đếm; không coi các dòng lặp là các ca độc lập để kết luận thống kê mạnh.

## 9.8. Báo cáo, phiếu đối chiếu và nghiệm thu

- [x] Xuất CSV kiểm từng lượt, JSON chỉ số, bảng phân loại, báo cáo Markdown và trang HTML; mỗi chỉ số có tử số/mẫu số và liên kết bằng chứng.
- [x] Tìm đúng bản báo cáo Vân để cập nhật quy tắc MissingEvidence/FP; nếu chưa có nguồn trong repo, tạo bản quy tắc thay thế và ghi việc đối chiếu tài liệu gốc còn chờ, không tự nhận đã sửa tài liệu đó.
- [x] Ghi vai trò Mai (kết luận), Huy (bằng chứng), Trang (nhãn), Vân (chỉ số), Thịnh (tích hợp). Lập phiếu xem lại; chỉ ghi công việc/xác nhận thực sự đã có.
- [x] Cập nhật `docs/bao-cao-doi-soat-va-chi-so.md` và nhật ký tổng hợp bằng ngôn ngữ dễ hiểu, có ví dụ và cây tệp; giữ nguyên báo cáo cũ và ghi phiên bản tính lại.

Nghiệm thu kỹ thuật khi: công thức qua kiểm thử; bảng nhãn truy được nguồn; không tính U_clean thành FP; lỗi thật không phát hiện không bị bỏ khỏi recall đầu-cuối chỉ vì thiếu bằng chứng; gọi sai loại hiển thị đúng; độ phủ bằng chứng có định nghĩa/mẫu số hoặc N/A; lỗi môi trường và chạy lại có lịch sử; bảng A/B không trộn các nhóm không tương thích. Nhãn chưa được thành viên xác nhận được ghi rõ, không dùng kết quả tự động thay cho xác nhận nghiên cứu độc lập.

## Tệp dự kiến liên quan

```text
contracts/evaluation-record.schema.json     # Dự kiến: bản ghi nhãn/kết luận/lượt tính chỉ số
datasets/labels/                            # Nhãn có trạng thái, nguồn và phiên bản
src/webtest/runner/measurement.py           # Chuẩn hóa chỉ số dùng chung
src/webtest/evaluation/                     # Chỉ thêm nếu cần tách module ghép nhãn/coverage khỏi runner
report_step7.py                             # Nguồn/adapter đối chiếu số liệu bước 7
report_step8.py                             # Giữ riêng số liệu kiểm Oracle bước 8
run_step9.py                                # Dự kiến: đọc manifest, ghép nhãn, tính, xuất báo cáo
tests/test_step9_metrics.py                 # Dự kiến: bảng kiểm tay và mẫu số
tests/test_step9_labels.py                  # Dự kiến: nhãn, ID, chạy lại và nguồn dữ liệu
tests/test_step9_evidence.py                # Dự kiến: proof, list, vắng và dữ liệu không đủ
docs/quy-tac-danh-gia.md                    # Dự kiến: định nghĩa chỉ số bằng ví dụ
docs/bao-cao-doi-soat-va-chi-so.md                      # Dự kiến: kết quả tính lại, cây tệp, giới hạn
runs/evaluation/<mã-phân-tích>/             # Dự kiến: manifest, bảng đối chiếu, chỉ số và HTML
```

Ưu tiên Python, thư viện chuẩn và unittest hiện có; bước 9 chủ yếu xử lý dữ liệu đã lưu, chưa cần gọi lại Gemini hoặc chạy lại toàn bộ trình duyệt. Chỉ thêm công cụ thống kê khi có yêu cầu phân tích tương ứng và đủ dữ liệu.

Tham khảo công thức nhị phân: [scikit-learn — precision, recall và F-measure](https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-f-measure-metrics). Cách xử lý INCONCLUSIVE và các mẫu số mở rộng ở trên là quy ước riêng được đề xuất cho dự án có quyền chưa kết luận, không phải mặc định nhị phân của thư viện.

## Đối chiếu hoàn thành

239 kiểm thử đạt; 130 lượt có nguồn và hash; lịch chạy đủ ô; 58 cặp cấu hình tương thích, 42 cặp cùng nhãn; giữ10 liên kết chạy lại. Nguồn Vân đã tìm thấy và được chú giải trong quy-tac-danh-gia.md, không sửa bản Downloads. Không gọi Gemini để phân tích. Các dấu hoàn thành là công việc do Codex thực hiện, không thay chữ ký thành viên hoặc kết luận nghiên cứu chính.
