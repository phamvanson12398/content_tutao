# STYLE.md: phong cách video ShortsForge

File này mô tả **chính xác** kiểu video cần dựng. Nó được rút ra từ một video mẫu
dạng tổng hợp camera hành trình (2 phút 30, 4 câu chuyện). Làm đúng từng mục.
Ngôn ngữ của mọi chữ hiện trên hình và mọi lời đọc được ghi trong `TASK.md`
và `lang.yaml`, **không phải** ngôn ngữ của file này.

---

## 1. Phân tích từng clip trước khi dựng

Với mỗi clip trong `input/`, xem hết clip (cả hình lẫn tiếng) và xác định:

1. **Chuyện gì xảy ra**: ai làm gì, ai đúng ai sai, kết quả ra sao.
2. **Chi tiết người xem dễ bỏ lỡ**: dây câu gần như vô hình, đèn tín hiệu, xe lấn làn từ xa...
3. **Mood**, để chọn emoji cho tiêu đề:
   - `drama` 🚗: tình huống khó tin, tranh cãi, va chạm
   - `funny` 🤣: hài, trêu chọc
   - `action` 😱: rượt đuổi, sốc, nguy hiểm
   - `lesson` ⚠️: lái xe ẩu và bị xử lý, có bài học
4. **Khoảnh khắc đỉnh điểm** (giây chính xác): để khoanh, zoom, phát lại chậm.
5. **Đoạn chết**: xe chạy mà không có gì xảy ra, người đứng im, đoạn lặp.
6. **Ai đang nói**, để chọn kiểu phụ đề (mục 5).
7. **Mặt người và biển số xe** cần làm mờ.

Nếu clip nói tiếng khác với ngôn ngữ video, hãy hiểu nội dung rồi **viết lại tự nhiên** bằng ngôn
ngữ video. Không dịch máy từng chữ.

## 2. Thời lượng

- Nếu `TASK.md` ghi **thời lượng tối đa** thì không được vượt.
- Nếu ghi **Tự động**, tự quyết theo các luật sau:
  - **Giữ trọn mạch mỗi câu chuyện**: bối cảnh → sự cố → phản ứng → kết quả. Không cắt mất đoạn kết.
  - **Chỉ cắt đoạn chết.** Trong một câu chuyện, cho clip chạy liền, ít cắt.
  - Độ dài tham khảo từ video mẫu:
    chuyện có đối thoại 60–70 giây, clip hài một khoảnh khắc 10–15 giây,
    rượt đuổi 20–25 giây, chuyện có bài học 30–40 giây.
  - Một clip thì tổng 30–90 giây. Nhiều clip thì tổng thường 1–3 phút.
  - **Không bao giờ vượt 180 giây.** Nếu bị vượt thì bỏ bớt clip yếu nhất, không cắt vụn các clip.
- Ghi lý do chọn thời lượng vào `edit_notes.json` → `duration_reason`, viết bằng **tiếng Việt**.

## 3. Thứ tự và nhịp

- Có nhiều clip: chuyện **mạnh nhất mở đầu**, chuyện **hài ngắn xen giữa** để đổi nhịp,
  chuyện **có bài học để cuối**.
- Giữa các câu chuyện: **cắt thẳng**, không dùng fade hay hiệu ứng chuyển cảnh.
- Tiêu đề đổi **đúng khung hình** chuyển sang câu chuyện mới.
- Mỗi câu chuyện có **một lần phát lại** khoảnh khắc đỉnh điểm, dài 2–4 giây, tốc độ 0,6×, ngay sau khi nó xảy ra.

## 4. Khuôn hình 9:16 (1080×1920, 30 fps), đo từ video mẫu

```
nền trắng #FFFFFF toàn khung
video_w  = 1080 (phủ kín chiều ngang)
video_h  = 1080 / tỉ_lệ_sau_cắt
video_h  = min(video_h, 1200)          # chừa chỗ cho tiêu đề
video_y  = 960 - video_h / 2           # TÂM VIDEO = GIỮA MÀN HÌNH (y = 960)
title_bottom = video_y - 30            # tiêu đề bám sát phía trên video
```

- Clip ngang 16:9 (camera hành trình): **cắt bớt hai bên còn khoảng 4:3** (giữ phần giữa,
  nơi có hành động) → video 1080×810, nằm ở y 555 → 1365.
