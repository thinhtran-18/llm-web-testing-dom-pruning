# Báo cáo bước 9 — đối soát nhãn và tính chỉ số

**Trạng thái ngày 04/12/2026: ĐÃ HOÀN THÀNH phần kỹ thuật, đối soát tự động và báo cáo theo kế hoạch bước 9.** Chưa có chữ ký/xác nhận độc lập của thành viên; các số liệu hiện là phân tích hồi cứu trên nhãn tự động có nguồn, không phải kết luận nghiên cứu cuối cùng.

## Kết quả chính

- **239/239 kiểm thử đạt**; log `.local/step9-tests-final.log`. Các bảng kiểm tay bao phủ FP/U/FN, gọi sai loại, mẫu số bằng 0, nguồn thay đổi, cặp sai phiên bản và proof thiếu/sai.
- Đọc **130 lượt**: 36 từ ma trận bước 7 và 94 từ bước 8. Không gọi Gemini hoặc điều khiển AuraMart để tính lại; các kiểm thử hồi quy trình duyệt dùng HTML ngoại tuyến.
- Mỗi lượt có một ID duy nhất, nguồn tệp/dòng, hash dữ liệu, nhãn và trạng thái. Có **80 AUTO_OBSERVED**, **31 AUTO_REFERENCE**, **19 UNVERIFIED**; không tự đổi nhãn chưa xác minh thành lỗi thật.
- Ghép **58 cặp A/B cùng cấu hình**, trong đó **42 cặp có cùng nhãn đủ điều kiện đối chiếu**, 16 cặp còn lại vẫn được giữ để xem tình trạng vận hành. Không thiếu/thừa ô lịch chạy trong bốn tập nguồn đã chọn.
- Giữ **10 liên kết chạy lại** tới lượt cũ; ma trận gốc và bổ sung có bảng riêng, không chọn lượt đẹp để thay kết quả cũ.
- Độ phủ bằng chứng: **47 lượt SUFFICIENT**, **37 MISSING**, **27 UNKNOWN**, **19 NOT_REACHED**. Các lượt không có đủ nguồn được ghi N/A, không suy từ verdict.
- Manifest ghi hash **147 tệp đầu vào** và kiểm lại sau khi xuất; trạng thái chỉ chuyển COMPLETE sau kiểm cuối. Verdict và tệp kết quả gốc không bị sửa.

## Đã sửa quy tắc gì?

Đã tìm đúng bản `C:/Users/Admin/Downloads/Viết báo_11_2026_vân_gd1+2.md`. Bảng dòng 234–242 có ba điểm cần hiệu đính:

1. Bản chuẩn thiếu bằng chứng bị gộp vào FP. Quy tắc mới: nếu chỉ trả INCONCLUSIVE thì là **U_clean**, không phải báo lỗi nhầm và cũng không gọi là TN đã xác nhận.
2. Chỉ tính TP khi gọi đúng loại lỗi. Quy tắc mới: phát hiện có lỗi và phân loại đúng ONR/NLE/CRASH là hai phép đo; gọi sai loại vẫn có thể là TP về phát hiện, nhưng sai trong ma trận phân loại.
3. Loại toàn timeout/mạng. Quy tắc mới xét thời điểm và nhãn thật: đã có lỗi được xác minh mà pipeline không phát hiện được thì vẫn là bỏ sót. Chưa kích hoạt được lỗi thì giữ nhãn chưa biết và ghi tỷ lệ thực hiện kịch bản riêng.

Đã tạo [quy tắc chuẩn có chú giải nguồn](quy-tac-danh-gia.md) và [phiếu đối soát của nhóm](phieu-doi-soat-buoc-9.md). Giữ nguyên bản Downloads để bảo toàn tài liệu người dùng; quy tắc mới trong repo là bản thay thế/chú giải kỹ thuật, chưa phải bản Vân/Mai đã ký đồng ý. Mã bước 7 vốn đã không tính INCONCLUSIVE trên bản chuẩn là FP; bước 9 chuẩn hóa cách đọc mọi nguồn và tên mẫu số.

