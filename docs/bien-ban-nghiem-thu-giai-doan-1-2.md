# Biên bản chuẩn bị nghiệm thu giai đoạn 1–2

Ngày 04/12/2026. Trạng thái: **chưa nghiệm thu hoàn tất**, chờ các thành viên xác minh độc lập, tái lập từ gói bàn giao và ký nhận. Người lập phần kỹ thuật: Thịnh với công cụ hỗ trợ; không ký thay thành viên.

| Hạng mục | Kết quả thực tế | Trạng thái |
|---|---|---|
| Kiểm thử hiện tại | `python -m unittest discover -s tests`: 239 kiểm thử, OK; chạy dòng lệnh, gồm kiểm thử Chromium chạy nền | Đạt kiểm tra tự động |
| Phân tích lại log lịch sử | 130 lượt, 58 cặp, 0 lượt không ghép; nguồn giữ nguyên | Đạt kiểm tra tự động |
| So sánh với phân tích tham chiếu | `records.json`, `pairs.json`, `metrics.json`, `per-case.json`, `confusion-matrices.json` khớp nội dung | Đạt kiểm tra tự động |
| Trang kiểm nhãn | 15 lỗi AuraMart xác minh trên ảnh và log 28/11; SauceDemo kiểm tay 22/23; `check_holdout.py` trên main 11/11 ĐẠT, 0 lộ nhãn; ca bất đồng SD-07:problem đã đối chiếu trace, giữ nhãn ONR | Trang đã xác nhận (10/12/2026) |
| Huy và Mai trình diễn | Mai đã chạy độc lập `unittest` (239/239 OK) và `run_demo.py` (PASS, ghi đủ trace sự kiện) ngày 04/12/2026; `run_step8.py` chờ gói AuraMart cục bộ. | Mai đã xác nhận phần chạy độc lập |
| Vân tái lập |  Đã chạy lại Step 9 ngày 10/12/2026 với nguồn docs/final-sources-gd4.json; kiểm tra report.md, rà soát bảng chỉ số và mẫu số trong báo cáo. Kết quả lần chạy mới ghi nhận 89 attempts, 38 cặp A/B, 0 cặp không ghép được. | Đã tái lập và rà soát báo cáo Step 9; chưa xác nhận độc lập toàn bộ nhãn và từng tình huống kiểm thử. |
| Gói bàn giao từ môi trường sạch | Chưa dựng và kiểm đủ mã, AuraMart, fixture, dữ liệu và tài khoản thử | Chưa đạt |
| Trình diễn LLM và reset mới | Chưa chạy trong đợt này | Chưa kiểm |
| Ký nghiệm thu | Chờ nhóm | Chưa ký |

Bằng chứng tái lập: [manifest](../runs/evaluation/20261204T031719432362Z/manifest.json), [báo cáo](../runs/evaluation/20261204T031719432362Z/report.md), [bảng lọc](../runs/evaluation/20261204T031719432362Z/summary.html), [báo cáo Step 9 ngày 10/12](../runs/evaluation/20261210T070300226583Z/report.md). Mốc lịch sử: `20261204T024537025007Z`. Lần chạy ngày 10/12 sử dụng nguồn trên máy hiện tại, chưa chứng minh gói di động. Các lượt chưa kết luận và nhãn chưa xác minh được giữ nguyên.

| Người | Phạm vi | Xác nhận/ngày |
|---|---|---|
| Trang | Ca, fixture, nhãn | Đã xác nhận (10/12/2026): `check_holdout.py` trên main 11/11 ĐẠT, 0 lộ nhãn, file trùng bản gốc; kiểm tay SauceDemo 22/23; 15 lỗi AuraMart xác minh trên ảnh và log 28/11. Ca bất đồng SD-07:problem: lượt verification INCONCLUSIVE do `script_exhausted`, nhưng cả 2 điều kiện ra ONR, ảnh cuối vẫn Name (A to Z) / Backpack $29.99, nên giữ nhãn ONR; đề nghị xem lại kịch bản verification khi thao tác không làm trang thay đổi |
| Huy | DOM, ánh xạ, token | Đã xác nhận (07/12/2026) — Đạt 286/286 unit tests (270 mốc `main` + 16 test GĐ3), lập `docs/bang-anh-xa-nghiem-thu.csv`, kiểm chứng 4 chế độ DOM với `gemini_count_tokens` và chạy độc lập AuraMart online (`GH-02`, `GH-06`, `TK-03`, `TT-03`); xem `docs/bao-cao-xac-nhan-dom-huy.md` |
| Mai | Oracle, bằng chứng, verdict | Đã xác nhận (04/12/2026) — Đạt 239 unit tests & `run_demo.py`; hoàn tất đối soát bước 9 & phần Oracle GĐ 4 trên Docs |
| Vân | Quy tắc, mẫu bảng, chỉ số | Đang hoàn thiện chạy thử GĐ 3 online & đối soát `step9-v1` |
| Thịnh | Tích hợp, biên bản, quyết định | Đã hoàn tất tích hợp khóa GĐ 3 & chạy đo GĐ 4 (09/12/2026): **292/292 unit tests OK**, AuraMart local 3k (89 lượt / 38 cặp), AuraMart online đối chiếu (15 lượt / 5 cặp), SauceDemo holdout (161 lượt / 23 biến thể); xem `docs/cau-hinh-khoa-gd3.md`, `docs/thinh-gd3-gd4.md` |