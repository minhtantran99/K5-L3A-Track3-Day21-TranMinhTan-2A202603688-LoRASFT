#!/usr/bin/env python3
"""Synthetic Vietnamese CSKH / order-support ticket extraction dataset (Free Track).

Task: Extract a strict 5-key JSON object from informal Vietnamese customer messages:
  {
    "intent": "tra_cuu" | "doi_dia_chi" | "khieu_nai_tre" | "hoan_tien" | "huy_don",
    "kenh": "app" | "web" | "hotline" | "zalo",
    "so_tien_vnd": int,      # normalized to VND integer (e.g. 250k -> 250000, 1tr2 -> 1200000; 0 if unmentioned)
    "uu_tien": "binh_thuong" | "gap",
    "can_hoan_tien": bool
  }

Each template family has its own `group` id so group-based splitting guarantees zero
template leakage between train and held-out dev.
"""
import json
import random
from pathlib import Path

SYSTEM = (
    "Trích xuất thông tin ticket CSKH tiếng Việt thành đúng một JSON gồm 5 trường: "
    '{"intent": "tra_cuu|doi_dia_chi|khieu_nai_tre|hoan_tien|huy_don", '
    '"kenh": "app|web|hotline|zalo", "so_tien_vnd": int, '
    '"uu_tien": "binh_thuong|gap", "can_hoan_tien": bool}. '
    "Chuẩn hoá số tiền về VNĐ (ví dụ 250k=250000, 1tr2=1200000, không nhắc=0). Chỉ trả lời JSON."
)

CHANNELS = [
    ("app", ["trên app", "qua ứng dụng", "ở app điện thoại"]),
    ("web", ["trên web", "qua website", "ở trang chủ"]),
    ("hotline", ["qua tổng đài", "gọi hotline", "qua số CSKH"]),
    ("zalo", ["qua Zalo", "nhắn Zalo OA", "trên Zalo"]),
]

AMOUNTS = [
    (0, ["chưa rõ giá trị", "không nhớ số tiền", "không ghi giá"]),
    (150_000, ["150k", "150 nghìn", "150.000đ"]),
    (250_000, ["250k", "250 nghìn", "250.000 đồng"]),
    (350_000, ["350k", "350 nghìn", "ba trăm năm mươi nghìn"]),
    (500_000, ["500k", "năm trăm nghìn", "500.000đ"]),
    (750_000, ["750k", "750 nghìn", "750.000 đồng"]),
    (1_200_000, ["1tr2", "1.2 triệu", "1 triệu 2"]),
    (1_500_000, ["1tr5", "1.5 triệu", "một triệu rưỡi"]),
    (2_000_000, ["2tr", "2 triệu", "2.000.000đ"]),
]

URGENCY = [
    ("gap", ["cần xử lý gấp trong hôm nay", "khẩn cấp giúp mình", "rất gấp rồi nha"]),
    ("binh_thuong", ["xử lý theo quy trình giúp mình", "lúc nào tiện phản hồi nhé", "không quá vội"]),
]