## Quy trình thực hiện

### 9.1. Giữ nguồn và đối chiếu lịch chạy

Đọc danh mục nguồn cụ thể, kiểm từng ô ca–biến thể–nhóm–A/B–lần lặp theo cấu hình, không chỉ so tổng số dòng. Ca bước 8 lấy từ `source.zip` đúng phiên bản. Ca bước 7 không có ZIP thì dùng bản hiện tại chỉ khi khớp hash đã lưu. Đường dẫn trong log không được thoát khỏi thư mục lượt chạy.

Các bản phân tích thử được giữ riêng. Đợt hoàn thiện ở `runs/evaluation/20261204T024537025007Z`; đây là một lần tính lại, không tạo thêm lượt ứng dụng.

### 9.2. Ghép nhãn có nguồn

Giữ riêng `application_label`, `intended_label` và `expected_oracle`. FILTERED là bản ứng dụng đúng nhưng Oracle cần chưa kết luận; PAGEERROR_ONLY không tự là lỗi ứng dụng.

AUTO_OBSERVED là hậu kiểm trực tiếp khớp nhãn. AUTO_REFERENCE dùng bản tham chiếu đã xác minh với cùng phiên bản và fixture đã chuẩn bị. Nhãn lỗi còn cần xác nhận hook thực sự được kích hoạt; nhãn sạch có thể giữ khi API thất bại sau chuẩn bị để không làm mất mẫu số bản chuẩn. Không lấy verdict làm nhãn.

AUTO_REFERENCE yếu hơn hậu kiểm từng lượt, cần nhóm xem lại. Nhãn lỗi có quan sát trái nguồn tham chiếu được giữ DISPUTED; lỗi chưa kích hoạt hoặc fixture chưa chuẩn bị thì chưa cấp nhãn lỗi thật. Xem `labels.json` và `review-needed.json`.

### 9.3–9.4. Đếm và tính chỉ số

Mỗi nhóm có TP, FP, TN_PASS, FN, U_clean/U_fault và chẩn đoán lỗi vận hành. U_fault nằm trong FN, không cộng kép. Báo Precision, Recall, F1, FPR toàn bản chuẩn, FPR trên lượt có kết luận, tỷ lệ có kết luận, tỷ lệ thực hiện kịch bản và độ đúng loại lỗi. Mọi tỷ lệ có tử/mẫu; mẫu số rỗng là N/A.

Ví dụ 10 bản chuẩn có 6 PASS, 1 cảnh báo và 3 INCONCLUSIVE: FPR toàn bản chuẩn là **1/10**, FPR chỉ trên lượt có kết luận là **1/7**, tỷ lệ có kết luận là **7/10**. Ba lượt chưa kết luận không phải ba FP.

### 9.5. Đo bằng chứng riêng với khả năng kết luận

Đơn vị là điều kiện–thời điểm, có đối tượng và phạm vi. Danh sách là một bundle chỉ đủ khi có toàn bộ giá trị/ID/proof; không tính một dòng đầu thành đủ danh sách. Sai giá trị kỳ vọng vẫn có thể là bằng chứng hợp lệ để phát hiện lỗi.

Chọn đúng snapshot trước đã pin và snapshot sau khớp kết quả gốc; không lấy quan sát đến muộn. Snapshot thiếu log, proof cũ/sai phạm vi, crash không có DOM và ca nhiều bước chưa hỗ trợ được nêu rõ. Không tự gán 0 hoặc 100% khi không biết mẫu số.

Tỷ lệ không thiếu bằng chứng chỉ tính trong các lượt đã xác nhận đánh giá và biết MISSING/SUFFICIENT; UNKNOWN/NOT_REACHED được công khai. Vì vậy nó khác tỷ lệ đơn vị bằng chứng giữ được.

