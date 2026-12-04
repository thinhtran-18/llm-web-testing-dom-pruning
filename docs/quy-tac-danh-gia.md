# Quy tắc đối soát nhãn và tính chỉ số — bước 9

Phiên bản quy tắc: **step9-v1**, ngày **04/12/2026**. Đây là quy tắc phân tích hồi cứu dữ liệu bước 7–8 đã thu. Không mô tả nó như một quy tắc đã đăng ký trước các lượt chạy cũ.

## 1. Đối chiếu đúng tài liệu nguồn của Vân

Đã đọc bản `C:/Users/Admin/Downloads/Viết báo_11_2026_vân_gd1+2.md`. Phần cần điều chỉnh nằm trong **BÁO CÁO TỔNG KẾT GIAI ĐOẠN 2 → 4. Khó khăn và vấn đề cần tiếp tục hoàn thiện → 2. Bảng quy tắc ánh xạ nhãn Oracle sang TP, FP, FN, TN**, dòng **234–242** của bản đã đọc.

Điểm chưa đúng ở dòng **241**: dòng bản chuẩn gộp “Báo lỗi nhầm (ONR / NLE) hoặc mất bằng chứng (MissingEvidence)” và ghi chung là **FP**. Nếu mất bằng chứng chỉ dẫn tới `INCONCLUSIVE`, chưa có cảnh báo lỗi ứng dụng thì không phải FP. Ngược lại, CRASH bị báo trên bản chuẩn cũng phải tính FP, dù dòng này của tài liệu cũ chưa liệt kê.

Hai chỗ cần làm rõ thêm:

- Dòng **238** chỉ gọi TP khi “Trả về đúng nhãn lỗi”. Cần tách **phát hiện có lỗi** khỏi **phân loại đúng ONR/NLE/CRASH**. Ví dụ lỗi ONR bị gọi NLE là phát hiện có lỗi nhưng gọi sai loại.
- Dòng **242** cho loại mọi `INCONCLUSIVE` do timeout/mạng khỏi mẫu hợp lệ. Không được loại tự động chỉ theo tên lỗi: lỗi thật đã xuất hiện nhưng pipeline không phát hiện được vẫn phải nằm trong chỉ số đầu-cuối tương ứng.

Các dòng **39** và **157** nêu Evidence Coverage nhưng chưa chốt đơn vị bằng chứng, mẫu số và thời điểm trước–sau. Quy tắc tại mục 6 dưới đây bổ sung phần đó.

**Bản Downloads gốc được giữ nguyên.** Tài liệu này là bản quy tắc thay thế/chú giải để nhóm xem lại, không phải tuyên bố đã sửa hoặc được Vân/Mai ký xác nhận trong bản gốc. Mã `src/webtest/runner/measurement.py` trước bước 9 đã không tính `INCONCLUSIVE` trên bản chuẩn thành FP; phần mới cần thống nhất các nguồn và mẫu số, không nên ghi rằng mã cũ mắc đúng lỗi của bảng nguồn.

## 2. Ba loại nhãn phải giữ riêng

| Trường | Ý nghĩa | Ví dụ |
|---|---|---|
| `intended_label` | Loại bản chạy dự định tạo ra | Dự định gây ONR khi xóa hàng |
| `application_label` | Trạng thái ứng dụng đã có bằng chứng xác minh | Samsung thật sự còn sau thao tác đúng và hết hạn: ONR |
| `expected_oracle` | Oracle nên trả gì với bằng chứng được cấp | Ứng dụng đúng nhưng witness bị bỏ: INCONCLUSIVE |

Chỉ nhìn tên biến thể hoặc verdict không đủ để xác nhận nhãn ứng dụng. Chưa tới thao tác chính hoặc chưa tiêm được lỗi thì nhãn lỗi thật có thể vẫn chưa biết.

`FILTERED` của bước 8 là thử **mất bằng chứng**: ứng dụng có thể PASS, còn Oracle cần chưa kết luận. `PAGEERROR_ONLY` gây một ngoại lệ JavaScript; không tự có nghĩa ứng dụng bị CRASH. Các bản crash do harness chủ động kích hoạt phải giữ rõ nguồn, không mô tả như một lỗi tự phát đã phát hiện trong mã ứng dụng.

Mỗi nhãn phải có trạng thái và nguồn: tự động quan sát trực tiếp, tham chiếu bản đã xác minh, người xác nhận, còn bất đồng hoặc chưa xác minh. Tự động xác minh không đồng nghĩa Trang đã tự kiểm tra. Nhãn `UNVERIFIED`/`DISPUTED` không được dùng để tự gán TP/FP.

## 3. Bảng phân loại kết quả

Trong phép **phát hiện có lỗi**, cảnh báo dương tính là ONR, NLE hoặc CRASH. PASS là kết luận đạt; `INCONCLUSIVE` là chưa kết luận. AGENT_ERROR và INFRA_ERROR là lỗi vận hành, không tự là cảnh báo lỗi ứng dụng.

