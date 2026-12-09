# BÁO CÁO KẾT QUẢ THỰC HIỆN GIAI ĐOẠN 3 & GIAI ĐOẠN 4 — PHẦN THU DOM, ÁNH XẠ, CẮT TỈA DOM, ĐO TOKEN VÀ PHÂN TÍCH MẤT BẰNG CHỨNG

**Đề tài:** Nâng cao hiệu quả kiểm thử chức năng web bằng AI Agent dựa trên LLM và cắt tỉa DOM theo điều kiện kiểm tra  
**Người thực hiện:** Nguyễn Quang Huy — Lập trình (Playwright, trích xuất DOM, ánh xạ phần tử, 4 chế độ cắt tỉa DOM, đo token & phân tích mất bằng chứng)  
**Giai đoạn:** Giai đoạn 3 (Tích hợp và chạy thử) & Giai đoạn 4 (Đánh giá và viết bài)  
**Ngày lập & cập nhật đối soát:** 07/12/2026 (cập nhật khóa GĐ3–GĐ4 ngày 09/12/2026)  
**Kho mã nguồn:** `llm-web-testing-dom-pruning` (nhánh `huy-xac-nhan-gd3-gd4-0912`, nền `main` commit `b22e9dc`)  
**Ứng dụng kiểm thử:** AuraMart (`http://127.0.0.1:3338`, `https://aura-mart-seven.vercel.app/vi`) & Holdout độc lập SauceDemo (`https://www.saucedemo.com`)  
**Tài liệu liên kết:** [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv) · [bao-cao-xac-nhan-dom-huy.md](bao-cao-xac-nhan-dom-huy.md) · [phieu-doi-soat-dom-huy.md](phieu-doi-soat-dom-huy.md) · [online-sources-20261207-huy.json](online-sources-20261207-huy.json) · [thinh-gd3-gd4.md](thinh-gd3-gd4.md) · [cau-hinh-khoa-gd3.md](cau-hinh-khoa-gd3.md)

---

# PHẦN I. BÁO CÁO GIAI ĐOẠN 3: TÍCH HỢP VÀ CHẠY THỬ

## 1. Nhiệm vụ phụ trách trong Giai đoạn 3
Theo kế hoạch tổng thể của nhóm, nhiệm vụ của Nguyễn Quang Huy trong Giai đoạn 3 gồm:
1. **Nối mã phần tử trong snapshot (`target_id`) với locator / `ElementHandle` thực thi an toàn**, bảo đảm phân biệt nút trùng nhãn theo vùng (`Scope Disambiguation`) và chặn lệnh dùng snapshot cũ hoặc phần tử đã bị thay thế.
2. **Kiểm tra giới hạn token, byte và 4 chế độ cắt tỉa DOM (`full`, `tag_filter`, `task_only`, `task_condition`)** trên cùng pipeline tích hợp (`SnapshotPruner`), phân biệt rõ ước lượng regex cục bộ với phép đếm `gemini_count_tokens` thật.
3. **Kiểm chứng bằng chứng trước–sau, witness vắng mặt/danh sách và các tình huống thiếu bằng chứng** trên ứng dụng thật AuraMart online (`https://aura-mart-seven.vercel.app/vi`), đối soát toàn bộ bộ dữ liệu `step9-v1`.

## 2. Kiến trúc nối mã phần tử snapshot với locator & ranh giới an toàn
Trong bản tích hợp (`src/webtest/browser/snapshot.py`, `executor.py`, `session.py`), cơ chế ánh xạ của Huy được nâng cấp từ CSS selector tĩnh của web demo GĐ1–2 (`target_mapper.py`) sang cơ chế **hai tầng an toàn theo phiên quan sát**:
- **Tầng công khai (gửi cho bộ lọc DOM, Agent và Oracle):** Mỗi phần tử hiển thị được cấp mã ngắn theo snapshot (`target_id = "n-1", "n-2", ...`), kèm siêu dữ liệu `tag`, `role`, `name`, `scope`, `value`, `actions`, `href`, `options` (đã che bí mật `email`/`password`/`shipping`), và nếu là đối tượng kiểm tra thì gắn `target_object`, `present`, `visible`, `proof`, `source_observation_id`.
- **Tầng riêng tư (chỉ nằm trong bộ nhớ Runner, không bao giờ gửi ra LLM):** `target_map[target_id]` giữ trực tiếp Playwright `ElementHandle`, `observation_id`, tập thao tác hợp lệ `actions` và chữ ký phần tử `fingerprint = {tag, role, name, scope, type, href, formAction, id, field, secretKind, documentUrl}`.
- **Xác minh tiền thực thi (`_PREFLIGHT` trong `executor.py`):** Trước khi gọi `click`/`fill`/`select`, hệ thống kiểm tra:
  1. `observation_id == current_observation(page)` — từ chối ngay lệnh lạc hậu (`stale_observation`).
  2. `actual["connected"]`, `actual["displayed"]`, `not actual["disabled"]` — chặn phần tử bị DOM dựng lại/gỡ bỏ (`target_detached`, `target_hidden`, `target_disabled`).
  3. `actual["fingerprint"] == entry["fingerprint"]` — chặn phần tử bị thay đổi vai trò/nhãn/đích điều hướng (`target_changed`, `unsafe_destination`).
- **Tối ưu tốc độ quan sát hậu điều kiện (`observe_evidence`):** Khi chờ trạng thái sau ổn định, `_CAPTURE_READONLY` chỉ trả JSON công khai mà không dựng hàng chục `ElementHandle` qua giao thức CDP/Playwright, giảm nguy cơ quá hạn trong cửa sổ 10–20 giây mà vẫn cho ra `proof` và `target_id` đồng nhất 100%.

Toàn bộ ánh xạ hai tầng của cả ba lớp ứng dụng (`23` đối tượng demo `demo/store.html`, toàn bộ đích thao tác và `15` đối tượng bằng chứng trên 5 ca AuraMart `DN-01`, `GH-02`, `GH-06`, `TK-03`, `TT-03`, và toàn bộ `11` ca `SD-01..SD-11` của tập Holdout SauceDemo được hợp nhất trên `main` ngày 09/12/2026) đã được chuẩn hóa đầy đủ trong [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv).

