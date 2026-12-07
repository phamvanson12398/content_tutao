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

## 1b. Cách phân tích của video mẫu (làm theo đúng trình tự này)
Đo trên video mẫu (câu chuyện dây câu, giây 11–51), người dẫn **dắt mắt người xem** qua 6 nhịp:

| Nhịp | Hình | Lời dẫn (mẫu tiếng Hàn → ý) |
|---|---|---|
| 1. Hỏi người xem | **Dừng hình** đúng lúc sự cố sắp xảy ra, chưa khoanh gì | "여러분 혹시 보셨나요?" → *Các bạn có thấy gì không?* |
| 2. Hé lộ hậu quả | Cho chạy tiếp 1–2 giây tới lúc có chuyện (xe dừng, va chạm) | (im lặng hoặc chữ tượng thanh) |
| 3. Tua lại và chỉ ra | **Tua lại** vài giây, **dừng hình**, **khoanh đỏ** (có thể 2 vòng cùng lúc) vật khó thấy | "Ngay lúc xe định đi qua thì dây câu đã được quăng ra…" |
| 4. Hậu quả và cân nhắc lỗi | Vẫn đứng hình hoặc chạy chậm | "Không biết nên cứ thế chạy qua và gây tai nạn" + "Cái này chắc chắn là khó thấy…" |
| 5. Soi chi tiết | **Zoom** vào chi tiết + **khoanh nét đứt** ngay trong lúc zoom | "여기 보시면 … 보이시죠" → *Các bạn nhìn đây, thấy … đúng không?* |
| 6. Chỉ điểm | **Mũi tên** ngắn chỉ vào vật hoặc điểm đích (chỗ xe định rẽ vào, chỗ va chạm) | "그러니까 … 여기로…" → *Tức là … chỗ này đây* |

Sau đó mới tới phần đối thoại (thoại cảm xúc, bong bóng, ô chat, **cảnh tái hiện cuộc nói chuyện** ở mục 5.4) và kết luận / bài học.
Ở câu chuyện hành động (xe tạt đầu): **mũi tên** chỉ vào chiếc xe sai ngay khi nó bắt đầu lấn, **zoom + khoanh** chiếc xe
đó, thêm **lời tưởng tượng** cạnh xe (`aside`: "Xe gì thế này?", cảnh sát: "Dừng lại~").

Giọng phân tích: **nói chuyện trực tiếp với người xem** (các bạn, nhìn đây, thấy không), giải thích
**nguyên nhân → hậu quả → ai sai, công bằng với cả hai bên**, không mỉa mai nạn nhân.

**Tua lại** = thêm một segment mới cùng clip, bắt đầu lùi lại vài giây, **giữ nguyên tiêu đề** (code tính
các segment liền nhau cùng tiêu đề là một câu chuyện).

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
- Clip dọc: cắt về 1080×1200 (tối đa), giữ phần có hành động (`crop_y` 0–1 chọn tâm vùng cắt theo chiều dọc,
  mặc định 0.5).
- Phần trắng **phía dưới** để trống, không đặt chữ, vì TikTok/Shorts đặt caption và nút ở đó.
- Vị trí tiêu đề **đổi theo chiều cao video của từng câu chuyện**: luôn bám ngay phía trên video.

## 5. Chữ

ShortsForge tự vẽ mọi chữ bằng đúng font của ngôn ngữ. Bạn chỉ cần viết nội dung và chọn loại item
trong `out/edit_plan.json` (tên loại ghi trong ngoặc ở từng mục dưới đây).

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
| **Dẫn chuyện** (`narration`) | lời kể, bối cảnh. **Trùng với lời đọc** | chữ trắng 40–44 px, nền đen 60% (BorderStyle 3), sát đáy khung video |
| **Thoại cảm xúc** (`shout`) | lời nhân vật: xin lỗi, hoảng hốt | chữ vàng #FFE100, viền đen 5 px, nghiêng nhẹ (`\fax-0.1`), hiện kiểu nảy (`\t` phóng 110%→100%), góc trái dưới khung video |
| **Bong bóng thoại** (`bubble`, `at` = vị trí người nói) | đối thoại khi không nghe rõ | hộp đen bo góc, chữ trắng 38 px, đuôi chỉ vào người nói (vẽ bằng `\p1`) |
| **Nhãn người nói** (`speaker`) | kể lại lời một người cụ thể | tên màu vàng trên nền đen (dòng nhỏ 30 px), lời thoại trắng trên nền đen ngay dưới |
| **Từ khoá tô màu** (`narration` + `highlight`) | cảnh hành động, người xem đọc lướt | một từ đổi màu: cam #FF8A00 (hành động), đỏ #FF2D55 (vi phạm), vàng #FFE100 (đồ vật), xanh #2F9BFF (kết quả) |