| Nhãn ứng dụng đã xác minh | Kết luận hệ thống | Cách ghi |
|---|---|---|
| PASS | PASS | `TN_PASS`: đã xác nhận bản chuẩn đạt |
| PASS | ONR / NLE / CRASH | `FP`: báo lỗi nhầm |
| PASS | INCONCLUSIVE | `U_clean`: bản chuẩn chưa kết luận, không phải FP và không gọi là TN đã xác nhận |
| PASS | AGENT_ERROR / INFRA_ERROR | Không phát cảnh báo ứng dụng; ghi lỗi vận hành riêng, không tự thành FP hoặc TN đã xác nhận |
| ONR / NLE / CRASH | ONR / NLE / CRASH | `TP` về phát hiện có lỗi; kiểm đúng loại ở bảng riêng |
| ONR / NLE / CRASH | PASS | `FN_PASS`: bỏ sót lỗi thật |
| ONR / NLE / CRASH | INCONCLUSIVE | `FN_UNCONCLUDED`, đồng thời có cờ `U_fault` để giải thích thiếu căn cứ |
| ONR / NLE / CRASH | AGENT_ERROR / INFRA_ERROR | Không phát hiện được lỗi thật: nằm trong phần bỏ sót đầu-cuối; ghi riêng nguyên nhân vận hành |
| Chưa xác minh được nhãn | Bất kỳ | Không gán TP/FP/FN tùy tiện; vẫn giữ attempt và lý do |

`U_fault` là phần chi tiết của các lỗi thật chưa được phát hiện, không cộng thêm lần nữa khi tính tổng FN. Tổng bỏ sót dùng `FN_PASS + FN_UNCONCLUDED`; phần thứ hai có thể gồm INCONCLUSIVE và lỗi vận hành sau khi nhãn lỗi thật đã được xác minh.

## 4. Công thức phải có cả tử số và mẫu số

| Chỉ số | Công thức và cách đọc |
|---|---|
| Precision phát hiện lỗi | `TP / (TP + FP)` — trong các cảnh báo, bao nhiêu cảnh báo có lỗi thật |
| Recall trên lỗi đã xác minh | `TP / N_fault_verified` — mẫu số gồm lỗi bị trả PASS và lỗi chưa kết luận |
| F1 phát hiện | `2TP / (2TP + FP + FN)` — dùng dạng theo số đếm để xử lý nhất quán trường hợp không có TP |
| `FPR_all_valid_normals` | `FP / N_clean_valid` — tất cả bản chuẩn có nhãn hợp lệ trong tập phân tích, gồm cả chưa kết luận |
| `FPR_decided` | `FP / (FP + TN_PASS)` — chỉ các bản chuẩn được kết luận đạt hoặc báo lỗi |
| Tỷ lệ có kết luận | `số PASS/ONR/NLE/CRASH / số attempt thuộc tập đang báo` |
| Tỷ lệ phát hiện trên kịch bản lỗi được giao | `số kịch bản có lỗi thật được phát hiện / số kịch bản lỗi được giao` |
| Tỷ lệ kích hoạt được lỗi | `số kịch bản lỗi thực sự được kích hoạt / số kịch bản lỗi được giao` |
| Đúng loại trên lỗi đã xác minh | `số verdict khớp đúng loại lỗi / N_fault_verified` |
| Đúng loại trong số TP | `số verdict khớp đúng loại lỗi / TP` |

Mẫu số bằng 0 thì ghi **N/A**, kèm tử/mẫu và lý do. Không thay số chưa biết bằng 0. Với dạng F1 theo số đếm, nếu mẫu số dương nhưng TP bằng 0 thì F1 bằng 0; nếu cả mẫu số bằng 0 thì N/A. Precision có thể N/A khi không có cảnh báo dù F1 tính được bằng 0 do vẫn có lỗi bị bỏ sót.

Không dùng `FP/(FP+TN_PASS)` rồi nói mẫu số đã bao gồm `U_clean`. Hai FPR trả lời hai câu hỏi khác nhau và phải luôn ghi tên. FPR thấp cũng cần được đọc cùng tỷ lệ có kết luận: hệ thống không báo gì không có nghĩa hệ thống kiểm thử tốt.

### Ví dụ 1 — bản chuẩn bị thiếu bằng chứng

Có 10 bản chuẩn: 6 PASS, 1 cảnh báo ONR và 3 INCONCLUSIVE.

- `FP=1`, `TN_PASS=6`, `U_clean=3`.
- Cảnh báo sai trên toàn bản chuẩn: `1/10 = 10%`.
- Cảnh báo sai trên bản chuẩn có kết luận: `1/7 ≈ 14,3%`.
- Tỷ lệ có kết luận: `7/10 = 70%`.

Ba lượt chưa kết luận không biến thành ba FP, cũng không được ghi như ba lượt đã kiểm đạt.

### Ví dụ 2 — phát hiện lỗi nhưng gọi sai loại

Nhãn thật là ONR nhưng hệ thống trả NLE: ghi TP trong bảng có lỗi/không lỗi, và ghi ô **ONR → NLE** trong ma trận phân loại. Không tính là gọi đúng ONR, không ghi thành bỏ sót hoàn toàn, không đổi nhãn thật cho khớp verdict.

