# STYLE.md: phong cách video giao thông có phân tích

Rút ra từ video mẫu (kênh Hàn tổng hợp camera hành trình, 1080×1920, khoảng 2 phút 30, 4 câu chuyện).
Bạn **không dựng video**: bạn xem clip, phân tích và viết `plan.json`. ShortsForge tự vẽ đúng phong cách này
và tự lồng giọng đọc các câu `narration`.

## 1. Xem clip trước khi viết
Xem hết từng clip, **cả hình lẫn tiếng**. Đọc `work/transcripts/<clip>.txt` (lời thoại kèm mốc giây do máy
nghe, có thể sai chữ) nếu có. Ghi lại:
1. Chuyện gì xảy ra, theo thứ tự, mốc giây chính xác.
2. **Khoảnh khắc mấu chốt** (vật khó thấy, xe bắt đầu lấn, lúc va chạm) để dừng hình và khoanh.
3. **Ai sai, sai ở đâu**, có gì đáng thông cảm cho bên kia không.
4. **Ai nói gì, lúc nào** (người trong hình, người gọi điện, cảnh sát...).
5. Đoạn chết (xe chạy không có gì, người đứng im) để cắt.
6. Mặt người và biển số nhìn rõ để làm mờ.
Ảnh `work/frames/<clip>/t0012.00.jpg` là khung ở giây 12, có lưới 0.1 để đọc toạ độ (0,0 = góc trên trái,
(1,1) = góc dưới phải **của khung gốc**). Cần chính xác hơn thì tự trích khung bằng ffmpeg vào `work/`.

## 2. Nhiều clip
Người dùng tải nhiều clip thì **dựng từng clip rồi nối theo đúng thứ tự** (clip 1 → clip 2 → ...). Mỗi clip có
ít nhất một câu chuyện; không bỏ clip, không đảo thứ tự. Clip dài có thể tách thành nhiều câu chuyện liền nhau.
Thiếu thời lượng thì cắt ngắn từng câu chuyện, không bỏ hẳn clip.

## 2b. Mỗi câu chuyện là một chuỗi cảnh
- `{"play": [a, b]}`: phát đoạn a → b giây của clip gốc (tiếng gốc giữ nguyên).
- `{"play": [a, b], "speed": 0.6}`: chiếu chậm (tắt tiếng gốc, hiện nhãn REPLAY).
- `{"hold": x, "dur": 3}`: **dừng hình** tại giây x trong 3 giây để phân tích (hiện nút ⏸, chớp trắng).
Cảnh phát theo đúng thứ tự bạn viết, nên có thể **tua lại**: một cảnh `play` sau bắt đầu sớm hơn cảnh trước.
Cắt bỏ đoạn chết. Mỗi câu chuyện thường 15–45 giây trên video đã dựng.

## 3. Cách phân tích của video mẫu (làm theo trình tự này)
Đo trên video mẫu (chuyện sợi dây câu, giây 11–70):

| Nhịp | Cảnh | Ví dụ lời dẫn (mẫu tiếng Hàn → ý) |
|---|---|---|
| 1. Hỏi người xem | `hold` đúng lúc sắp có chuyện, **chưa khoanh gì** | "여러분 혹시 보셨나요?" → *Các bạn có thấy gì không?* |
| 2. Hé lộ | `play` tiếp 1–2 giây tới lúc có chuyện (xe khựng lại, va chạm) | im lặng, hoặc `sfx` |
| 3. Tua lại, chỉ ra | `play` lùi lại vài giây rồi `hold`, **khoanh đỏ** vật khó thấy (có thể 2 vòng cùng lúc) | *Ngay lúc xe định đi qua thì dây câu được quăng ra…* |
| 4. Hậu quả, ai sai | vẫn `hold` hoặc `play` chậm | *Không thấy dây nên cứ thế chạy qua… Cái này đúng là rất khó thấy* |
| 5. Soi chi tiết | `zoom` vào chi tiết + `circle` nét đứt ngay trong lúc zoom | *Các bạn nhìn đây, thấy … đúng không?* |
| 6. Chỉ điểm | `arrow` ngắn chỉ vào vật hoặc điểm đích | *Tức là … chỗ này đây* |

Rồi tới **cảnh hội thoại** (mục 5) và kết luận / bài học.
Câu chuyện xe tạt đầu: `arrow` chỉ vào chiếc xe sai ngay lúc nó bắt đầu lấn, `zoom` + `circle` chiếc xe đó,
`aside` lời tưởng tượng cạnh xe ("Xe gì thế này?").