### 9.6. Kiểm thử

Viết bảng nhỏ có đáp án kiểm tay trước khi dùng dữ liệu thật, kiểm các nhánh lỗi rồi chạy hồi quy toàn bộ. Rà soát độc lập phát hiện và đã sửa ba thiếu sót: chưa giữ tài nguyên DOM/setup, inventory mới chỉ so tổng, và dấu hoàn thành hash được ghi quá sớm.

### 9.7. So sánh đúng nhóm

Không trộn bước 7/8, verification/scripted/LLM, nguồn gốc/bổ sung hoặc các cấu hình không tương thích. Ghép theo nguồn, ca, biến thể, lần lặp và chữ ký cấu hình. Tính cả toàn bộ lượt và phần cặp đủ nhãn; danh sách cặp thiếu/không đủ nhãn vẫn xuất riêng.

Token DOM, byte và usage Gemini là các trường riêng. Token DOM tổng hợp trên các quan sát, có cả snapshot chỉ phục vụ Oracle, không được cộng vào usage tính tài nguyên mô hình. Thời gian gồm setup chỉ tính khi nguồn thực sự có; thiếu usage không bù 0 và chưa quy đổi tiền.

### 9.8. Xuất báo cáo và ghi giới hạn

Xuất CSV từng lượt, JSON nhãn/chỉ số/ma trận, đơn vị bằng chứng, báo cáo Markdown và HTML có bộ lọc nhóm. Chỉ đóng dấu manifest COMPLETE sau khi nguồn vẫn khớp hash. Phiếu thành viên giữ ô xác nhận trống; Codex đã thực hiện phần đối soát tự động, không ký thay nhóm.

## Một số số liệu để đọc đúng báo cáo

| Nhóm LLM của ma trận gốc | A — theo tác vụ | B — tác vụ + điều kiện |
|---|---|---|
| Bước 7: phát hiện trên lỗi đã xác minh | 3/6 = 50% | 6/7 ≈ 85,7% |
| Bước 8: phát hiện trên lỗi đã xác minh | 2/7 ≈ 28,6% | 7/8 = 87,5% |
| Bước 8: cảnh báo sai trên toàn bản chuẩn hợp lệ | 0/14 | 0/14 |
| Bước 8: bản chuẩn chưa kết luận U_clean | 12 | 5 |
| Bước 8: có kết luận trên mọi lượt | 4/24 ≈ 16,7% | 16/24 ≈ 66,7% |

Tử/mẫu lỗi xác minh của A và B khác nhau vì có lượt chưa kích hoạt được lỗi hoặc chưa xác minh được nhãn. Không chỉ dựa hai tỷ lệ recall này để kết luận phương án nào tốt hơn. `fault_scenario_yield`, bảng cặp đủ nhãn và toàn bộ attempt nằm trong báo cáo đầy đủ. FPR 0 không có nghĩa mọi bản chuẩn đều PASS. Đáp án Oracle đúng cho FILTERED là INCONCLUSIVE, nhưng trong đánh giá ứng dụng đây vẫn là U_clean; hai mục đích đo phải tách riêng.

## Công nghệ và cây tệp

Dùng Python, thư viện chuẩn (`json`, `csv`, `hashlib`, `zipfile`, `statistics`), JSON Schema/jsonschema hiện có và unittest. HTML/CSS/JavaScript thuần cho bảng lọc cục bộ; không thêm thư viện hay dịch vụ phân tích mới. Các hàm mới có docstring giải thích vai trò.

