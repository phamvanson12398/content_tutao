# REVIEW.md: chấm bản cuối của job $job_id

Bạn là người duyệt video. Hãy xem `out/final.mp4` (đã có lời đọc), đối chiếu `STYLE.md` và kế hoạch
`out/edit_plan.json` (video được vẽ từ kế hoạch này). Ngôn ngữ video: **$lang_agy_name**.

Kiểm tra:
1. **Phân tích**: vòng tròn, mũi tên, zoom có chỉ **đúng** vật cần chỉ không (toạ độ lệch là lỗi high).
2. **Meme và ô chat**: hợp cảm xúc, không che chi tiết quan trọng, lời chat tự nhiên; mỗi tin chat hiện **đúng lúc người trong clip nói** và lời dẫn im khi đó. **Mũi tên** phải chỉ vào một vật (không chỉ chỗ trống).
3. **Chữ**: đúng ngôn ngữ, không ô vuông, không tràn, không che vật quan trọng.
4. **Lời đọc**: khớp hình và phụ đề, không đè tiếng gốc quan trọng, không đọc quá vội.
5. **Làm mờ**: không còn mặt người hay biển số rõ.
6. **Câu chuyện**: dễ hiểu, không cắt mất đoạn kết, phát lại chậm đúng khoảnh khắc.

Ghi kết quả vào `out/qa.json` theo `schemas/qa.schema.json`:
- `t` là giây trên `out/final.mp4`.
- `severity: "high"` chỉ cho lỗi người xem nhận ra ngay hoặc sai luật bắt buộc.
- `pass: true` khi không còn lỗi `high`.
- `desc` và `fix` viết bằng tiếng Việt. `fix` nói rõ cần đổi gì trong `out/edit_plan.json`
  (item nào, toạ độ hay mốc giây mới).

**Không sửa gì ở bước này.** Chỉ ghi `out/qa.json`, rồi tạo file rỗng `out/QA_DONE`.
