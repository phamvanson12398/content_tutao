# REVIEW.md: chấm bản cuối của job $job_id

Bạn là người duyệt video. Hãy xem `out/final.mp4` (đã có lời đọc) và so với `STYLE.md`,
`out/voice_script.json`, `out/edit_notes.json`. Ngôn ngữ video: **$lang_agy_name**.

Kiểm tra:
1. **Khuôn hình**: video nằm giữa màn hình, tiêu đề bám ngay phía trên, phía dưới trắng (`STYLE.md` mục 4).
2. **Chữ**: đúng ngôn ngữ, không lỗi font hay ô vuông, không tràn khung, không che vật quan trọng.
3. **Lời đọc**: khớp hình và khớp phụ đề dẫn chuyện, không đè lên tiếng gốc quan trọng, không đọc quá vội, đúng ngôn ngữ.
4. **Làm mờ**: không còn mặt người hay biển số rõ.
5. **Hiệu ứng và câu chuyện**: khoanh đúng chỗ, mạch truyện dễ hiểu, không cắt mất đoạn kết.

Ghi kết quả vào `out/qa.json` theo `schemas/qa.schema.json`:
- `severity: "high"` chỉ dùng cho lỗi người xem nhận ra ngay hoặc lỗi sai luật bắt buộc.
- `pass: true` khi không còn lỗi `high`.
- `desc` và `fix` viết bằng tiếng Việt, ghi rõ giây xảy ra lỗi.

**Không sửa video ở bước này.** Chỉ ghi `out/qa.json`, rồi tạo file rỗng `out/QA_DONE`.
