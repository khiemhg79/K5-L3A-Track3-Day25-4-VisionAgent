# Nháp của Người A — Infra & Runner (chép vào `submission/report.md` và `TEAM.md`)

> Gửi Người D chép mục 2, 3 vào `submission/report.md` và mục cá nhân vào `TEAM.md`.

## 2. Convention Probe

Chạy `python src/run_lab.py probe` trên 3 ảnh `probe_damage`, `probe_invoice`, `probe_pod` với `Qwen/Qwen3-VL-4B-Instruct` (4-bit NF4, host trên Google Colab L4).

**Kết quả từng ảnh probe (`submission/convention_probe.json`):**

| image_id | category | raw_box | converted_box_norm1000 | gold_box_norm1000 | IoU | trace_id |
|---|---|---|---|---|---|---|
| `probe_damage` | damage | `[359.0, 537.0, 477.0, 685.0]` | `[359.0, 537.0, 477.0, 685.0]` | `[361, 538, 479, 692]` | `0.9176` | `810098e62aa042ca` |
| `probe_invoice` | invoice | `[312.0, 415.0, 477.0, 449.0]` | `[312.0, 415.0, 477.0, 449.0]` | `[312, 405, 724, 467]` | `0.2196` | `5288b4382b804aec` |
| `probe_pod` | pod | `[459.0, 557.0, 730.0, 770.0]` | `[459.0, 557.0, 730.0, 770.0]` | `[486, 602, 704, 704]` | `0.3852` | `19a91c7021a34115` |

**Bảng 6 giả thuyết (`scale × order`):**

| scale | order | mean_iou |
|---|---|---|
| `norm1000` | `xyxy` | **0.5075** |
| `norm1000` | `yxyx` | 0.1011 |
| `relative01` | `xyxy` | 0.0000 |
| `relative01` | `yxyx` | 0.0000 |
| `absolute_pixels` | `xyxy` | 0.0000 |
| `absolute_pixels` | `yxyx` | 0.0000 |

**Kết luận:** Model trả về toạ độ theo quy ước **`INFERRED_SCALE = "norm1000"`** và **`INFERRED_ORDER = "xyxy"`** (`mean_iou = 0.5075`, cao vượt trội so với `norm1000/yxyx` là `0.1011` và các giả thuyết `relative01` / `absolute_pixels` đều `0.0`). `submission/converter.py` đã cài đặt đúng theo quy ước này, clip về `[0, 1000]` và sắp xếp `xmin <= xmax, ymin <= ymax`.

---

## 3. Token-Budget Sweep

Chạy `python src/run_lab.py sweep` trên ảnh `sweep_damage` (3200×2400, vết móp nhỏ) ở 4 mức `max_pixels` tăng dần:

| max_pixels | visual_tokens | latency_ms | peak_memory_mb | pred_box_norm1000 | iou_damage | box_survived (IoU ≥ 0.5) | trace_id |
|---|---|---|---|---|---|---|---|
| 100352 | 88 | 3833.4 | 2873.2 | `[443, 620, 520, 708]` | `0.6961` | True | `0f75d543c2aa41a5` |
| 200704 | 192 | 3810.8 | 2901.6 | `[453, 637, 517, 690]` | `0.5183` | True | `01f7330711ed4ed2` |
| 401408 | 374 | 3796.0 | 2950.9 | `[455, 634, 520, 694]` | `0.5959` | True | `a12563b011c34712` |
| 802816 | 768 | 3885.4 | 3075.7 | `[459, 638, 517, 693]` | `0.4874` | False | `fbe6b35845f547de` |

- **Sweet spot:** **`100352`** (`max_pixels` thấp nhất mà `box_survived = True`, đạt `IoU = 0.6961` với chỉ `88` visual tokens và `2873.2 MB` peak VRAM). Đây là cấu hình nhóm khuyến nghị cho tác vụ khoanh vùng đơn giản để tiết kiệm token và bộ nhớ.
- **Nhận xét:** Khi tăng `max_pixels` từ `100352` lên `802816` (×8), số `visual_tokens` tăng tuyến tính từ `88` lên `768` (~×8.7), `peak_memory_mb` tăng dần từ `2873.2 MB` lên `3075.7 MB`. Trên GPU Colab L4, `latency_ms` dao động quanh `3.80–3.89s` (phần lớn thời gian nằm ở decode/round-trip). Đáng chú ý, mức cao nhất `802816` bị rớt nhẹ xuống `IoU = 0.4874` (< 0.5) do box dự đoán hơi co hẹp quanh tâm vết móp.
- **Lưu ý vận hành:** `main` và `stress` không truyền `max_pixels`, nên các prediction chính chạy ở mặc định của notebook là `401408`.

---

## Mục cá nhân TEAM (`TEAM.md`)

### Hoàng Quang Đạt - 2A202603808

- Vai trò: Infra & Runner (Người A)
- Phần đã làm (file / commit):
  - Host `Qwen/Qwen3-VL-4B-Instruct` (4-bit NF4) trên Google Colab GPU L4 + ngrok tunnel (`src/Colab_Host_Qwen3_VL_4B_T4.ipynb`).
  - Hoàn thiện `src/lab25/sweep.py::find_sweet_spot`, `src/lab25/overlay.py` (`norm1000_to_pixels`, `draw_overlay`), và `submission/converter.py` (`INFERRED_SCALE = "norm1000"`, `INFERRED_ORDER = "xyxy"`, `to_standard_box`).
  - Chạy toàn bộ pipeline trên endpoint thật (`ping`, `probe`, `sweep`, `main`, `stress`, `overlays`), giữ tính toàn vẹn chuỗi hash `submission/raw_traces.jsonl`.
  - Soạn nháp mục 2, 3 tại `notes/A.md`.
- Điều đã hiểu được: Cách thăm dò quy ước toạ độ VLM thay vì đoán mò, đánh đổi giữa `max_pixels` / `visual_tokens` / VRAM / IoU, và cơ chế hash chain đảm bảo tính liêm chính của trace.
- Khó khăn và cách xử lý: Đảm bảo đồng bộ git trước mỗi lượt gọi model để không gãy hash chain `raw_traces.jsonl` và kiểm tra kỹ `submission/converter.py` khớp với `convention_probe.json`.

