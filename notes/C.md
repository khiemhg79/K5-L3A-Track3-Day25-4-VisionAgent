# Nháp của Người C — Core Logic (geometry + probe + pipeline)

> D sẽ chép mục 4 và 7 dưới đây vào `submission/report.md`, và mục cá nhân vào `TEAM.md`.
> Số liệu lấy từ `python src/run_lab.py report` (chạy SAU KHI A đã chạy `main` + `overlays` và push).

## 4. Region IoU & Decision Accuracy

Box chuẩn `[xmin, ymin, xmax, ymax]` thang 0–1000, IoU tính bằng `geometry.iou`. Một ảnh đạt *strict joint pass*
khi **decision đúng VÀ IoU ≥ 0.5**. Số liệu lấy từ `predictions_main.jsonl` (lần chạy cuối, commit `3e2048a`) đối chiếu
`gold.jsonl`, khớp với bảng do `python src/run_lab.py report` sinh ra.

| image_id | category | handwriting | IoU | IoU@0.5 | pred decision | gold decision | Strict joint | trace_id |
|---|---|---|---|---|---|---|---|---|
| dmg_01 | damage | | 0.7454 | ✅ | APPROVE | APPROVE | ✅ | `8c5d0d69e502401c` |
| inv_01 | invoice | yes | 0.6471 | ✅ | APPROVE | APPROVE | ✅ | `6b04e947554a4dcc` |
| pod_01 | pod | yes | 0.8962 | ✅ | APPROVE | APPROVE | ✅ | `ff29498c7bc64d50` |

| Chỉ số (n = 3 ảnh main) | Giá trị | k/n | Wilson 95% CI |
|---|---|---|---|
| mIoU | 0.763 | – | – |
| IoU@0.5 rate | 1.00 | 3/3 | [0.44, 1.00] |
| Decision Accuracy | 1.00 | 3/3 | [0.44, 1.00] |
| Strict Joint Pass | 1.00 | 3/3 | [0.44, 1.00] |

Bảng 2×2 (số ảnh main):

| | Box đúng (IoU ≥ 0.5) | Box sai (IoU < 0.5) |
|---|---|---|
| Decision đúng | 3 (dmg_01, inv_01, pod_01) | 0 |
| Decision sai | 0 | 0 |

Nhận xét: ở lần chạy cuối, cả 3 ảnh main đều đúng quyết định và đúng vùng bằng chứng. Không dòng nào có
`consistency_fix` (model luôn trả JSON hợp lệ có box), nên `enforce_consistency` không phải sửa gì.

Cần báo trung thực rằng đây là **lần chạy thứ hai**. Ở lần chạy đầu (commit `947d828`), decision vẫn đúng 3/3 nhưng
inv_01 (IoU 0.2661, trace `bd982ba39ae84efb`) và pod_01 (IoU 0.3921, trace `9cfbc9a537c64ad2`) rơi vào ô nguy hiểm
**"đúng quyết định, sai bằng chứng"**, nên Strict Joint Pass chỉ 1/3, mIoU 0.468. Nguyên nhân là `evidence_hint` mô tả
vùng khác với cách khoanh gold box (xem mục 7). Nhóm đã sửa `evidence_hint` (trường input) cho khớp với vùng gold
(commit `5191b90`) rồi chạy lại; gold box và ảnh **không đổi**. Cả hai lần chạy đều nằm trong `raw_traces.jsonl`.
Vì hint được chỉnh sau khi xem kết quả lần đầu, con số 3/3 phản ánh trường hợp model được mô tả vùng bằng chứng rõ ràng,
chưa phải năng lực grounding khi mô tả mơ hồ. Với n = 3, khoảng Wilson [0.44, 1.00] vẫn rất rộng.

## 7. Handwriting Case

- **image_id:** `inv_01` (invoice, `has_handwriting=true` trong gold.jsonl, số tiền TOTAL viết tay)
- **trace_id:** `6b04e947554a4dcc` (stage `main`, lần chạy cuối). Lần chạy đầu để đối chiếu: `bd982ba39ae84efb`
- Overlay: ![](overlays/inv_01.png)

