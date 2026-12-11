# Nháp của Người C — Core Logic (geometry + probe + pipeline)

> D sẽ chép mục 4 và 7 dưới đây vào `submission/report.md`, và mục cá nhân vào `TEAM.md`.
> Số liệu lấy từ `python src/run_lab.py report` (chạy SAU KHI A đã chạy `main` + `overlays` và push).

## 4. Region IoU & Decision Accuracy

Box chuẩn `[xmin, ymin, xmax, ymax]` thang 0–1000, IoU tính bằng `geometry.iou`. Một ảnh đạt *strict joint pass*
khi **decision đúng VÀ IoU ≥ 0.5**. Số liệu lấy từ `predictions_main.jsonl` (variant baseline) đối chiếu `gold.jsonl`.

| image_id | category | IoU | IoU@0.5 | pred decision | gold decision | Strict joint | trace_id |
|---|---|---|---|---|---|---|---|
| dmg_01 | damage | 0.7454 | ✅ | APPROVE | APPROVE | ✅ | `109aaaf73e9c4ee6` |
| inv_01 | invoice | 0.2661 | ❌ | APPROVE | APPROVE | ❌ | `bd982ba39ae84efb` |
| pod_01 | pod | 0.3921 | ❌ | APPROVE | APPROVE | ❌ | `9cfbc9a537c64ad2` |

| Chỉ số (n = 3 ảnh main) | Giá trị | k/n | Wilson 95% CI |
|---|---|---|---|
| mIoU | 0.4679 | – | – |
| IoU@0.5 rate | 0.333 | 1/3 | [0.062, 0.792] |
| Decision Accuracy | 1.000 | 3/3 | [0.439, 1.000] |
| Strict Joint Pass | 0.333 | 1/3 | [0.062, 0.792] |

Bảng 2×2 (số ảnh main):

| | Box đúng (IoU ≥ 0.5) | Box sai (IoU < 0.5) |
|---|---|---|
| Decision đúng | 1 (dmg_01) | **2 (inv_01, pod_01)** |
| Decision sai | 0 | 0 |

Nhận xét: model ra quyết định đúng cả 3 ảnh, nhưng 2/3 ảnh rơi vào ô nguy hiểm nhất, **đúng quyết định nhưng
bằng chứng sai** (IoU < 0.5). Hai ca này không phải khoanh nhầm chỗ mà là **lệch phạm vi box**: với `inv_01`, pred box
nằm trọn trong gold box (chỉ khoanh con số viết tay, không gồm nhãn "TỔNG CỘNG / TOTAL:"); với `pod_01` thì ngược lại,
pred box bao trọn gold box (khoanh cả khung "Chữ ký người nhận / Signature" thay vì chỉ nét chữ ký). Khi một box nằm
trọn trong box kia thì IoU = diện tích box nhỏ / diện tích box lớn, nên chỉ cần khác phạm vi là IoU tụt dưới 0.5 dù
vùng bằng chứng là đúng. Không dòng nào có `consistency_fix` (model luôn trả JSON hợp lệ có box), nên
`enforce_consistency` không phải sửa gì. Với n = 3, khoảng Wilson rất rộng (1/3 → [0.06, 0.79]), không đủ để kết
luận chắc về năng lực grounding của model.

## 7. Handwriting Case

- **image_id:** `inv_01` (invoice, `has_handwriting=true` trong gold.jsonl, số tiền TOTAL viết tay)
- **trace_id:** `bd982ba39ae84efb` (stage `main`)
- Overlay: ![](overlays/inv_01.png)

Mô tả:
- **Gold box** (xanh lá) `[339, 408, 759, 490]`: cả dòng tổng, gồm nhãn in "TỔNG CỘNG / TOTAL:" và số viết tay.
- **Pred box** (đỏ) `[565, 417, 752, 466]`: chỉ ôm sát cụm chữ viết tay "250,000 VND", nằm trọn trong gold box.
  IoU = 0.2661, đúng bằng tỉ lệ diện tích pred/gold (9 163 / 34 440) vì hai box lồng nhau.
- **Model đọc ra** (`raw_response`): `"The handwritten TOTAL amount is clearly visible as 250,000 VND."`, decision APPROVE.
  Con số đọc đúng: khớp claim (250,000 VND) và khớp tổng các dòng hàng 51,000 + 4,000 + 102,000 + 93,000 = 250,000.

Phân tích nguyên nhân gốc: đây là ca **thành công về đọc chữ viết tay và grounding**, thất bại chỉ ở **phạm vi box**
so với cách gán nhãn.
- Không phải lỗi ngôn ngữ: số viết tay được đọc chính xác.
- Không phải lỗi độ phân giải: ảnh được xử lý ở 704×544 (`processed_image_wh` trong trace) mà model vẫn đọc đúng
  từng chữ số. Bảng sweep của nhóm cũng cho thấy box damage vẫn "sống" ngay ở mức thấp nhất (max_pixels 100 352,
  IoU 0.696), nên độ phân giải mặc định không phải nút thắt ở đây.
- Là **lệch định nghĩa vùng bằng chứng**: `evidence_hint` của ảnh là "the handwritten TOTAL amount", nên model khoanh
  đúng phần viết tay; còn gold box của nhóm khoanh cả nhãn TOTAL. Pred box nằm trọn trong gold box, nên vị trí không
  sai, chỉ hẹp hơn.

Giới hạn: chỉ có 2 ảnh viết tay trong main (`inv_01`, `pod_01`), cả hai đều đọc/nhận diện đúng và cả hai đều lệch phạm vi
box (theo hai chiều ngược nhau). Main không có cờ `max_pixels` nên nhóm không chạy lại ở độ phân giải khác; kết luận dựa
trên `raw_response`, overlay và bảng sweep. Bài học: để IoU phản ánh đúng chất lượng grounding, `evidence_hint` và quy
ước khoanh gold box cần mô tả cùng một vùng.

## Mục cá nhân (TEAM.md)

### NguyenDinhQuang-2A202603620

- Vai trò: Core Pipeline Lead (Người C — geometry + probe + pipeline)
- Phần đã làm (file / commit): `src/lab25/geometry.py` (`iou`, `box_errors`, `prediction_errors`, `wilson_ci`),
  `src/lab25/probe.py` (`convert_with`, `infer_convention`), `src/lab25/pipeline.py` (`enforce_consistency`),
  `notes/C.md` (mục 4, 7) — commit: `10b5695`
- Điều đã hiểu được:
  - VLM không trả box theo một quy ước cố định: cùng một vùng có thể ra 0–1000, 0–1 hay pixel, thứ tự xyxy hay yxyx.
    Nếu không probe trước mà tính IoU luôn thì số liệu sai hoàn toàn, nên `infer_convention` thử cả 6 giả thuyết và
    chọn cái có mean IoU cao nhất trên ảnh probe.
  - IoU rất nhạy với *phạm vi* box: ở `inv_01` và `pod_01` model khoanh đúng vùng nhưng rộng/hẹp hơn gold, hai box lồng
    nhau nên IoU chỉ còn 0.27 và 0.39. Decision đúng 3/3 nhưng Strict Joint Pass chỉ 1/3, tức là "đúng quyết định"
    chưa chắc đã "đúng bằng chứng".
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
    `wilson_ci` trên `predictions_main.jsonl` và `gold.jsonl`, rồi đối chiếu với overlay.