### Ví dụ 3 — chưa tới điểm tiêm lỗi

Giao 10 kịch bản lỗi, kích hoạt được 8 và phát hiện được 6. Recall trên lỗi đã xuất hiện là `6/8`; tỷ lệ phát hiện trên toàn kịch bản được giao là `6/10`. Hai kịch bản chưa kích hoạt được giữ trong mẫu số thứ hai, không bị gán nhãn lỗi thật một cách giả định.

## 5. Lỗi vận hành và chạy lại

Ghi riêng lỗi API, đóng trang, sai thao tác, timeout và mất bằng chứng. Tiêu chí xử lý được chốt trước khi tính lại số liệu:

1. Lỗi xảy ra trước khi có đủ căn cứ đánh giá ứng dụng: nhãn có thể chưa biết; ghi chưa đủ điều kiện tính chỉ số ứng dụng, nhưng attempt vẫn nằm trong bảng mọi lượt và chỉ số thực hiện kịch bản.
2. Lỗi thật đã được xác minh nhưng pipeline không phát hiện được do API/Agent/thiếu bằng chứng: không được loại ra chỉ để tăng recall đầu-cuối.
3. Lỗi chỉ được suy từ tên biến thể, chưa thực sự kích hoạt: giữ nhãn chưa xác minh; ghi mức hoàn thành kịch bản riêng.
4. Chạy lại tạo attempt mới và liên kết `rerun_of`. Giữ cả lượt cũ; không tự chọn lần tốt nhất để thay thế.

Ma trận gốc, nhóm bổ sung, verification, scripted và LLM có bảng riêng. Chỉ ghép A/B khi các điều kiện đối chiếu tương thích. Nhãn bất đồng và trường hợp không đủ điều kiện phải có danh sách, không biến mất khỏi báo cáo.

## 6. Độ phủ bằng chứng khác với tỷ lệ lượt không thiếu bằng chứng

Một **đơn vị bằng chứng** được xác định bằng ca, bước, điều kiện, thời điểm trước/sau, đối tượng và phạm vi. Điều kiện chỉ cần phần tử xuất hiện sau thì không mặc định cần phần tử có sẵn trước; tăng/giảm hoặc `initial_present` có yêu cầu trước riêng.

**Độ phủ bằng chứng cần thiết** là số đơn vị hợp lệ được giữ sau lọc chia cho số đơn vị bắt buộc theo hợp đồng đã chốt. Đúng nguồn và đủ phạm vi là một phần của sự hợp lệ. Một giá trị quan sát sai kỳ vọng vẫn có thể là bằng chứng hợp lệ để kết luận lỗi; không được coi “giá trị sai” là “không có bằng chứng”.

Với danh sách, một gói bằng chứng chỉ hợp lệ khi chứng minh được đủ toàn bộ phạm vi đã định, gồm các dòng và thông tin đầy đủ của danh sách. Không đếm một dòng đầu thành gói đầy đủ của danh sách 12 dòng. Với phần tử biến mất, proof vắng mặt được xác nhận là một đơn vị bằng chứng hợp lệ.

**Tỷ lệ lượt không gặp thiếu bằng chứng** là phép đo theo lượt đã thực sự đi tới Oracle. Một lượt API lỗi trước khi tới Oracle không được gắn là “đủ bằng chứng” chỉ vì log không có chữ MissingEvidence; nó là `NOT_REACHED`. Khi không xác định được việc đã tới Oracle từ log, giữ `UNKNOWN`.

Ví dụ: giữ được 3/4 đơn vị là độ phủ 75%, nhưng lượt vẫn có thể chưa kết luận vì thiếu một đơn vị bắt buộc. Ngược lại, đầy đủ bằng chứng mà phát hiện giá trị sai vẫn là độ phủ 100%, cùng verdict ONR.

Nếu log cũ không có đủ dữ liệu về mẫu số, nguồn, phạm vi hoặc thời điểm, ghi N/A cùng lý do. Không suy độ phủ từ việc verdict khác INCONCLUSIVE. Crash không có DOM sau được ghi riêng, không giả định bằng chứng DOM là đủ hoặc không cần.

## 7. Cách đọc báo cáo bước 9

- Mỗi chỉ số có tử số, mẫu số và tập dữ liệu sử dụng.
- Ma trận phân loại giữ cột INCONCLUSIVE, AGENT_ERROR và INFRA_ERROR riêng; không ép tất cả thành nhãn lỗi ứng dụng.
- Số lần chạy khác số ca khác nhau. Các lần lặp và lượt bổ sung không phải những ca độc lập mới.
- Token DOM khác usage toàn yêu cầu; không cộng chúng với nhau. Usage thiếu vẫn chưa biết.
- Ít lần lặp thì ưu tiên mô tả bảng đếm. Không kết luận B chắc chắn tốt hơn trên mọi website chỉ từ các lượt hiện có.

Quy tắc này là căn cứ kỹ thuật để tính lại. Việc thành viên đã tự rà, đồng ý hay còn bất đồng được ghi tại [phiếu đối soát bước 9](phieu-doi-soat-buoc-9.md), không suy ra từ việc tài liệu đã được tạo.
