"""B_label_from_json.py — gán nhãn 13 ảnh tự tạo bằng gold box (pixel) do B_make_images.py tính sẵn.

    python notes/B_label_from_json.py
Dùng chung logic của B_label.py (claim/category/lý do... lấy từ B_config.py).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from B_config import IMAGES  # noqa: E402
from B_label import label_one  # noqa: E402

boxes = json.loads((Path(__file__).resolve().parent / "B_gold_boxes.json").read_text(encoding="utf-8"))["images"]
bad = 0
for c in IMAGES:
    r = label_one(c, boxes[c["file"]]["box_px"], gui=False) if c["split"] != "abstention" \
        else label_one(c, None, gui=False)
    bad += r != "saved"
print("OK: đã gán nhãn 13 ảnh" if not bad else f"{bad} ảnh lỗi")