## 3. Chuẩn hóa 4 chế độ cắt tỉa DOM trên `SnapshotPruner` & Công cụ đối chứng `verify_dom_modes.py`
Để đáp ứng Mục 10.4 của kế hoạch nghiệm thu và cho phép so sánh công bằng cả 4 cấu hình nghiên cứu trên cùng một pipeline tuần tự hóa JSON + che bí mật + `gemini_count_tokens`:
1. **Mở rộng `SnapshotPruner` (`src/webtest/pruning/adapter.py`) theo quy trình TDD:**
   - Hỗ trợ đầy đủ 5 chế độ: `integration`, `full`, `tag_filter`, `task_only`, `task_condition`, giữ nguyên 100% hành vi tương thích ngược với 270 bài test nền.
   - **Quy tắc minh bạch cho `mode="full"`:** Không bao giờ âm thầm cắt nút rồi vẫn gọi là `full`. Trước khi gọi bộ đếm từ xa `counter`, kiểm tra `dom_bytes <= byte_budget`; nếu vượt byte thì bỏ qua `counter` và gắn cờ `full_budget_exceeded=True, budget_overflow_kind="byte"`. Nếu vừa byte nhưng vượt `model_token_budget`, vẫn giữ đủ nút và gắn cờ `full_budget_exceeded=True, budget_overflow_kind="token"` (hoặc ném `AgentError("full_budget_exceeded")` khi bật `strict_full_budget=True`).
   - **Chế độ `mode="tag_filter"`:** Ủy quyền sang `DOMPruner` giữ thẻ tương tác và tiêu đề/văn bản ngắn (≤ 100 ký tự), áp dụng cùng cơ chế giới hạn byte và cắt nửa đuôi khi vượt trần token (`budget_trimmed=True`).
2. **Xây dựng công cụ [verify_dom_modes.py](../verify_dom_modes.py) và bộ kiểm thử mới:**
   - Bổ sung 16 bài kiểm thử mới ([tests/test_huy_stage3_dom_pruning.py](../tests/test_huy_stage3_dom_pruning.py): 8 test; [tests/test_verify_dom_modes.py](../tests/test_verify_dom_modes.py): 8 test), nâng tổng bộ test tự động lên **286/286 PASS (`OK`)**.
   - Chấm độ phủ bằng chứng trên từng khung hình bằng chính hàm `_unit_error` của `src/webtest/evaluation/evidence.py` (`step9-v1`) để đồng bộ tuyệt đối với bộ chỉ số của Vân và báo cáo Test Oracle của Mai.

## 4. Kết quả chạy thử thực tế trên AuraMart online (`https://aura-mart-seven.vercel.app`, 07/12/2026)
- **Xác minh trực tiếp (`run_step7.py --verification-only`):** Đạt **5/5** (`GH-02:none` PASS, `GH-02:L-01` ONR, `GH-06:none` PASS, `TK-03:none` PASS, `TT-03:none` PASS; 100% `verified=true`).
- **Kiểm chứng Oracle + Bộ lọc không LLM (`run_step8.py --agent scripted`, 5 kịch bản):**
  - `verification:integration`: **5/5** khớp đáp án chuẩn (`4 PASS`, `1 ONR`), `audit_verified = True` 100%.
  - `scripted:task_condition` (Phương pháp B): **5/5** khớp đáp án chuẩn (`4 PASS`, `1 ONR`), `audit_verified = True` 100%, `incorrect_decisive = 0`.
  - `scripted:task_only` (Phương pháp A): **1/5** khớp đáp án (`GH-02:none`), **4/5** dừng an toàn ở `INCONCLUSIVE` (`3 missing_evidence` trên `GH-06:none`, `GH-06:DELETE_NO_EFFECT`, `TK-03:none`; và `1 agent_blocked` trên `TT-03:none`), `incorrect_decisive = 0`.
- **Kiểm chứng cặp LLM thật (`run_step8.py --agent llm --scenario GH-06:none --model gemini-3.5-flash-lite --repetitions 1`):**
  - Lượt 1 (`runs/step8/20261207T152536509762Z`): gặp lỗi quá tải tạm thời `HTTP 503 UNAVAILABLE` từ phía máy chủ Google -> cả hai nhánh A/B ghi nhận trung thực `INCONCLUSIVE (api_error)` và giữ nguyên trong danh mục nguồn.
  - Lượt 2 (`runs/step8/20261207T152817966633Z`): hoàn tất trọn vẹn với `verification:integration = PASS` (`0.594s`), `llm:task_only = INCONCLUSIVE (missing_evidence, 12.406s, usage 3.833 token)` và `llm:task_condition = PASS (all_steps_passed, 8.438s, usage 3.903 token)`, tái lập nhất quán kết quả độc lập của Mai (06/12/2026).
- **Phát hiện vận hành quan trọng qua thực nghiệm online:** Cookie xác thực của AuraMart gồm hai tầng: `__Secure-better-auth.session_token` (hạn 7 ngày) và access token ngắn hạn `__Host-auramart_access` (TTL đúng **900 giây = 15 phút**). Các ca gọi thẳng `/api/cart?locale=vi` sẽ trả `HTTP 401` khi access cookie hết hạn 15 phút, trong khi gọi `GET /api/auth/get-session` trước (như ca `TT-03` làm) sẽ tự động cấp lại `__Host-auramart_access` mới 900 giây. Ghi nhận này hữu ích cho toàn nhóm khi chạy các đợt thực nghiệm dài trên AuraMart online.

---

# PHẦN II. BÁO CÁO GIAI ĐOẠN 4: KIỂM TRA TOKEN THỰC DÙNG, MỨC GIỮ BẰNG CHỨNG VÀ PHÂN TÍCH CA MẤT BẰNG CHỨNG

## 1. Kiểm tra token thực dùng và phân tách đơn vị đo tài nguyên

### 1.1. So sánh 4 đơn vị đo tài nguyên và độ lệch của bộ đếm regex cục bộ
Từ 96 phép đo đối chứng 4 chế độ trên 8 snapshot thật của AuraMart online ([runs/dom_modes/20261207T152756312817Z/results.json](../runs/dom_modes/20261207T152756312817Z/results.json)), có 94 dòng trả `status="ok"` có đủ cả 4 chỉ số (`dom_bytes`, `regex_tokens`, `legacy_line_regex_tokens`, `dom_tokens` từ `gemini_count_tokens`), còn 2 dòng `TK-03` (`before` và `after`) của `task_condition` tại trần `1.000` token dừng đúng quy tắc với mã `minimal_cluster_budget`:
- **Tỷ số `regex_tokens / gemini_count_tokens` trên cùng chuỗi JSON DOM:** trung bình **1.622×** (thấp nhất **1.354×**, cao nhất **1.776×**, `n = 94`). Lý do là chuỗi JSON chứa nhiều dấu ngoặc kép, dấu hai chấm, dấu phẩy và đường dẫn URL mà regex `\w+|[^\w\s]|\s+` tách thành từng token riêng lẻ, trong khi bộ tách subword BPE/SentencePiece của Gemini gộp nhiều cụm JSON phổ biến thành một token duy nhất.
- **Tỷ số so với `legacy_line_regex_tokens` (định dạng dòng GĐ2):** Ngược lại, đếm dòng văn bản cũ lại *thấp hơn* đáng kể so với `gemini_count_tokens` của JSON (ví dụ `GH-02 after full`: `2.847` regex dòng cũ vs `4.927` token Gemini JSON vs `7.682` regex JSON vs `15.800` byte UTF-8) vì định dạng dòng cũ không mang cấu trúc JSON `evidence` và `proof`.
- **Kết luận phương pháp luận:** Không bao giờ được đánh đồng byte UTF-8, ước lượng regex và token Gemini; việc tách riêng 3 trường `dom_bytes`, `dom_tokens` (`gemini_count_tokens`) và `observed_total_tokens` (Gemini API usage) trong hệ thống là hoàn toàn cần thiết và có căn cứ định lượng rõ ràng.

