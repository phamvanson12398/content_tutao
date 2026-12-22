# REVISE.md: sửa video theo góp ý của người dùng

Video đã dựng xong từ `plan.json`. Người dùng xem và góp ý như dưới đây. **Sửa trực tiếp `plan.json`** cho đúng
góp ý; phần người dùng không nhắc tới thì giữ nguyên. Vẫn theo đủ luật trong `STYLE.md` và `TASK.md` (ngôn ngữ video:
**$lang_name**). Cần thì xem lại clip, ảnh lưới (`work/frames/`) và lời thoại (`work/transcripts/`).

## Góp ý lần này
$feedback

## Góp ý các lần trước (đã sửa, đừng làm hỏng lại)
$history

Gợi ý:
- Chữ / lời dẫn sai, thiếu ý: sửa `text`, thêm `narration`.
- Khoanh / mũi tên / zoom lệch: xem ảnh lưới đúng giây đó rồi sửa toạ độ.
- Còn chữ của video gốc chưa mờ: thêm vùng vào `cover` của câu chuyện đó.
- Muốn phân tích kỹ hơn ở đoạn nào: tách cảnh `play`, thêm `hold` có lời dẫn và khoanh / mũi tên.
- Đổi giọng: sửa `voice` (chỉ khi giọng đang để tự động).

Không hỏi lại. Sửa xong `plan.json` là xong.
