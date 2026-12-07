# Phiếu đối soát DOM, Ánh xạ, Token & Bằng chứng — Giai đoạn 3 (Nguyễn Quang Huy)

> **Phạm vi và giới hạn xác nhận:**
> - **Đã hoàn tất đối soát cá nhân (Nguyễn Quang Huy, 07/12/2026):** Đối soát toàn bộ 36 phép đo cùng snapshot của bước 7 ([replay.json](../runs/step7/20261203T154248960740Z/replay.json)), toàn bộ bảng đơn vị bằng chứng [evidence-units.csv](../runs/evaluation/20261204T031719432362Z/evidence-units.csv) và tài nguyên DOM/usage của 130 lượt lịch sử `step9-v1` ([20261204T031719432362Z](../runs/evaluation/20261204T031719432362Z/report.md)), kiểm chứng giao diện `SnapshotPruner` + `snapshot.py`, và rà soát 19 bản ghi trong [review-needed.json](../runs/evaluation/20261204T031719432362Z/review-needed.json).
> - **Lượt chạy kiểm chứng độc lập của Huy trên AuraMart online (`https://aura-mart-seven.vercel.app`, ngày 07/12/2026):** Đã tự chạy 7 đợt `run_step8.py` (5 kịch bản `--agent scripted` + 2 đợt `--agent llm` cho `GH-06:none`, tổng 21 lượt / 7 cặp), 5 lượt `run_step7.py --verification-only` (5/5 đạt `verified=true`), và 96 phép đo đối chứng đủ **4 chế độ** (`full`, `tag_filter`, `task_only`, `task_condition`) với `gemini_count_tokens` thật tại [runs/dom_modes/20261207T152756312817Z/report.md](../runs/dom_modes/20261207T152756312817Z/report.md). Toàn bộ log sạch đã được đưa lên nhánh PR và lập danh mục [online-sources-20261207-huy.json](online-sources-20261207-huy.json) (trừ ảnh `TT-03` `final.png` giữ cục bộ theo quy ước nhóm) để Trang, Vân, Mai và Thịnh kiểm chéo trực tiếp.
> - **Chưa có xác nhận chéo:** **Thịnh, Mai, Vân và Trang chưa rà soát chéo** phiếu này và các lượt chạy ngày 07/12/2026. Không trộn mẫu số chạy online ngày 07/12/2026 vào tập lịch sử `step9-v1` (130 lượt / 58 cặp) hay tập online 05/12 (42 lượt / 14 cặp).

---

## 1. Đối soát 36 phép đo cùng snapshot bước 7 (`replay.json` — tập lịch sử cục bộ)

Nguồn kiểm chứng: [runs/step7/20261203T154248960740Z/replay.json](../runs/step7/20261203T154248960740Z/replay.json) (3 ca `DN-01`, `GH-02`, `TT-03` × 2 pha `before`/`after` × 2 chế độ `task_only`/`task_condition` × 3 trần `1.000`/`3.000`/`6.000` token Gemini, hàng rào `100.000` byte).