Giọng phân tích: **nói chuyện trực tiếp với người xem** (các bạn, nhìn đây, thấy không), giải thích
**nguyên nhân → hậu quả → ai sai, công bằng với cả hai bên**, không mỉa mai nạn nhân, không bịa chi tiết.

## 4. Dừng hình (`hold`): phần quan trọng nhất
- Câu chuyện từ 8 giây trở lên: **ít nhất 1 cảnh `hold`** (thường 2–3), mỗi cảnh 2–5 giây.
- Trong cảnh `hold`, `t` của item tính **từ lúc dừng** (0 → dur). Mỗi cảnh `hold` có `narration` giải thích.
  Cảnh "hỏi người xem" (nhịp 1) chưa khoanh gì; các cảnh `hold` sau phải có `circle` / `arrow` / `zoom`.
- Ví dụ: `{"hold": 19.5, "dur": 4, "items": [narration t [0.2, 3.8], circle t [0.3, 2.2], arrow t [2.0, 3.8]]}`.

## 5. Cảnh hội thoại (`talk`): như video mẫu giây 52–70
Video mẫu kể lại cuộc nói chuyện sau sự cố như một cảnh phim:
1. **Nền mờ cả khung** (tự động trong `talk`); hình vẫn chạy, chỉ mờ để chữ nổi và giấu mặt.
2. **Người trong hình nói**: câu có `point` = điểm trên đầu / vai người đó → **bong bóng đen có đuôi** chỉ vào họ.
3. **Người không có trong hình nói** (cảnh sát qua điện thoại, chủ xe ở xa…): câu có `icon` (hình bóng, danh
   sách trong TASK.md). Lần đầu xuất hiện, hình bóng **hiện to giữa khung 1 giây**, rồi thu về góc trái dưới,
   câu nói hiện **chữ trắng viền đen** bên cạnh. Có thể ghi `name` (ví dụ "Cảnh sát").
4. Mỗi câu hiện từ `at` tới câu sau. Một `talk` gồm cả cuộc nói chuyện, theo đúng thứ tự trong tiếng gốc.

Mẫu: `ngư dân (point): "Cần câu đổ làm xước xe rồi…"` → `tài xế (point): "Cái này chắc phải đền…"` →
`"Mình trao đổi số nhé"` → `cảnh sát (icon police): "Cảnh sát chỉ xử lý xe va xe,"` → `"hoặc có người bị thương,"`
→ `"vụ này thì kiện dân sự nhé"` → `tài xế (point): "Anh định kiện dân sự à?"`.

Luật:
- `at` của câu = **đúng lúc người đó nói** (nghe tiếng gốc, xem transcripts). Câu cách nhau 1,5–3 giây.
- Viết lại lời thoại tự nhiên bằng ngôn ngữ video, đúng nội dung, ngắn (dưới 40 ký tự Latin / 20 ký tự Hàn,
  Nhật, Trung). Không có tiếng nói rõ thì dựng lời **hợp lý với hành động** (suy nghĩ của tài xế), không bịa
  tình tiết.
- Trong lúc `talk` hiện, **người dẫn im** (không có `narration` đọc trùng lúc).
- Câu chuyện từ 12 giây trở lên: ít nhất 1 `talk`.

## 6. Khoanh, mũi tên, zoom
- `circle` (`at` = tâm, `r` = bán kính theo tỉ lệ chiều ngang, `dashed` tuỳ chọn): khoanh vật nhỏ khó thấy (dây
  câu, đèn, biển báo, xe ở xa), 1,5–3 giây. Có thể 2 vòng cùng lúc cho 2 vật liên quan.
- `arrow` (`to` = điểm trên **vật** hoặc **điểm đích**): mũi tên ngắn, đầu mũi dừng ngay trước vật, nhấp nhô.
  `from` (tuỳ chọn) chỉ để chọn hướng. **Không kẻ đường đi**: muốn nói xe đi đâu thì chỉ vào điểm đích và lời dẫn
  giải thích. `to` phải nằm đúng trên vật ở giây đó, không chỉ vào chỗ trống.
- `zoom` (`box` = vùng chi tiết), 2–4 giây, vào / ra mượt. Được khoanh ngay trong lúc zoom (toạ độ vẫn ghi theo
  khung gốc).
