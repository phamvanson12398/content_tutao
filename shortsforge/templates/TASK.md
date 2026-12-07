# TASK.md: nhiệm vụ cho job $job_id

Bạn là biên tập viên video. Hãy dựng các clip trong `input/` thành **một video Shorts dọc hoàn chỉnh
(chưa có lời đọc)** theo đúng phong cách trong `STYLE.md`.

## Thông số của job này
- **Ngôn ngữ video: $lang_agy_name** (mã `$lang_code`). Viết **mọi** chữ hiện trên hình và mọi lời đọc bằng ngôn ngữ này.
- **Thời lượng:** $duration_rule
- **Clip nguồn** (thứ tự này không bắt buộc, tự sắp theo `STYLE.md` mục 3):
$clip_list
- **Font** (đã có sẵn trong `fonts/`):
  - Tiêu đề: `fonts/$title_font_file` (family: `$title_font_family`)
  - Phụ đề: `fonts/$sub_font_file` (family: `$sub_font_family`)
- **Giọng đọc:** $voice_rule
- **Giới hạn tốc độ lời đọc:** $max_rate $unit_label/giây. Phụ đề tối đa $sub_max_chars ký tự/dòng, ngắt dòng kiểu `$line_break`.

## Các bước
1. Đọc `STYLE.md` và `lang.yaml`.
2. Xem và phân tích từng clip (`STYLE.md` mục 1).
3. Quyết định thời lượng, thứ tự, đoạn cắt (`STYLE.md` mục 2–3).
4. Viết tiêu đề, phụ đề, lời đọc. Đặt hiệu ứng (`STYLE.md` mục 5–8).
5. Dựng video bằng FFmpeg (và Python/OpenCV nếu cần làm mờ). Script phụ để trong `work/`.
6. Tự kiểm tra: xem lại vài khung hình của video đã dựng, đối chiếu khuôn ở `STYLE.md` mục 4.

## Bắt buộc phải tạo đủ 3 file
1. `out/video_novoice.mp4`: video đã dựng, chưa có lời đọc (`STYLE.md` mục 9).
2. `out/voice_script.json`: đúng `schemas/voice_script.schema.json`, `"lang": "$lang_code"`,
   `"video": "out/video_novoice.mp4"`, `"duration"` = độ dài thật của video đã dựng.$voice_fields
3. `out/edit_notes.json`: đúng `schemas/edit_notes.schema.json`, gồm các câu chuyện, mốc thời gian,
   `duration_reason` (tiếng Việt), `thumbnail_t` (giây có hình đẹp nhất để làm ảnh bìa), và
   `publish` (tiêu đề đăng bài, caption, hashtag bằng $lang_agy_name).

Không hỏi lại. Khi đã tạo xong cả 3 file, tạo thêm file rỗng `out/DONE`.
