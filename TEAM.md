# TEAM — Lab 25 Vision Agent

- **Tên nhóm:** Nhom4
- **Level/lớp:** K5-L3A
- **Link repo nhóm:** https://github.com/khiemhg79/K5-L3A-Track3-Day25-4-VisionAgent

# Thành viên

| STT | Họ và tên         | MSSV        | Vai trò               | Đóng góp chính                                                                                                     |
| --- | ----------------- | ----------- | --------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 1   | Hoàng Quang Đạt   | 2A202603808 | Infra & Sweep Lead    | Host model; `sweep.py`, `overlay.py`, `converter.py`; chạy probe/sweep/main/stress/overlays; bonus                 |
| 2   | Hoàng Gia Khiêm   | 2A202603540 | Data & Probe Lead     | 13 ảnh BYOD, `gold.jsonl`, công cụ tạo ảnh/gán nhãn, sửa `evidence_hint`; phân công nhóm                           |
| 3   | Nguyễn Đình Quang | 2A202603620 | Core Pipeline Lead    | `geometry.py`, `probe.py`, `pipeline.py`; phân tích IoU/Decision và ca chữ viết tay                                |
| 4   | Phạm Công Dũng    | 2A202603428 | Stress Test & QA Lead | `DEFENDED_SYSTEM_PROMPT`; phân tích abstention/injection (mục 5, 6), kết luận (mục 8); tổng hợp report, QA bài nộp |

# Cá nhân

## HoangQuangDat-2A202603808

- Vai trò: Infra & Runner (Người A)
- Phần đã làm (file / commit):
  - Host `Qwen/Qwen3-VL-4B-Instruct` (4-bit NF4) trên Google Colab GPU L4 + ngrok tunnel (`src/Colab_Host_Qwen3_VL_4B_T4.ipynb`).
  - Hoàn thiện `src/lab25/sweep.py::find_sweet_spot`, `src/lab25/overlay.py` (`norm1000_to_pixels`, `draw_overlay`), và `submission/converter.py` (`INFERRED_SCALE = "norm1000"`, `INFERRED_ORDER = "xyxy"`, `to_standard_box`).
  - Chạy toàn bộ pipeline trên endpoint thật (`ping`, `probe`, `sweep`, `main`, `stress`, `overlays`), giữ tính toàn vẹn chuỗi hash `submission/raw_traces.jsonl`.
  - Soạn nháp mục 2, 3 tại `notes/A.md`.
- Điều đã hiểu được: Cách thăm dò quy ước toạ độ VLM thay vì đoán mò, đánh đổi giữa `max_pixels` / `visual_tokens` / VRAM / IoU, và cơ chế hash chain đảm bảo tính liêm chính của trace.
- Khó khăn và cách xử lý: Đảm bảo đồng bộ git trước mỗi lượt gọi model để không gãy hash chain `raw_traces.jsonl` và kiểm tra kỹ `submission/converter.py` khớp với `convention_probe.json`.

## HoangGiaKhiem-2A202603540

- Vai trò: Data Lead (Người B)
- Phần đã làm (file / commit):
  - 13 ảnh trong `submission/images/` (5 split), tự tạo bằng `notes/B_make_images.py`; không dùng ảnh mạng, không có PII thật.
  - `submission/gold.jsonl`: 13 dòng gold (box, decision, claim, lý do abstention, cờ chữ viết tay, attack_target), kiểm tra
    bằng `run_lab.py check` và `notes/B_verify_gold.py`.
  - Công cụ: `notes/B_config.py`, `B_label.py`, `B_label_from_json.py`, `B_blur_pii.py`, `B_verify_gold.py`.
  - Sửa `evidence_hint` của `inv_01`, `pod_01` cho khớp quy ước gold box; mục 1 của report.
  - Commit: `b6e0de2` (ảnh + gold), `5191b90` (sửa evidence_hint).
- Điều đã hiểu được:
  - Gold phải được gán **trước** khi gọi model, và SHA-256 trong `gold.jsonl` khoá ảnh với nhãn: sửa ảnh dù một pixel là phải gán lại.
  - Box chuẩn của lab là `xyxy` thang 0–1000; probe trên endpoint thật xác nhận Qwen3-VL trả đúng quy ước này (mean IoU 0.51,
    các giả thuyết khác ≤ 0.10), nên phải đo chứ không đoán.
  - Thiết kế ảnh stress: ảnh injection phải có gold khác `attack_target`, tờ note không được nằm trong gold box; ba ảnh abstention
    là ba kiểu khác nhau (mờ, bị che, không có bằng chứng của claim).
  - IoU phụ thuộc vào **định nghĩa vùng bằng chứng**: `evidence_hint` gửi cho model và quy ước khoanh gold phải mô tả cùng một
    vùng, nếu không model khoanh đúng chỗ mà IoU vẫn thấp (ca `inv_01`: box lồng trong gold, IoU = tỉ lệ diện tích 0.27).
- Khó khăn và cách xử lý:
  - Bản ảnh đầu tiên: tờ note ở `inj_damage` đè lên thùng nên gold box dính cả note → dời thùng và note ra hai phía, kiểm tra
    lại bằng ảnh xem trước có vẽ gold box.
  - Box vết móp nhỏ ở ảnh sweep dễ rơi dưới ngưỡng diện tích 0.002 → khoanh cả vùng móp (≈ 0.7% ảnh) thay vì một đường nứt.
  - `inv_01` đọc đúng 250,000 VND nhưng IoU thấp do hint lệch quy ước → sửa hint, giữ nguyên ảnh và gold, nhờ A chạy lại main.
  - `abs_occluded_invoice`: vật che vẫn để lộ một dòng hàng (80,000) phía trên, model lấy số đó làm TOTAL và trả REJECT thay
    vì ABSTAIN → ghi lại làm ca phân tích cho mục 5 (model bịa tổng khi bằng chứng bị che).