# 25 distinct template groups across 5 intents (5 distinct template families per intent).
# Splitting by group keeps entire phrasing families strictly on one side (train or dev).
TEMPLATES = [
    # tra_cuu (5 groups)
    ("grp_tracuu_01", "tra_cuu", False, "Mình đặt đơn {amt_phrase} {ch_phrase}, nhờ kiểm tra trạng thái vận chuyển, {urg_phrase}."),
    ("grp_tracuu_02", "tra_cuu", False, "Kiểm tra giúp em đơn hàng {amt_phrase} tạo {ch_phrase}, giờ giao tới đâu rồi ạ? {urg_phrase}."),
    ("grp_tracuu_03", "tra_cuu", False, "Alo shop xem hộ mã vận đơn {amt_phrase} đặt {ch_phrase}, {urg_phrase}."),
    ("grp_tracuu_04", "tra_cuu", False, "Cho tôi hỏi tiến độ gói hàng {amt_phrase} đặt {ch_phrase}, hiện {urg_phrase}."),
    ("grp_tracuu_05", "tra_cuu", False, "Đơn {amt_phrase} mình vừa lên {ch_phrase} sao chưa thấy cập nhật hành trình vậy, {urg_phrase}."),
    # doi_dia_chi (5 groups)
    ("grp_diachi_01", "doi_dia_chi", False, "Cho mình đổi địa chỉ nhận đơn {amt_phrase} đã đặt {ch_phrase} sang quận 7, {urg_phrase}."),
    ("grp_diachi_02", "doi_dia_chi", False, "Em đặt nhầm nơi nhận đơn {amt_phrase} {ch_phrase}, cập nhật lại địa chỉ mới giúp em, {urg_phrase}."),
    ("grp_diachi_03", "doi_dia_chi", False, "Nhờ CSKH chuyển điểm giao cho kiện {amt_phrase} lên đơn {ch_phrase}, {urg_phrase}."),
    ("grp_diachi_04", "doi_dia_chi", False, "Mình muốn sửa số nhà giao hàng của đơn {amt_phrase} mua {ch_phrase}, {urg_phrase}."),
    ("grp_diachi_05", "doi_dia_chi", False, "Hỗ trợ đổi thông tin người nhận và địa chỉ cho đơn {amt_phrase} đặt {ch_phrase}, {urg_phrase}."),
    # khieu_nai_tre (5 groups)
    ("grp_tre_01", "khieu_nai_tre", False, "Đơn hàng {amt_phrase} đặt {ch_phrase} bị trễ hẹn 3 ngày chưa thấy giao, {urg_phrase}."),
    ("grp_tre_02", "khieu_nai_tre", False, "Giao quá chậm luôn, kiện {amt_phrase} mình đặt {ch_phrase} kẹt ở kho mãi, {urg_phrase}."),
    ("grp_tre_03", "khieu_nai_tre", False, "Phản ánh shipper hẹn hoài không giao đơn {amt_phrase} gửi yêu cầu {ch_phrase}, {urg_phrase}."),
    ("grp_tre_04", "khieu_nai_tre", False, "Quá hạn giao dự kiến rồi mà đơn {amt_phrase} báo {ch_phrase} vẫn chưa tới tay, {urg_phrase}."),
    ("grp_tre_05", "khieu_nai_tre", False, "Khiếu nại giao trễ: gói hàng {amt_phrase} đặt {ch_phrase} bị dời lịch liên tục, {urg_phrase}."),
    # hoan_tien (5 groups)
    ("grp_hoantien_01", "hoan_tien", True, "Sản phẩm lỗi nên mình yêu cầu hoàn tiền đơn {amt_phrase}, đã nhắn {ch_phrase}, {urg_phrase}."),
    ("grp_hoantien_02", "hoan_tien", True, "Đơn {amt_phrase} giao thiếu hàng, mở yêu cầu {ch_phrase} để hoàn tiền giúp em, {urg_phrase}."),
    ("grp_hoantien_03", "hoan_tien", True, "Hàng bị móp méo khi nhận, đề nghị hoàn tiền đơn {amt_phrase} qua tài khoản, mình báo {ch_phrase}, {urg_phrase}."),
    ("grp_hoantien_04", "hoan_tien", True, "Mình đã trả hàng xong, nhờ hoàn tiền cho đơn {amt_phrase} theo phiếu tạo {ch_phrase}, {urg_phrase}."),
    ("grp_hoantien_05", "hoan_tien", True, "Giao sai mẫu hoàn toàn, yêu cầu trả hàng hoàn tiền đơn {amt_phrase} đã liên hệ {ch_phrase}, {urg_phrase}."),
    # huy_don (5 groups)
    ("grp_huydon_01", "huy_don", False, "Mình đổi ý không mua nữa, huỷ giúp đơn {amt_phrase} vừa đặt {ch_phrase}, {urg_phrase}."),
    ("grp_huydon_02", "huy_don", True, "Tôi lỡ thanh toán trước đơn {amt_phrase} {ch_phrase}, giờ muốn huỷ đơn và hoàn tiền lại, {urg_phrase}."),
    ("grp_huydon_03", "huy_don", False, "Nhờ tổng đài huỷ đơn COD {amt_phrase} mới tạo {ch_phrase}, {urg_phrase}."),
    ("grp_huydon_04", "huy_don", True, "Huỷ đơn {amt_phrase} đặt {ch_phrase} và hoàn tiền về ví giúp mình vì đặt trùng, {urg_phrase}."),
    ("grp_huydon_05", "huy_don", False, "Em bấm nhầm số lượng đơn {amt_phrase} {ch_phrase}, huỷ đơn này giúp em đặt lại, {urg_phrase}."),
]


