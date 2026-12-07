# BÁO CÁO KẾT QUẢ THỰC HIỆN GIAI ĐOẠN 3 & GIAI ĐOẠN 4 — PHẦN THU DOM, ÁNH XẠ, CẮT TỈA DOM, ĐO TOKEN VÀ PHÂN TÍCH MẤT BẰNG CHỨNG

**Đề tài:** Nâng cao hiệu quả kiểm thử chức năng web bằng AI Agent dựa trên LLM và cắt tỉa DOM theo điều kiện kiểm tra  
**Người thực hiện:** Nguyễn Quang Huy — Lập trình (Playwright, trích xuất DOM, ánh xạ phần tử, 4 chế độ cắt tỉa DOM, đo token & phân tích mất bằng chứng)  
**Giai đoạn:** Giai đoạn 3 (Tích hợp và chạy thử) & Giai đoạn 4 (Đánh giá và viết bài)  
**Ngày lập báo cáo:** 07/12/2026  
**Kho mã nguồn:** `llm-web-testing-dom-pruning` (nhánh `huy-hoan-thien-gd3-gd4`, nền `main` commit `2be98af`)  
**Ứng dụng kiểm thử thật:** AuraMart online (`https://aura-mart-seven.vercel.app/vi`)  
**Tài liệu liên kết:** [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv) · [bao-cao-xac-nhan-dom-huy.md](bao-cao-xac-nhan-dom-huy.md) · [phieu-doi-soat-dom-huy.md](phieu-doi-soat-dom-huy.md) · [online-sources-20261207-huy.json](online-sources-20261207-huy.json)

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

Toàn bộ ánh xạ 2 tầng (23 đối tượng tầng demo `store.html` + toàn bộ đích thao tác và 15 đối tượng bằng chứng trên 5 ca AuraMart `DN-01`, `GH-02`, `GH-06`, `TK-03`, `TT-03`) đã được chuẩn hóa đầy đủ trong [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv).

## 3. Chuẩn hóa 4 chế độ cắt tỉa DOM trên `SnapshotPruner` & Công cụ đối chứng `verify_dom_modes.py`
Để đáp ứng Mục 10.4 của kế hoạch nghiệm thu và cho phép so sánh công bằng cả 4 cấu hình nghiên cứu trên cùng một pipeline tuần tự hóa JSON + che bí mật + `gemini_count_tokens`:
1. **Mở rộng `SnapshotPruner` (`src/webtest/pruning/adapter.py`) theo quy trình TDD:**
   - Hỗ trợ đầy đủ 5 chế độ: `integration`, `full`, `tag_filter`, `task_only`, `task_condition`, giữ nguyên 100% hành vi tương thích ngược với 270 bài test nền.
   - **Quy tắc minh bạch cho `mode="full"`:** Không bao giờ âm thầm cắt nút rồi vẫn gọi là `full`. Trước khi gọi bộ đếm từ xa `counter`, kiểm tra `dom_bytes <= byte_budget`; nếu vượt byte thì bỏ qua `counter` và gắn cờ `full_budget_exceeded=True, budget_overflow_kind="byte"`. Nếu vừa byte nhưng vượt `model_token_budget`, vẫn giữ đủ nút và gắn cờ `full_budget_exceeded=True, budget_overflow_kind="token"` (hoặc ném `AgentError("full_budget_exceeded")` khi bật `strict_full_budget=True`).
   - **Chế độ `mode="tag_filter"`:** Ủy quyền sang `DOMPruner` giữ thẻ tương tác và tiêu đề/văn bản ngắn (≤ 100 ký tự), áp dụng cùng cơ chế giới hạn byte và cắt nửa đuôi khi vượt trần token (`budget_trimmed=True`).