| Ca | Pha | Nút nguồn | Trần `1.000` token: A vs B (Nút · Token · Coverage) | Trần `3.000` token: A vs B (Nút · Token · Coverage) | Trần `6.000` token: A vs B (Nút · Token · Coverage) | Đối soát cơ chế lọc & bằng chứng |
|---|---|---:|---|---|---|---|
| `DN-01` | `before` | 18 | A: 9 nút · 469 tok · 0/2 (0.0%)<br>B: 10 nút · 545 tok · 1/2 (50.0%) | A: 9 nút · 469 tok · 0/2 (0.0%)<br>B: 10 nút · 545 tok · 1/2 (50.0%) | A: 9 nút · 469 tok · 0/2 (0.0%)<br>B: 10 nút · 545 tok · 1/2 (50.0%) | Ở `before` chưa đăng nhập nên chỉ có `page_path` (1/2 khả dụng); A cắt mất `page_path`, B giữ đúng `page_path` (+76 tok) |
| `DN-01` | `after` | 61 | A: 10 nút · 546 tok · 0/2 (0.0%)<br>B: 12 nút · 692 tok · **2/2 (100.0%)** | A: 41 nút · 2.355 tok · 0/2 (0.0%)<br>B: 43 nút · 2.501 tok · **2/2 (100.0%)** | A: 41 nút · 2.355 tok · 0/2 (0.0%)<br>B: 43 nút · 2.501 tok · **2/2 (100.0%)** | A cắt mất cả 2 nút chỉ đọc `page_path` & `account_logged_in` ở mọi trần; B bảo toàn 2/2 ngay tại trần 1.000 (+146 tok) |
| `GH-02` | `before` | 74 | A: 11 nút · 650 tok · 0/2 (0.0%)<br>B: 13 nút · 842 tok · **2/2 (100.0%)** | A: 47 nút · 2.822 tok · 2/2 (100.0%)<br>B: 47 nút · 2.822 tok · 2/2 (100.0%) | A: 47 nút · 2.822 tok · 2/2 (100.0%)<br>B: 47 nút · 2.822 tok · 2/2 (100.0%) | Tại trần 1.000, A bị cắt đuôi mất 2 ô số lượng; tại 3.000–6.000, A giữ đủ do `input[type=number]` là nút tương tác |
| `GH-02` | `after` | 74 | A: 12 nút · 684 tok · 0/2 (0.0%)<br>B: 13 nút · 842 tok · **2/2 (100.0%)** | A: 48 nút · 2.866 tok · 2/2 (100.0%)<br>B: 48 nút · 2.866 tok · 2/2 (100.0%) | A: 48 nút · 2.866 tok · 2/2 (100.0%)<br>B: 48 nút · 2.866 tok · 2/2 (100.0%) | Khẳng định ở trần hẹp (1.000), ưu tiên `condition_evidence` giúp B giữ 2/2 với 842 tok trong khi A mất sạch 0/2 |
| `TT-03` | `before` | 73 | A: 10 nút · 554 tok · 0/7 (0.0%)<br>B: 11 nút · 626 tok · 1/7 (14.3%) | A: 40 nút · 2.276 tok · 0/7 (0.0%)<br>B: 41 nút · 2.348 tok · 1/7 (14.3%) | A: 40 nút · 2.276 tok · 0/7 (0.0%)<br>B: 41 nút · 2.348 tok · 1/7 (14.3%) | Ở `before` (màn nhập giao hàng), 6 trường xem lại đơn chưa xuất hiện trong DOM; chỉ `page_path` (1/7) khả dụng và B giữ được |
| `TT-03` | `after` | 73 | A: 9 nút · 494 tok · 0/7 (0.0%)<br>B: 11 nút · 869 tok · **7/7 (100.0%)** | A: 37 nút · 2.131 tok · 0/7 (0.0%)<br>B: 44 nút · 2.739 tok · **7/7 (100.0%)** | A: 37 nút · 2.131 tok · 0/7 (0.0%)<br>B: 44 nút · 2.739 tok · **7/7 (100.0%)** | Cả 7 bằng chứng đều là nút văn bản/meta không tương tác nên A loại bỏ 0/7 ở mọi trần; B giữ 7/7 chỉ với 869 tok ở trần 1.000 |

**Xác nhận của Huy về Mục 1:** Toàn bộ 36/36 dòng đều đếm được qua `gemini_count_tokens`, tuân thủ nghiêm trần `1.000/3.000/6.000`, và bảo toàn đúng nguyên tắc: nhánh A (`task_only`) không bao giờ nhận `conditions`, còn nhánh B (`task_condition`) ưu tiên nút `condition_evidence` trước các nút `interactive_candidate`.

---

## 2. Đối soát độ phủ bằng chứng & tài nguyên DOM theo `step9-v1` (130 lượt lịch sử)

Nguồn kiểm chứng: [evidence-units.csv](../runs/evaluation/20261204T031719432362Z/evidence-units.csv), [records.json](../runs/evaluation/20261204T031719432362Z/records.json), [metrics.json](../runs/evaluation/20261204T031719432362Z/metrics.json), [pairs.json](../runs/evaluation/20261204T031719432362Z/pairs.json), [review-needed.json](../runs/evaluation/20261204T031719432362Z/review-needed.json).

