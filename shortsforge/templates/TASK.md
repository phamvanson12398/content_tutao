# TASK.md: nhiệm vụ cho job $job_id

Bạn là biên tập viên video Shorts kiểu **tổng hợp camera hành trình có phân tích**. Nhiệm vụ của bạn là
**xem kỹ, phân tích và viết kế hoạch dựng** `out/edit_plan.json`. **Không tự dựng video**: ShortsForge sẽ
tự vẽ đúng phong cách (khuôn hình, tiêu đề, phụ đề, ô chat, vòng tròn, mũi tên, zoom, làm mờ, meme)
theo kế hoạch của bạn. Kế hoạch càng chi tiết thì video càng giống video mẫu.

## Thông số của job này
- **Ngôn ngữ video: $lang_agy_name** (mã `$lang_code`). Viết **mọi** chữ hiện trên hình, ô chat, lời đọc,
  caption bằng ngôn ngữ này.
- **Thời lượng:** $duration_rule
- **Giọng đọc:** $voice_rule
- **Clip nguồn:**
$clip_list
- **Ảnh chụp từng giây có lưới toạ độ**: `work/frames/<tên clip>/t0012.00.jpg` (giây 12). Lưới chia 0.1;
  điểm (0,0) là góc trên trái, (1,1) là góc dưới phải **của khung hình gốc**. Dùng ảnh này để đọc đúng
  toạ độ `at`, `to`, `box`. Cần xem kỹ hơn thì tự trích thêm khung bằng ffmpeg vào `work/`.
- **Lời thoại trong clip kèm mốc giây** (máy nghe, có thể sai chữ): `work/transcripts/<tên clip>.txt` nếu có.
  Dùng để đặt `at` của từng tin trong ô chat đúng lúc người nói.
- **Tốc độ lời đọc tối đa:** $max_rate $unit_label/giây. Phụ đề tối đa $sub_max_chars ký tự/dòng.

## Các bước
1. Đọc `STYLE.md` (luật phong cách) và `lang.yaml`.
2. Xem hết từng clip, cả hình lẫn tiếng (`STYLE.md` mục 1). Xem ảnh lưới quanh các khoảnh khắc quan trọng.
   Lên mạch phân tích theo **6 nhịp của video mẫu** (`STYLE.md` mục 1b): hỏi người xem → hé lộ → tua lại và
   khoanh → hậu quả, ai sai → zoom soi chi tiết → mũi tên chỉ vật / điểm đích.
3. Quyết định câu chuyện, đoạn cắt, thứ tự, đoạn phát lại chậm (`STYLE.md` mục 2–3).
4. Viết kế hoạch: tiêu đề, lời dẫn, **phân tích** (khoanh, mũi tên chỉ vật / điểm đích, zoom), **ô chat**
   (mỗi tin hiện đúng lúc người nói, lời dẫn im khi đó), **cảnh tái hiện cuộc nói chuyện**, bong bóng thoại,
   chữ tượng thanh, **meme**, làm mờ (`STYLE.md` mục 5–8).
5. Tự kiểm: mọi mốc `t` nằm trong đoạn `[start, end]` của câu chuyện; toạ độ đúng vật cần chỉ; `to` của
   mũi tên nằm trên một vật chứ không phải chỗ trống.

## Mức tối thiểu cho MỖI câu chuyện (code sẽ kiểm tra, thiếu là phải làm lại)
- Câu chuyện từ 8 giây: ≥ 1 lần **dừng hình để phân tích** (`freezes`), mỗi lần có `circle`/`arrow`/`zoom`
  và một `narration` giải thích, gắn `"freeze": k` (`STYLE.md` mục 6a). Đây là phần quan trọng nhất.
- ≥ 1 `narration` (lời dẫn), thường 1 câu mỗi 3–6 giây khi không có tiếng thoại quan trọng.
- ≥ 1 phân tích `circle` / `arrow` / `zoom` vào chi tiết quan trọng (thường 2–4).
- ≥ 1 `meme` phản ứng hợp cảm xúc (thường 1–3, đặt ở khoảnh khắc đỉnh điểm hoặc phản ứng).
- Câu chuyện dài từ 12 giây: ≥ 1 ô `chat` (hoặc `bubble`, `offscreen`) thể hiện lời nói / suy nghĩ của người
  trong clip. Có cuộc nói chuyện quan trọng (cãi nhau, gọi cảnh sát) thì dựng **cảnh tái hiện** (`STYLE.md` mục 5.4).