Thêm hai loại chữ phụ:
- **Câu châm biếm** (`aside`) trong ngoặc, ví dụ `(bắt tui đi nè~)`: chữ trắng hoặc vàng 30–34 px, viền đen, đặt cạnh nhân vật. **Không đọc.**
- **Chữ tượng thanh** (`sfx`), ví dụ `빠~앙` / `BÍP~`: chữ trắng 130–150 px, viền đen 8 px, giữa khung video, phóng to 130% rồi thu về 100% trong 0,25 giây. **Không đọc.**

Phụ đề tối đa 2 dòng. Số ký tự mỗi dòng không vượt `sub_max_chars` trong `lang.yaml`. Ngắt dòng theo `line_break`.

### 5.3 Ô chat (`chat`)
Ô chat kiểu tin nhắn điện thoại (tin bên trái nền xám, bên phải nền xanh, hiện dần từng tin) đặt trong
khung video. Dùng để **kể lại cuộc nói chuyện** hoặc **dựng lời thoại / suy nghĩ hài hước** của người trong clip,
giống các kênh tổng hợp camera hành trình:
- 2–5 tin, mỗi tin ngắn (dưới 40 ký tự Latin hoặc 20 ký tự Hàn/Nhật/Trung), giọng nói đời thường.
- `side: left` = người trong clip (tài xế khác, người đi đường), `side: right` = chủ xe quay camera.
  Có thể ghi `name` cho người nói; `title` là tên cuộc trò chuyện (tuỳ chọn).
- **Mỗi tin hiện đúng lúc người trong clip nói câu đó**: ghi `at` (giây trong clip gốc; trong dừng hình là giây
  kể từ lúc dừng) cho từng tin. Nghe tiếng gốc, đối chiếu `work/transcripts/<tên clip>.txt` (lời thoại kèm mốc
  giây do máy nghe, nếu có). `at` tăng dần.
- `t` của ô chat bắt đầu đúng lúc tin đầu (≤ 0,6 giây trước) và kết thúc 1,5–3 giây sau tin cuối.
- Trong lúc ô chat hiện, người trong clip đang nói nên **lời dẫn có đọc phải im** (code kiểm tra). Muốn có chữ
  dẫn cùng lúc thì đặt `"voice": false`.
- Nếu trong clip không có lời thoại nghe được (chỉ dựng suy nghĩ), đặt ô chat vào khoảng lặng giữa hai câu dẫn,
  mỗi tin cách nhau 1,5–2,5 giây.
- `pos: top` (mặc định) hoặc `bottom`. Chọn chỗ không che hành động chính.
- Nội dung phải khớp chuyện thật trong clip (nghe tiếng gốc). Không bịa tình tiết sai sự thật về người thật.

### 5.4 Cảnh tái hiện cuộc nói chuyện (`blur` cả khung + `bubble` + `offscreen`)
Video mẫu (giây 52–70, chuyện dây câu) kể lại cuộc nói chuyện sau sự cố như một cảnh phim:
1. **Nền mờ cả khung**: item `blur` **không có `box`** trong suốt cảnh (code tự làm mờ dần vào / ra). Hình vẫn
   chạy (người đứng nói chuyện), chỉ mờ để chữ nổi lên và giấu mặt.
2. **Người trong hình nói**: `bubble` đen có đuôi chỉ vào người nói (`at` = điểm trên đầu / vai người đó),
   mỗi câu một `bubble` ~2–3 giây, nối nhau theo đúng thứ tự trong tiếng gốc.
   Ví dụ: "Cần câu đổ xuống làm xước xe…" → "Cái này chắc phải đền…" → "Mình trao đổi số điện thoại nhé".
3. **Người không có trong hình nói** (cảnh sát qua điện thoại, chủ xe ở xa…): item `offscreen`, `who` = hình bóng
   (danh sách trong TASK.md). Hình bóng đen hiện **to giữa khung** khoảng 1–2 giây (lúc người đó xuất hiện), rồi
   thu về góc trái dưới; từng câu (`lines`, mỗi câu có `at`) hiện chữ trắng viền đen bên cạnh.
   Ví dụ cảnh sát: "Cảnh sát chỉ xử lý va chạm xe với xe," → "hoặc có người bị thương," → "còn vụ này thì kiện
   dân sự nhé".