### 2.1. Phân bổ trạng thái bằng chứng trên toàn bộ 130 lượt lịch sử
- **`SUFFICIENT`:** `47/130` (36.2%) — đủ toàn bộ đơn vị bằng chứng hợp lệ theo `step9-v1`.
- **`MISSING`:** `37/130` (28.5%) — tới được Oracle nhưng thiếu ít nhất 1 đơn vị bằng chứng bắt buộc.
- **`UNKNOWN`:** `27/130` (20.8%) — thiếu dấu vết xác nhận đạt mốc Oracle hoặc đứt quãng sau pha `before`.
- **`NOT_REACHED`:** `19/130` (14.6%) — dừng do lỗi hạ tầng/API/fixture trước khi có snapshot `after`.
- **Cặp A/B:** `58` cặp cùng cấu hình, `42` cặp đủ nhãn so sánh, `0` lượt không ghép.
- **Đối chiếu 19 bản ghi `review-needed.json` (khớp xác nhận của Trang tại [ghi-nhan-doi-soat-trang-20261207.md](ghi-nhan-doi-soat-trang-20261207.md)):** 11 lượt `NOT_REACHED` (gồm cả `TT-03/L-11`), 5 lượt `UNKNOWN` (2 `GH-02/L-02`, 2 `DN-01/L-09`, 1 `GH-02/CRASH`), và 3 lượt `SETUP_FAILED` (`TK-03` ở `step8_main`, đã có 2 đợt bổ sung). Toàn bộ giữ `UNVERIFIED`.

### 2.2. Đối soát chi tiết đơn vị bằng chứng bị mất theo ca & chế độ (`step8_main` — khớp 100% với `per-case.json` và phiếu của Mai)

| Nhóm chạy | Ca | Chế độ | Số lượt có dữ liệu | Đơn vị hợp lệ / cần | Nguyên nhân mất (`reason` trong `evidence-units.csv`) | Đối tượng bị mất cụ thể |
|---|---|---|---:|---:|---|---|
| `step8_main/llm` | `GH-06` | `task_condition` | 12 *(gồm FILTERED)* | 31/35 (88.6%) | `missing_target`: 4 | `cart_item_presence_samsung_s24_ultra` (4 — do biến thể cố ý `FILTERED` loại witness) |
| `step8_main/llm` | `GH-06` | `task_only` | 12 | 24/40 (60.0%) | `missing_target`: 16 | `cart_heading` (8), `cart_item_presence_samsung_s24_ultra` (6), `cart_item_quantity_iphone_16` (2) |
| `step8_main/llm` | `TK-03` | `task_condition` | 6 *(5 có coverage)* | 5/5 (100.0%) | — | Không mất đơn vị nào khi tới được pha `after` |
| `step8_main/llm` | `TK-03` | `task_only` | 6 *(4 có coverage)* | 0/4 (0.0%) | `missing_target`: 4 | `search_results` (4/4) |
| `step8_main/llm` | `TT-03` | `task_condition` | 2 | 14/14 (100.0%) | — | Giữ trọn 7/7 đơn vị trên cả 2/2 lượt |
| `step8_main/llm` | `TT-03` | `task_only` | 2 | 0/14 (0.0%) | `missing_target`: 14 | Mất toàn bộ 7 đối tượng xem lại trên cả 2/2 lượt |
| `step8_main/llm` | `DN-01` | `task_condition` | 2 | 3/4 (75.0%) | `missing_target`: 1 | `account_logged_in` (1 — ở lượt dừng do `api_error`) |
| `step8_main/llm` | `DN-01` | `task_only` | 2 | 0/4 (0.0%) | `missing_target`: 4 | `page_path` (2), `account_logged_in` (2) |
| `step8_main/llm` | `GH-02` | `task_condition` | 2 *(1 có coverage)* | 4/4 (100.0%) | — | Giữ trọn 2 trước + 2 sau trên lượt hoàn tất (1/2 lượt kia dừng `api_error`) |
| `step8_main/llm` | `GH-02` | `task_only` | 2 | 8/8 (100.0%) | — | Giữ đủ 4+4 do ô số lượng là phần tử tương tác ở ngân sách 6.000 token |
| `step8_main/scripted` | Tổng 5 ca | `task_condition` | 12 *(10 có coverage)* | 34/36 (94.4%) | `missing_target`: 2 | Chỉ mất 2 đơn vị ở biến thể cố ý `GH-06:FILTERED` (1 trước + 1 sau) |
| `step8_main/scripted` | Tổng 5 ca | `task_only` | 12 *(11 có coverage)* | 20/41 (48.8%) | `missing_target`: 21 | `cart_heading` (5), `cart_item_presence_samsung_s24_ultra` (3), `cart_item_quantity_iphone_16` (1), `search_results` (3), 7 trường `TT-03` (7), `page_path` & `account_logged_in` `DN-01` (2) |