### 1.2. Phân tích chi phí token DOM và mức tiết kiệm giữa 4 chế độ trên AuraMart online (pha `after`, ngày 07/12/2026)

| Ca (nút nguồn) | `full` (Token · Vượt trần?) | `tag_filter` @1k / @3k / @6k (Token · Coverage) | `task_only` @1k / @3k / @6k (Token · Coverage) | `task_condition` @1k / @3k / @6k (Token · Coverage) | Mức giảm token của `task_condition` so với `full` (tại mức đạt 100% coverage) |
|---|---:|---|---|---|---|
| `GH-02` (80) | 4.927 *(>1k, >3k)* · 2/2 | 511 (0/2) · 2.238 (2/2) · 4.885 (2/2) | 654 (0/2) · 2.815 (2/2) · 2.815 (2/2) | **846 (2/2)** · **2.815 (2/2)** · **2.815 (2/2)** | **-82.8%** tại trần 1k (846 vs 4.927); **-42.9%** tại trần 6k |
| `GH-06` (72) | 4.414 *(>1k, >3k)* · 3/3 | 909 (0/3) · 1.939 (2/3) · 4.372 (3/3) | 735 (1/3) · 2.608 (2/3) · 2.608 (2/3) | **957 (3/3)** · **2.683 (3/3)** · **2.683 (3/3)** | **-78.3%** tại trần 1k (957 vs 4.414); **-39.2%** tại trần 6k (+75 tok vs A) |
| `TK-03` (168) | 11.022 *(>1k, >3k, >6k)* · 1/1 | 575 (0/1) · 2.311 (0/1) · 4.690 (0/1) | 512 (0/1) · 2.633 (0/1) · 5.397 (0/1) | `min_cluster_budget` · **2.629 (1/1)** · **4.204 (1/1)** | **-76.1%** tại trần 3k (2.629 vs 11.022); **-61.9%** tại trần 6k (**thấp hơn cả A 1.193 token!**) |
| `TT-03` (77) | 4.283 *(>1k, >3k)* · 7/7 | 525 (0/7) · 2.060 (2/7) · 4.204 (7/7) | 462 (0/7) · 2.095 (0/7) · 2.095 (0/7) | **849 (7/7)** · **2.703 (7/7)** · **2.703 (7/7)** | **-80.2%** tại trần 1k (849 vs 4.283); **-36.9%** tại trần 6k |

**Ba phát hiện tài nguyên nổi bật từ bảng trên:**
1. **`full` thất bại về ngân sách trên trang danh mục thực tế:** Trên `TK-03` (168 nút), `full` cần tới **11.022 token Gemini** (vượt gần gấp đôi trần `6.000` token), còn trên `GH-02`/`GH-06`/`TT-03` đều vượt cả hai trần `1.000` và `3.000`.
2. **`task_condition` không nhất thiết tốn nhiều token hơn `task_only`:** Ở `TK-03 after` tại trần `6.000` token, `task_only` giữ 87 nút tương tác tiêu tốn **5.397 token** nhưng vẫn **0/1 bằng chứng**, trong khi `task_condition` ưu tiên gói `search_results` kèm các nút lọc chính (45 nút) chỉ tốn **4.204 token** — **ít hơn `task_only` 1.193 token (-22.1%)** mà đạt **1/1 (100%) bằng chứng**! *(Vì thuật toán cắt nửa đuôi trong `SnapshotPruner` khi gặp gói `search_results` lớn ở đầu danh sách đã cắt bớt một nửa nút tương tác phụ ở đuôi, vừa giữ trọn bằng chứng vừa giảm nhiễu cho Agent.)*
3. **Chi phí cận biên trên lượt LLM thật rất nhỏ nhưng giảm mạnh thời gian chờ:** Trên lượt `run_step8.py --agent llm` ngày 07/12/2026 (`GH-06:none`, `20261207T152817966633Z`), `task_condition` chỉ tăng **+71 token DOM** trên mỗi snapshot (`3.128` vs `3.057`) và **+70 token API usage** (`3.903` vs `3.833`, tương đương **+1.8%**), nhưng rút ngắn thời gian thực thi từ **12.41 giây** xuống **8.44 giây** (-32.0%) vì chốt `PASS` ngay sau khi giỏ ổn định thay vì chờ cạn cửa sổ 10 giây như `task_only`! Xu hướng này khớp chặt với tập lịch sử `step8_main/llm` (`task_condition` tốn tổng **155.265** token DOM / **117.702** usage / **277.1s** so với `task_only` tốn **159.711** token DOM / **140.375** usage / **370.0s** — nhiều lượt `task_only` phải quan sát lặp tới hết timeout nên tổng token tích lũy qua cả lượt còn *cao hơn* `task_condition`!).

### 1.3. Tổng hợp tài nguyên thực tế trên bộ dữ liệu lịch sử `step9-v1` (130 lượt)

| Nhóm dữ liệu (`step9-v1`) | Số lượt | Token DOM tích lũy | Byte DOM tích lũy | Token DOM lớn nhất / snapshot | Usage Gemini quan sát được | Lần gọi thiếu usage | Thời gian runner (s) | Độ phủ đơn vị bằng chứng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `step7_main/llm/task_condition` | 18 | 110.950 | 338.292 | 3.364 | 101.596 | 6 | 132.31 | 42/64 (65.6%) |
| `step7_main/llm/task_only` | 18 | 100.104 | 305.478 | 3.364 | 96.580 | 12 | 175.56 | 18/49 (36.7%) |
| `step8_main/llm/task_condition` | 24 | 155.265 | 452.987 | 4.587 | 117.702 | 4 | 277.13 | 57/62 (91.9%) |
| `step8_main/llm/task_only` | 24 | 159.711 | 475.536 | 5.817 | 140.375 | 3 | 370.00 | 32/70 (45.7%) |
| `step8_main/scripted/task_condition` | 12 | N/A | 335.957 | N/A | N/A | N/A | 71.39 | 34/36 (94.4%) |
| `step8_main/scripted/task_only` | 12 | N/A | 293.475 | N/A | N/A | N/A | 137.53 | 20/41 (48.8%) |
| `step8_main/verification/integration` | 12 | N/A | 545.044 | N/A | N/A | N/A | 71.75 | 34/36 (94.4%) |

