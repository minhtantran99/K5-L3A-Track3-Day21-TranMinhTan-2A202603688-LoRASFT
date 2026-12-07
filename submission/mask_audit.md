# Mask audit · đường tự do · custom_data/train.jsonl · row tk-0000

## Phần được tính loss (53 / 239 token)

```text
{"intent": "tra_cuu", "kenh": "web", "so_tien_vnd": 1200000, "uu_tien": "binh_thuong", "can_hoan_tien": false}<|im_end|>
```

## Phần chỉ là context (trích)

```text
<|im_start|>system
Trích xuất thông tin ticket CSKH tiếng Việt thành đúng một JSON gồm 5 trường: {"intent": "tra_cuu|doi_dia_chi|khieu_nai_tre|hoan_tien|huy_don", "kenh": "app|web|hotline|zalo", "so_tien_vnd": int, "uu_tien": "binh_thuong|gap", "can_hoan_tien": bool}. Chuẩn hoá số tiền về VNĐ (ví dụ 250k=250000, 1tr2=1200000, không nhắc=0). Chỉ trả lời JSON.<|im_end|>
<|im_start|>user
Mình đặt đơn 1 triệu 2 qua website, nhờ kiểm tra trạng thái vận chuyển, lúc nào tiện phản hồi nhé.<|im_end|>
<|im_start|>assistant
<think>

</think>



```

| Kiểm tra | Kết quả |
|---|---|
| examples → rows | 200 → 200 (mask last) |
| tokens per row (p50 / p95 / max) | 242 / 250 / 253 |
| supervised share of all tokens | 21.4% |
| rows skipped | 0 |
| this row: supervised tokens | 53 / 239 |
| tool results supervised? | False |
| benchmark | 20 items · scorer json |
| overlap train ↔ bench (exact / near / same group) | 0 / 0 / 0 |

## Nhận xét của bạn

Dữ liệu `custom_data/train.jsonl` gồm 200 dòng synthetic do script `custom_data/make_tickets.py` sinh ra cho bài toán trích xuất và chuẩn hoá ticket CSKH tiếng Việt sang JSON 5 trường. Ở dòng mẫu `tk-0000`, loss chỉ tính trên **53 / 239 token** (chiếm 21.4% trên toàn bộ tập train) tương ứng đúng chuỗi JSON đầu ra của assistant kèm token kết thúc `<|im_end|>`, trong khi toàn bộ system prompt, nội dung tin nhắn user và khối `<think>\n\n</think>` rỗng đều bị loại khỏi loss (gán `-100`) để model chỉ học tạo câu trả lời chuẩn hoá chứ không học vẹt phần đề bài. Do cấu trúc bài toán chỉ có 1 lượt user → assistant (không có lượt tool), `tool results supervised?` là `False`; nếu sau này mở rộng sang multi-turn có tool thì kết quả từ tool cũng bắt buộc nằm trong phần context bị loại khỏi loss. Bộ benchmark `custom_data/dev.jsonl` (20 item, scorer `json`) được tách theo nhóm mẫu câu (`group`) với các chỉ số trùng lặp `exact / near / same_group = 0 / 0 / 0`, đảm bảo dữ liệu đánh giá hoàn toàn held-out và không bị rò rỉ mẫu câu từ tập train.