### 2.3. Kiểm tra các tình huống bắt buộc trong `docs/phieu-doi-soat-buoc-9.md` (phần Huy)

| Hạng mục đối chiếu | Bằng chứng kiểm tra | Kết luận của Huy |
|---|---|---|
| Phần tử bị lọc bỏ KHÔNG bị tự hiểu là vắng mặt (`present=false`) | Kiểm tra mã nguồn `adapter.py` (`evidence_from_nodes`) + `tests/test_huy_stage3_dom_pruning.py::test_filtered_out_evidence_is_absent_from_evidence_not_present_false` + `GH-06:FILTERED` trong `step8_main` | **Đạt:** Phần tử bị loại biến mất khỏi khóa `evidence`, Oracle trả `INCONCLUSIVE (missing_evidence / unproven_absence)`, không tự suy `present=false`. |
| Witness vắng mặt có nguồn và phạm vi cùng snapshot | `snapshot.py` (dòng 293–307) + `evidence.py` (`_proof_error`) + kiểm thử trên `GH-06:none` online ngày 07/12/2026 | **Đạt:** `cart_item_presence_samsung_s24_ultra` ghi rõ `present=false, visible=false, proof={kind:"presence", scope:"current_page:cart", complete:true, observation_id}` và khớp `source_observation_id`. |
| Danh sách chỉ đủ khi có trọn gói (`total`, `ids` duy nhất, `complete=true`) | `snapshot.py` (dòng 201–207, 308–317) + `TK-03` online ngày 07/12/2026 (`12` sản phẩm trên trang 1, `complete=true`) | **Đạt:** `search_results` mang đủ 12 chuỗi mô tả và 12 URL duy nhất; khi trần 1.000 token không chứa nổi bundle, `SnapshotPruner` báo `minimal_cluster_budget` thay vì cắt dở danh sách. |
| Tách riêng DOM tokens, DOM bytes, regex estimate và API usage | `metrics.json` (`step7_main`, `step8_main`) + `runs/dom_modes/20261207T152756312817Z/results.json` | **Đạt:** Không cộng DOM tokens vào Gemini usage; `regex_estimate` trên JSON cao hơn `gemini_count_tokens` trung bình `1.622×` (min `1.354×`, max `1.776×`) và được lưu tách biệt hoàn toàn. |

---

## 3. Lượt chạy kiểm chứng độc lập của Huy trên AuraMart online (ngày 07/12/2026)

> **Tách mẫu số & khả năng kiểm chéo:** Tất cả các lượt dưới đây chạy trên `https://aura-mart-seven.vercel.app` bằng phiên đăng nhập thử riêng của Huy (trích từ Microsoft Edge, lưu cục bộ không đưa vào Git), tách riêng khỏi mẫu số `step9-v1` lịch sử (`130` lượt) và đợt online 05/12 (`42` lượt). Danh mục nguồn chuẩn hóa: [online-sources-20261207-huy.json](online-sources-20261207-huy.json) (`run_step9.py --sources docs/online-sources-20261207-huy.json` trả `records: 21, pairs: 7, unpaired: 0, source_inputs_unchanged: true`). Ảnh `TT-03` `final.png` được giữ cục bộ (không commit vào Git do có thông tin liên hệ ở chân trang, theo `docs/huong-dan-kiem-thu-auramart-online.md`).
>
> *Ghi chú vận hành kỹ thuật:* Trong đợt chạy đầu lúc `15:18–15:19 UTC`, 4 lệnh giữa đợt gặp `online_session_check_http_401` do cookie ngắn hạn `__Host-auramart_access` (TTL 900 giây = 15 phút) hết hạn lúc `15:19:00 UTC` trong khi cookie phiên 7 ngày `__Secure-better-auth.session_token` vẫn hợp lệ; sau khi làm mới access cookie qua `/api/auth/get-session`, toàn bộ các kịch bản chạy hoàn tất 100% không lỗi 401. Với lượt LLM `GH-06:none`, cả hai lần gọi (lần 1 gặp HTTP 503 tạm thời từ Google, lần 2 hoàn tất) đều được giữ nguyên trong danh mục nguồn, không chọn lọc che giấu.