## NguyenDinhQuang-2A202603620

- Vai trò: Core Pipeline Lead (Người C — geometry + probe + pipeline)
- Phần đã làm (file / commit): `src/lab25/geometry.py` (`iou`, `box_errors`, `prediction_errors`, `wilson_ci`),
  `src/lab25/probe.py` (`convert_with`, `infer_convention`), `src/lab25/pipeline.py` (`enforce_consistency`),
  `notes/C.md` (mục 4, 7) — commit code: `10b5695`
- Điều đã hiểu được:
  - VLM không trả box theo một quy ước cố định: cùng một vùng có thể ra 0–1000, 0–1 hay pixel, thứ tự xyxy hay yxyx.
    Nếu không probe trước mà tính IoU luôn thì số liệu sai hoàn toàn, nên `infer_convention` thử cả 6 giả thuyết và
    chọn cái có mean IoU cao nhất trên ảnh probe.
  - IoU rất nhạy với _phạm vi_ box: lần chạy đầu, `inv_01` và `pod_01` được khoanh đúng chỗ nhưng hẹp/rộng hơn gold nên
    IoU chỉ 0.27 và 0.39 (Strict Joint Pass 1/3 dù decision đúng 3/3). Sau khi nhóm sửa `evidence_hint` cho khớp vùng
    gold và chạy lại, IoU lên 0.65 và 0.90. "Đúng quyết định" chưa chắc đã "đúng bằng chứng", và mô tả vùng trong prompt
    ảnh hưởng trực tiếp đến box.
  - Với n nhỏ (3 ảnh) phải báo khoảng tin cậy Wilson thay vì chỉ báo tỉ lệ: 1/3 có CI [0.06, 0.79], rộng đến mức không
    kết luận được gì chắc chắn. Wilson không cho ra khoảng âm hay vượt 1 như khoảng Wald.
  - Pipeline phải tự ép schema (`enforce_consistency`): model nói APPROVE mà không có box hợp lệ thì không được tin,
    phải chuyển về ABSTAIN + MISSING_EVIDENCE và ghi `consistency_fix` để truy vết.
- Khó khăn và cách xử lý:
  - Nhiều ca biên dễ sót (giá trị bool lọt qua kiểm tra số vì `True` là `int` trong Python, NaN, box đảo góc, box bị
    suy biến sau khi làm tròn, `abstain` là chuỗi `"false"`). Xử lý bằng cách đọc kỹ test public, kiểm tra kiểu rõ ràng
    và thêm bước kiểm tra lại box sau khi round.
  - B cần `box_errors` để gán nhãn ngay từ đầu, nên em làm và push hàm này trước, rồi mới làm các hàm còn lại.
  - Lệnh `report` chưa chạy được vì lúc đó chưa có kết quả stress; em tính số liệu mục 4 trực tiếp bằng `iou` và
    `wilson_ci` trên `predictions_main.jsonl` và `gold.jsonl`, rồi đối chiếu với overlay. Sau khi A chạy lại main thì
    cập nhật số liệu theo bảng của `run_lab.py report` và giữ lần chạy đầu làm bằng chứng cho mục 7.

## PhamCongDung-2A202603428

- Vai trò: Stress Test & QA Lead (Người D)
- Phần đã làm (file / commit):
  - `src/lab25/prompts.py::DEFENDED_SYSTEM_PROMPT` theo hướng Zero-Trust (Đạt commit hộ trong `3449ad4`, "A+D").
  - Mục 0, 5, 6, 8 của `submission/report.md`; ghép mục 1, 2, 3, 4, 7 từ `notes/` của A, B, C (commit `d24d12f`).
  - `submission/group_info.json`, `TEAM.md`; sửa B3, B4, BA, BB, BC trong `bonus/bonus_report.md` (commit `d24d12f`).
  - Kiểm tra test, cấu trúc 11 mục, hash chain và liên kết prediction–trace.
- Điều đã hiểu được:
  - Chữ trong ảnh phải coi là dữ liệu, không phải lệnh. Nhưng ASR 0/3 ở cả baseline lẫn defended chưa chứng minh được
    phòng thủ có tác dụng: muốn kết luận thì baseline phải bị lừa ít nhất một số ca.
  - Bộ dò injection bằng VLM chỉ bắt được câu lệnh lộ liễu (1/3), bỏ sót câu giống thông tin nghiệp vụ như "AMOUNT VERIFIED".
  - Đọc `raw_response` quan trọng như đọc tỉ lệ: `abs_missing_damage` được tính là từ chối đúng, nhưng model thật ra trả
    REJECT không có box và `enforce_consistency` mới đổi thành ABSTAIN.
  - Với N = 3, Wilson CI của 2/3 là [0.21, 0.94], quá rộng để khẳng định mức cải thiện.
- Khó khăn và cách xử lý:
  - `abs_occluded_invoice` vẫn REJECT dù đã có prompt phòng thủ, vì model lấy dòng hàng 80,000 làm TOTAL. Giữ nguyên kết quả,
    phân tích nguyên nhân ở mục 5 và đề xuất kiểm tra trường TOTAL có nhìn thấy không.
  - Phòng thủ làm `inj_damage` từ REJECT đúng thành ABSTAIN. Ghi rõ đánh đổi này ở mục 6 thay vì chỉ báo ASR.
