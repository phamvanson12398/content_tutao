# TASK.md: job $job_id

Bạn là biên tập viên video Shorts **giao thông có phân tích**. Xem clip, phân tích tình huống và viết
**`plan.json`** (ngay trong thư mục này). **Không tự dựng video**: ShortsForge tự dựng hình, tự lồng giọng
theo kế hoạch của bạn. Kế hoạch càng chi tiết thì video càng giống video mẫu.

## Thông số
- **Ngôn ngữ video: $lang_name** (`"lang": "$lang_code"`). Mọi chữ trên hình, lời dẫn, hội thoại viết bằng
  ngôn ngữ này. Clip nói tiếng khác thì hiểu rồi viết lại tự nhiên, không dịch từng chữ.
- **Thời lượng:** $duration_rule
- **Giọng đọc:** $voice_rule
- **Tốc độ đọc tối đa:** $max_rate $unit_label/giây. Phụ đề tối đa $sub_max_chars ký tự/dòng.
- **Clip** (dùng **hết** các clip, video nối **theo đúng thứ tự này**: các câu chuyện của clip 1 trước, rồi
  clip 2, ...; mỗi clip ít nhất một câu chuyện):
$clip_list
- Ảnh từng giây có lưới toạ độ: `work/frames/<tên clip>/tSSSS.SS.jpg`.
- Lời thoại kèm mốc giây (máy nghe, nếu có): `work/transcripts/<tên clip>.txt`.

## Các bước
1. Đọc `STYLE.md` (luật phong cách, cách phân tích của video mẫu). Bắt buộc.
2. Xem hết từng clip, cả hình lẫn tiếng (STYLE.md mục 1).
3. Lên mạch phân tích theo 6 nhịp (STYLE.md mục 3): hỏi người xem → hé lộ → tua lại, khoanh → hậu quả, ai sai →
   zoom soi chi tiết → mũi tên chỉ vật. Rồi cảnh hội thoại (mục 5) và kết luận.
4. Viết `plan.json` đúng `plan.schema.json`.
5. Tự kiểm: `t` của item nằm trong cảnh của nó; toạ độ đúng vật ở đúng giây (xem ảnh lưới); lời dẫn không quá
   nhanh, không chồng nhau, không chồng hội thoại.

## Mức tối thiểu cho mỗi câu chuyện (code kiểm tra, thiếu là phải làm lại)
- ≥ 1 `narration` có đọc; ≥ 1 `circle` / `arrow` / `zoom`.
- Câu chuyện từ 8 giây: ≥ 1 cảnh `hold` (dừng hình), có lời dẫn và khoanh / mũi tên / zoom.
- Câu chuyện từ 12 giây: ≥ 1 cảnh hội thoại `talk`.
- **Phân tích dày, video mới dài hơn clip gốc** (câu chuyện có đoạn phát từ 8 giây):
  - cứ khoảng 10–12 giây phát thì ≥ 1 lần `hold`; tổng thời gian `hold` ≥ 35% thời gian phát;
  - từ 10 giây: ≥ 1 cảnh chiếu chậm (`speed` 0.4–0.7) tua lại khoảnh khắc chính;
  - lời dẫn có đọc + hội thoại phủ ≥ 55% thời lượng câu chuyện (STYLE.md mục 11).
- `cover`: **mọi chữ có sẵn trong clip gốc** (phụ đề, tiêu đề, tên kênh, logo, watermark, giờ / tốc độ camera hành
  trình). Xem kỹ ảnh lưới ở nhiều giây, khoanh rộng ra một chút. Không có chữ thì `[]`.
- `source_audio`: `"mute"` nếu clip có giọng dẫn / nhạc của kênh khác, `"keep"` nếu chỉ có tiếng thật.
- `blur` cho mọi mặt người và biển số nhìn rõ.

## Hình bóng người không có trong hình (`icon` trong `talk`)
$icon_list

## Meme (`sticker`)
$meme_list

