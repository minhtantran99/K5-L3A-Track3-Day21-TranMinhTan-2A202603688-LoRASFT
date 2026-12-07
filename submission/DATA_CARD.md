# Data card · chỉ cho đường tự do

Nhóm đi đường LogiX thì bỏ qua file này. Viết ngắn, mỗi ô 1–3 câu.

## Dữ liệu train
- Nguồn: Dữ liệu synthetic tự sinh bằng script `custom_data/make_tickets.py` cho bài toán trích xuất và chuẩn hoá ticket CSKH tiếng Việt sang JSON 5 trường (`intent`, `kenh`, `so_tien_vnd`, `uu_tien`, `can_hoan_tien`).
- License, quyền dùng: Tự tạo 100% synthetic phục vụ bài lab (không sử dụng dữ liệu người dùng thật, không chứa PII hay bản quyền bên thứ ba).
- Số example → số row: 200 → 200 · token p50 / p95: 242 / 250 · share được tính loss: 21.4% (0.2139)
- Đã làm sạch gì, bỏ gì, vì sao: Khử trùng lặp prompt trong mỗi nhóm (`seen_prompts`), chuẩn hoá khoảng trắng/dấu câu, và tách cứng 5 template group sang tập `dev` (loại bỏ toàn bộ các câu thuộc 5 group đó khỏi tập `train`, kể cả phần dư không chọn vào 20 item `dev`, để tránh rò rỉ mẫu câu).

## Benchmark
- Đo cái gì, vì sao quan trọng với nhóm: Đo độ chính xác trích xuất cấu trúc JSON 5 trường và chuẩn hoá số tiền tiếng Việt (`250k` → `250000`, `1tr2` → `1200000`, `1.5 triệu` → `1500000`, không ghi → `0`), đồng thời phân biệt cờ `can_hoan_tien` dựa trên ngữ cảnh (ví dụ `huy_don` có kèm hoàn tiền hay không). Quan trọng vì model 0.6B khi zero-shot dễ trả lời dài dòng bằng văn xuôi hoặc sai định dạng/đơn vị tiền.
- Nguồn và số item: `custom_data/dev.jsonl`, gồm 20 item (4 item/intent từ 5 template group held-out) · scorer: `json` · ngưỡng PASS: 1.0 (khớp toàn bộ 5 trường).
- Vì sao benchmark là held-out: Chia theo `group` mẫu câu (20 group train hoàn toàn tách biệt với 5 group dev); kết quả kiểm tra overlap từ `results/free_check.json` là `exact / near / group = 0 / 0 / 0`.
- Scorer có thể sai ở đâu (đúng mà bị chấm sai, sai mà vẫn qua): Scorer `json` (`s_json` trong `labkit/custom.py`) kiểm tra tập con key (`_subset`) và cho phép *extra keys*, đồng thời `first_json()` tách khối JSON đầu tiên dù xung quanh có văn bản thừa — nên model sinh thêm key lạ hoặc nói dài dòng trước/sau JSON vẫn đạt PASS (sai mà vẫn qua ở pass^k, chỉ bị phản ánh qua `tokens / solved`). Ngược lại, nếu model trả lời đúng ý nhưng viết thiếu dấu hoặc nhầm kiểu dữ liệu (`"250000"` thay vì `250000`) sẽ bị chấm FAIL.

## Regression
- Đo thứ gì không được train: Đo trên 20 task đầu của `LogiX SQL` dev (`--regress logix-sql --limit 20`, prompt `few`, k = 3) — tác vụ viết câu `SELECT` SQLite không liên quan và không nằm trong dữ liệu train để kiểm tra adapter có làm suy giảm năng lực sẵn có của model gốc hay không.