4. Có thể quay lại `bubble` cho câu đáp của người trong hình ("Anh định kiện dân sự à?").
- Lời thoại đã hiện bằng chữ thì **lời dẫn im** (không đặt `narration` có đọc trùng lúc).
- Viết lại lời thoại tự nhiên bằng ngôn ngữ video, đúng nội dung tiếng gốc, ngắn (dưới 40 ký tự Latin mỗi câu).

## 6. Phân tích và hiệu ứng nhấn mạnh
Đây là phần làm nên chất "phân tích" của video mẫu: chỉ cho người xem **thấy điều họ dễ bỏ lỡ** và
**ai sai ở đâu**. Mỗi câu chuyện thường có 2–4 lần nhấn mạnh, đi kèm một câu `narration` giải thích.
- **Vòng tròn đỏ** (`circle`, `at` = tâm, `r` = bán kính theo tỉ lệ chiều ngang, `dashed` tuỳ chọn):
  khoanh vật nhỏ khó thấy (dây câu, đèn tín hiệu, biển báo, xe ở xa), hiện 1,5–3 giây. Vòng tự vẽ dần trong 0,3 giây.
- **Mũi tên đỏ** (`arrow`, `to` = điểm trên **vật**): mũi tên chỉ dùng để **chỉ vào một vật** (chiếc xe sai,
  người, biển báo, đèn, ổ gà). Code vẽ mũi tên ngắn, đầu mũi dừng ngay trước vật và nhấp nhô nhẹ. `from` (tuỳ chọn)
  chỉ để chọn mũi tên đến từ phía nào; `r` (tuỳ chọn) = bán kính vòng tròn đang khoanh vật đó để mũi tên dừng
  ngoài vòng. `to` phải nằm **đúng trên vật** ở giây đó (xem ảnh lưới), hoặc đúng **điểm đích** (chỗ xe định
  rẽ vào, chỗ va chạm), không chỉ vào mặt đường trống vô nghĩa.
  **Không kẻ đường đi / đường thẳng** lên hình: ShortsForge không có loại vẽ đường. Muốn nói xe đi đâu thì
  mũi tên chỉ vào điểm đích và lời dẫn giải thích.
- **Zoom** (`zoom`, `box` = vùng chi tiết): phóng vùng đó lên khung video, chuyển vào và ra mượt 0,3 giây, dài 2–4 giây.
- Được **kết hợp**: zoom rồi khoanh ngay trong lúc zoom; 2 vòng tròn cùng lúc cho 2 vật liên quan;
  mũi tên + vòng tròn. Toạ độ vẫn ghi theo khung gốc, code tự đổi khi đang zoom.
- Toạ độ đọc trên ảnh lưới `work/frames/...` **tại đúng giây đó**. Vật di chuyển thì chọn lúc nó đứng yên
  hoặc dùng vòng tròn lớn hơn.
- **Phát lại chậm**: xem mục 3.
- **Icon hình bóng** (ví dụ cảnh sát): dùng khi kể lại lời một người không có mặt. Icon phóng ra rồi thu về góc trái, chữ hiện từng chữ một.
- Không chồng hai lần `zoom`. Không bày quá 3 hình nhấn mạnh cùng lúc.

## 6a. Dừng hình để phân tích (`freezes`) — đặc trưng của video mẫu
Ở khoảnh khắc quan trọng, **hình đứng lại** (đứng khung), người dẫn giải thích, các vòng tròn / mũi tên /
zoom lần lượt hiện trên hình đứng yên, rồi video **chạy tiếp từ đúng chỗ đã dừng**.
- Dừng khi: ngay **trước** cú va chạm (chỉ cho người xem thấy nguy hiểm sắp tới), lúc có chi tiết khó thấy
  (dây câu, đèn đỏ, xe lấn làn), hoặc lúc cần chỉ rõ **ai sai**.
- Mỗi câu chuyện từ 8 giây có **ít nhất 1 lần dừng**, thường 1–3 lần, mỗi lần 2–5 giây.
- Khai báo trong câu chuyện: `"freezes": [{"at": 12.3, "dur": 4.0}]` (`at` = giây trong clip gốc).
- Item hiện trong lần dừng thứ k ghi `"freeze": k`, và `t` của nó tính **bằng giây kể từ lúc dừng**
  (0 → `dur`). Ví dụ trong 4 giây dừng: `narration` [0.2, 3.8] giải thích, `circle` [0.3, 2.0],
  rồi `arrow` [2.0, 3.8], có thể thêm `meme` hoặc `aside`.
