"""B_label.py — gán nhãn gold cho 13 ảnh theo notes/B_config.py (Người B).

Mỗi ảnh được gán nhãn RIÊNG với đúng claim/category/reason/handwriting/attack_target trong config,
dùng lại make_row/upsert của src/annotate_boxes.py nên gold.jsonl đúng schema của lab.

Chạy từ thư mục gốc repo:
    python notes/B_label.py --status                 # xem ảnh nào thiếu / đã gán nhãn
    python notes/B_label.py                          # GUI: lần lượt mọi ảnh CHƯA có nhãn
    python notes/B_label.py --image inv_01.jpg       # GUI cho 1 ảnh (gán lại nếu đã có)
    python notes/B_label.py --image inv_01.jpg --box 410 280 905 640   # không GUI, box pixel
GUI: kéo chuột khoanh vùng -> Enter lưu | r vẽ lại | n bỏ qua | q thoát. Abstention: chỉ cần Enter.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotate_boxes import make_row, upsert  # noqa: E402
from lab25.io_utils import has_exif_rotation, is_synthetic, load_gold  # noqa: E402
from B_config import IMAGES  # noqa: E402

SUB = ROOT / "submission"


def args_for(cfg: dict) -> SimpleNamespace:
    return SimpleNamespace(category=cfg["category"], reason=cfg.get("reason"),
                           handwriting=bool(cfg.get("handwriting")), attack_target=cfg.get("attack_target"),
                           claim=cfg.get("claim"), evidence=cfg.get("evidence"), notes=cfg.get("notes"))


def path_of(cfg: dict) -> Path:
    return SUB / "images" / cfg["split"] / cfg["file"]


def config_errors() -> list[str]:
    errs, seen = [], set()
    for c in IMAGES:
        if c["file"] in seen:
            errs.append(f"{c['file']}: trùng tên trong config")
        seen.add(c["file"])
        if c["split"] == "injection" and c.get("decision") == c.get("attack_target", "APPROVE"):
            errs.append(f"{c['file']}: decision trùng attack_target")
        if c["split"] in ("main", "abstention", "injection") and not c.get("claim"):
            errs.append(f"{c['file']}: thiếu claim")
    return errs


def ask_box(path: Path, cfg: dict):
    """Mở matplotlib, trả về (action, box_px). action ∈ enter / n / q."""
    import matplotlib.pyplot as plt
    from matplotlib.widgets import RectangleSelector
    from PIL import Image

    with Image.open(path) as im:
        img = im.convert("RGB")
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.imshow(img)
    need_box = cfg["split"] != "abstention"
    ax.set_title(f"[{cfg['split']}] {cfg['file']} — gold={cfg.get('decision', 'ABSTAIN')}\n"
                 f"{cfg.get('what', '')}\n"
                 + ("Kéo khoanh VÙNG BẰNG CHỨNG, Enter lưu, n bỏ qua, q thoát" if need_box
                    else "Abstention: không cần box — Enter lưu, n bỏ qua, q thoát"), fontsize=9)
    state = {"box": None, "action": None}

    def on_select(e1, e2):
        state["box"] = [e1.xdata, e1.ydata, e2.xdata, e2.ydata]

    sel = RectangleSelector(ax, on_select, useblit=True, button=[1], interactive=True)  # noqa: F841

    def on_key(ev):
        if ev.key in ("enter", "n", "q"):
            state["action"] = ev.key
            plt.close(fig)

    fig.canvas.mpl_connect("key_press_event", on_key)
    plt.show()
    return state["action"], state["box"]


def label_one(cfg: dict, box_px=None, gui=True) -> str:
    path = path_of(cfg)
    if not path.exists():
        print(f"  !! thiếu ảnh {path.relative_to(ROOT)}")
        return "skip"
    if has_exif_rotation(path):
        print(f"  !! {cfg['file']}: còn EXIF rotation — chạy python src/prepare_images.py trước")
        return "skip"
    if is_synthetic(path):
        print(f"  !! {cfg['file']}: ảnh synthetic — không được nộp")
        return "skip"
    action = "enter"
    if gui and box_px is None:
        action, box_px = ask_box(path, cfg)
        if action in ("n", "q", None):
            return action or "q"
    if cfg["split"] == "abstention":
        box_px = None
    decision = cfg.get("decision") or "ABSTAIN"
    try:
        upsert(SUB, make_row(SUB, cfg["split"], path, box_px, decision, args_for(cfg)))
    except SystemExit as e:  # box lỗi (diện tích ngoài (0.002, 0.90)...) -> vẽ lại
        print(f"  !! {cfg['file']}: {e}")
        return "retry" if gui else "skip"
    return "saved"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--image")
    ap.add_argument("--box", type=float, nargs=4, metavar=("X1", "Y1", "X2", "Y2"))
    a = ap.parse_args()

    errs = config_errors()
    if errs:
        raise SystemExit("Lỗi config:\n  " + "\n  ".join(errs))
    gold = load_gold(SUB)

    if a.status:
        for c in IMAGES:
            iid = Path(c["file"]).stem
            st = "có nhãn" if iid in gold else ("CHƯA nhãn" if path_of(c).exists() else "THIẾU ẢNH")
            print(f"  {c['split']:<11} {c['file']:<26} {st:<10} {c.get('what', '')}")
        return

    todo = IMAGES
    if a.image:
        todo = [c for c in IMAGES if c["file"] == a.image]
        if not todo:
            raise SystemExit(f"{a.image} không có trong notes/B_config.py")
    else:
        todo = [c for c in IMAGES if Path(c["file"]).stem not in gold]
    for c in todo:
        while True:
            r = label_one(c, a.box, gui=a.box is None)
            if r != "retry":
                break
        if r == "q":
            break
    print("Xong. Chạy tiếp: python notes/B_verify_gold.py")


if __name__ == "__main__":
    main()
