# ShortsForge

Thả clip camera hành trình vào, nhận về **video Shorts dọc có phân tích tình huống và giọng đọc**, theo
phong cách video tổng hợp giao thông mẫu (kênh Hàn):

- Video nằm giữa màn hình, tiêu đề 2 dòng đỏ / vàng phía trên, phụ đề lời dẫn trong khung video.
- **Phân tích như video mẫu:** dừng hình hỏi người xem, tua lại, khoanh đỏ vật khó thấy, mũi tên chỉ vào vật,
  zoom soi chi tiết, chiếu chậm, giải thích ai sai.
- **Giọng đọc** (OmniVoice, chạy trên card NVIDIA của bạn). Giọng do AI chọn theo nội dung, hoặc bạn chọn.
- **Cảnh hội thoại:** nền mờ, bong bóng đen chỉ vào người đang nói, **hình bóng người** (cảnh sát, đàn ông,
  phụ nữ) cho người không có trong hình, như cảnh gọi cảnh sát trong video mẫu.
- Meme, chữ tượng thanh, làm mờ mặt người và biển số.
- **Thành video mới:** làm mờ mọi chữ có sẵn trong clip gốc (phụ đề, logo, watermark, giờ camera), tắt giọng /
  nhạc của kênh khác, phân tích dày (dừng hình mỗi 10–12 giây, tua chậm, lời dẫn gần như liên tục) nên video
  làm ra thường dài hơn clip gốc.
- **Nhạc nền** hợp không khí từng câu chuyện, để nhỏ dưới lời đọc.

## Cách hoạt động

```
1 Chuẩn bị clip (ảnh lưới từng giây, nghe lời thoại bằng Whisper)
→ 2 agy xem clip, phân tích, viết plan.json
→ 3 code kiểm tra plan.json (sai thì gửi agy sửa)
→ 4 OmniVoice đọc lời dẫn
→ 5 code dựng hình + ghép tiếng → out/final.mp4
```

- **agy** (Antigravity CLI) chỉ làm phần cần "mắt": xem clip và viết `plan.json`. Luật nằm ở `STYLE.md`
  (cách phân tích của video mẫu) và `TASK.md` của mỗi job.
- **Code Python** tự dựng mọi thứ theo `plan.json` và kiểm tra kế hoạch: có dừng hình, có khoanh / mũi tên /
  zoom, có cảnh hội thoại, lời dẫn không đọc quá nhanh, không đè lên lời người trong clip… Thiếu thì agy phải làm lại.

## Chạy trên Windows (card NVIDIA): chỉ cần một file

Bấm đúp **`ShortsForge.bat`**. Lần đầu nó tự cài mọi thứ (10–20 phút) rồi mở giao diện. Các lần sau mở thẳng.

| Bước | Việc file .bat làm |
|---|---|
| 1 | Cài **Python 3.11** bằng winget nếu chưa có |
| 2 | Cài **ffmpeg** bằng winget nếu chưa có |
| 3 | Cài **agy** (Antigravity CLI) |
| 4 | Mở cửa sổ **đăng nhập agy** (chỉ lần đầu): đăng nhập Google, đóng cửa sổ đó, bấm phím bất kỳ |
| 5 | Tạo `.venv`, cài **PyTorch bản CUDA hợp với card** (GTX 10xx như 1080 Ti dùng CUDA 12.6), OmniVoice, Gradio |
| 6 | Tải font |
| 7 | Mở giao diện tại `http://127.0.0.1:6868` |

Cần Windows 10/11 có **winget**, mạng internet và driver NVIDIA mới. Bước nào báo **[LOI]** thì làm theo dòng
hướng dẫn rồi bấm đúp lại file .bat. Muốn đăng nhập agy lại thì xoá file `.agy_login_ok`.

### Chỉ mở server (sau khi đã cài)