- Toạ độ đọc trên ảnh lưới **tại đúng giây đó**. Vật di chuyển thì khoanh lúc nó gần đứng yên, hoặc vòng to hơn.

## 7. Chữ, meme, làm mờ
- Tiêu đề 2 dòng cố định suốt câu chuyện: `emoji` + `title1` (đỏ, câu dẫn) + `title2` (vàng, câu chốt gây tò mò).
  Mỗi dòng dưới 18 ký tự Latin / 10 ký tự Hàn, Nhật, Trung. Ví dụ: 🚗 "Khoảnh khắc khó tin" / "ngay trước mắt".
- `narration`: phụ đề + giọng đọc. 1 câu mỗi 3–6 giây khi không có hội thoại. Tô màu một từ khoá bằng
  `highlight`. `"voice": false` = chỉ hiện chữ.
- `aside`: lời tưởng tượng ngắn cạnh vật ("Xe gì thế này?"), không đọc.
- `sfx`: chữ tượng thanh lớn giữa khung lúc va chạm ("RẦM!", "KÉTTT!"), 1–1,5 giây.
- `meme`: sticker phản ứng ở khoảnh khắc đỉnh điểm (0–2 mỗi câu chuyện), `caption` ngắn tuỳ chọn.
- `blur`: làm mờ **mọi mặt người và biển số** nhìn rõ (`box`, `box_end` nếu vật di chuyển).

## 8. Giọng đọc
Khi TASK.md nói bạn tự chọn: ghi `voice` bằng các từ OmniVoice hiểu, mỗi nhóm chọn tối đa một từ:
- giới tính: male, female
- tuổi: child, teenager, young adult, middle-aged, elderly
- cao độ: very low pitch, low pitch, moderate pitch, high pitch, very high pitch
- kiểu: whisper (hiếm khi dùng)
- chỉ tiếng Anh: american accent, british accent, ...
Kênh giao thông phân tích thường hợp `male, middle-aged, low pitch` (chắc, đáng tin) hoặc
`female, young adult, moderate pitch` (nhẹ nhàng, hài hước). Ghi lý do ngắn trong `voice_reason`.

## 9. Tốc độ đọc và thời lượng
- Mỗi `narration` có thời gian đọc = độ dài `t` (cảnh chiếu chậm: chia cho `speed`). Code kiểm tra tốc độ đọc
  không vượt mức tối đa trong TASK.md. Câu dài thì tách làm hai hoặc kéo dài `t`.
- Lời dẫn không chồng nhau, và không chồng lên `talk`.
- Câu dẫn đọc xong rồi mới hết cảnh: không để một câu vắt qua hai cảnh.

## 10. Nhạc nền
Mỗi câu chuyện chọn một bài (`music`) trong thư viện nhạc của kênh, hợp không khí: căng thẳng / hồi hộp cho va chạm,
cãi nhau; tò mò cho tình huống khó hiểu; vui nhộn cho chuyện hài; nhẹ nhàng cho chuyện tử tế. Nhạc chỉ làm nền,
code tự để nhỏ và hạ thêm khi có lời đọc. Câu chuyện liền nhau cùng không khí thì giữ cùng bài.

## 11. Biến thành video mới, phân tích nhiều hơn
Video làm ra phải là **video mới**, không phải clip gốc chèn thêm chữ:
- **Dài hơn clip gốc** nhờ phân tích: cứ 10–12 giây phát thì dừng hình ít nhất một lần, mỗi lần 2–6 giây; tua lại
  và chiếu chậm khoảnh khắc chính; zoom soi chi tiết. Clip gốc 65 giây thường ra video 90–120 giây.
- **Lời dẫn gần như liên tục:** kể ai làm gì, chỉ chi tiết khó thấy, vì sao nguy hiểm, ai sai và sai luật gì, nên làm
  gì để tránh. Chỉ im khi người trong clip nói (dựng thành `talk`) hoặc để tiếng va chạm vang lên.
- Đoạn chết (xe chạy không có gì xảy ra) thì cắt bớt, nhưng đổi lại phân tích kỹ những khoảnh khắc đáng nói.
- **Làm mờ mọi chữ có sẵn trong clip gốc** (`cover`): phụ đề, tiêu đề, tên kênh, logo, watermark, giờ / tốc độ
  camera. Chữ trên hình chỉ còn chữ của ta.
- Clip gốc có giọng dẫn / nhạc của kênh khác thì `source_audio: "mute"`, chỉ còn giọng ta, nhạc ta.