---

## 2. Phân tích chuyên sâu các ca mất bằng chứng (Missing-Evidence Taxonomy)

Tổng hợp từ `130` lượt `step9-v1`, `36` dòng `replay.json`, `96` dòng đối chứng 4 chế độ, `21` lượt chạy online ngày 07/12/2026 và toàn bộ tập chạy khóa `3,000` token ngày 09/12/2026 (`89` lượt AuraMart cục bộ + `15` lượt online đối chiếu + `161` lượt Holdout SauceDemo), các tình huống mất bằng chứng sau cắt tỉa DOM phân thành **5 cơ chế kỹ thuật rõ rệt**:

| Mã cơ chế | Tên cơ chế mất bằng chứng | Ca điển hình & Chế độ bị ảnh hưởng | Bản chất kỹ thuật ở tầng DOM & Bộ lọc | Tác động lên Agent & Test Oracle (khớp báo cáo Mai & dữ liệu khóa 09/12) |
|---|---|---|---|---|
| **ME-1** | **Mất phần tử văn bản / tiêu đề / trạng thái chỉ đọc ngoài mục tiêu thao tác** | `TT-03` (`task_only`: 0/14 ở `step8_main`, 0/14 ở chính/bổ sung 3k 09/12); `DN-01` (`task_only`: 0/4); SauceDemo `SD-01..06, 08..11` (`task_only`) | `task_only` chỉ giữ `action_target`, `action_label` khớp thực thể/vùng bước và nút tương tác (`is_interactive=True`). Các thẻ `span`/`strong`/`h2` hoặc nút `meta` chỉ đọc (`page_path`, `account_logged_in`, `cart_badge_count`, `complete_header`, `checkout_subtotal`, `checkout_shipping`, `checkout_total`) có `actions=[]` nên bị loại bỏ hoàn toàn ở **mọi mức trần** (kể cả khi không bị cắt ngân sách như SauceDemo). Ngược lại `SD-07` (`first_item_name`, `first_item_price`) tình cờ sống sót nhờ trùng `scope="Products"` trong `action_label`. | Ở `TT-03`, mất tiêu đề `checkout_review_heading` làm nhánh `scripted` trả `agent_blocked` (`script_exhausted`), còn nhánh `llm` (cả `step8_main` lẫn 09/12) tự gọi `finish` sớm khi DOM rỗng bằng chứng rồi bị `milestone_reached` chặn tại `INCONCLUSIVE (milestone_not_stable)`. Ở `DN-01` và SauceDemo `SD-02, 03, 04, 05, 09` mất `cart_badge_count`/`page_path` gây `missing_before`/`missing_evidence` -> `U_clean` / `FN_UNCONCLUDED`. |
| **ME-2** | **Mất phần tử khả dụng vùng chứa (`ui_available` / `is_visible`) dù bằng chứng sản phẩm vẫn còn** | `GH-06` (`task_only`: mất `cart_heading` ở 8/8 lượt `step8_main`, 3/3 lượt online 07/12 và 12/12 lượt 09/12); SauceDemo `SD-01, 08, 10` (`inventory_list`, `checkout_summary`) | Trong `GH-06`, witness vắng mặt `cart_item_presence_samsung_s24_ultra` trùng chuỗi "Samsung Galaxy S24 Ultra" nên may mắn sống sót qua `action_label`, còn `<h1>Giỏ hàng</h1>` (`cart_heading`) không tương tác và không trùng chuỗi sản phẩm nên bị `task_only` loại bỏ. Trên SauceDemo, các nút `meta` `inventory_list` (`scope="current_page:inventory"`) và `checkout_summary` (`scope="current_page:checkout"`) cũng bị `task_only` loại sạch dù `0` lượt SauceDemo tràn 3k. | Vì Oracle chấm đa điều kiện theo toán tử **AND**, thiếu 1 điều kiện khả dụng vùng chứa (`cart-available`, `sd01_list`, `sd08_overview`, `sd10_list`) buộc toàn ca dừng an toàn ở `INCONCLUSIVE`: biến bản chuẩn thành `U_clean` và biến bản lỗi `DELETE_NO_EFFECT` thành `FN_UNCONCLUDED`. |
| **ME-3** | **Mất hoàn toàn gói bằng chứng danh sách (`collection witness`) hoặc chứng cứ vắng mặt đối chứng** | `TK-03` (`task_only`: 0/4 `step8_main`, 0/6 `09/12 3k`, `tag_filter`: 0/1 mọi trần); SauceDemo `SD-05` (`cart_item_presence_bike_light` 2/4 ở pha before & after) | Đối tượng `search_results` là một nút `meta` (`actions=[]`) chứa danh sách 12 mô tả sản phẩm + 12 URL `ids` ở cuối snapshot (`n-163`). `task_only` loại hoàn toàn nút `meta` này; `tag_filter` cắt bỏ ở mọi trần. Tương tự trên `SD-05`, chứng cứ đối chứng `cart_item_presence_bike_light` có `actions=[]` và khác thực thể bước ("Sauce Labs Onesie") nên bị `task_only` bỏ mất. | Mất 100% khả năng phát hiện lỗi sai dòng cuối (`LAST_ROW_WRONG`) và kết quả rỗng (`EMPTY_RESULTS`) ở `TK-03 task_only`; ở `SD-05 task_only` mất điều kiện giữ đối chứng Bike Light nên dừng sớm `missing_before`. |
| **ME-4** | **Bị cắt nửa đuôi do ngân sách token hẹp dù phần tử thuộc loại tương tác** | `GH-02` tại trần `1.000` token (`task_only` & `tag_filter`: 0/2); **mới phát hiện tại trần `3.000` token (09/12):** `GH-06 task_only` (`8/8` lượt không `FILTERED` mất `cart_item_quantity_iphone_16` ngay pha `before`) và **`TK-03 task_condition` rơi `n-28`** | Các ô `input[type=number]` hoặc điều khiển form (`combobox Danh mục`) được xếp vào nhóm `interactive_candidate` (`P3` ở `task_only`, `P4` ở `task_condition`) theo thứ tự DOM. Tại `3.000` token ngày 09/12, vòng cắt trên `GH-06` (`76 -> 24` nút, `1.620` tok) làm `task_only` cắt rơi cả `cart_item_quantity_iphone_16` ngay pha `before` (`ME-2 + ME-4` cùng xảy ra -> `missing_before`). Ở chiều ngược lại trên `TK-03 task_condition` (`164` nút), `n-163 search_results` kèm bản sao ở `evidence` chiếm `4.445/7.817 B` (`56.9%` DOM), đẩy vòng cắt thứ hai (`44 -> 23` nút) cắt rơi `n-28` trong `P4`. | Khẳng định cả hai vế của giả thuyết nghiên cứu: (1) dưới trần hẹp, ngay cả bằng chứng tương tác cũng dễ gãy trong `task_only` (`GH-02 @1k`, `GH-06 @3k`) nếu không vào `P1`; (2) trên trang danh mục dài ở trần `3.000`, `TK-03` bộc lộ đánh đổi khiến `5/6` lượt nhánh B rơi `out_of_task_filter_mutation` — định hướng ưu tiên điều khiển biểu mẫu cùng `target.scope` trước liên kết điều hướng. |
| **ME-5** | **Tràn ngân sách cụm bằng chứng tối thiểu (`minimal_cluster_budget`) & thiếu witness có kiểm soát (`FILTERED`)** | `TK-03` tại trần `1.000` token (`task_condition`: `minimal_cluster_budget`); `GH-06:FILTERED` (`step8_main` & `09/12 3k`: dừng nhất quán `initial_scope_mismatch`) | Bản thân nút `search_results` + nút `Áp dụng` lớn hơn trần `1.000` token nên `SnapshotPruner` từ chối cắt dở cụm bắt buộc. Ở `GH-06:FILTERED`, witness cố ý bị rút trước lọc để kiểm chứng Oracle không gian lận. *(Lưu ý phân biệt với `SD-08:problem` và `SD-09:error` đạt `NLE wrong_stable_path` trên SauceDemo: thiếu bằng chứng ở các lượt này xảy ra ở cả `verification` lẫn `task_condition` do lỗi thật khiến ứng dụng không điều hướng sang trang đích, không phải do cắt tỉa.)* | Đảm bảo tính trung thực tuyệt đối của phép đo (`FP = 0`): thà dừng tường minh khi không đủ ngân sách hoặc thiếu witness nguồn còn hơn cắt dở danh sách hoặc suy diễn sai lệch. |