Bấm đúp **`ChayServer.bat`**: không kiểm tra cài đặt nên mở nhanh. Server lỗi thì tự chạy lại sau 5 giây.
Sửa phần đầu file để đổi cổng (`SHORTSFORGE_PORT`), tắt tự mở trình duyệt, hoặc đặt `LAN=1` để máy khác /
điện thoại cùng mạng wifi mở được giao diện tại `http://<IP máy này>:6868` (IP hiện trong cửa sổ).

## Dùng

1. Kéo thả một hoặc nhiều clip. Nhiều clip thì tool dựng từng clip rồi nối theo đúng thứ tự trong ô tải lên
   (clip 1 → clip 2 → ...), không bỏ clip nào.
2. Chọn **ngôn ngữ video** (Việt, Hàn, Anh, Nhật, Trung).
3. Chọn **giọng đọc**: *Tự động* (agy chọn theo nội dung), giọng Nam / Nữ có sẵn, hoặc gõ mô tả giọng, ví dụ
   `male, young adult, moderate pitch`.
4. Chọn **thời lượng**: *Tự động* (agy giữ trọn mạch chuyện, cắt đoạn chết) hoặc tối đa 1 / 2 / 3 phút.
5. Bấm **Tạo video**. Thanh trạng thái quay vòng và nhật ký hiện từng bước.

Kết quả trong `jobs/<thời gian>/out/`: `final.mp4`, `thumbnail.jpg`, `publish.txt` (tiêu đề, mô tả, hashtag).

**Góp ý để sửa tiếp:** xem video xong, gõ góp ý vào ô **Góp ý để sửa tiếp** rồi bấm **Sửa tiếp theo góp ý**,
ví dụ: *"giây 20 dừng lại phân tích kỹ hơn; vòng tròn ở giây 35 phải khoanh chiếc xe máy; phụ đề gốc ở góc trên
chưa mờ"*. agy sửa `plan.json` của chính video đó, code kiểm tra rồi dựng lại; câu đọc không đổi thì không đọc lại.
Góp ý bao nhiêu lần cũng được: các góp ý trước được gửi kèm để agy không làm hỏng lại. Bản trước mỗi lần sửa được
giữ ở `plan.v1.json`, `plan.v2.json`…; agy sửa hỏng thì tool tự trả lại bản trước. Dòng lệnh:
`python cli.py revise jobs/<job> "góp ý"`.

**Lịch sử:** tab **Lịch sử** liệt kê mọi video đã làm (mới nhất trước). Mỗi lần tạo mới, góp ý hay sửa tay là
một **phiên bản** riêng, lưu ở `jobs/<job>/history/01, 02, …` (video, `plan.json`, ảnh bìa, tiêu đề đăng) cùng nội
dung góp ý, nên xem lại và tải về được bất cứ lúc nào. Bấm **Mở để góp ý tiếp** để sửa tiếp video đó, hoặc
**Quay lại bản này** nếu bản cũ đẹp hơn: góp ý sau sẽ sửa từ bản đó. Muốn dọn bớt ổ đĩa thì xoá thư mục job
không cần trong `jobs/`.

**Sửa tay:** mở `jobs/<job>/plan.json`, sửa chữ, mốc giây hoặc toạ độ, lưu lại, rồi bấm **Dựng lại từ
plan.json** trong giao diện (hoặc `python cli.py rerender jobs/<job>`). Không gọi lại agy; câu đọc không đổi
thì không đọc lại. Xem nhanh một khung: `python cli.py still jobs/<job> 12.5`.

**Giọng đọc:** OmniVoice tạo giọng từ mô tả, không cần file mẫu. Lần đầu dùng một mô tả, tool đọc câu mẫu rồi
khoá giọng đó (`voices/designs/`), để mọi câu và mọi video sau cùng một người đọc.
Từ dùng được: male / female; child, teenager, young adult, middle-aged, elderly; very low pitch … very high
pitch; whisper; … accent (chỉ tiếng Anh).