### 3.1. Kết quả 7 đợt `run_step8.py` online của Huy (21 lượt, 7 cặp A/B)

| Đợt & Kịch bản | Thư mục log đối chiếu | Nhóm / Chế độ | Đáp án | Verdict | Audit | Lý do | DOM Bytes | DOM Tokens (max) | Gemini Usage (In/Out/Tổng) | Thời gian (s) |
|---|---|---|---|---|:-:|---|---:|---:|---:|---:|
| 1. `GH-06:none` (scripted) | [20261207T151835147051Z](../runs/step8/20261207T151835147051Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 30.004 | N/A | N/A | 0.781 |
| 1. `GH-06:none` (scripted) | [20261207T151835147051Z](../runs/step8/20261207T151835147051Z/results.json) | `scripted:task_only` | `PASS` | `INCONCLUSIVE` | `True` | `missing_evidence` | 18.175 | N/A | N/A | 10.094 |
| 1. `GH-06:none` (scripted) | [20261207T151835147051Z](../runs/step8/20261207T151835147051Z/results.json) | `scripted:task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | 18.667 | N/A | N/A | 0.734 |
| 2. `GH-06:DELETE_NO_EFFECT` | [20261207T152413995089Z](../runs/step8/20261207T152413995089Z/results.json) | `verification:integration` | `ONR` | `ONR` | `True` | `conditions_mismatch` | 31.586 | N/A | N/A | 10.094 |
| 2. `GH-06:DELETE_NO_EFFECT` | [20261207T152413995089Z](../runs/step8/20261207T152413995089Z/results.json) | `scripted:task_only` | `ONR` | `INCONCLUSIVE` | `True` | `missing_evidence` | 19.600 | N/A | N/A | 10.094 |
| 2. `GH-06:DELETE_NO_EFFECT` | [20261207T152413995089Z](../runs/step8/20261207T152413995089Z/results.json) | `scripted:task_condition` | `ONR` | `ONR` | `True` | `conditions_mismatch` | 29.992 | N/A | N/A | 10.063 |
| 3. `GH-02:none` (scripted) | [20261207T152452441626Z](../runs/step8/20261207T152452441626Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 66.595 | N/A | N/A | 1.969 |
| 3. `GH-02:none` (scripted) | [20261207T152452441626Z](../runs/step8/20261207T152452441626Z/results.json) | `scripted:task_only` | `PASS` | `PASS` | `True` | `all_steps_passed` | 40.852 | N/A | N/A | 5.109 |
| 3. `GH-02:none` (scripted) | [20261207T152452441626Z](../runs/step8/20261207T152452441626Z/results.json) | `scripted:task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | 40.852 | N/A | N/A | 1.719 |
| 4. `TK-03:none` (scripted) | [20261207T152508539605Z](../runs/step8/20261207T152508539605Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 110.181 | N/A | N/A | 1.500 |
| 4. `TK-03:none` (scripted) | [20261207T152508539605Z](../runs/step8/20261207T152508539605Z/results.json) | `scripted:task_only` | `PASS` | `INCONCLUSIVE` | `True` | `missing_evidence` | 54.330 | N/A | N/A | 20.609 |
| 4. `TK-03:none` (scripted) | [20261207T152508539605Z](../runs/step8/20261207T152508539605Z/results.json) | `scripted:task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | 68.460 | N/A | N/A | 1.328 |
| 5. `TT-03:none` (scripted) | [20261207T151914600382Z](../runs/step8/20261207T151914600382Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 28.422 | N/A | N/A | 0.625 |
| 5. `TT-03:none` (scripted) | [20261207T151914600382Z](../runs/step8/20261207T151914600382Z/results.json) | `scripted:task_only` | `PASS` | `INCONCLUSIVE` | `True` | `agent_blocked` | 14.480 | N/A | N/A | 0.531 |
| 5. `TT-03:none` (scripted) | [20261207T151914600382Z](../runs/step8/20261207T151914600382Z/results.json) | `scripted:task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | 16.612 | N/A | N/A | 0.656 |
| 6. `GH-06:none` (LLM #1 — 503) | [20261207T152536509762Z](../runs/step8/20261207T152536509762Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 45.783 | N/A | N/A | 0.766 |
| 6. `GH-06:none` (LLM #1 — 503) | [20261207T152536509762Z](../runs/step8/20261207T152536509762Z/results.json) | `llm:task_only` | `PASS` | `INCONCLUSIVE` | `False` | `api_error` *(HTTP 503)* | 9.800 | 3.057 (3.057) | N/A *(thiếu usage)* | 1.453 |
| 6. `GH-06:none` (LLM #1 — 503) | [20261207T152536509762Z](../runs/step8/20261207T152536509762Z/results.json) | `llm:task_condition` | `PASS` | `INCONCLUSIVE` | `False` | `api_error` *(HTTP 503)* | 10.046 | 3.128 (3.128) | N/A *(thiếu usage)* | 1.078 |
| 7. `GH-06:none` (LLM #2 — OK) | [20261207T152817966633Z](../runs/step8/20261207T152817966633Z/results.json) | `verification:integration` | `PASS` | `PASS` | `True` | `all_steps_passed` | 30.004 | N/A | N/A | 0.594 |
| 7. `GH-06:none` (LLM #2 — OK) | [20261207T152817966633Z](../runs/step8/20261207T152817966633Z/results.json) | `llm:task_only` | `PASS` | `INCONCLUSIVE` | `True` | `missing_evidence` | 18.175 | 5.669 (3.057) | 3.710 / 123 / 3.833 | 12.406 |
| 7. `GH-06:none` (LLM #2 — OK) | [20261207T152817966633Z](../runs/step8/20261207T152817966633Z/results.json) | `llm:task_condition` | `PASS` | `PASS` | `True` | `all_steps_passed` | 28.567 | 8.885 (3.128) | 3.780 / 123 / 3.903 | 8.438 |

### 3.2. Kết quả 5 lượt `run_step7.py --verification-only` online & đối chứng 4 chế độ DOM (`runs/dom_modes/20261207T152756312817Z`)
- **`run_step7.py --verification-only`:** đạt **5/5** (`GH-02:none` PASS, `GH-02:L-01` ONR, `GH-06:none` PASS, `TK-03:none` PASS, `TT-03:none` PASS; toàn bộ `verified=true`).
- **Đối chứng 4 chế độ DOM (`full`, `tag_filter`, `task_only`, `task_condition`):** 96 dòng đánh giá trên 8 snapshot `before`/`after` thật từ 4 ca chuẩn trên (`GH-02`, `GH-06`, `TK-03`, `TT-03`), lưu đầy đủ tại [runs/dom_modes/20261207T152756312817Z/report.md](../runs/dom_modes/20261207T152756312817Z/report.md) và [results.csv](../runs/dom_modes/20261207T152756312817Z/results.csv).

---

## 4. Kết luận của người đối soát (Nguyễn Quang Huy)

- ☑ **Đồng ý với phần kỹ thuật đã kiểm tra:** Ánh xạ `target_object`/witness/scope, 4 chế độ cắt tỉa DOM, ranh giới đếm token (`dom_bytes` / `regex_tokens` / `gemini_count_tokens`), số liệu `replay.json` (36 dòng) và `step9-v1` (130 lượt / 58 cặp).
- **Họ tên:** Nguyễn Quang Huy — **Ngày:** 07/12/2026 — **Phạm vi:** Mô-đun thu DOM, ánh xạ phần tử, 4 chế độ cắt tỉa, đo token và phân tích mức giữ bằng chứng (chờ xác nhận chéo từ Thịnh, Mai, Vân và Trang).