## 3. Bảng đối chiếu phối hợp đa thành viên trong Giai đoạn 4

| Thành viên | Điểm phối hợp trực tiếp với phần của Nguyễn Quang Huy | Trạng thái đồng bộ số liệu (cập nhật 09/12/2026) |
|---|---|---|
| **Chu Bách Trúc Mai** *(Test Oracle)* | Khớp 1-1 mối quan hệ nhân–quả: Huy giải thích *tại sao* bộ lọc cắt mất phần tử (`ME-1..ME-5`, gồm cả `milestone_not_stable` trên `TT-03 llm` và `missing_before` trên `GH-06` 3k), Mai giải thích *cách Oracle xử lý* (`missing_evidence -> INCONCLUSIVE / U_clean`, `FP = 0`). | **Khớp 100%** trên toàn bộ `10` dòng `step8_main`, `19` bản ghi `review-needed.json`, `89` lượt AuraMart local 3k và `161` lượt SauceDemo holdout 3k (`FPR = 0.0%`). |
| **Nguyễn Thị Cẩm Vân** *(Thực nghiệm & Chỉ số)* | Tách rõ `dom_tokens`, `dom_bytes`, `regex_tokens` và `observed_total_tokens` (API usage); tách độ phủ đơn vị bằng chứng (`evidence_coverage`) khỏi tỷ lệ lượt không thiếu bằng chứng (`SUFFICIENT / reached`). | **Khớp 100%** với bộ chỉ số `step9-v1` trên `130` lượt lịch sử, `42` lượt online 05/12, `21` lượt online Huy 07/12, và các đợt khóa 09/12 (`89` AuraMart local 3k, `15` online 3k đối chiếu, `161` SauceDemo 3k). |
| **Trang** *(Dữ liệu & Nhãn)* | Hoàn thiện bảng ánh xạ hai tầng [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv) cho cả `demo_store_html`, `auramart_snapshot` và tầng mới `saucedemo_holdout` (`11` ca / `23` biến thể) khớp `datasets/holdout/saucedemo/fixtures.json`; kiểm tra `check_holdout.py` ĐẠT `11/11` (0 lộ nhãn). | **Đã hoàn thiện & đồng bộ 100%** với `target_map_goi_y_cho_Huy` của Trang và tích hợp `snapshot.py` trên `main` (`b22e9dc`). |
| **Trần Văn Thịnh** *(Nhóm trưởng & Tích hợp)* | Mở rộng `SnapshotPruner` cho 4 chế độ không phá vỡ test nền (**292/292 OK**); kiểm toán độc lập phân tích cắt đuôi `TK-03` tại `3.000` token trong [thinh-gd3-gd4.md](thinh-gd3-gd4.md) và đối soát thuật toán + `ME-1..ME-5` trên toàn bộ bộ dữ liệu khóa 09/12. | **Đã kiểm tra lại & xác nhận trên `main` (`b22e9dc`)**, ghi đầy đủ kết quả đối soát kỹ thuật tại Mục 5 của [phieu-doi-soat-dom-huy.md](phieu-doi-soat-dom-huy.md). |

---

## 4. Đối soát cấu hình khóa GĐ3–GĐ4 (`3,000` token, 09/12/2026) và Holdout độc lập SauceDemo

