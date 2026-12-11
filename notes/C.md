# Nháp của Người C — Core Logic (geometry + probe + pipeline)

> D sẽ chép mục 4 và 7 dưới đây vào `submission/report.md`, và mục cá nhân vào `TEAM.md`.
> Số liệu lấy từ `python src/run_lab.py report` (chạy SAU KHI A đã chạy `main` + `overlays` và push).
> Không bịa số. Ô nào chưa có số thì để trống, KHÔNG để chữ TODO khi bàn giao cho D.

## 4. Region IoU & Decision Accuracy

Box chuẩn: `[xmin, ymin, xmax, ymax]` thang 0–1000. IoU tính bằng `geometry.iou`; một ảnh
"strict joint pass" khi **decision đúng VÀ IoU ≥ 0.5**.

| image_id | category | IoU | IoU@0.5 | pred decision | gold decision | Strict joint |
|---|---|---|---|---|---|---|
| (vd dmg_01) | damage | | | | | |
| (vd pod_01) | pod | | | | | |
| (vd inv_01) | invoice | | | | | |

| Chỉ số (n = 3 ảnh main) | Giá trị | k/n | Wilson 95% CI |
|---|---|---|---|
| mIoU | | – | – |
| IoU@0.5 rate | | | |
| Decision Accuracy | | | |
| Strict Joint Pass | | | |

Bảng 2×2 (số ảnh main):

| | Box đúng (IoU ≥ 0.5) | Box sai (IoU < 0.5) |
|---|---|---|
| Decision đúng | | |
| Decision sai | | |

Nhận xét (2–4 câu): ảnh nào đạt/không đạt, vì sao. Lưu ý ô "decision đúng nhưng box sai" là lỗi nguy hiểm
nhất vì nhìn như đúng. Nếu có dòng prediction có `consistency_fix` khác null, nêu ra: đó là chỗ
`enforce_consistency` đã ép model về ABSTAIN vì thiếu box / box sai / decision rác.
Với n = 3, CI Wilson rất rộng (vd 2/3 → [0.21, 0.94]), nên không kết luận mạnh.

## 7. Handwriting Case

- **image_id:** (ảnh có `has_handwriting=true` trong gold.jsonl, vd `inv_01`)
- **trace_id:** (lấy từ dòng tương ứng trong `submission/predictions_main.jsonl`)
- Overlay: `![](overlays/<image_id>.png)`

Mô tả:
- Gold box (xanh lá) nằm ở: …
- Pred box (màu kia) nằm ở: … — IoU = …
- Model đọc ra (trích `rationale` / `raw_response` trong `raw_traces.jsonl` theo trace_id): …

Phân tích nguyên nhân gốc (chọn 1, có bằng chứng):
- Lỗi độ phân giải (chữ nhỏ bị nén mất — đối chiếu bảng sweep của A, mức max_pixels thấp box có sống không)
- Lỗi ngôn ngữ (khoanh đúng chỗ nhưng đọc sai số/chữ)
- Lỗi grounding (đọc đúng nhưng khoanh lệch)
- Hoặc: ca thành công — nêu trung thực, kèm bằng chứng, và nói rõ giới hạn chỉ có 1 mẫu.

## Mục cá nhân (TEAM.md)

### NguyenDinhQuang-2A202603620

- Vai trò: Core Pipeline Lead (Người C — geometry + probe + pipeline)
- Phần đã làm (file / commit): `src/lab25/geometry.py` (`iou`, `box_errors`, `prediction_errors`, `wilson_ci`),
  `src/lab25/probe.py` (`convert_with`, `infer_convention`), `src/lab25/pipeline.py` (`enforce_consistency`),
  `notes/C.md` (mục 4, 7) — commit: (dán SHA)
- Điều đã hiểu được: (tự viết — vd: vì sao phải suy ra quy ước toạ độ của VLM trước khi tính IoU; vì sao
  Wilson CI tốt hơn khoảng Wald khi n nhỏ; vì sao pipeline phải ép "không có box hợp lệ thì ABSTAIN")
- Khó khăn và cách xử lý: (tự viết)