2. **Xây dựng công cụ [verify_dom_modes.py](../verify_dom_modes.py) và bộ kiểm thử mới:**
   - Bổ sung 14 bài kiểm thử mới ([tests/test_huy_stage3_dom_pruning.py](../tests/test_huy_stage3_dom_pruning.py): 8 test; [tests/test_verify_dom_modes.py](../tests/test_verify_dom_modes.py): 6 test), nâng tổng bộ test tự động lên **284/284 PASS (`OK`, 19.37s)**.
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

Tổng hợp từ 130 lượt `step9-v1`, 36 dòng `replay.json`, 96 dòng đối chứng 4 chế độ và 21 lượt chạy online ngày 07/12/2026, các tình huống mất bằng chứng sau cắt tỉa DOM phân thành **5 cơ chế kỹ thuật rõ rệt**:

| Mã cơ chế | Tên cơ chế mất bằng chứng | Ca điển hình & Chế độ bị ảnh hưởng | Bản chất kỹ thuật ở tầng DOM & Bộ lọc | Tác động lên Agent & Test Oracle (khớp báo cáo Mai) |
|---|---|---|---|---|
| **ME-1** | **Mất phần tử văn bản / tiêu đề / trạng thái chỉ đọc ngoài mục tiêu thao tác** | `TT-03` (`task_only`: 0/14 ở `step8_main/llm`, 0/7 ở online 07/12); `DN-01` (`task_only`: 0/4 ở `step8_main/llm`) | `task_only` chỉ giữ `action_target`, `action_label` khớp thực thể bước và nút tương tác (`is_interactive=True`). Các thẻ `span`/`strong`/`h2` chứa số lượng đơn, tạm tính, phí giao hàng, tổng tiền, `page_path` và `account_logged_in` có `actions=[]` nên bị loại bỏ hoàn toàn ở **mọi mức trần** (kể cả 6.000 token). | Ở `TT-03`, việc cắt mất tiêu đề `checkout_review_heading` còn làm chính Agent mù mốc xác nhận sau bấm -> trả `agent_blocked` trước khi Oracle chấm; ở `DN-01`, Oracle trả `INCONCLUSIVE (missing_evidence -> U_clean)`. |
| **ME-2** | **Mất phần tử khả dụng vùng chứa (`ui_available`) dù bằng chứng sản phẩm vẫn còn** | `GH-06` (`task_only`: 24/40 ở `step8_main/llm`, mất `cart_heading` ở 8/8 lượt `step8_main` và cả 3/3 lượt online 07/12) | Trong `GH-06`, thực thể `Samsung Galaxy S24 Ultra` trùng chuỗi với witness `n-78` nên witness vắng mặt may mắn sống sót qua nhãn `action_label`, còn ô số lượng iPhone sống sót vì là `input[type=number]`. Tuy nhiên thẻ `<h1>Giỏ hàng</h1>` (`cart_heading`) không tương tác và không chứa chuỗi "Samsung" nên bị `task_only` loại bỏ sạch. | Vì Oracle chấm đa điều kiện theo toán tử **AND**, thiếu 1/3 điều kiện (`cart-available`) buộc toàn ca dừng an toàn ở `INCONCLUSIVE (missing_evidence)`: biến bản chuẩn thành `U_clean` và biến bản lỗi `DELETE_NO_EFFECT` thành bỏ sót `FN_UNCONCLUDED` (`U_fault`). |
| **ME-3** | **Mất hoàn toàn gói bằng chứng danh sách (`collection witness`)** | `TK-03` (`task_only`: 0/4 ở `step8_main/llm`, 0/3 ở `scripted`, 0/2 ở mỗi đợt bổ sung; `tag_filter`: 0/1 ở mọi trần) | Đối tượng `search_results` được tổng hợp thành một nút `meta` (`actions=[]`) chứa danh sách 12 văn bản sản phẩm + `proof.ids` đặt ở cuối snapshot (168 nút). `task_only` không giữ nút `meta` này; `tag_filter` loại/cắt đuôi nút `meta` này ở mọi trần `1k/3k/6k`. | Mất 100% khả năng phát hiện lỗi sai dòng cuối (`LAST_ROW_WRONG`) và kết quả rỗng (`EMPTY_RESULTS`); Oracle buộc trả `INCONCLUSIVE (missing_evidence)` -> Recall = `0/2 (0.0%)` trên cả 2 đợt bổ sung của `task_only`, so với `1/1 (100.0%)` ở `task_condition` khi không lỗi API. |
| **ME-4** | **Bị cắt đuôi do ngân sách token hẹp dù phần tử thuộc loại tương tác** | `GH-02` tại trần `1.000` token (`task_only` & `tag_filter`: 0/2 ở cả `replay.json` lẫn online 07/12; trong khi ở `3.000/6.000` đạt 2/2) | Trên trang giỏ hàng `/vi/cart`, 2 ô số lượng `input[type=number]` là phần tử tương tác nên có mặt trong nhóm `interactive_candidate` (ưu tiên P3) của `task_only`. Khi ngân sách rộng (3k–6k), chúng nằm gọn trong danh sách; nhưng khi siết ngân sách xuống `1.000` token, thuật toán cắt nửa đuôi loại bỏ nhóm P3, kéo theo mất cả 2 ô số lượng. Ngược lại `task_condition` xếp chúng vào nhóm P1 (`condition_evidence`) nên giữ trọn 2/2 chỉ với 846 token. | Chứng minh trực tiếp câu hỏi nghiên cứu: ngay cả khi bằng chứng vô tình là thẻ tương tác, `task_only` vẫn dễ gãy dưới trần token chặt, còn `task_condition` bảo vệ ổn định cụm bằng chứng tối thiểu. |
| **ME-5** | **Tràn ngân sách cụm bằng chứng tối thiểu (`minimal_cluster_budget`) & thiếu witness có kiểm soát (`FILTERED`)** | `TK-03` tại trần `1.000` token (`task_condition`: `minimal_cluster_budget`); `GH-06:FILTERED` (`step8_main`: 4 đơn vị ở LLM, 2 đơn vị ở scripted/verification) | Riêng bản thân nút `search_results` (12 dòng sản phẩm + 12 URL định danh) cùng nút `Áp dụng` đã lớn hơn `1.000` token Gemini (~1.5k–2.6k token), nên `SnapshotPruner` từ chối cắt dở cụm bắt buộc và báo rõ `minimal_cluster_budget`. Ở `FILTERED`, witness cố ý bị lược bỏ trước lọc để xác minh Oracle không gian lận dùng DOM gốc cứu verdict. | Đảm bảo tính trung thực tuyệt đối của phép đo: thà dừng tường minh vì trần token không đủ chứa cụm bằng chứng tối thiểu còn hơn cắt dở danh sách gây chấm `PASS` giả tạo. |