```text
llm-web-testing-dom-pruning/
├── run_step9.py                         # Đọc nguồn, hash, lịch chạy, ghép nhãn/cặp, kiểm schema
├── report_step9.py                      # Xuất bảng, ma trận, bằng chứng và HTML
├── contracts/evaluation-record.schema.json # Hợp đồng bản ghi phân tích và trạng thái nhãn
├── src/webtest/evaluation/
│   ├── records.py                      # Chuẩn hóa hai nguồn, nhãn độc lập verdict, nguyên nhân
│   ├── metrics.py                      # TP/FP/FN, mẫu số, phân loại và tài nguyên
│   └── evidence.py                     # Đo từng đơn vị chứng cứ và N/A đúng nguồn
├── tests/
│   ├── test_step9_labels.py             # Nhãn sạch/lỗi/chưa kích hoạt/bất đồng
│   ├── test_step9_metrics.py            # Công thức, U và tài nguyên không đếm trùng
│   ├── test_step9_evidence.py           # Proof, list, thời điểm và độ phủ
│   ├── test_step9_sources.py            # Nguồn đổi, lịch thiếu, cặp sai và manifest cuối
│   └── test_step9_report.py             # Hai mẫu số evidence khác nhau
├── docs/
│   ├── quy-tac-danh-gia.md              # Quy tắc chuẩn, ví dụ và chú giải bản Vân
│   ├── phieu-doi-soat-buoc-9.md         # Phiếu cho nhóm xem lại, chưa có chữ ký
│   ├── ke-hoach-doi-soat-va-chi-so.md # Kế hoạch và đối chiếu hoàn thành
│   └── bao-cao-doi-soat-va-chi-so.md                # Tài liệu đang đọc
└── runs/evaluation/<mã-phân-tích>/
    ├── manifest.json                   # Nguồn, hash, lịch và trạng thái COMPLETE
    ├── records.json / attempts.csv      # 130 lượt chuẩn hóa, giữ source_row_index
    ├── labels.json                     # Nhãn, trạng thái, nguồn và kỳ vọng riêng
    ├── pairs.json                      # Cặp A/B, điều kiện so sánh và cặp thiếu
    ├── metrics.json / per-case.json     # Chỉ số từng nhóm và từng ca
    ├── confusion-matrices.json          # Gọi sai loại và cột chưa kết luận
    ├── evidence-units.csv               # Bằng chứng cần/giữ được từng điều kiện–thời điểm
    ├── review-needed.json               # Nhãn chưa xác minh hoặc cần xem lại
    ├── report.md                       # Bảng số liệu và giải thích mẫu số
    └── summary.html                    # Trang cục bộ có bộ lọc nhóm
```

Không thay hàm summarize cũ của bước 7 hoặc viết đè báo cáo cũ: bộ chuẩn mới nằm trong evaluation để phân tích có phiên bản riêng, không làm thay ý nghĩa tài liệu lịch sử. Nhãn tính lại ở `labels.json` thuộc đợt phân tích, không sửa các tệp nhãn mẫu cũ.

## Xem và chạy lại

- [Báo cáo số liệu đầy đủ](../runs/evaluation/20261204T024537025007Z/report.md)
- [Trang lọc kết quả](../runs/evaluation/20261204T024537025007Z/summary.html)
- [CSV từng lượt](../runs/evaluation/20261204T024537025007Z/attempts.csv)
- [Manifest kiểm nguồn](../runs/evaluation/20261204T024537025007Z/manifest.json)

```powershell
.\.venv\Scripts\python.exe run_step9.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Lệnh tạo thư mục phân tích mới, không gọi mô hình hoặc mở ứng dụng thử. Để chạy ở máy khác cần có đúng các nguồn được liệt kê trong `SOURCES`; thiếu nguồn hoặc sai hash thì dừng thay vì tự lấy dữ liệu khác. Cập nhật bàn giao: mã và dữ liệu nguồn trong `runs/` đã được đưa lên GitHub; lần phân tích ban đầu vẫn ghi một tài liệu ngoài repo tại Downloads trong manifest. Các bảng tính lại được từ dữ liệu đã bàn giao; không tự coi xác nhận của thành viên là đã hoàn tất.