- Clip gần vuông: giữ nguyên tỉ lệ, ví dụ 1:1 → 1080×1080.
- Clip dọc: cắt về 1080×1200 (tối đa), giữ phần có hành động.
- Phần trắng **phía dưới** để trống, không đặt chữ, vì TikTok/Shorts đặt caption và nút ở đó.
- Vị trí tiêu đề **đổi theo chiều cao video của từng câu chuyện**: luôn bám ngay phía trên video.

## 5. Chữ

Font nằm trong thư mục `fonts/` của job. Tên font cho ngôn ngữ đang làm ghi trong `TASK.md`.
Bắt buộc dùng đúng font đó, nếu không chữ sẽ hiện thành ô vuông. Khuyên dùng file ASS
(`PlayResX: 1080`, `PlayResY: 1920`) và FFmpeg `ass=...:fontsdir=fonts`.

### 5.1 Tiêu đề (2 dòng, căn giữa, cố định suốt một câu chuyện)
- **Dòng 1**: emoji + câu, màu **đỏ #E3141B**, viền tối #5A0A0A 4 px, không bóng. Cỡ 92–100 px.
- **Dòng 2**: màu **vàng #FFE100**, **viền đen 7 px**, **bóng đổ đen lệch 4 px xuống dưới**. Cỡ 92–100 px.
- Mỗi dòng tối đa khoảng 12–14 ký tự Latin hoặc 9–10 ký tự Hàn/Nhật/Trung. Dài hơn thì giảm cỡ chữ, không xuống dòng thứ ba.
- Nội dung: **gây tò mò, bỏ lửng**. Dòng 1 nêu bối cảnh, dòng 2 là cú móc. Mẫu (tiếng Hàn):
  - 🚗 눈앞에서 벌어진 / 믿을 수 없는 순간 ("khoảnh khắc khó tin ngay trước mắt")
  - 🤣 달리기 전에 내민 / 종이 한 장의 정체! ("danh tính tờ giấy giơ ra trước khi đua!")
  - 😱 끝까지 도망가려 / 했지만 결국… ("cố chạy trốn đến cùng nhưng cuối cùng…")
  - ⚠️ 남을 배려하지 / 않은 운전의 최후 ("cái kết của kiểu lái xe không nghĩ cho người khác")
- Emoji vẽ bằng font emoji màu của hệ điều hành nếu được. Nếu không thì chèn ảnh PNG emoji.

### 5.2 Năm kiểu phụ đề (đều nằm BÊN TRONG khung video)
| Kiểu | Khi nào | Cách vẽ |
|---|---|---|
| **Dẫn chuyện** | lời kể, bối cảnh. **Trùng với lời đọc** | chữ trắng 40–44 px, nền đen 60% (BorderStyle 3), sát đáy khung video |
| **Thoại cảm xúc** | lời nhân vật: xin lỗi, hoảng hốt | chữ vàng #FFE100, viền đen 5 px, nghiêng nhẹ (`\fax-0.1`), hiện kiểu nảy (`\t` phóng 110%→100%), góc trái dưới khung video |
| **Bong bóng thoại** | đối thoại khi không nghe rõ | hộp đen bo góc, chữ trắng 38 px, đuôi chỉ vào người nói (vẽ bằng `\p1`) |
| **Nhãn người nói** | kể lại lời một người cụ thể | tên màu vàng trên nền đen (dòng nhỏ 30 px), lời thoại trắng trên nền đen ngay dưới |
| **Từ khoá tô màu** | cảnh hành động, người xem đọc lướt | một từ đổi màu: cam #FF8A00 (hành động), đỏ #FF2D55 (vi phạm), vàng #FFE100 (đồ vật), xanh #2F9BFF (kết quả) |

Thêm hai loại chữ phụ:
- **Câu châm biếm** trong ngoặc, ví dụ `(bắt tui đi nè~)`: chữ trắng hoặc vàng 30–34 px, viền đen, đặt cạnh nhân vật. **Không đọc.**
- **Chữ tượng thanh**, ví dụ `빠~앙` / `BÍP~`: chữ trắng 130–150 px, viền đen 8 px, giữa khung video, phóng to 130% rồi thu về 100% trong 0,25 giây. **Không đọc.**

Phụ đề tối đa 2 dòng. Số ký tự mỗi dòng không vượt `sub_max_chars` trong `lang.yaml`. Ngắt dòng theo `line_break`.

