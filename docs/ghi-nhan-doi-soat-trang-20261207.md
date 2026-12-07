# Ghi nhận ý kiến đối soát của Trang về phiếu Oracle của Mai

**Người nhận xét:** Trang (`@thtrang006-afk`).  
**Ngày nhận xét:** 07/12/2026.  
**Nguồn:** [comment của Trang trên PR #15](https://github.com/thinhtran-18/llm-web-testing-dom-pruning/pull/15#issuecomment-7470154769). Đây là bản ghi lại comment trên GitHub, không phải file hay commit do Trang trực tiếp tạo.

## Phạm vi Trang đã rà soát

Trang cho biết đã tính lại từ [`records.json`](../runs/evaluation/20261204T031719432362Z/records.json) của đợt phân tích `20261204T031719432362Z` và xác nhận đã rà **Mục 1 và Mục 2** trong [phiếu đối soát của Mai](phieu-doi-soat-oracle-mai.md):

- **Mục 2:** Trang báo 10 dòng số liệu khớp.
- **Mục 1:** Trang đồng ý giữ `UNVERIFIED` cho cả 19 lượt cần đối soát. Trang lưu ý nhóm 5 lượt `UNKNOWN` gồm GH-02/L-02 **2 lượt**, DN-01/L-09 **2 lượt** và GH-02/CRASH **1 lượt**; không phải 3, 1 và 1 như nội dung Mai đã ghi. Danh sách nhóm 11 lượt còn thiếu TT-03/L-11.
- **Viết bài:** Với TT-03, DN-01 và GH-02, Trang đề nghị ghi số lượt cạnh phần trăm vì mỗi chế độ chỉ có 2 lượt trong bảng tương ứng.

Khi đưa ghi nhận này vào dự án, đã kiểm tra lại file [`review-needed.json`](../runs/evaluation/20261204T031719432362Z/review-needed.json) bằng công cụ trên máy Thịnh: có 19 bản ghi; nhóm `UNKNOWN` đúng là 2 GH-02/L-02, 2 DN-01/L-09 và 1 GH-02/CRASH. TT-03/L-11 xuất hiện trong nhóm `NOT_REACHED`. Nội dung gốc của Mai được giữ nguyên để nhóm đối chiếu và Mai có thể cập nhật xác nhận của mình.

## Phần Trang chưa xác minh

Trang nhận xét các tổng ở Mục 3 khớp bảng chi tiết, nhưng **chưa xác minh độc lập các lượt chạy của Mai ngày 06/12/2026** vì log tương ứng chưa có trên repository tại thời điểm Trang bình luận. Trang đề nghị Mai đưa các thư mục thật trong `runs/step8/` lên, bao gồm `results.json`, `summary.html`, đồng thời ghi rõ môi trường online hay cục bộ.

Ngày đưa ghi nhận này vào `main`, chưa tìm thấy log `runs/step8/20261206*` trên nhánh của Mai hoặc trong repository. Vì vậy chưa suy ra mã lượt, môi trường hay xác nhận mới cho Mục 3; cần Mai cung cấp đúng log và Trang/Vân tiếp tục đối chiếu.
