# LAB 21 · Báo cáo (1 trang)

Nhóm: Tran Minh Tan (2A202603688 — nhóm 1 người) · Máy: CPU (Intel i7-13700H, 32 GB RAM, không có GPU) · Adapter: live do cá nhân train (`adapters/tickets-lora`)
Đường: tự do (dữ liệu synthetic & benchmark tự dựng `custom_data/`, scorer `json`) · Model: `Qwen/Qwen3-0.6B`
Repo: `K5-L3A-Track3-Day21-TranMinhTan-2A202603688-LoRASFT` · Thành viên và đóng góp: xem `TEAM.md`
Link adapter / GGUF: Chưa upload (đã lưu cục bộ tại `adapters/tickets-lora` và `out/custom-{f16,Q8_0,Q4_K_M}.gguf`; cần upload Drive/HF và điền link trước khi nộp LMS) · Công cụ AI đã dùng: Antigravity (hỗ trợ sinh code dataset, chạy lệnh và tổng hợp báo cáo theo số liệu từ `results/`)

## 1 · Mask audit
Ở dòng mẫu `tk-0000` (`custom_data/train.jsonl`), loss chỉ tính trên **53 / 239 token** (chiếm **21.4%** trên toàn bộ 200 dòng train: `10,326 / 48,269` token), tương ứng đúng JSON 5 trường của assistant và token `<|im_end|>`. Toàn bộ system prompt, nội dung user và khối `<think>\n\n</think>` rỗng bị gán `-100` để model không học vẹt đề bài hay tự bịa phần quan sát/context (`tool results supervised? = False`). Tập `custom_data/dev.jsonl` (20 item) được tách theo `group` mẫu câu với `overlap exact / near / same_group = 0 / 0 / 0` (`results/free_check.json`).

## 2 · Train
Config: `r = 16`, `α = 32`, `target_modules = all-linear` (`10,092,544 / 606,142,464` tham số, `1.67%`), `lr = 2e-4`, `epochs = 1.0`, `effective_batch = 8` · rows: `200` · thời gian: `12.4` phút (`742.2` giây, `25` steps).
Train loss giảm đều từ `0.1866` (step 5) xuống `0.0174` (step 25, trung bình `0.0632`), nhưng loss trên tập train chỉ đo mức khớp token đã thấy và không chứng minh được khả năng tổng quát hoá trên template mới hay bảo toàn contract khác — chỉ bước 3 mới trả lời được điều đó.

## 3 · Base vs adapted trên cùng dev task / benchmark item IDs (k = 3, n = 20)

| | prompt | pass^k | tokens / solved |
|---|---|---|---|
| base (prompt tốt nhất) | few | 0.15 | 3691 |
| adapted | zero | 0.05 | 661 |
| regression: LogiX SQL (`--limit 20`, few) | base → adapted | 0.20 → 0.00 | |

*(Tham khảo thêm từ `results/`: `base-custom-zero` đạt `pass^k = 0.05`, `pass^1 = 0.07`, `3792` tok/solved; `base-custom-few` đạt `pass^1 = 0.17`; `adapted-custom-zero` đạt `pass^1 = 0.37`.)*

Kết luận: Xét riêng `pass^k` (`k = 3`), `adapted` (`0.05`) **không thắng** `base-few` (`0.15`), dù `adapted` đạt `pass^1 = 0.37` (cao hơn gấp đôi `base-few` `0.17`, giải đúng ít nhất 1/3 lượt ở `13/20` item so với `4/20`) và giảm **5.6×** chi phí token mỗi lượt giải đúng (`661` vs `3691`). Nguyên nhân là khi train 1 epoch (`25` bước) và lấy mẫu ở `temperature = 0.7`, nhiều item của `adapted` chỉ đúng `1/3` hoặc `2/3` lượt (nhầm giữa `uu_tien` hoặc nhầm `tra_cuu` với `khieu_nai_tre`) nên không đạt `3/3` cho `pass^k`. Đổi lại, regression trên `LogiX SQL` giảm `0.20 → 0.00` (`delta = -0.20`, `format = 0.60 → 0.00`): kiểm tra mẫu trong `results/adapted-sql-few.json` cho thấy model vẫn viết được câu `SELECT` nhưng quên bọc khối ```` ```sql ```` do đã quen xuất văn bản JSON trần không có markdown fence.

## 4 · Export
| file | MB | pass^k |
|---|---|---|
| trước export (HF) | — | 0.05 |
| `custom-f16.gguf` | 1198.2 | 0.05 |
| `custom-Q8_0.gguf` | 639.4 | 0.05 |
| `custom-Q4_K_M.gguf` | 396.7 | 0.00 |

Chat template nằm trong GGUF (`template_in_gguf = true`, 4168 ký tự). Bản `f16` và `Q8_0` giữ nguyên `pass^k = 0.05` (giảm nhẹ `pass^1` từ `0.37` xuống `0.30`), trong khi `Q4_K_M` rớt xuống `pass^k = 0.00` (`pass^1 = 0.22`) do lượng tử hoá 4-bit trên model 0.6B làm sai lệch trích xuất trường/số tiền.

**Thí nghiệm thêm (`--no-template-kwargs`, `results/export-no-kwargs.json`):** Khi không gửi `enable_thinking=false` tới `llama-server`, độ dài prompt giảm từ `190` xuống `186` token (mất tiền tố `<think>\n\n</think>`) và cả `custom-f16.gguf` lẫn `custom-Q8_0.gguf` đều rớt về `pass^1 = 0.00`, `pass^k = 0.00` vì prompt sai lệch với prefix lúc train và model tiêu hết `96` token đầu ra vào suy luận nội bộ trước khi sinh JSON.

## 5 · Điều chúng tôi chưa chắc
Bộ dữ liệu synthetic `200` train / `20` dev chỉ có 25 template group nên chưa đại diện hết ngôn ngữ tự nhiên ngoài thực tế; với `n = 20` item dev, mỗi 1 item thay đổi `0.05` điểm `pass^k`. Phép đo mới chạy 1 seed (`seed = 21`), `1` epoch (`25` steps) ở `temperature = 0.7` (`k = 3`) và `regression` chạy trên `--limit 20` task `LogiX SQL` đầu tiên để phù hợp tốc độ CPU, nên chưa kiểm chứng liệu tăng lên 2–3 epoch hoặc thêm ít mẫu giữ format ```` ```sql ```` có cải thiện đồng thời cả `pass^k` lẫn regression hay không.