def main(per_group: int = 10, seed: int = 21):
    rng = random.Random(seed)
    out_dir = Path(__file__).resolve().parent
    all_path = out_dir / "tickets_all.jsonl"
    train_path = out_dir / "train.jsonl"
    dev_path = out_dir / "dev.jsonl"

    # Choose 1 dev template group per intent (5 dev groups = 50 items? Wait: 4 items per dev group = 20 dev items,
    # or 4 dev groups across intents = 20-24 dev items! Let's generate 9 per train group & 5 per dev group -> 189 train, 25 dev!)
    # Even cleaner: generate 9 examples per group (225 total), then pick 1 group per intent (or 4 groups = 36? No, 5 groups * 4 = 20 dev!).
    # Wait: let's generate 9 examples per group cleanly, and use labkit.custom.split(rows, 0.12, seed=21) -> exact 3 groups (27 dev) or 20 dev!
    records = []
    idx = 0
    for grp, intent, refund, tpl in TEMPLATES:
        seen_prompts = set()
        for _ in range(per_group):
            for _attempt in range(50):
                ch_code, ch_phrases = rng.choice(CHANNELS)
                amt_val, amt_phrases = rng.choice(AMOUNTS)
                urg_code, urg_phrases = rng.choice(URGENCY)
                amt_p = rng.choice(amt_phrases)
                ch_p = rng.choice(ch_phrases)
                urg_p = rng.choice(urg_phrases)
                msg = tpl.format(amt_phrase=amt_p, ch_phrase=ch_p, urg_phrase=urg_p)
                msg = " ".join(msg.split()).replace(" ,", ",").replace(" .", ".")
                if msg not in seen_prompts:
                    seen_prompts.add(msg)
                    break
            # If refund template has 0 amount, still keep schema consistent
            ans = json.dumps(
                {
                    "intent": intent,
                    "kenh": ch_code,
                    "so_tien_vnd": amt_val,
                    "uu_tien": urg_code,
                    "can_hoan_tien": refund,
                },
                ensure_ascii=False,
            )
            records.append(
                {
                    "id": f"tk-{idx:04d}",
                    "group": grp,
                    "system": SYSTEM,
                    "prompt": msg,
                    "completion": ans,
                }
            )
            idx += 1

    # Write raw dataset
    with open(all_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Deterministic stratified-by-intent group split: hold out 1 complete template group per intent (5 groups -> 25 dev items if we pick 5/group, or 20 dev items if 4 groups)
    # Using fixed 4 held-out groups (one each from tra_cuu, doi_dia_chi, khieu_nai_tre, hoan_tien, huy_don -> 5 groups; take 4 items per dev group? Or 5 groups * 4? Wait: let's make per_group=9 for train, or just keep 5 dev groups * 5 items? Let's check!)
    dev_groups = {"grp_tracuu_05", "grp_diachi_05", "grp_tre_05", "grp_hoantien_05", "grp_huydon_05"}
    train_recs = [r for r in records if r["group"] not in dev_groups]
    dev_recs = []
    # Cap dev at 4 items per held-out group (20 dev items total, balanced across all 5 intents)
    # Note: we do NOT put the unused items of dev_groups into train, preserving strict group separation!
    counts = {g: 0 for g in dev_groups}
    for r in records:
        if r["group"] in dev_groups and counts[r["group"]] < 4:
            counts[r["group"]] += 1
            dev_recs.append(
                {
                    "id": r["id"],
                    "group": r["group"],
                    "system": r["system"],
                    "prompt": r["prompt"],
                    "reference": json.loads(r["completion"]),
                    "scorer": "json",
                }
            )

    with open(train_path, "w", encoding="utf-8") as f:
        for r in train_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(dev_path, "w", encoding="utf-8") as f:
        for r in dev_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"wrote {all_path.name} ({len(records)}), {train_path.name} ({len(train_recs)}), {dev_path.name} ({len(dev_recs)})")


if __name__ == "__main__":
    main()