## 3. Bảng đối chiếu phối hợp đa thành viên trong Giai đoạn 4

| Thành viên | Điểm phối hợp trực tiếp với phần của Nguyễn Quang Huy | Trạng thái đồng bộ số liệu (07/12/2026) |
|---|---|---|
| **Chu Bách Trúc Mai** *(Test Oracle)* | Khớp 1-1 mối quan hệ nhân–quả: Huy giải thích *tại sao* bộ lọc cắt mất phần tử (ME-1..ME-5), Mai giải thích *cách Oracle xử lý* (`missing_evidence -> INCONCLUSIVE / U_clean`, `FP = 0`). | **Khớp 100%** trên toàn bộ 10 dòng `step8_main` (`per-case.json`), 19 bản ghi `review-needed.json` (đã cập nhật đúng sửa đổi của Trang: 2 `GH-02/L-02`, 2 `DN-01/L-09`, 1 `GH-02/CRASH` ở nhóm `UNKNOWN`), và cùng tái lập nhất quán ca `GH-06:none` LLM online (`task_condition` PASS vs `task_only` `missing_evidence`). |
| **Nguyễn Thị Cẩm Vân** *(Thực nghiệm & Chỉ số)* | Tách rõ `dom_tokens`, `dom_bytes`, `regex_tokens` và `observed_total_tokens` (API usage); tách độ phủ đơn vị bằng chứng (`evidence_coverage`) khỏi tỷ lệ lượt không thiếu bằng chứng (`SUFFICIENT / reached`). | **Khớp 100%** với bảng tài nguyên và bảng độ phủ của `run_step9.py` (`130` lượt / `58` cặp lịch sử; `42` lượt / `14` cặp online 05/12; `21` lượt / `7` cặp Huy 07/12 tách riêng). |
| **Trang** *(Dữ liệu & Nhãn)* | Cung cấp bảng ánh xạ 2 tầng [bang-anh-xa-nghiem-thu.csv](bang-anh-xa-nghiem-thu.csv), đính kèm đầy đủ thư mục log sạch của Huy ngày 07/12/2026 vào nhánh PR để Trang kiểm chéo độc lập; ghi rõ `tử/mẫu` cạnh mọi `%`. | Đã sẵn sàng cho Trang kiểm chéo; bộ đọc `target_object` cho `holdout-saucedemo` được ghi nhận vào mục Giới hạn & Việc tiếp theo chờ nhóm hợp nhất thư mục `holdout-saucedemo`. |
| **Trần Văn Thịnh** *(Nhóm trưởng & Tích hợp)* | Mở rộng sạch `SnapshotPruner` hỗ trợ đủ 4 chế độ không phá vỡ 270 test nền; không sửa `loop.py` hay `datasets/cases/*.json`; gửi bản thảo phần thuật toán & mất bằng chứng để Thịnh biên tập vào bài báo chung. | Đã hoàn thiện trên nhánh `huy-hoan-thien-gd3-gd4`, đạt **284/284 test PASS**, sẵn sàng cho Thịnh rà soát trước khi merge. |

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
  1. $P_1$: `action_target` (đích thao tác phục vụ Agent) và $P_1'$: `condition_evidence` (nút có `target_object`, `data-testid`, selector ánh xạ hoặc mốc `landmark` khớp với $C$, bao gồm cả dấu hiệu `application_fatal` nếu $C$ khai báo `fatal_markers`).
  2. $P_2$: `action_label` (ngữ cảnh định vị quanh đích thao tác).
  3. $P_3$: `container_context` (vùng chứa/dòng chứa đối tượng bằng chứng).
  4. $P_4$: `interactive_candidate` (ứng viên tương tác bổ trợ).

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
       Nếu UTF8Bytes(SerializeJSON(Kept + [v])) <= B_byte: Kept.append(v)
       Ngược lại nếu B_tok != None và v in Required: báo lỗi 'minimal_cluster_byte_limit'
  6. Nếu Counter != None:
       Lặp:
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