- `blur` cho mọi mặt người và biển số nhìn rõ.

## Danh sách meme (`sticker`)
$meme_list

## Hình bóng người ngoài hình (`who` của `offscreen`, STYLE.md mục 5.4)
$silhouette_list

## Kết quả bắt buộc: `out/edit_plan.json`
Đúng `schemas/edit_plan.schema.json`, `"lang": "$lang_code"`. Ví dụ rút gọn (giá trị chỉ minh hoạ):

```json
{
  "lang": "$lang_code",
  "duration_reason": "Giữ trọn mạch chuyện, cắt 8 giây xe chạy không có gì.",$voice_example
  "segments": [
    {"id": 1, "source": "input/01_clip.mp4", "start": 3.0, "end": 41.5, "crop_x": 0.5,
     "mood": "drama", "emoji": "🚗", "title_line1": "...", "title_line2": "...",
     "summary": "...", "replay": {"start": 21.0, "end": 24.0},
     "freezes": [{"at": 19.5, "dur": 4.0}]}
  ],
  "items": [
    {"seg": 1, "t": [3.0, 6.5], "type": "narration", "text": "..."},
    {"seg": 1, "t": [7.0, 10.0], "type": "narration", "text": "...", "highlight": {"word": "...", "color": "red"}},
    {"seg": 1, "freeze": 1, "t": [0.2, 3.8], "type": "narration", "text": "Dừng lại một chút: ..."},
    {"seg": 1, "freeze": 1, "t": [0.3, 2.0], "type": "circle", "at": [0.62, 0.48], "r": 0.07},
    {"seg": 1, "freeze": 1, "t": [2.0, 3.9], "type": "arrow", "to": [0.62, 0.48], "r": 0.07},
    {"seg": 1, "t": [12.0, 14.0], "type": "circle", "at": [0.62, 0.48], "r": 0.07},
    {"seg": 1, "t": [14.5, 16.5], "type": "arrow", "to": [0.55, 0.55], "from": [0.3, 0.9]},
    {"seg": 1, "t": [17.0, 20.0], "type": "zoom", "box": [0.45, 0.35, 0.3, 0.3]},
    {"seg": 1, "t": [20.5, 22.0], "type": "sfx", "text": "RẦM!"},
    {"seg": 1, "t": [21.0, 24.0], "type": "meme", "sticker": "shock", "caption": "...", "place": [0.8, 0.25]},
    {"seg": 1, "t": [25.2, 30.5], "type": "chat", "title": "...", "messages": [
      {"side": "left", "name": "Tài xế xe tải", "text": "...", "at": 25.4},
      {"side": "right", "name": "Tôi", "text": "...", "at": 28.1}]},
    {"seg": 1, "t": [26.0, 28.5], "type": "bubble", "text": "...", "at": [0.35, 0.5]},
    {"seg": 1, "t": [34.0, 44.0], "type": "blur"},
    {"seg": 1, "t": [34.0, 37.0], "type": "bubble", "text": "...", "at": [0.6, 0.35]},
    {"seg": 1, "t": [37.0, 43.5], "type": "offscreen", "who": "police", "lines": [
      {"text": "...", "at": 38.5}, {"text": "...", "at": 40.5}]},
    {"seg": 1, "t": [29.0, 31.0], "type": "shout", "text": "..."},
    {"seg": 1, "t": [31.0, 33.0], "type": "aside", "text": "(...)", "at": [0.7, 0.4]},
    {"seg": 1, "t": [3.0, 9.0], "type": "blur", "box": [0.4, 0.6, 0.12, 0.05], "box_end": [0.45, 0.62, 0.14, 0.06]}
  ],
  "thumbnail": {"seg": 1, "t": 21.5},
  "publish": {"title": "...", "caption": "...", "hashtags": ["..."]}
}
```

Mốc `t` của item là **giây trong clip gốc** của câu chuyện `seg` (không phải giây trên video đã dựng),
trừ item có `"freeze": k`: khi đó `t` tính từ lúc dừng hình.
Lời đọc lấy từ các dòng `narration` (đặt `"voice": false` nếu chỉ hiện chữ).

Không hỏi lại. Khi đã viết xong `out/edit_plan.json`, tạo file rỗng `out/DONE`.