## 6. Hiệu ứng nhấn mạnh
- **Vòng tròn đỏ** #E3141B nét 6 px (liền hoặc đứt): khoanh vật nhỏ khó thấy, hiện 1–2 giây.
- **Mũi tên đỏ**: chỉ hướng xe tạt đầu hoặc lấn làn.
- **Zoom**: crop vùng chi tiết rồi phóng lên khung video. Chuyển vào và ra mượt trong 0,3 giây.
- **Phát lại chậm**: xem mục 3.
- **Icon hình bóng** (ví dụ cảnh sát): dùng khi kể lại lời một người không có mặt. Icon phóng ra rồi thu về góc trái, chữ hiện từng chữ một.
- Tối đa **một** hiệu ứng nhấn mạnh tại một thời điểm.

## 7. Làm mờ (bắt buộc)
- Làm mờ **mọi khuôn mặt người** và **mọi biển số xe** nhìn rõ được, bám theo từng khung hình
  (ví dụ OpenCV + bộ phát hiện mặt và biển số, gaussian blur mạnh).
- Làm mờ chữ, logo và watermark của kênh khác có trong clip gốc.
- Không làm mờ tiêu đề, phụ đề hay hiệu ứng của mình.

## 8. Lời đọc (`out/voice_script.json`)
- Lời đọc là **giọng dẫn chuyện**. Mỗi câu có ô thời gian `t: [bắt đầu, kết thúc]` tính theo
  **video đã dựng** (không phải clip gốc).
- **Văn bản lời đọc = văn bản phụ đề dẫn chuyện** tại cùng thời điểm, để người xem đọc theo.
- Câu đầu tiên bắt đầu trong 0,5 giây đầu (giữ người xem ngay).
- **Không đọc đè** lên đoạn tiếng gốc quan trọng (người nói, tiếng va chạm). Chừa khoảng lặng
  ở khoảnh khắc đỉnh điểm.
- Các câu không chồng lên nhau, xếp theo thời gian, `id` tăng dần từ 1.
- **Tốc độ**: số đơn vị đọc chia cho độ dài ô ≤ `max_rate` trong `lang.yaml`
  (ví dụ tiếng Việt 4,5 âm tiết/giây). Ô càng dài thì câu càng có thể dài. Không nhồi chữ.
- Thoại cảm xúc, bong bóng thoại, câu châm biếm, chữ tượng thanh: nếu ghi vào file thì để
  `"voice": false` (chỉ hiện chữ, không đọc).
- **Chọn giọng dẫn chuyện** (khi `TASK.md` yêu cầu): ghi `"voice_design"` và `"voice_design_reason"`
  vào `voice_script.json`. Chọn theo **không khí chung** của video và người xem mục tiêu, giống người
  dẫn của kênh tổng hợp camera hành trình:
  - Kịch tính, tai nạn, cảnh báo: giọng trầm, chững chạc (ví dụ `male, middle-aged, low pitch`).
  - Hài hước, nhẹ nhàng, nhiều tình huống vui: giọng trẻ, sáng (ví dụ `female, young adult, moderate pitch`).
  - Cảm động, bài học: giọng ấm, chậm (ví dụ `male, elderly, low pitch` hoặc `female, middle-aged, low pitch`).
  Chỉ dùng các từ sau, cách nhau bằng dấu phẩy, mỗi nhóm tối đa một từ:
  giới tính `male`, `female`; tuổi `child`, `teenager`, `young adult`, `middle-aged`, `elderly`;
  cao độ `very low pitch`, `low pitch`, `moderate pitch`, `high pitch`, `very high pitch`;
  kiểu `whisper` (hầu như không dùng); giọng vùng (chỉ khi video tiếng Anh) `american accent`,
  `british accent`, `australian accent`, `canadian accent`, `indian accent`.
  Không viết từ nào khác (không "ấm", "hào hứng"...). Nên có đủ giới tính, tuổi, cao độ.
- **Không** tự thêm nhạc nền hay lời đọc vào `video_novoice.mp4`. Giữ nguyên tiếng gốc của clip,
  kể cả đoạn phát lại chậm (âm thanh đoạn đó có thể tắt).

## 9. Xuất file
- `out/video_novoice.mp4`: H.264 (`libx264 -crf 18 -preset medium -pix_fmt yuv420p`), 1080×1920, 30 fps,
  âm thanh AAC 48 kHz stereo (tiếng gốc; clip không có tiếng thì để track im lặng).
- `out/voice_script.json`, `out/edit_notes.json`: đúng schema trong `schemas/`.
- Mọi file tạm, script phụ để trong `work/`.