Thực nghiệm đối chứng trên ứng dụng AuraMart (`https://aura-mart-seven.vercel.app`) và bộ dữ liệu đối soát `step9-v1` (130 lượt lịch sử, 58 cặp A/B) cho thấy ba kết quả chính ở tầng cắt tỉa DOM:

1. **Hiệu quả nén token gắn liền với bảo toàn bằng chứng:** Trên 4 kịch bản thực tế pha `after` đo bằng `gemini_count_tokens`, chế độ `full` tiêu tốn từ `4.283` đến `11.022` token (vượt trần `1.000` và `3.000` trên cả 4 ca, và vượt cả trần `6.000` trên trang danh mục `TK-03`). Phương pháp đề xuất `task_condition` giảm **78.3%–82.8%** token so với `full` tại trần `1.000` token trên `GH-02`, `GH-06` và `TT-03` trong khi vẫn duy trì **100%** độ phủ bằng chứng hợp lệ. Trên `TK-03` tại trần `6.000`, `task_condition` tiêu tốn `4.204` token — thậm chí thấp hơn `task_only` (`5.397` token) **22.1%** — nhờ thu gọn phần tử tương tác dư thừa để nhường chỗ cho gói `search_results`.
2. **Tác động của cấu trúc phần tử đến độ phủ bằng chứng của `task_only`:** Ở `step8_main/llm`, độ phủ đơn vị bằng chứng của `task_condition` đạt **91.9% (57/62)** (phần thiếu duy nhất ngoài lỗi API đến từ biến thể cố ý `FILTERED`), trong khi `task_only` chỉ đạt **45.7% (32/70)**. Phân tích từng ca chỉ ra quy luật rõ ràng: `task_only` chỉ giữ được bằng chứng khi đối tượng kiểm tra vô tình trùng là phần tử tương tác (`GH-02` ở ngân sách 6.000 token: 8/8 = 100%), nhưng mất **0%–60%** khi bằng chứng nằm ở văn bản/tiêu đề chỉ đọc (`TT-03`: 0/14, `DN-01`: 0/4), tiêu đề khả dụng vùng chứa (`GH-06`: mất `cart_heading` ở 8/8 lượt), hoặc gói danh sách (`TK-03`: 0/4). Đặc biệt ở `TT-03`, việc `task_only` cắt mất tiêu đề `checkout_review_heading` không chỉ khiến Oracle thiếu bằng chứng mà còn làm chính Agent không nhận ra đã tới màn xem lại đơn (`agent_blocked`).
3. **Tính nhất quán giữa ước lượng và phép đo mô hình thật:** Trên 94 cấu hình đo thành công bằng `gemini-3.5-flash-lite`, bộ đếm regex cục bộ trên chuỗi JSON ước lượng cao hơn `gemini_count_tokens` trung bình **1.622×** (`1.354×–1.776×`). Việc đếm trực tiếp trên chuỗi JSON đã che bí mật và tách riêng `dom_tokens` khỏi `observed_total_tokens` (API usage) loại bỏ sai số quy đổi khi so sánh A/B.

