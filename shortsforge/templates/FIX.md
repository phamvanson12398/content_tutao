# FIX.md: sửa bản dựng của job $job_id

Bản dựng trước còn các lỗi dưới đây. **Chỉ sửa đúng các lỗi này**, giữ nguyên phần còn lại.
Luật vẫn như trong `STYLE.md` và `TASK.md` (ngôn ngữ video: **$lang_agy_name**).

## Lỗi cần sửa
$problems

## Sau khi sửa
- Cập nhật các file liên quan trong `out/` (`video_novoice.mp4`, `voice_script.json`, `edit_notes.json`).
- Nếu sửa video làm thay đổi mốc thời gian thì cập nhật lại `voice_script.json` cho khớp.
- Xoá `out/DONE` cũ, rồi tạo lại file rỗng `out/DONE` khi xong.

Không hỏi lại.