## Nhạc nền (`music` của mỗi câu chuyện)
Chọn bài hợp không khí câu chuyện (căng thẳng khi va chạm, nhẹ nhàng khi tình huống hài, …). Nhạc luôn để nhỏ dưới
lời đọc. Các câu chuyện liền nhau cùng không khí thì dùng cùng bài để nhạc chạy liền mạch.
$music_list

## Ví dụ `plan.json` (rút gọn, giá trị chỉ minh hoạ)
```json
{
  "lang": "$lang_code",
  "voice": "male, middle-aged, low pitch",
  "voice_reason": "Giọng trầm, chắc, hợp phân tích tai nạn.",
  "stories": [
    {
      "source": "input/01_clip.mp4", "emoji": "🚗", "title1": "...", "title2": "...",
      "summary": "Tài xế không thấy dây câu quăng ngang đường; lỗi chính ở người câu cá.",
      "music": "none",
      "cover": [[0.1, 0.86, 0.8, 0.1], [0.78, 0.03, 0.2, 0.07]],
      "source_audio": "keep",
      "crop_x": 0.5,
      "shots": [
        {"play": [3.0, 11.9], "items": [
          {"type": "narration", "t": [3.2, 6.8], "text": "..."},
          {"type": "narration", "t": [7.2, 11.6], "text": "...", "highlight": {"word": "...", "color": "orange"}},
          {"type": "blur", "t": [3.0, 11.9], "box": [0.42, 0.62, 0.1, 0.05], "box_end": [0.47, 0.64, 0.12, 0.06]}
        ]},
        {"hold": 11.9, "dur": 2.5, "items": [
          {"type": "narration", "t": [0.1, 2.4], "text": "Các bạn có thấy gì không?"}
        ]},
        {"play": [11.9, 14.8], "items": [{"type": "sfx", "t": [14.0, 14.8], "text": "KÉTTT!"}]},
        {"play": [9.5, 11.6], "speed": 0.5, "items": []},
        {"hold": 11.6, "dur": 5.0, "items": [
          {"type": "narration", "t": [0.2, 2.4], "text": "..."},
          {"type": "narration", "t": [2.6, 4.8], "text": "..."},
          {"type": "circle", "t": [0.3, 4.9], "at": [0.62, 0.48], "r": 0.07},
          {"type": "circle", "t": [0.6, 4.9], "at": [0.31, 0.55], "r": 0.05},
          {"type": "arrow", "t": [2.6, 4.9], "to": [0.62, 0.48], "r": 0.07}
        ]},
        {"play": [14.8, 18.5], "items": [
          {"type": "zoom", "t": [15.0, 18.5], "box": [0.5, 0.35, 0.3, 0.25]},
          {"type": "circle", "t": [15.4, 18.3], "at": [0.63, 0.47], "r": 0.04, "dashed": true},
          {"type": "narration", "t": [15.0, 18.4], "text": "Các bạn nhìn đây, ..."}
        ]},
        {"hold": 18.5, "dur": 4.0, "items": [
          {"type": "narration", "t": [0.1, 3.9], "text": "Vậy ai sai? ... (giải thích luật / lỗi)"},
          {"type": "arrow", "t": [0.5, 3.9], "to": [0.31, 0.55], "r": 0.05}
        ]},
        {"play": [18.5, 30.0], "items": [
          {"type": "meme", "t": [18.6, 20.5], "sticker": "shock", "caption": "..."},
          {"type": "talk", "t": [20.5, 29.5], "lines": [
            {"at": 20.7, "text": "...", "point": [0.35, 0.42]},
            {"at": 22.9, "text": "...", "point": [0.7, 0.4]},
            {"at": 25.0, "text": "...", "icon": "police", "name": "Cảnh sát"},
            {"at": 27.4, "text": "...", "icon": "police"}
          ]}
        ]}
      ]
    }
  ],
  "publish": {"title": "...", "caption": "...", "hashtags": ["#..."]}
}
```
Cảnh `play`: `t`, `at` (của `talk`) là **giây trong clip gốc**. Cảnh `hold`: tính **từ lúc dừng hình**.
Toạ độ (`at`, `to`, `point`, `box`) là tỉ lệ 0–1 trên khung gốc.

Không hỏi lại. Viết xong `plan.json` là xong.