## III.4. Giới hạn kỹ thuật và hướng phát triển

- **Phạm vi resolver hiện tại:** Các quy tắc ánh xạ `target_object` trong `snapshot.py` hiện gắn với cấu trúc giao diện của AuraMart (hai sản phẩm chủ đạo Samsung Galaxy S24 Ultra, Apple iPhone 16 và 5 ca cốt lõi `DN-01`, `GH-02`, `GH-06`, `TK-03`, `TT-03`). Việc mở rộng sang ứng dụng đánh giá độc lập (`holdout-saucedemo` theo đề xuất của Trang gồm 11 ca / 23 biến thể) cần bổ sung lớp adapter tách biệt cấu hình theo ứng dụng mà không hard-code vào `snapshot.py`, nhằm đánh giá khả năng tổng quát hóa ngoài miền tinh chỉnh.
- **Thuật toán cắt nửa đuôi (`half-tail drop`):** Cơ chế loại bỏ `ceil(|Optional|/2)` nút phụ giúp giảm số lần gọi `count_tokens`, nhưng chưa tối ưu hóa sát trần token (có thể loại bớt nhiều nút ngữ cảnh hơn mức tối thiểu cần bỏ). Trong nghiên cứu tiếp theo, có thể cải tiến bằng tìm kiếm nhị phân (binary search) trên độ dài phần tử tùy chọn hoặc ước lượng trọng số từng nút đã hiệu chỉnh theo hệ số `1.62×` để giảm gọi API mà vẫn tận dụng tốt ngân sách.
- **Giới hạn mẫu số và phiên bản triển khai online:** Các lượt chạy trên `https://aura-mart-seven.vercel.app` ngày 07/12/2026 cung cấp bằng chứng tái lập độc lập cho cơ chế hoạt động của 4 chế độ DOM và cặp LLM `GH-06:none`, nhưng chưa tự động xác minh hash triển khai máy chủ xuyên suốt giữa các ngày và có số lần lặp nhỏ; kết luận thống kê tổng quát cần đợt thực nghiệm khóa phiên bản có số lần lặp lớn hơn (theo giao thức chốt của Vân) và bộ ca trên ứng dụng độc lập.
