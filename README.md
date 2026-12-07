# ShortsForge

Thả clip vào, chọn ngôn ngữ, nhận về **video Shorts dọc hoàn chỉnh có lời đọc**, theo phong cách
video tổng hợp camera hành trình mẫu: video nằm giữa màn hình, tiêu đề đỏ/vàng bám phía trên,
5 kiểu phụ đề, vòng tròn, zoom, làm mờ mặt và biển số.

- **agy CLI** (Antigravity) xem clip, phân tích, viết kịch bản và dựng video chưa có lời đọc.
- **OmniVoice** (mã nguồn mở, chạy trên card NVIDIA của bạn) đọc lời bằng ngôn ngữ đã chọn.
- **Code Python** kiểm tra kết quả của agy, ghép lời đọc, hạ tiếng gốc khi có lời đọc, chuẩn hoá âm lượng.

```
1 Giao diện → 2 agy xem clip → 3 agy viết kịch bản → 4 agy dựng video
→ 5 OmniVoice đọc → 6 Ghép tiếng → 7 agy kiểm tra (sửa tối đa 2 vòng) → 8 MP4 + ảnh bìa + caption
```

## Cài đặt (Windows + card NVIDIA)

Cần có sẵn:
1. **Python 3.11** ([python.org](https://www.python.org/downloads/)), nhớ tick *Add python.exe to PATH*.
2. **Driver NVIDIA** mới (hỗ trợ CUDA 12.8).
3. **Antigravity CLI (`agy`)**. Sau khi cài, mở *Command Prompt*, gõ `agy` và **đăng nhập Google một lần**.
   Chế độ chạy tự động `agy -p` không tự đăng nhập được.

Rồi bấm đúp **`install_windows.bat`**. File này sẽ:
- tạo môi trường `.venv`
- cài PyTorch bản CUDA, Gradio, OmniVoice
- tải font
- cài ffmpeg nếu chưa có
- chạy kiểm tra

Cài xong ffmpeg thì đóng cửa sổ và mở lại. Kiểm tra lại bất cứ lúc nào bằng:

```bash
.venv\Scripts\python cli.py check
```

## Tạo giọng đọc (một lần cho mỗi giọng)

Mỗi ngôn ngữ cần một **giọng mẫu do người bản xứ đọc**: 10–20 giây, một người nói rõ, không nhạc nền.
Chỉ dùng giọng của bạn hoặc của người đã đồng ý cho nhân bản giọng.

```bash
.venv\Scripts\python scripts\make_voice.py --lang vi --voice vi_nam --ref mau_vi.wav
```

```bash
.venv\Scripts\python scripts\make_voice.py --lang ko --voice ko_nam --ref mau_ko.wav --ref-text "안녕하세요 ..."
```

Giọng được lưu vào `voices/<lang>/` kèm một file `.sample.wav` để nghe thử. Danh sách giọng của mỗi ngôn ngữ
nằm trong `languages/<lang>.yaml`. Muốn thêm giọng thì thêm một dòng vào mục `voices` rồi chạy lệnh trên.

## Dùng

Bấm đúp **`run.bat`**, trình duyệt mở `http://127.0.0.1:7860`:
1. Kéo thả một hoặc nhiều clip.
2. Chọn **ngôn ngữ video** (Tiếng Việt, 한국어, English, 日本語, 中文) và **giọng đọc** (bấm *Nghe thử*).
3. **Thời lượng**: để *Tự động* thì agy tự quyết theo nội dung, hoặc chọn mức tối đa.
4. Bấm **Tạo video**. Theo dõi 8 trạm. Xem output của agy trong *Nhật ký agy*.
5. Xong thì xem video, tải MP4, ảnh bìa, caption.
6. Muốn sửa lời đọc: mở *Lời đọc*, sửa chữ hoặc thời gian, rồi bấm **Lưu, đọc lại câu đã sửa và ghép lại**.
   Chỉ các câu đã sửa được đọc lại.

Chạy không cần giao diện:

```bash
.venv\Scripts\python cli.py run clip1.mp4 clip2.mp4 --lang ko
```

```bash
.venv\Scripts\python cli.py run input\*.mp4 --lang vi --voice vi_nu --max-sec 90 --bgm assets\bgm\nhac.mp3
```

Mỗi lần làm video là một thư mục trong `jobs/` (clip, `TASK.md` gửi agy, kết quả trong `out/`, nhật ký trong `logs/`).

## Chỉnh phong cách

- **`STYLE.md`**: luật dựng rút ra từ video mẫu (khuôn hình, chữ, hiệu ứng, thời lượng, lời đọc).
  agy đọc file này mỗi lần dựng, nên muốn đổi kiểu video thì sửa ở đây.
- **`languages/<lang>.yaml`**: font, giới hạn tốc độ đọc (`max_rate`), độ dài dòng phụ đề, giọng.
  Có thể đổi sang bản OmniVoice tinh chỉnh tiếng Việt bằng dòng `tts_model`.
- **`settings.yaml`**: đường dẫn agy, model, thời gian chờ, mức hạ tiếng gốc, nhạc nền, âm lượng −14 LUFS.

Thêm ngôn ngữ mới: chép một file yaml trong `languages/`, đổi `code`, font, `max_rate`, rồi tạo giọng mẫu.

## Khi có lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| `agy chưa đăng nhập` | Mở cmd, gõ `agy`, đăng nhập Google, rồi chạy lại |
| agy chạy mãi không xong | Tăng `agy.run_timeout_sec` / `print_timeout` trong `settings.yaml`. Xem `jobs/<job>/logs/agy.log` |
| `agy chưa tạo đúng kết quả sau khi sửa` | Lỗi cụ thể nằm trong thông báo và `jobs/<job>/FIX.md`. Có thể làm `STYLE.md` rõ hơn |
| agy dừng để hỏi quyền | Giữ `agy.skip_permissions: true`, hoặc cho phép thư mục `jobs` trong cài đặt của agy |
| `PyTorch không thấy GPU` | Cập nhật driver NVIDIA, chạy lại `install_windows.bat` |
| `Chưa có giọng mẫu` | Chạy `scripts\make_voice.py` cho giọng đó |
| Chữ hiện ô vuông | Font sai ngôn ngữ: chạy `scripts\download_fonts.py`, kiểm tra `fonts` trong yaml |

## Test

```bash
.venv\Scripts\python -m pytest -q
```

Test dùng một agy giả (`tests/fake_agy.py`) và giọng giả (`SHORTSFORGE_FAKE_TTS=1`), nên chạy được
cả khi không có agy và GPU. Test chạy trọn 8 trạm, vòng sửa khi câu đọc quá nhanh, và sửa tay rồi đọc lại.

## Lưu ý

- agy tự dựng nên kết quả mỗi lần chạy có thể khác nhau. Code luôn kiểm tra 3 file agy trả về
  (đúng định dạng, đúng mốc thời gian, tốc độ đọc) và gửi lại agy sửa khi sai.
- `agy -p` từng có lỗi không in gì hoặc treo khi chạy qua subprocess, nên tool chạy agy trong
  pseudo-terminal (ConPTY qua `pywinpty` trên Windows) và đọc kết quả từ file, không dựa vào stdout.
- Hãy kiểm tra giấy phép của model OmniVoice bạn chọn trước khi dùng cho kênh có kiếm tiền.
  Clip nguồn cũng phải là clip bạn có quyền sử dụng.
