"""B_blur_pii.py — che PII (SĐT, địa chỉ, tên người nhận, số TK, khuôn mặt, mã QR...) trên ảnh. Người B.

Chạy SAU prepare_images.py và TRƯỚC khi gán nhãn + git add (sửa ảnh sau khi gán nhãn => phải gán lại).
Ảnh gốc được sao lưu vào outputs/pii_backup/ (thư mục bị .gitignore, KHÔNG lên GitHub).

    python notes/B_blur_pii.py submission/images/main/pod_01.jpg              # GUI
    python notes/B_blur_pii.py submission/images/main/pod_01.jpg --box 100 50 600 120 --box 80 700 500 760
GUI: kéo khoanh 1 vùng -> a (thêm vùng, tô đen ngay để xem) ; lặp lại ; Enter lưu | q thoát không lưu.
--mode pixelate (mặc định, khó khôi phục) | blur | black
Lưu ý: KHÔNG che vùng bằng chứng (chữ ký, TOTAL, chỗ hư hại) — chỉ che thông tin cá nhân.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / "outputs" / "pii_backup"


def apply(img: Image.Image, boxes, mode: str) -> Image.Image:
    img = img.copy()
    for b in boxes:
        x1, y1, x2, y2 = (int(round(v)) for v in b)
        x1, x2 = sorted((max(0, x1), min(img.width, x2)))
        y1, y2 = sorted((max(0, y1), min(img.height, y2)))
        if x2 - x1 < 2 or y2 - y1 < 2:
            continue
        region = img.crop((x1, y1, x2, y2))
        if mode == "black":
            ImageDraw.Draw(img).rectangle((x1, y1, x2, y2), fill=(0, 0, 0))
            continue
        if mode == "blur":
            region = region.filter(ImageFilter.GaussianBlur(radius=max(8, (x2 - x1) // 6)))
        else:  # pixelate
            s = max(1, min(x2 - x1, y2 - y1) // 8)
            region = region.resize((max(1, (x2 - x1) // s), max(1, (y2 - y1) // s)), Image.BILINEAR)
            region = region.resize((x2 - x1, y2 - y1), Image.NEAREST).filter(ImageFilter.GaussianBlur(2))
        img.paste(region, (x1, y1))
    return img


def gui(img: Image.Image, mode: str):
    import matplotlib.pyplot as plt
    from matplotlib.widgets import RectangleSelector

    fig, ax = plt.subplots(figsize=(12, 8))
    shown = ax.imshow(img)
    ax.set_title("Kéo khoanh vùng PII -> a (thêm) ; Enter lưu ; q thoát không lưu")
    st = {"cur": None, "boxes": [], "action": None}

    def on_select(e1, e2):
        st["cur"] = [e1.xdata, e1.ydata, e2.xdata, e2.ydata]

    sel = RectangleSelector(ax, on_select, useblit=True, button=[1], interactive=True)  # noqa: F841

    def on_key(ev):
        if ev.key == "a" and st["cur"]:
            st["boxes"].append(st["cur"]); st["cur"] = None
            shown.set_data(apply(img, st["boxes"], mode)); fig.canvas.draw_idle()
        elif ev.key in ("enter", "q"):
            if ev.key == "enter" and st["cur"]:
                st["boxes"].append(st["cur"])
            st["action"] = ev.key; plt.close(fig)

    fig.canvas.mpl_connect("key_press_event", on_key)
    plt.show()
    return st["boxes"] if st["action"] == "enter" else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--box", type=float, nargs=4, action="append", metavar=("X1", "Y1", "X2", "Y2"))
    ap.add_argument("--mode", choices=("pixelate", "blur", "black"), default="pixelate")
    a = ap.parse_args()
    path = Path(a.image)
    with Image.open(path) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
    boxes = a.box or gui(img, a.mode)
    if not boxes:
        print("Không lưu gì."); return
    BACKUP.mkdir(parents=True, exist_ok=True)
    bk = BACKUP / path.name
    if not bk.exists():
        shutil.copy2(path, bk)
    out = apply(img, boxes, a.mode)
    fmt = "PNG" if path.suffix.lower() == ".png" else "JPEG"
    out.save(path, format=fmt, **({"quality": 92} if fmt == "JPEG" else {}))  # lưu KHÔNG kèm EXIF
    print(f"Đã che {len(boxes)} vùng trên {path} (bản gốc: {bk.relative_to(ROOT)})")


if __name__ == "__main__":
    main()