Sau khi kho mã nguồn hợp nhất cấu hình khóa [cau-hinh-khoa-gd3.md](cau-hinh-khoa-gd3.md) (PR #21 `@7a8dc82` và PR #22 `@b22e9dc`, `gemini-3.5-flash-lite`, `dom_token_budget = 3.000`, `repetitions = 2`), Huy đã kiểm tra lại toàn bộ mã nguồn (`292/292` unit test OK; `check_holdout.py` ĐẠT `11/11`) và đối chiếu chi tiết hai kết quả then chốt ở tầng DOM & bằng chứng:

1. **Tổng hợp đối soát bộ dữ liệu khóa ngày 09/12/2026 (`89` AuraMart local + `15` online + `161` SauceDemo):**
   - Trên **AuraMart cục bộ 3k** ([report.md](../runs/evaluation/20261209T111820303537Z/report.md)): trong đợt chính (`24` lượt/nhánh), `task_condition` đạt độ phủ **`34/36 (94.4%)`** (chỉ thiếu 2 đơn vị của biến thể cố ý `GH-06:FILTERED`), Recall **`5/5 (100.0%)`**, `Precision = 100.0%`, `FPR = 0.0%`, tổng tiêu thụ DOM **`78.017`** token / usage **`61.024`** / thời gian **`76.56s`**; trong khi `task_only` chỉ đạt **`26/78 (33.3%)`** coverage, Recall **`2/10 (20.0%)`**, tiêu tốn **`118.200`** token DOM / **`102.267`** usage / **`335.09s`**. Ở đợt bổ sung `TT-03:none`, `task_condition` đạt **`14/14 (100.0%)`** coverage và `2/2` PASS (`6.651` usage, `4.32s`), còn `task_only` **`0/14 (0.0%)`** đều dừng tại `INCONCLUSIVE (milestone_not_stable)`.
   - Trên **Holdout độc lập SauceDemo** ([report.md](../runs/holdout/20261209T111738032267Z/report.md), `161` lượt trên `11` ca / `23` biến thể): không có bất kỳ khung hình nào tràn `3.000` token (`budget_trimmed = False` trên mọi lượt), nên mọi mất mát của `task_only` (`74/162 = 45.7%` coverage; Recall `2/18 = 11.1%`; có kết luận `3/46 = 6.5%`) phản ánh thuần túy bản chất **bỏ điều kiện** (`ME-1/ME-2/ME-3` mất `page_path`, `cart_badge_count`, `inventory_list`, `checkout_summary`, `complete_header`, `cart_item_presence_bike_light`), trong khi `task_condition` giữ **`165/170 (97.1%)`**, đạt Recall **`15/18 (83.3%)`**, có kết luận **`40/46 (87.0%)`**, `Precision = 100.0%`, `FPR = 0.0%`, và chạy nhanh hơn **`2.1×`** (`290.14s` vs `610.07s`).
2. **Kiểm toán phân tích cắt đuôi `TK-03` tại trần `3,000` token trong [thinh-gd3-gd4.md](thinh-gd3-gd4.md#L65):**
   - **Xác nhận đúng** toàn bộ chuỗi sự kiện trên `TK-03` (`164` nút nguồn, nút `n-163 search_results` có 12 sản phẩm + 12 URL, DOM nhánh B bị cắt còn `23` nút / `7.817` byte / `2.920–2.936` token, rơi `n-28 combobox Danh mục` ở nhóm `P4/P3 interactive_candidate`, gây **`5/6` lượt** dừng `out_of_task_filter_mutation` trong khi ở `6.000` token lịch sử giữ được `44` nút / `4.583–4.587` token gồm `n-28` nên hoàn thành bình thường).
   - **Bổ sung 2 hiệu đính kỹ thuật & nguyên nhân sâu (chi tiết ở [phieu-doi-soat-dom-huy.md](phieu-doi-soat-dom-huy.md#L117)):** (i) nút `n-163` (`2.327 B`) bị `evidence_from_nodes` nhân bản thêm `2.197 B` sang khối `evidence`, nên cụm `search_results` thực tế chiếm **`4.445 / 7.817` byte (`56.9%` DOM, ~`60%` trần `3.000` token)** chứ không phải một mình chiếm "gần trọn `3.000` token"; (ii) đứng trước `n-28` trong DOM nguồn là **`20` điều khiển tương tác** (`16` liên kết + `3` nút + `1` `searchbox`, `n-1..n-23`), còn `n-18` là mốc dừng sau vòng cắt thứ 2 (15 nút đầu); và (iii) `n-28` rơi vào `P4` do `action_label` (`P2`) chỉ nhận `heading/label/text` còn `container_context` (`P3`) không đọc `target.scope` ở schema `step8`.

---

# PHẦN III. BẢN THẢO PHẦN CỦA NGUYỄN QUANG HUY CHO BÀI BÁO KHOA HỌC

*(Nội dung chuẩn hóa học thuật dưới đây dùng để ghép trực tiếp vào Mục Phương pháp — Mô-đun thu và cắt tỉa DOM theo điều kiện kiểm tra — và Mục Phân tích Tài nguyên & Mất Bằng chứng trong bản thảo bài báo chung của nhóm.)*

## III.1. Thu thập DOM quan sát được, phân tách vùng chứa và cơ chế chứng cứ (Witness)

Trong kiểm thử chức năng web dựa trên LLM, cây HTML thô chứa số lượng lớn phần tử ẩn, cấu trúc bố cục dư thừa và dữ liệu nhạy cảm, gây lãng phí ngân sách ngữ cảnh và làm tăng nguy cơ ảo giác định vị. Để giải quyết vấn đề này, mô-đun thu thập DOM (`DOMSnapshot` / `snapshot.py`) chuẩn hóa trang hiện tại theo ba nguyên tắc:

1. **Lọc phần tử quan sát được và che bí mật trước nguồn:** Chỉ giữ các phần tử có thể tương tác (`button`, `a[href]`, `input`, `select`, `textarea`, vai trò ARIA tương tác) cùng các tiêu đề và nút văn bản trực tiếp đang hiển thị thực tế (`checkVisibility` và kích thước hộp bao `> 0`). Mọi trường chứa thông tin đăng nhập (`email`, `password`) hoặc thông tin giao hàng (`shipping`) đều được che bằng `[REDACTED]` trước khi đi vào bộ lọc, bộ đếm token hoặc mô hình LLM.
2. **Phân biệt nút trùng nhãn theo vùng chứa (Scope Disambiguation) và ánh xạ hai tầng:** Với mỗi nút, hệ thống duyệt ngược cây tổ tiên theo danh sách vùng ngữ nghĩa (`article`, `section`, `form`, `[data-scope]`, `[data-entity]`, tiêu đề vùng gần nhất) để gắn thuộc tính `scope`. Nhờ đó, hai nút có nhãn giống hệt nhau (ví dụ hai nút `"Xóa"` trong giỏ hàng của hai sản phẩm khác nhau) được phân biệt tường minh qua bộ ba `(role, name, scope)` và được gán `target_id` duy nhất trong snapshot (`n-1, n-2, ...`). Tầng thực thi giữ bản đồ `target_id -> (ElementHandle, observation_id, fingerprint)` tách riêng khỏi đầu vào LLM và kiểm tra tiền thực thi (`preflight`) để từ chối mọi lệnh dùng snapshot cũ (`stale_observation`) hoặc phần tử đã bị DOM thay thế (`target_detached`, `target_changed`).
3. **Biểu diễn tường minh bằng chứng vắng mặt và danh sách đầy đủ:** Trong kiểm thử hộp đen, việc một phần tử bị bộ cắt tỉa loại bỏ khác căn bản với việc phần tử đó thực sự biến mất khỏi ứng dụng web. Do đó, bộ thu tạo các nút chứng cứ chỉ đọc (`witness`) kèm siêu dữ liệu `proof = {kind, scope, complete, observation_id}` cho hai tình huống then chốt: (i) chứng cứ vắng mặt (`kind="presence"`, `present=false`, `visible=false` khi vùng chứa đã tải xong) và (ii) chứng cứ danh sách đầy đủ (`kind="collection"`, mang mảng văn bản từng dòng, tổng số `total` và danh sách định danh duy nhất `ids`). Quy tắc tạo witness áp dụng đồng nhất cho mọi nhánh đối chứng (không đọc điều kiện ca để hỏi thêm cho riêng nhánh B).

## III.2. Thuật toán cắt tỉa DOM 4 chế độ bảo vệ Cụm Bằng chứng Tối thiểu

Đặt $S = \{v_1, \dots, v_n\}$ là tập nút quan sát được trong một snapshot, $T$ là mô tả mục tiêu thao tác của bước kiểm thử (vai trò, nhãn, thực thể, vùng chứa), $C$ là tập điều kiện kiểm tra dạng JSON chứa danh sách `target_object` kỳ vọng, $B_{\text{byte}}$ là hàng rào kích thước byte UTF-8 và $B_{\text{tok}}$ là ngân sách token theo bộ đếm của mô hình LLM. Hệ thống triển khai 4 chế độ cắt tỉa trên cùng một bộ tuần tự hóa JSON công khai `serialize_dom(nodes, evidence)`:

- **Chế độ 1 — DOM đầy đủ (`full`):** Giữ toàn bộ $S$ (nhãn `full_snapshot`). Nếu vượt $B_{\text{byte}}$ thì không gửi lên API đếm và gắn cờ vượt trần byte; nếu vượt $B_{\text{tok}}$ thì không cắt bớt nút mà ghi nhận tường minh trạng thái `full_budget_exceeded` làm đường cơ sở tham chiếu.
- **Chế độ 2 — Lọc theo thẻ (`tag_filter`):** Giữ các nút tương tác (`tag_interactive`) và các tiêu đề/văn bản ngắn $\le 100$ ký tự (`tag_text`), loại bỏ văn bản dài và nút phụ thừa; khi vượt $B_{\text{tok}}$, cắt nửa đuôi danh sách đến khi thỏa ngân sách.
- **Chế độ 3 — Phương pháp A (`task_only`, đối chứng):** Xếp hạng nút theo 3 mức ưu tiên chỉ dựa trên $T$ (tuyệt đối không truyền $C$):
  1. $P_1$: `action_target` (nút khớp vai trò, nhãn và vùng/thực thể của $T$).
  2. $P_2$: `action_label` (nhãn/văn bản nằm cùng vùng hoặc chứa tên thực thể của $T$).
  3. $P_3$: `interactive_candidate` (các nút tương tác còn lại trên trang).
- **Chế độ 4 — Phương pháp B (`task_condition`, đề xuất):** Xếp hạng nút theo 5 mức ưu tiên kết hợp cả $T$ và $C$, bảo vệ tuyệt đối **Cụm Bằng chứng Tối thiểu** $M = P_1 \cup P_1'$:
  1. $P_1$: `action_target` (đích thao tác phục vụ Agent) và $P_1'$: `condition_evidence` (nút có `target_object`, `data-testid`, selector ánh xạ, `check_ref` hoặc mốc `landmark` khớp với $C$, bao gồm cả dấu hiệu `application_fatal` nếu $C$ khai báo `fatal_markers`).
  2. $P_2$: `action_label` (tiêu đề/nhãn/văn bản hoặc nút chứa tên thực thể quanh đích thao tác).
  3. $P_3$: `container_context` (vùng chứa/dòng chứa theo `check_scope` cũ; trên bộ dữ liệu chuẩn hóa `step8` trường `check` không còn dùng nên nhóm này để trống, đẩy toàn bộ điều khiển tương tác phụ trợ ngoài `action_target` sang $P_4$).
  4. $P_4$: `interactive_candidate` (ứng viên tương tác bổ trợ xếp theo thứ tự DOM).

**Kiểm soát ngân sách hai tầng (Byte Guardrail + Model Token Budget):**
```text
Thuật toán PruneAndEnforceBudget(S, T, C, mode, B_byte, B_tok, Counter):
  1. S_safe <- RedactSecrets(PublicFields(S))
  2. (OrderedNodes, Reasons) <- SelectAndPrioritize(S_safe, T, C if mode=='task_condition' else None, mode)
  3. Nếu mode == 'full':
       Dom <- SerializeJSON(OrderedNodes, EvidenceFrom(OrderedNodes))
       Nếu UTF8Bytes(Dom) > B_byte: trả về (OrderedNodes, full_budget_exceeded=True, kind='byte')
       Nếu Counter != None:
         Tok <- Counter(Dom)
         trả về (OrderedNodes, Tok, full_budget_exceeded=(Tok > B_tok), kind='token' nếu vượt)
  4. Required <- {v in OrderedNodes | Reasons[v] in {'action_target', 'condition_evidence'}}
  5. Kept <- []
     Với mỗi v theo thứ tự OrderedNodes:
       Candidate <- Kept + [v]
       Nếu UTF8Bytes(SerializeJSON(Candidate, EvidenceFrom(Candidate))) <= B_byte: Kept <- Candidate
       Ngược lại nếu B_tok != None và v in Required: báo lỗi 'minimal_cluster_byte_limit'
  6. Nếu Counter != None:
       Lặp (kiểm tra còn hạn thời gian remaining_s trước mỗi lần gọi):
         Dom <- SerializeJSON(Kept, EvidenceFrom(Kept))
         Tok <- CachedCount(Counter, Dom)
         Nếu B_tok == None hoặc Tok <= B_tok: dừng
         Optional <- [v in Kept | v not in Required]
         Nếu Optional rỗng: báo lỗi 'minimal_cluster_budget'
         Loại nửa cuối (ceil(|Optional|/2)) phần tử khỏi Optional trong Kept
  7. Gắn dom_sha256 = SHA256(Dom) để Agent xác minh chuỗi gửi khớp chuỗi đã đếm; trả về kết quả.
```

Việc loại bỏ theo nửa đuôi `ceil(|Optional|/2)` giảm độ phức tạp số lần gọi API `count_tokens` từ $O(|S|)$ xuống $O(\log |S|)$, trong khi luôn bảo toàn toàn bộ tập `Required` và xác minh tính toàn vẹn bằng `dom_sha256` trước khi gọi `generate_content`.

## III.3. Kết quả kiểm chứng tài nguyên và giải thích cơ chế mất bằng chứng

Thực nghiệm đối chứng trên AuraMart, bộ dữ liệu `step9-v1` lịch sử (130 lượt, 58 cặp A/B) và **bộ dữ liệu khóa `3,000` token ngày 09/12/2026** (`89` lượt AuraMart cục bộ + `161` lượt Holdout độc lập SauceDemo) cho thấy bốn kết quả chính ở tầng cắt tỉa DOM:

1. **Hiệu quả nén token gắn liền với bảo toàn bằng chứng:** Trên 4 kịch bản thực tế pha `after` đo bằng `gemini_count_tokens`, chế độ `full` tiêu tốn từ `4.283` đến `11.022` token (vượt trần `1.000` và `3.000` trên cả 4 ca, và vượt cả trần `6.000` trên trang danh mục `TK-03`). Phương pháp đề xuất `task_condition` giảm **78.3%–82.8%** token so với `full` tại trần `1.000` token trên `GH-02`, `GH-06` và `TT-03` trong khi vẫn duy trì **100%** độ phủ bằng chứng hợp lệ. Trên `TK-03` tại trần `6.000`, `task_condition` tiêu tốn `4.204` token — thấp hơn `task_only` (`5.397` token) **22.1%** — nhờ thu gọn phần tử tương tác dư thừa để nhường chỗ cho gói `search_results`.
2. **Tác động của cấu trúc phần tử đến độ phủ bằng chứng của `task_only` trên cả hai ứng dụng:** Ở `step8_main/llm`, độ phủ đơn vị bằng chứng của `task_condition` đạt **91.9% (57/62)** so với **45.7% (32/70)** của `task_only`. Khi khóa ngân sách ở **`3.000` token** ngày 09/12/2026, độ phủ của `task_condition` giữ ổn định ở **94.4% (34/36)** trên AuraMart cục bộ (chỉ thiếu 2 đơn vị của `GH-06:FILTERED`), **100.0% (14/14)** trên `TT-03` bổ sung và **97.1% (165/170)** trên ứng dụng hoàn toàn độc lập **SauceDemo**; trong khi `task_only` tụt xuống tương ứng **33.3% (26/78)**, **0.0% (0/14)** và **45.7% (74/162)** — kéo tỷ lệ có kết luận trên SauceDemo từ **87.0% xuống 6.5%** và Recall từ **83.3% xuống 11.1%**. Phân tích `ME-1..ME-5` chứng minh nguyên nhân có tính hệ thống: `task_only` chỉ giữ được bằng chứng khi vô tình là thẻ tương tác trong ngân sách (`GH-02 @3k/6k`) hoặc trùng tên/vùng bước (`SD-07` trùng `scope="Products"`), nhưng mất toàn bộ phần tử văn bản/trạng thái (`TT-03`, `DN-01`, `page_path`, `cart_badge_count`), phần tử khả dụng vùng chứa (`cart_heading`, `inventory_list`, `checkout_summary`), danh sách (`search_results`), hoặc bị cắt đuôi ở trần chặt (`GH-02 @1k`, `GH-06 @3k` mất `cart_item_quantity_iphone_16` ngay pha `before`).
3. **Tính nhất quán giữa ước lượng và phép đo mô hình thật:** Trên 94 cấu hình đo thành công bằng `gemini-3.5-flash-lite`, bộ đếm regex cục bộ trên chuỗi JSON ước lượng cao hơn `gemini_count_tokens` trung bình **1.622×** (`1.354×–1.776×`). Việc đếm trực tiếp trên chuỗi JSON đã che bí mật và tách riêng `dom_tokens` khỏi `observed_total_tokens` (API usage) loại bỏ sai số quy đổi khi so sánh A/B.
4. **Đánh đổi phát hiện được trên danh sách dài ở trần `3.000` token (`TK-03`):** Trong khi toàn bộ 161 lượt SauceDemo đều không vượt `3.000` token, trang danh mục dài `TK-03` (`164` nút nguồn) cho thấy gói `search_results` kèm bản sao ở `evidence` chiếm **`4.445 / 7.817` byte (`56.9%`)**, khiến vòng cắt nửa đuôi thứ hai (`44 -> 23` nút) loại bỏ `combobox Danh mục` (`n-28`, nằm trong `P4` sau `20` điều khiển header/nav) và dẫn tới `5/6` lượt nhánh B dừng an toàn ở `out_of_task_filter_mutation`.

## III.4. Giới hạn kỹ thuật và hướng phát triển

- **Kiến trúc bộ giải mã `target_object` theo ứng dụng:** Trong phiên bản hiện tại của `snapshot.py`, ngoài quy tắc chung (`data-target-object`, `[data-observation-region]`, `[data-collection]`), các quy tắc nhận diện chuyên biệt cho AuraMart và bộ Holdout độc lập **SauceDemo (`11` ca `SD-01..SD-11`, `23` biến thể)** vẫn được viết trực tiếp bằng nhánh điều kiện theo tên miền/mốc trang (`isSauceDemo`, `data-test`) để chứng minh khả năng tổng quát hóa ngoài miền tinh chỉnh (`97.1%` coverage, Recall `83.3%`, `FPR = 0%`). Trong kỹ thuật sản phẩm hóa tiếp theo, cần tách phần cấu hình `target_object` thành tệp ánh xạ khai báo theo ứng dụng (tổng quát hóa từ `docs/bang-anh-xa-nghiem-thu.csv`) thay vì mở rộng `snapshot.py` bằng mã lệnh thủ công.
- **Thuật toán cắt nửa đuôi và thứ tự ưu tiên điều khiển biểu mẫu (`TK-03 @3k`):** Phát hiện từ `TK-03` tại `3.000` token chỉ ra hai cải tiến cụ thể cho bước sau: (1) ưu tiên các điều khiển biểu mẫu cùng `target.scope` (`select`, `combobox`, `input`) vào nhóm `P2/P3` trước các liên kết điều hướng đầu trang (`<a href>`) trong `P4`, tránh bị cắt mất khi ngân sách hẹp; (2) tránh nhân bản nguyên mảng `value`/`ids` của gói `collection` giữa `nodes` và `evidence` khi tuần tự hóa gửi LLM, đồng thời thay cắt nửa đuôi `ceil(|Optional|/2)` bằng tìm kiếm nhị phân có đệm hệ số `1.62×` để tận dụng sát trần token.
- **Giới hạn mẫu số và phiên bản triển khai online:** Các lượt chạy kiểm chứng thực tế trên `https://aura-mart-seven.vercel.app` (ngày 07/12 và 09/12/2026) xác nhận tính tái lập của giao thức và cơ chế tự làm mới phiên `900s`, nhưng vẫn giữ tách riêng khỏi cohort có kiểm soát cục bộ (`http://127.0.0.1:3338`) vì phiên bản triển khai máy chủ công khai có thể thay đổi độc lập ngoài kiểm soát SHA-256 cục bộ; còn đợt đo khóa `repetitions = 2` giúp định lượng rõ xu hướng nhưng cần tăng số lần lặp nếu thực hiện kiểm định giả thuyết thống kê ở quy mô lớn hơn.