- Mỗi lần dừng **bắt buộc** có ≥ 1 `circle`/`arrow`/`zoom` và 1 `narration` giải thích.
- Tọa độ lấy trên ảnh lưới **đúng giây `at`**. Tiếng gốc tự tắt lúc dừng; lời đọc nói trong lúc đó.
- Lời dẫn thường (không có `freeze`) không được kéo qua điểm dừng: kết thúc câu trước `at`.

## 6b. Meme (`meme`)
Sticker meme động tạo nhịp vui và cảm xúc, như video mẫu dùng icon phản ứng:
- 1–3 meme mỗi câu chuyện, ở **khoảnh khắc phản ứng**: ngay sau cú sốc, lúc tài xế làm trò ngớ ngẩn, lúc bị phạt.
- Chọn `sticker` hợp cảm xúc trong danh sách ở `TASK.md` (ưu tiên meme riêng của kênh nếu hợp).
- `caption` (tuỳ chọn): 1–3 từ kiểu meme ("Ủa?", "Toang", "헐", "WHAT"). Viết bằng ngôn ngữ video.
- `place` = vị trí trong **khung video đã dựng** (0–1), mặc định góc phải trên [0.8, 0.25];
  `size` 0.2–0.35. Không che vật đang được khoanh hoặc phụ đề.
- Mỗi meme hiện 1,5–3 giây. Chuyện nghiêm trọng (có người bị thương) thì dùng meme nhẹ nhàng
  (`eyes`, `warning`, `thinking`) hoặc không cười cợt nạn nhân.

## 7. Làm mờ (bắt buộc)
- Làm mờ **mọi khuôn mặt người** và **mọi biển số xe** nhìn rõ được bằng item `blur`
  (`box` lúc đầu, `box_end` lúc cuối nếu vật di chuyển; vùng được nội suy theo thời gian).
  Vật đổi hướng thì chia thành nhiều item `blur` ngắn. Để `box` rộng hơn vật một chút.
- Làm mờ chữ, logo và watermark của kênh khác có trong clip gốc.
- Không làm mờ tiêu đề, phụ đề hay hiệu ứng của mình.

## 8. Lời đọc (các dòng `narration`)
- Lời đọc là **giọng dẫn chuyện**, lấy từ các dòng `narration`. Mỗi dòng có `t: [bắt đầu, kết thúc]`
  tính bằng **giây trong clip gốc**; ShortsForge tự đổi sang thời gian trên video đã dựng.
- **Văn bản lời đọc = văn bản phụ đề dẫn chuyện** tại cùng thời điểm, để người xem đọc theo.
- Câu đầu tiên bắt đầu trong 0,5 giây đầu (giữ người xem ngay).
- **Không đọc đè** lên đoạn tiếng gốc quan trọng (người nói, tiếng va chạm). Chừa khoảng lặng
  ở khoảnh khắc đỉnh điểm.
- Các câu `narration` không chồng lên nhau. Không đặt `narration` trong đoạn phát lại chậm.
- **Tốc độ**: số đơn vị đọc chia cho độ dài ô ≤ `max_rate` trong `lang.yaml`
  (ví dụ tiếng Việt 4,5 âm tiết/giây). Ô càng dài thì câu càng có thể dài. Không nhồi chữ.
- Thoại cảm xúc, bong bóng, ô chat, câu châm biếm, chữ tượng thanh **không được đọc** (dùng đúng loại item).
  `narration` chỉ muốn hiện chữ thì đặt `"voice": false`.
- **Chọn giọng dẫn chuyện** (khi `TASK.md` yêu cầu): ghi `"voice_design"` và `"voice_design_reason"`
  vào `edit_plan.json`. Chọn theo **không khí chung** của video và người xem mục tiêu, giống người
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
- Tiếng gốc được giữ nguyên; đoạn phát lại chậm tự tắt tiếng. Nhạc nền và lời đọc do ShortsForge ghép.

## 9. Kết quả
- Chỉ cần `out/edit_plan.json` đúng `schemas/edit_plan.schema.json`. ShortsForge tự dựng
  `out/video_novoice.mp4` (1080×1920, 30 fps), tự tạo `voice_script.json` và `edit_notes.json`.
- Mọi file tạm, script phụ để trong `work/`.
