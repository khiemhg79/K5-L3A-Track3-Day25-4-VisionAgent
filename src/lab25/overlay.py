"""Bước 6 — Visual overlay: Gold box (xanh lá) + Predicted box (đỏ)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

GOLD_COLOR = (0, 200, 0)
PRED_COLOR = (230, 0, 0)


def norm1000_to_pixels(box, img_w: int, img_h: int) -> list[int]:
    """[xmin, ymin, xmax, ymax] 0–1000 -> pixel của ảnh kích thước (img_w, img_h)."""
    x1, y1, x2, y2 = map(float, box)
    return [
        max(0, min(img_w, round(x1 * img_w / 1000.0))),
        max(0, min(img_h, round(y1 * img_h / 1000.0))),
        max(0, min(img_w, round(x2 * img_w / 1000.0))),
        max(0, min(img_h, round(y2 * img_h / 1000.0))),
    ]


def _draw_labeled_box(draw: ImageDraw.ImageDraw, box_px: list[int], color: tuple[int, int, int], label: str,
                      width: int, font: ImageFont.ImageFont) -> None:
    x1, y1, x2, y2 = box_px
    draw.rectangle([x1, y1, x2, y2], outline=color, width=width)
    tb = draw.textbbox((0, 0), label, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    pad = 2
    ly = max(0, y1 - th - 2 * pad)
    draw.rectangle([x1, ly, x1 + tw + 2 * pad, ly + th + 2 * pad], fill=color)
    draw.text((x1 + pad, ly + pad), label, fill=(255, 255, 255), font=font)


def draw_overlay(image_path, gold_box, pred_box, out_path, caption: str = "") -> Path:
    """Vẽ gold (xanh lá) và pred (đỏ) lên ảnh gốc, lưu PNG vào out_path.

    - gold_box / pred_box: box 0–1000 hoặc None (bỏ qua box None).
    - Độ dày nét tỉ lệ với kích thước ảnh (≥ 3 px), có nhãn "GOLD"/"PRED".
    - caption (tuỳ chọn) in ở góc trên trái trên nền đen.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(image_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    img_w, img_h = im.size
    width = max(3, round(min(img_w, img_h) / 200))
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default()

    if gold_box is not None and len(gold_box) == 4:
        _draw_labeled_box(draw, norm1000_to_pixels(gold_box, img_w, img_h), GOLD_COLOR, "GOLD", width, font)
    if pred_box is not None and len(pred_box) == 4:
        _draw_labeled_box(draw, norm1000_to_pixels(pred_box, img_w, img_h), PRED_COLOR, "PRED", width, font)

    if caption:
        tb = draw.textbbox((0, 0), caption, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pad = 4
        draw.rectangle([0, 0, tw + 2 * pad, th + 2 * pad], fill=(0, 0, 0))
        draw.text((pad, pad), caption, fill=(255, 255, 255), font=font)

    im.save(out_path, format="PNG")
    return out_path
