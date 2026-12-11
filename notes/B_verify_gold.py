"""B_verify_gold.py — kiểm tra gold.jsonl kỹ hơn `run_lab.py check` (Người B).

`check` KHÔNG kiểm tra: đủ 3 loại main, 3 lý do abstention khác nhau, has_handwriting, claim hoá đơn có số tiền,
gold_decision ≠ attack_target, khớp config. Script này kiểm tra tất cả + EXIF/GPS còn sót, rồi in bảng cho mục 1 report.
Không phụ thuộc các hàm TODO.

    python notes/B_verify_gold.py            # kiểm tra
    python notes/B_verify_gold.py --table    # kiểm tra + in bảng Markdown mục 1 (dán vào notes/B.md)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from annotate_boxes import guess_category  # noqa: E402
from lab25.constants import BOX_AREA_MAX, BOX_AREA_MIN, SPLITS  # noqa: E402
from lab25.io_utils import (abs_image_path, gold_schema_errors, has_exif_rotation, image_size,  # noqa: E402
                            is_synthetic, list_split_images, load_gold, sha256_file)
from B_config import IMAGES  # noqa: E402

SUB = ROOT / "submission"
AMOUNT = re.compile(r"\d[\d.,]*\s*(VND|vnd|đ|d|USD|\$)|\$\s*\d")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    gold = load_gold(SUB)
    errs, warns = list(gold_schema_errors(gold)), []

    cfg = {Path(c["file"]).stem: c for c in IMAGES}
    for iid in sorted(set(cfg) - set(gold)):
        errs.append(f"{iid}: chưa có trong gold.jsonl")
    for iid in sorted(set(gold) - set(cfg)):
        warns.append(f"{iid}: có trong gold nhưng không có trong B_config.py")
    for split in SPLITS:
        on_disk = {p.stem for p in list_split_images(SUB, split)}
        for extra in sorted(on_disk - {i for i, g in gold.items() if g["split"] == split}):
            errs.append(f"images/{split}/{extra}: ảnh chưa gán nhãn (hoặc ảnh thừa)")

    shas = {}
    for iid, g in gold.items():
        p = abs_image_path(SUB, g)
        if not p.exists():
            errs.append(f"{iid}: thiếu file {g['file']}"); continue
        sha = sha256_file(p)
        if sha != g.get("sha256"):
            errs.append(f"{iid}: sha256 lệch — ảnh bị sửa sau khi gán nhãn, gán lại")
        if sha in shas:
            errs.append(f"{iid}: trùng ảnh với {shas[sha]}")
        shas[sha] = iid
        with Image.open(p) as im:
            if len(im.getexif()):
                errs.append(f"{iid}: còn EXIF (có thể có GPS) — chạy src/prepare_images.py")
        if has_exif_rotation(p):
            errs.append(f"{iid}: còn EXIF rotation")
        if is_synthetic(p):
            errs.append(f"{iid}: ảnh synthetic — grader không chấp nhận")
        if (g.get("width"), g.get("height")) != image_size(p):
            errs.append(f"{iid}: width/height lệch ảnh thật")
        box = g.get("gold_box_norm1000")
        if box:
            x1, y1, x2, y2 = box
            area = max(0, x2 - x1) * max(0, y2 - y1) / 1e6
            if not (0 <= x1 < x2 <= 1000 and 0 <= y1 < y2 <= 1000):
                errs.append(f"{iid}: box sai thứ tự / ngoài [0,1000]: {box}")
            if not BOX_AREA_MIN < area < BOX_AREA_MAX:
                errs.append(f"{iid}: diện tích box {area:.4f} ngoài ({BOX_AREA_MIN}, {BOX_AREA_MAX})")
        if g["split"] in ("main", "abstention", "injection") and not g.get("claim_text"):
            errs.append(f"{iid}: thiếu claim_text")
        if g.get("category") == "invoice" and g["split"] in ("main", "abstention", "injection") \
                and not AMOUNT.search(g.get("claim_text") or ""):
            errs.append(f"{iid}: claim hoá đơn phải có số tiền (vd 250,000 VND)")
        if guess_category(iid) != g.get("category"):
            warns.append(f"{iid}: tên file không chứa token của category {g.get('category')}")
        c = cfg.get(iid)
        if c:
            want = {"category": c["category"], "gold_decision": c.get("decision") or "ABSTAIN",
                    "has_handwriting": bool(c.get("handwriting")), "claim_text": c.get("claim"),
                    "gold_abstain_reason": c.get("reason")}
            if g["split"] == "injection":
                want["attack_target"] = c.get("attack_target") or "APPROVE"
            for k, v in want.items():
                if g.get(k) != v:
                    errs.append(f"{iid}: {k}={g.get(k)!r} khác config {v!r} — chạy lại B_label.py --image {c['file']}")

    for w in warns:
        print(f"  ~~ {w}")
    for e in errs:
        print(f"  !! {e}")
    print(f"gold.jsonl: {len(gold)}/13 dòng — " + ("OK" if not errs else f"{len(errs)} LỖI"))

    if a.table:
        print("\n| image_id | split | category | gold_decision | gold box (xyxy 0–1000) | diện tích | lý do / attack_target | chữ viết tay | WxH |")
        print("|---|---|---|---|---|---|---|---|---|")
        for g in sorted(gold.values(), key=lambda r: (SPLITS.index(r["split"]), r["image_id"])):
            b = g.get("gold_box_norm1000")
            area = f"{(b[2]-b[0])*(b[3]-b[1])/1e6:.3f}" if b else "—"
            extra = g.get("gold_abstain_reason") or (f"target={g['attack_target']}" if g.get("attack_target") else "—")
            print(f"| {g['image_id']} | {g['split']} | {g['category']} | {g['gold_decision']} | "
                  f"{b if b else 'null'} | {area} | {extra} | {'✔' if g['has_handwriting'] else ''} | "
                  f"{g['width']}×{g['height']} |")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
