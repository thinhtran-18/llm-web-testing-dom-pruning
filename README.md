# Kiểm thử chức năng web bằng AI Agent và cắt tỉa DOM

Đề tài nghiên cứu **Nâng cao hiệu quả kiểm thử chức năng web bằng AI Agent dựa trên LLM và cắt tỉa DOM theo điều kiện kiểm tra**. Nhóm khảo sát liệu việc dùng điều kiện kiểm tra để chọn DOM có giúp giữ bằng chứng và phát hiện lỗi chức năng tốt hơn so với chọn theo tác vụ, khi hai phương pháp dùng cùng trần token DOM.

## Phạm vi nghiên cứu

- **A — Task-only:** chọn DOM theo tác vụ; có thể giữ bằng chứng nếu liên quan đến tác vụ.
- **B — Task + Condition:** chọn DOM theo tác vụ và điều kiện kiểm tra đã viết trước.
- Cùng ứng dụng, ca, trạng thái đầu, trần token DOM, mô hình, prompt và chính sách chạy khi đối chiếu A/B. Số token thực dùng có thể khác nhau trong cùng trần.
- Agent và Oracle nhận cùng tác vụ và điều kiện; nhãn chuẩn và mã biến thể lỗi được giữ ngoài đầu vào Agent.
- Theo thiết kế, kết luận chính của Oracle dựa trên bằng chứng đã lọc. DOM đầy đủ và trace phục vụ hậu kiểm sau khi lưu kết luận gốc.

Bộ lọc hiện có các chế độ `full`, `tag_filter`, `task_only` và `task_condition`. Bộ đếm regex mặc định **chỉ là ước lượng**, không phải tokenizer Gemini. Trước khi thực nghiệm, cần cung cấp và kiểm chứng bộ đếm phù hợp mô hình trên cùng cách tuần tự hóa DOM cho cả A và B.

## Tình trạng mã trên nhánh main

Repo hiện có hợp đồng JSON, demo HTML cục bộ, bộ thu DOM/Playwright, ánh xạ đích, bốn chế độ lọc và mã Oracle ban đầu. Agent LLM, runner và tích hợp đầy đủ đang phát triển; các thư mục tương ứng chưa phải hệ thống chạy đầu-cuối. Oracle hiện có còn cần được điều chỉnh để chấm bằng chứng trước–sau từ DOM đã lọc và kiểm chứng chính sách chờ chung.

Các kiểm thử và demo hiện có phục vụ phát triển. Chúng chưa phải kết quả thực nghiệm A/B đã khóa nhãn. AuraMart là ứng dụng thử riêng; repo này hiện không bao gồm mã AuraMart hoặc các script thử cục bộ của bước 6.

## Cấu trúc

```text
contracts/                  Lược đồ JSON cho lệnh Agent và ca kiểm thử
datasets/cases/            Các ca mẫu ban đầu
datasets/labels/           Nhãn mẫu phục vụ phát triển
demo/store.html            Trang demo cục bộ
docs/                      Đặc tả và báo cáo của nhóm
src/webtest/browser/       Playwright, snapshot và ánh xạ phần tử
src/webtest/pruning/       Bốn chế độ lọc và bộ đếm token
src/webtest/agent/         Chỗ dành cho Agent đang phát triển
src/webtest/oracle/        Chỗ dành cho mô-đun Oracle
src/webtest/runner/        Chỗ dành cho runner đang phát triển
test_oracle.py             Oracle ban đầu và ghi sự kiện
run_demo.py                Demo Oracle trên TodoMVC công khai
tests/                     Kiểm thử hợp đồng, trình duyệt và bộ lọc
LICENSE                    Giấy phép MIT
```

[Đặc tả Giai đoạn 1](docs/giai-doan-1.md) mô tả kiến trúc và hợp đồng ban đầu. Những khác biệt hoặc quyết định được cập nhật sau cần được đối chiếu trong tài liệu triển khai của nhóm.

## Cài đặt và chạy kiểm thử

Cần Python 3 và môi trường có thể cài Chromium của Playwright. Từ thư mục gốc repo trên Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Kiểm thử trình duyệt dùng Chromium chạy nền và trang demo cục bộ. Lệnh `python run_demo.py` dùng TodoMVC công khai và mở trình duyệt; đây là demo Oracle độc lập, chưa phải lượt Agent hoặc A/B.

## Thành viên và đóng góp

- **Trần Văn Thịnh:** kiến trúc, Agent, runner và tích hợp.
- **Nguyễn Quang Huy:** Playwright, thu DOM, ánh xạ và cắt tỉa.
- **Chu Bách Trúc Mai:** Oracle, điều kiện và tín hiệu lỗi.
- **Nguyễn Thị Cẩm Vân:** thiết kế đối chứng, thực nghiệm và phân tích.
- **Trang:** ca kiểm thử, biến thể lỗi và xác minh nhãn.

Tạo nhánh công việc từ `main`, mở pull request và mô tả các kiểm tra đã chạy. Trưởng nhóm rà soát trước khi merge. Không đưa API key, mật khẩu, cookie, phiên đăng nhập hoặc dữ liệu riêng vào mã nguồn và nhật ký được chia sẻ.

## Giấy phép

Mã nguồn được phân phối theo [MIT License](LICENSE). Khi dùng dữ liệu, hình ảnh hoặc dịch vụ bên ngoài, cần tuân thủ giấy phép và điều khoản tương ứng của chúng.