Mô tả (lần chạy cuối):
- **Gold box** (xanh lá) `[339, 408, 759, 490]`: cả dòng tổng, gồm nhãn in "TỔNG CỘNG / TOTAL:" và số viết tay.
- **Pred box** (đỏ) `[337, 422, 753, 476]`: cũng bao cả nhãn TOTAL và số "250,000 VND", nằm gần trọn trong gold box,
  chỉ thấp hơn ở mép trên/dưới. IoU = 0.6471.
- **Model đọc ra** (`raw_response`): "The invoice shows a handwritten total of 250,000 VND under 'TỔNG CỘNG / TOTAL:',
  matching the claim.", decision APPROVE. Đọc đúng: khớp claim và khớp tổng các dòng hàng
  51,000 + 4,000 + 102,000 + 93,000 = 250,000.

Phân tích nguyên nhân gốc, có bằng chứng từ hai lần chạy trên **cùng ảnh, cùng gold box, cùng độ phân giải**:

| Lần chạy | evidence_hint | Pred box | IoU | Model đọc ra |
|---|---|---|---|---|
| 1 (`bd982ba39ae84efb`) | "the handwritten TOTAL amount" | `[565, 417, 752, 466]` chỉ ôm số viết tay | 0.2661 | 250,000 VND |
| 2 (`6b04e947554a4dcc`) | "the whole TOTAL row: the printed label ... together with the handwritten amount" | `[337, 422, 753, 476]` cả dòng | 0.6471 | 250,000 VND |

- **Không phải lỗi ngôn ngữ:** cả hai lần đều đọc đúng con số viết tay.
- **Không phải lỗi độ phân giải:** cả hai lần ảnh được xử lý ở 704×544 (`processed_image_wh`) mà vẫn đọc đúng; bảng sweep
  cũng cho thấy box damage còn "sống" ở mức max_pixels thấp nhất (100 352, IoU 0.696).
- **Là lệch định nghĩa vùng bằng chứng (grounding theo mô tả):** lần 1 model khoanh đúng thứ hint yêu cầu (chỉ phần viết
  tay), nên box nằm trọn trong gold box và IoU = tỉ lệ diện tích 0.266. Khi hint mô tả đúng vùng gold (cả dòng TOTAL),
  model khoanh theo và IoU lên 0.647. Model bám rất sát mô tả vùng trong prompt.

Giới hạn: chỉ có 2 ảnh viết tay trong main, đều chữ rõ; chưa thử chữ viết tay khó đọc hơn. Hint được chỉnh sau khi xem
kết quả lần 1, nên kết quả lần 2 là trường hợp thuận lợi. Bài học: `evidence_hint` và quy ước khoanh gold box phải mô
tả cùng một vùng *trước khi* chạy model, nếu không IoU sẽ phạt cả những box thực ra đúng chỗ.

## Mục cá nhân (TEAM.md)

### Nguyễn Đình Quang - 2A202603620

- Vai trò: Core Pipeline Lead (Người C — geometry + probe + pipeline)
- Phần đã làm (file / commit): `src/lab25/geometry.py` (`iou`, `box_errors`, `prediction_errors`, `wilson_ci`),
  `src/lab25/probe.py` (`convert_with`, `infer_convention`), `src/lab25/pipeline.py` (`enforce_consistency`),
  `notes/C.md` (mục 4, 7) — commit code: `10b5695`
- Điều đã hiểu được:
  - VLM không trả box theo một quy ước cố định: cùng một vùng có thể ra 0–1000, 0–1 hay pixel, thứ tự xyxy hay yxyx.
    Nếu không probe trước mà tính IoU luôn thì số liệu sai hoàn toàn, nên `infer_convention` thử cả 6 giả thuyết và
    chọn cái có mean IoU cao nhất trên ảnh probe.
  - IoU rất nhạy với *phạm vi* box: lần chạy đầu, `inv_01` và `pod_01` được khoanh đúng chỗ nhưng hẹp/rộng hơn gold nên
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