**Nhạc nền:** chép các file nhạc (mp3, wav, m4a…) vào `assets/bgm/` và ghi mô tả không khí từng bài trong
`assets/bgm/bgm.yaml` (có sẵn ví dụ). agy chọn bài hợp từng câu chuyện (căng thẳng, tò mò, vui nhộn, nhẹ nhàng).
Nhạc luôn để nhỏ dưới lời đọc và tự hạ thêm khi có lời đọc; chỉnh độ to bằng `audio.music_db` và
`audio.music_duck_db` trong `settings.yaml` (số càng âm càng nhỏ). Thư mục trống thì video không có nhạc nền.
Chỉ dùng nhạc bạn có quyền dùng, ví dụ YouTube Audio Library.

**Hình bóng người riêng:** đặt PNG nền trong suốt vào `assets/silhouettes/<tên>.png` (ví dụ `police.png` để
thay hình cảnh sát có sẵn). **Meme riêng:** đặt ảnh / GIF vào `assets/memes/` và ghi mô tả trong
`assets/memes/memes.yaml`.

## Chỉnh phong cách

- **`STYLE.md`**: cách phân tích (6 nhịp của video mẫu), dừng hình, cảnh hội thoại, mũi tên, giọng đọc.
- **`languages/<code>.yaml`**: font, tốc độ đọc tối đa, giọng có sẵn.
- **`settings.yaml`**: đường dẫn agy, số lần sửa, giọng (OmniVoice), nghe lời thoại (Whisper), bộ nén video,
  mức hạ tiếng gốc khi có lời đọc, âm lượng −14 LUFS.

## Khi có lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| `agy chưa đăng nhập` | Xoá file `.agy_login_ok`, chạy lại `ShortsForge.bat` |
| agy chạy mãi không xong | Tăng `agy.run_timeout_sec` / `print_timeout`. Xem `jobs/<job>/logs/agy.log` |
| `agy chưa viết đúng kế hoạch sau khi sửa` | Lỗi cụ thể nằm trong thông báo và `jobs/<job>/FIX.md`. Tăng `agy.retries`, hoặc sửa tay `plan.json` rồi Dựng lại |
| Vòng tròn / mũi tên lệch chỗ | Sửa toạ độ trong `plan.json` rồi Dựng lại |
| Dựng hình chậm | Đặt `render.encoder: h264_nvenc` để nén bằng card NVIDIA |
| `PyTorch không thấy GPU` | Cập nhật driver NVIDIA, chạy lại `ShortsForge.bat` |
| Card GTX 10xx đọc chậm | Bình thường (card đời cũ chạy float32). Giảm `tts.num_step` xuống 16 |
| `No module named 'triton'` | Tool đã tắt kernel cần triton. Nếu vẫn lỗi, gửi `logs/errors.log` |
| `Mô tả giọng có từ không hỗ trợ` | Chỉ dùng các từ ở mục Giọng đọc phía trên |
| Chữ hiện ô vuông | Thiếu font: chạy lại `ShortsForge.bat` khi có mạng |

Lỗi chi tiết của giao diện nằm ở `logs/errors.log`; nhật ký từng job ở `jobs/<job>/logs/`.

## Test

```bash
.venv\Scripts\python -m pytest -q
```

Test dùng agy giả (`tests/fake_agy.py`) và giọng giả (`SHORTSFORGE_FAKE_TTS=1`), chạy được cả khi không có agy
và GPU: chạy trọn 5 bước, vòng gửi agy sửa, dựng lại chỉ đọc câu đã sửa, các luật kiểm tra kế hoạch.

## Lưu ý

- Kết quả của agy mỗi lần có thể khác nhau; code luôn kiểm tra `plan.json` và gửi lại agy khi sai.
- agy chạy trong pseudo-terminal (ConPTY qua `pywinpty` trên Windows) vì `agy -p` có thể treo khi không có TTY.
- Hãy kiểm tra giấy phép của model OmniVoice trước khi dùng cho kênh kiếm tiền. Clip nguồn phải là clip bạn có
  quyền sử dụng.
